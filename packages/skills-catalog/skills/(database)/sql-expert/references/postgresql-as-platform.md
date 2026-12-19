# PostgreSQL como plataforma da aplicação — guia completo

> Objetivo: começar (e, dependendo do volume, continuar) usando **só o PostgreSQL** — sem RabbitMQ, sem Redis, sem Elasticsearch e sem banco vetorial separado. Menos serviços = menos custo de infraestrutura, menos deploy, menos monitoramento, menos backup e menos ponto de falha.
>
> Regra de ouro: ferramenta especializada entra quando a **medição** mostrar o gargalo, não por costume. Dependendo da quantidade de usuários, talvez ela nunca precise entrar.

> **Nota de alinhamento (`plataforma-comercio`):** Ao aplicar estes padrões em `backend/`, mantenha **UUIDv7** como chave primária e valores monetários em **centavos inteiros (`integer`/`bigint`)** conforme ADR-019/ADR-020, mesmo nos trechos genéricos do guia que exemplificam `bigint IDENTITY` ou `numeric(10,2)`.

## Sumário

1. [Mapa: o que cada serviço vira dentro do PostgreSQL](#1-mapa-o-que-cada-serviço-vira-dentro-do-postgresql)
2. [Fila de jobs sem RabbitMQ](#2-fila-de-jobs-sem-rabbitmq) (`SKIP LOCKED`, `LISTEN`/`NOTIFY`, Outbox)
3. [Cache sem Redis](#3-cache-sem-redis) (`shared_buffers`, Materialized Views, TTL, Rate Limiting)
4. [Busca textual sem Elasticsearch](#4-busca-textual-sem-elasticsearch) (`tsvector`, `unaccent`, `pg_trgm`)
5. [Índices: a caixa de ferramentas](#5-índices-a-caixa-de-ferramentas) (`B-tree`, `GIN`, `GiST`, `BRIN`, `INCLUDE`, `pg_stat_statements`)
6. [JSONB sem bagunça](#6-jsonb-sem-bagunça-sem-banco-de-documentos) (e `range` types, `citext`, `inet`)
7. [Geolocalização com PostGIS](#7-geolocalização-com-postgis)
8. [Vetores, embeddings e RAG com pgvector](#8-vetores-embeddings-e-rag-com-pgvector)
9. [Conexões e várias instâncias: PgBouncer](#9-conexões-e-várias-instâncias-pgbouncer)
10. [Alta disponibilidade, réplicas e várias instâncias do Postgres](#10-alta-disponibilidade-réplicas-e-várias-instâncias-do-postgres)
11. [Particionamento](#11-particionamento)
12. [Agendamento com pg_cron](#12-agendamento-com-pg_cron)
13. [Segurança multi-tenant com Row-Level Security](#13-segurança-multi-tenant-com-row-level-security) (RLS e Advisory Locks)
14. [Backup e recuperação no tempo (PITR)](#14-backup-e-recuperação-no-tempo-pitr)
15. [Observabilidade mínima](#15-observabilidade-mínima)
16. [Arquitetura de partida (só Postgres)](#16-arquitetura-de-partida-só-postgres)
17. [Quando adicionar a ferramenta especializada](#17-quando-adicionar-a-ferramenta-especializada)
18. [Checklist de início](#18-checklist-de-início)

---

## 1. Mapa: o que cada serviço vira dentro do PostgreSQL

| Necessidade | Serviço que você adiaria | Como o PostgreSQL resolve |
|---|---|---|
| Fila de jobs / background | RabbitMQ, SQS | Tabela de jobs + `FOR UPDATE SKIP LOCKED` |
| Eventos confiáveis | Broker + outbox manual | Padrão **outbox** na mesma transação |
| Notificação em tempo real leve | Pub/Sub | `LISTEN` / `NOTIFY` |
| Cache | Redis, Memcached | `shared_buffers` + cache do SO, views materializadas, tabela de cache com TTL |
| Busca textual | Elasticsearch, Algolia | Full-Text Search (`tsvector`/`tsquery`) + `pg_trgm` + `unaccent` |
| Geolocalização | Serviço de mapas/geo | Extensão **PostGIS** |
| Busca semântica / RAG | Pinecone, Weaviate etc. | Extensão **pgvector** (HNSW) |
| Dados flexíveis | MongoDB | **JSONB** com índice GIN |
| Muitas conexões / várias instâncias da app | — | **PgBouncer** (pooler de conexões) |
| Alta disponibilidade / leitura escalada | — | Replicação física + réplicas de leitura |
| Tabelas gigantes | Sharding manual | Particionamento; **Citus** se precisar distribuir entre nós |
| Séries temporais / métricas | InfluxDB | **TimescaleDB** (extensão) |
| Agendamento de tarefas | Cron externo | **pg_cron** (extensão) |
| Segurança multi-tenant | Filtro só na aplicação | **Row-Level Security (RLS)** |
| Backup / recuperação | Ferramenta externa | `pg_dump`, backup físico + WAL/PITR |

---

## 2. Fila de jobs sem RabbitMQ

### 2.1 Schema da fila

```sql
CREATE TABLE jobs (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tipo          text        NOT NULL,              -- ex.: 'enviar_email', 'gerar_relatorio'
  payload       jsonb       NOT NULL DEFAULT '{}',
  status        text        NOT NULL DEFAULT 'pendente'
                CHECK (status IN ('pendente','processando','concluido','falhou','morto')),
  prioridade    int         NOT NULL DEFAULT 0,    -- maior = mais urgente
  tentativas    int         NOT NULL DEFAULT 0,
  max_tentativas int        NOT NULL DEFAULT 5,
  disponivel_em timestamptz NOT NULL DEFAULT now(), -- agendamento / backoff
  travado_ate   timestamptz,                        -- lease do worker
  worker_id     text,
  ultimo_erro   text,
  chave_unica   text UNIQUE,                        -- idempotência (opcional)
  criado_em     timestamptz NOT NULL DEFAULT now(),
  atualizado_em timestamptz NOT NULL DEFAULT now()
);

-- Índice parcial: só indexa o que está na fila
CREATE INDEX idx_jobs_fila
  ON jobs (prioridade DESC, disponivel_em, criado_em)
  WHERE status = 'pendente';
```

### 2.2 Worker pegando trabalho (o coração da fila)

O `SKIP LOCKED` permite vários workers ao mesmo tempo: cada um pega uma linha diferente, sem duplicar e sem travar os outros.

```sql
-- Dentro de uma transação curta:
UPDATE jobs
SET status = 'processando',
    worker_id = $1,
    travado_ate = now() + interval '5 minutes',
    tentativas = tentativas + 1,
    atualizado_em = now()
WHERE id = (
  SELECT id FROM jobs
  WHERE status = 'pendente'
    AND disponivel_em <= now()
  ORDER BY prioridade DESC, criado_em
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING *;
```

Processe **fora** da transação (não segure conexão/lock durante chamada externa). Ao terminar:

```sql
-- Sucesso
UPDATE jobs SET status = 'concluido', atualizado_em = now() WHERE id = $1;

-- Falha com retry e backoff exponencial (1min, 2min, 4min, 8min...)
UPDATE jobs
SET status = CASE WHEN tentativas >= max_tentativas THEN 'morto' ELSE 'pendente' END,
    disponivel_em = now() + (interval '1 minute' * power(2, tentativas - 1)),
    ultimo_erro = $2,
    atualizado_em = now()
WHERE id = $1;
```

### 2.3 Recuperando jobs de worker que morreu

Se o worker cair no meio, o job fica `processando` com o lease vencido. Um processo periódico devolve para a fila:

```sql
UPDATE jobs
SET status = 'pendente', worker_id = NULL, atualizado_em = now()
WHERE status = 'processando' AND travado_ate < now();
```

### 2.4 Acordando o worker sem polling: LISTEN/NOTIFY

```sql
-- Ao inserir o job (trigger ou na própria aplicação):
SELECT pg_notify('novos_jobs', 'job:' || $1);

-- Worker fica escutando:
LISTEN novos_jobs;
```

`NOTIFY` é leve e transacional (só dispara no commit), mas **não é fila**: se ninguém estiver escutando, a notificação se perde. Por isso a fonte da verdade é a tabela; o `NOTIFY` só evita polling. Mantenha também um polling lento de segurança (ex.: a cada 30s).

> Atenção: `LISTEN` exige conexão dedicada — não funciona atrás do PgBouncer em modo transaction (ver seção 9). Use uma conexão direta separada só para o listener.

### 2.5 Padrão outbox (a vantagem que broker sozinho não dá)

Salvar o dado e criar o job/evento **na mesma transação**: ou os dois acontecem, ou nenhum. Nada de gravar no banco, cair antes de publicar na fila e perder o evento.

```sql
BEGIN;
INSERT INTO pedidos (cliente_id, total) VALUES ($1, $2) RETURNING id;
INSERT INTO jobs (tipo, payload)
VALUES ('pedido_criado', jsonb_build_object('pedido_id', $pedido_id));
COMMIT;
```

### 2.6 Limpeza

Jobs concluídos viram histórico. Apague os antigos em lotes (ou particione por data, seção 11):

```sql
DELETE FROM jobs
WHERE id IN (
  SELECT id FROM jobs
  WHERE status = 'concluido' AND atualizado_em < now() - interval '30 days'
  LIMIT 10000
);
```

**Limites da fila no banco:** volume altíssimo de mensagens/segundo, roteamento complexo (topics, fan-out para muitos consumidores independentes) e desacoplamento entre vários serviços pedem um broker dedicado. Para jobs internos da aplicação, a tabela ganha em simplicidade, inspeção com SQL e consistência.

---

## 3. Cache sem Redis

### 3.1 O cache que já existe

Os dados mais acessados ficam em memória no `shared_buffers`, junto com o cache de páginas do sistema operacional. Consulta repetida sobre dado “quente” muitas vezes nem toca o disco. Antes de cachear, corrija índice e consulta (seção 5) — muito “preciso de Redis” é índice faltando.

### 3.2 Views materializadas para consulta pesada

Pré-calcule relatórios e agregações:

```sql
CREATE MATERIALIZED VIEW vendas_por_dia AS
SELECT date_trunc('day', criado_em) AS dia,
       count(*) AS pedidos,
       sum(total) AS receita
FROM pedidos
GROUP BY 1;

CREATE UNIQUE INDEX ON vendas_por_dia (dia);  -- necessário p/ refresh concorrente

-- Atualiza sem bloquear leituras:
REFRESH MATERIALIZED VIEW CONCURRENTLY vendas_por_dia;
```

Agende o refresh com pg_cron (seção 12) ou via job da fila.

### 3.3 Tabela de cache com TTL (quando precisa de cache explícito)

```sql
CREATE TABLE cache (
  chave      text PRIMARY KEY,
  valor      jsonb NOT NULL,
  expira_em  timestamptz NOT NULL
);

-- Gravar/atualizar
INSERT INTO cache (chave, valor, expira_em)
VALUES ($1, $2, now() + interval '10 minutes')
ON CONFLICT (chave) DO UPDATE
SET valor = EXCLUDED.valor, expira_em = EXCLUDED.expira_em;

-- Ler (ignora expirado)
SELECT valor FROM cache WHERE chave = $1 AND expira_em > now();

-- Limpeza periódica
DELETE FROM cache WHERE expira_em <= now();
```

Serve para: resposta de API externa, configuração, resultado caro e reutilizável, sessão simples. Para sessão, uma tabela `sessoes` com expiração funciona do mesmo jeito.

### 3.4 Rate limiting e contadores

```sql
CREATE TABLE rate_limit (
  chave       text NOT NULL,
  janela      timestamptz NOT NULL,  -- ex.: date_trunc('minute', now())
  contador    int NOT NULL DEFAULT 0,
  PRIMARY KEY (chave, janela)
);

INSERT INTO rate_limit (chave, janela, contador)
VALUES ($1, date_trunc('minute', now()), 1)
ON CONFLICT (chave, janela)
DO UPDATE SET contador = rate_limit.contador + 1
RETURNING contador;
```

**Quando Redis faz falta de verdade:** cache distribuído com expiração fina em altíssima frequência, estruturas em memória com latência extrema, pub/sub entre muitas instâncias, filas leves em volume muito alto. Meça antes.

---

## 4. Busca textual sem Elasticsearch

### 4.1 Full-Text Search

```sql
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

ALTER TABLE posts
ADD COLUMN busca tsvector
GENERATED ALWAYS AS (
  setweight(to_tsvector('portuguese', unaccent(coalesce(titulo,''))), 'A') ||
  setweight(to_tsvector('portuguese', unaccent(coalesce(descricao,''))), 'B')
) STORED;

CREATE INDEX idx_posts_busca ON posts USING GIN (busca);
```

Consulta com ranking (título pesa mais que descrição):

```sql
SELECT *,
  ts_rank(busca, query) AS relevancia
FROM posts,
  websearch_to_tsquery('portuguese', unaccent($1)) AS query
WHERE busca @@ query
ORDER BY relevancia DESC
LIMIT 20;
```

Você ganha: índice em tabela grande, raiz das palavras em português (“programação” ≈ “programar”), stop words ignoradas, ranking e pesos por campo. Evite `ILIKE '%termo%'` como busca principal: o `%` inicial impede índice comum e não há relevância.

### 4.2 Tolerância a erro de digitação (pg_trgm)

```sql
CREATE INDEX idx_posts_titulo_trgm ON posts USING GIN (titulo gin_trgm_ops);

SELECT titulo, similarity(titulo, $1) AS sim
FROM posts
WHERE titulo % $1          -- operador de similaridade
ORDER BY sim DESC
LIMIT 20;
```

Combinação prática: Full-Text Search para a busca principal + `pg_trgm` como “você quis dizer?”.

---

## 5. Índices: a caixa de ferramentas

| Índice | Para quê |
|---|---|
| **B-tree** | Igualdade, intervalos, ordenação (o padrão) |
| **GIN** | Valores compostos: Full-Text Search, JSONB, arrays, trigram |
| **GiST** | Espacial (PostGIS), proximidade, similaridade |
| **BRIN** | Tabelas enormes naturalmente ordenadas (logs, data): índice pequeno e barato |
| **Parcial** | Só o subconjunto que importa (`WHERE status='pendente'`) |
| **Por expressão** | Resultado de função, ex.: `lower(email)` |
| **INCLUDE** | Colunas extras no índice p/ responder sem voltar à tabela |
| **HNSW / IVFFlat** | Vetores do pgvector (seção 8) |

```sql
CREATE INDEX idx_pedidos_cliente_data ON pedidos (cliente_id, criado_em DESC);
CREATE INDEX idx_usuarios_email_lower ON usuarios (lower(email));
CREATE INDEX idx_pedidos_pendentes ON pedidos (criado_em) WHERE status = 'pendente';
```

Índice acelera leitura, mas custa espaço e um pouco de escrita. Meça com `EXPLAIN ANALYZE` (plano real) e descubra as queries que mais consomem com `pg_stat_statements`:

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
-- requer shared_preload_libraries = 'pg_stat_statements' no postgresql.conf

SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;
```

---

## 6. JSONB sem bagunça (sem banco de documentos)

Regra: **coluna** para o estruturado e sempre consultado (nome, preço, status, datas, FKs); **JSONB** para o flexível/opcional (configurações, metadados, payload de integração, atributos que variam por tipo).

```sql
CREATE TABLE produtos (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nome      text NOT NULL,
  preco     numeric(10,2) NOT NULL,
  atributos jsonb NOT NULL DEFAULT '{}'
);

CREATE INDEX idx_produtos_atributos ON produtos USING GIN (atributos);

SELECT * FROM produtos
WHERE atributos @> '{"cor": "preto", "voltagem": "220"}';
```

Você mantém transação ACID, joins e integridade — sem sincronizar um segundo banco. O erro é jogar tudo num JSON gigante e perder tipagem, FK e estatísticas do otimizador.

Tipos úteis além do JSONB: `uuid`, `inet`/`cidr` (IP), `timestamptz`, `numeric` (dinheiro — nunca `float`), arrays, `range` types (intervalos com constraint de não-sobreposição via GiST, ótimo para reservas/agenda), `citext` (texto sem diferenciar caixa).

---

## 7. Geolocalização com PostGIS

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE lojas (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nome        text NOT NULL,
  localizacao geography(Point, 4326) NOT NULL
);

CREATE INDEX idx_lojas_geo ON lojas USING GiST (localizacao);

-- Lojas num raio de 5 km, da mais perto para a mais longe
SELECT nome,
  ST_Distance(localizacao, ST_MakePoint($lng, $lat)::geography) AS metros
FROM lojas
WHERE ST_DWithin(localizacao, ST_MakePoint($lng, $lat)::geography, 5000)
ORDER BY metros;
```

Também responde: ponto dentro de área de atendimento (`ST_Contains`), interseção de regiões, buffers, rotas/áreas. O índice GiST filtra pela área antes do cálculo preciso, então continua rápido com milhões de registros. Dado geográfico fica na mesma transação e no mesmo backup do resto.

---

## 8. Vetores, embeddings e RAG com pgvector

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documentos (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id bigint NOT NULL,
  titulo    text,
  conteudo  text,
  busca     tsvector,               -- p/ busca híbrida
  embedding vector(1536)            -- dimensão do seu modelo
);

CREATE INDEX idx_docs_embedding
  ON documentos USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_docs_busca ON documentos USING GIN (busca);
```

Busca semântica pura:

```sql
SELECT titulo, conteudo
FROM documentos
WHERE tenant_id = $2
ORDER BY embedding <=> $1   -- distância de cosseno
LIMIT 5;
```

**Busca híbrida** (o diferencial): similaridade vetorial + Full-Text Search (termos exatos) + filtros relacionais (tenant, data, permissão) na mesma consulta, com transação e integridade. Sem sincronizar banco vetorial separado.

HNSW = busca aproximada rápida, índice maior, construção mais lenta. IVFFlat = índice menor, precisa de dados para treinar as listas. Para a maioria dos RAGs, HNSW é o padrão.

---

## 9. Conexões e várias instâncias: PgBouncer

Cada conexão com o PostgreSQL custa memória e processo. Várias instâncias da aplicação × dezenas de conexões = banco gastando mais tempo gerenciando conexão do que respondendo query.

**PgBouncer** é um pooler que fica entre a aplicação e o banco:

- Centenas de conexões da aplicação reutilizam poucas conexões reais.
- Modo **transaction** (recomendado): a conexão volta ao pool ao fim de cada transação.
- Menos memória, menos sobrecarga, muito mais estabilidade sob pico.

Cuidados no modo transaction: prepared statements do lado do servidor, `LISTEN/NOTIFY`, advisory locks de sessão e tabelas temporárias não funcionam como numa conexão dedicada — use conexão direta para esses casos pontuais (ex.: o listener da fila).

Do lado do banco, o **MVCC** garante concorrência: quem lê não bloqueia quem escreve e vice-versa; cada transação enxerga uma versão consistente dos dados.

Regras práticas:

- Pool da aplicação pequeno por instância; PgBouncer concentra.
- Transação curta: nunca segure transação aberta esperando API externa ou usuário.
- `statement_timeout` e `idle_in_transaction_session_timeout` configurados para matar query/transação esquecida.

---

## 10. Alta disponibilidade, réplicas e “várias instâncias do Postgres”

São coisas diferentes — não confunda:

1. **PgBouncer** — várias instâncias **da aplicação** falando com um banco (seção 9).
2. **Replicação física (streaming)** — um primário (escrita) + réplicas (leitura e standby). Se o primário cair, uma réplica é promovida. Ferramentas: **Patroni** (failover automático, padrão de mercado), repmgr, ou o serviço gerenciado da nuvem (RDS, Cloud SQL, Neon, Supabase etc.).
3. **Replicação lógica** — copia tabelas específicas entre bancos; serve para migração de versão, CDC (capturar mudanças para outro sistema) e consolidar dados.
4. **Citus** — extensão que distribui tabelas entre vários nós (sharding gerenciado pelo próprio Postgres) quando um servidor só não sustenta escrita/volume.
5. **TimescaleDB** — extensão para séries temporais (métricas, IoT, logs) com compressão e retenção automática.

Ordem natural de crescimento: um primário bem configurado → PgBouncer → réplica de leitura/standby com failover → particionamento → (só se medir necessidade) Citus/sharding.

---

## 11. Particionamento

Tabelas gigantes divididas por data, categoria ou hash. Consulta lê só as partições relevantes; arquivar dado antigo vira `DROP`/`DETACH` de partição, não `DELETE` de milhões de linhas.

```sql
CREATE TABLE eventos (
  id        bigint GENERATED ALWAYS AS IDENTITY,
  criado_em timestamptz NOT NULL,
  tipo      text NOT NULL,
  payload   jsonb NOT NULL DEFAULT '{}',
  PRIMARY KEY (id, criado_em)
) PARTITION BY RANGE (criado_em);

CREATE TABLE eventos_2026_12 PARTITION OF eventos
  FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
```

Candidatas: `jobs`, `eventos`, `logs`, `auditoria`, qualquer tabela que só cresce. Automatize a criação de partições futuras com pg_cron.

---

## 12. Agendamento com pg_cron

```sql
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Refresh da view materializada a cada hora
SELECT cron.schedule(
  'refresh-vendas',
  '0 * * * *',
  $$REFRESH MATERIALIZED VIEW CONCURRENTLY vendas_por_dia$$
);

-- Limpeza de cache expirado a cada 10 minutos
SELECT cron.schedule(
  'limpa-cache',
  '*/10 * * * *',
  $$DELETE FROM cache WHERE expira_em <= now()$$
);
```

Use para: refresh de views, limpeza de cache/jobs antigos, criação de partições, recuperação de jobs travados. (Em serviço gerenciado, confirme se pg_cron está disponível; alternativa é um job recorrente da própria fila.)

---

## 13. Segurança multi-tenant com Row-Level Security

Política no banco define quais linhas cada tenant vê — segurança não depende só de a aplicação lembrar do `WHERE`.

```sql
ALTER TABLE documentos ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON documentos
  USING (tenant_id = current_setting('app.tenant_id')::bigint);

-- Na conexão/transação da requisição:
SET LOCAL app.tenant_id = '42';
```

Combine com PgBouncer em modo transaction usando `SET LOCAL` dentro da transação.

Outros itens de segurança/operação:

- Usuário da aplicação **sem** superuser e sem dono das tabelas.
- Constraints (`CHECK`, `UNIQUE`, FK) como última linha de defesa da integridade.
- **Advisory locks** para exclusão mútua entre instâncias (ex.: só um worker roda a rotina X): `pg_try_advisory_xact_lock(chave)`.

---

## 14. Backup e recuperação no tempo (PITR)

- **Lógico:** `pg_dump`/`pg_restore` — simples, portável, bom para começar e para restaurar tabela específica.
- **Físico + WAL:** backup base + arquivamento contínuo de WAL = restaurar para um **ponto exato no tempo** (ex.: um minuto antes daquele `DELETE` sem `WHERE`). Ferramentas: pgBackRest, Barman, ou o backup do serviço gerenciado.
- Backup que nunca foi restaurado é só uma esperança: **teste a restauração** periodicamente.

---

## 15. Observabilidade mínima

- `pg_stat_statements` — queries que mais consomem (seção 5).
- `EXPLAIN (ANALYZE, BUFFERS)` — plano real de uma query lenta.
- `pg_stat_activity` — quem está conectado, o que está rodando, o que está travado esperando lock.
- `auto_explain` — loga plano de query que passar do limite de tempo.
- Alertas básicos: disco, conexões, replicação atrasada, transação longa aberta, autovacuum atrasado (tabelas com muito update/delete — como `jobs` e `cache` — precisam de vacuum em dia; ajuste `autovacuum` por tabela se necessário).

---

## 16. Arquitetura de partida (só Postgres)

```text
                    ┌──────────────────────────────┐
  App (instância 1) │                              │
  App (instância 2) ├──► PgBouncer ──► PostgreSQL  │ primário
  App (instância N) │        (pool)        │       │
                    └──────────────────────────────┘       │
  Workers (jobs) ──► conexão direta (LISTEN) + pool        ▼
                                            réplica (leitura/standby)
  Dentro do banco:
    • tabelas do domínio + JSONB onde é flexível
    • jobs (fila) + outbox na mesma transação
    • cache (tabela com TTL) + views materializadas
    • Full-Text Search + pg_trgm + unaccent
    • PostGIS (geo) • pgvector (RAG) • RLS (multi-tenant)
    • pg_cron (limpezas/refresh) • pg_stat_statements (medição)
```

Custo: um banco (e o PgBouncer, que é leve) em vez de banco + Redis + RabbitMQ + Elasticsearch + banco vetorial — cada um com sua máquina, deploy, monitoramento e backup.

---

## 17. Quando adicionar a ferramenta especializada

Adicione quando a **medição** mostrar, por exemplo:

- **Redis:** cache distribuído com latência extrema e expiração fina em altíssima frequência; pub/sub entre muitas instâncias; estruturas em memória específicas.
- **RabbitMQ/broker:** volume altíssimo de mensagens, roteamento complexo, muitos consumidores independentes, desacoplamento real entre serviços.
- **Elasticsearch:** busca em escala gigante com relevância/regras muito específicas além do Full-Text Search.
- **Banco vetorial dedicado:** escala extrema de vetores ou requisitos que o pgvector não atende.
- **Sharding/Citus:** escrita além do que um primário bem dimensionado sustenta.

Sair por necessidade comprovada, não por moda de arquitetura. E, dependendo do volume de usuários, esse dia pode nunca chegar — e isso é arquitetura enxuta, não limitação.

---

## 18. Checklist de início

- [ ] PostgreSQL atualizado, usuário da aplicação sem superuser
- [ ] Extensões: `pg_trgm`, `unaccent`, `postgis`, `vector`, `pg_stat_statements`, `pg_cron` (conforme uso)
- [ ] Tabela `jobs` + worker com `SKIP LOCKED` + retry/backoff + recuperação de travados
- [ ] Outbox: job/evento na mesma transação do dado
- [ ] Cache: índices certos → views materializadas → tabela de cache com TTL
- [ ] Busca: `tsvector` gerado + GIN + ranking; `pg_trgm` p/ erro de digitação
- [ ] PgBouncer em modo transaction; conexão direta só p/ `LISTEN`
- [ ] Transações curtas; `statement_timeout` configurado
- [ ] Backup testado (restauração de verdade) + PITR se o dado é crítico
- [ ] `pg_stat_statements` ligado; revisar top queries periodicamente
- [ ] Particionamento nas tabelas que só crescem; limpeza agendada
- [ ] RLS se for multi-tenant
