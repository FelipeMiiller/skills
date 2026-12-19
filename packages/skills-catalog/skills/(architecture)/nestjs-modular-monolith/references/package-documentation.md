# Package Canonical Documentation Standards

> **Context:** Every package / bounded context module within the modular monolith (in `packages/*`) MUST maintain comprehensive, self-contained documentation starting with a canonical `README.md` at its root.

---

## 0. Regra de Ouro: Sincronização Contínua (Mandatório & Sempre)

> [!IMPORTANT]
> **A todo momento em que qualquer alteração for feita no código, os documentos correspondentes DEVEM ser atualizados imediatamente. SEMPRE.**
> NUNCA faça commits ou encerre tarefas sem atualizar o `README.md` do package/shared, a pasta `docs/` e o `STATE.md`. Código sem documentação atualizada é considerado código quebrado.

---

## 1. Por que essa regra é mandatória?

Esta documentação serve como a **fonte da verdade arquitetural e operacional** tanto para desenvolvedores humanos quanto, de forma crítica, para **Agentes de IA**.

Qualquer IA ou engenheiro que interagir com o package deve entender imediatamente:
1. O que o package faz e quais fronteiras de bounded context ele governa.
2. Como a arquitetura interna está organizada (Pattern 1 Flat vs Pattern 2 Subdomínios, entidades e camadas Clean Architecture).
3. Como outros packages ou o frontend devem consumir suas APIs, serviços e eventos.
4. Regras de persistência, chaves (UUIDv7 mandatório na aplicação via RFC 9562), soft-delete e ciclo de vida.
5. Passo a passo para implementar novas funcionalidades, endpoints ou regras de negócio no package.
6. Como rodar testes (unitários, integração real com Postgres e E2E) e critérios de qualidade.

---

## 2. Estrutura Obrigatória do `README.md` do Package

Todo `README.md` na raiz de um package deve conter as seguintes seções estruturadas:

1. **Visão Geral & Bounded Context**:
   - Nome do package (`@platform/<nome>`) e objetivo de negócio.
   - Padrão arquitetural adotado (Pattern 1 Flat vs Pattern 2 Subdomain-Based).
   - ADRs e decisões arquiteturais governantes (links para `docs/adr/ADR-*.md`).

2. **Arquitetura & Subdomínios**:
   - Tabela ou matriz descrevendo cada subdomínio/componente interno e suas responsabilidades.
   - Entidades de domínio, agregados e value objects.
   - Dependências permitidas e proibidas.

3. **Persistência & Banco de Dados**:
   - Tabelas governadas com prefixo/namespace específico (ex: `iam_*`, `catalog_*`).
   - Padrão canônico de colunas: `...defaultColumns()` com UUIDv7 obrigatório (RFC 9562).
   - Políticas de soft-delete (`deleted_at`), índices parciais (`WHERE deleted_at IS NULL`) e expurgo permanente.

4. **Guia de Integração (Como Consumir)**:
   - Como importar o módulo principal (ex: `CatalogModule`, `IamModule`).
   - Serviços públicos exportados pelo barrel `index.ts`.
   - DTOs, schemas Zod e tipos compartilhados.
   - Permissões RBAC expostas e eventos emitidos/escutados.

5. **Guia de Implementação (Como Estender e Desenvolver)**:
   - Passo a passo para adicionar novo endpoint, comando, query ou subdomínio.
   - Padrões de injeção de dependência e transações (`this.dbService.transaction`).
   - Tratamento de exceções canônicas de domínio.

6. **Testes & Validação**:
   - Comandos para executar testes unitários, testes de integração reais (PostgreSQL sem mocks, porta 5433) e E2E.
   - Localização das fixtures e factories de teste (`test-utils/`).

---

## 3. Modularização da Documentação (`docs/`)

Para evitar que o `README.md` principal fique excessivamente longo ou difícil de navegar:
- O `README.md` deve ser o **guia mestre executivo e de onboarding**.
- Detalhes exaustivos (ex: tabelas com dezenas de endpoints REST e payloads completos, matrizes de cálculo complexas, fluxogramas de máquina de estado, manuais de migração) devem ser extraídos para arquivos específicos dentro de `docs/` do próprio package:
  - `packages/<nome>/docs/endpoints.md` — Contratos HTTP detalhados.
  - `packages/<nome>/docs/domain-rules.md` — Fórmulas matemáticas, regras de precificação, algoritmos de FTS.
  - `packages/<nome>/docs/state-machine.md` — Transições de estado de pedidos, reservas ou pagamentos.
- O `README.md` DEVE conter links diretos clicáveis para esses documentos complementares.

---

## 4. Documentação de Packages Compartilhados (`shared/`)

A pasta `shared/` obedece a uma divisão arquitetural estrita e **cada elemento DEVE ter seu próprio README.md**:

1. **`shared/common/` (`@shared/common`)**:
   - Pure TypeScript, **zero** `@Module()` do NestJS.
   - Contém serviços puros, utilitários (`core/utils`), filtros de exceção Fastify (`core/filters`), exceções de domínio (`core/exceptions`) e schemas Zod base (`core/types`).
   - Seu `README.md` deve documentar a árvore de utilitários, schemas e como registrar os filtros globais.

2. **`shared/modules/` (`@shared/*`)**:
   - Módulos de infraestrutura completos do NestJS.
   - **Cada um dos 8 módulos possui seu próprio README.md**:
     - `persistences/`: `@shared/persistences` (DatabaseModule `@Global()`, Pool, Drizzle, `uuidV7Column()`, `defaultColumns()`).
     - `auth/`: `@shared/auth` (Guards, decorators `@TenantId()`, `@Public()`, cookies httpOnly).
     - `config/`: `@shared/config` (ConfigService Zod-validated, baseEnvSchema).
     - `loggers/`: `@shared/loggers` (Pino structured logger `@Global()`).
     - `integrations/`: `@shared/integrations` (RabbitMQ config e contratos de integração/notificação).
     - `event/`: `@shared/event` (EventModule `@Global()`, EventEmitter in-process).
     - `cache/`: `@shared/cache` (CacheModule `@Global()`, Redis).
     - `http-client/`: `@shared/http-client` (HttpClientModule, Axios).
   - Um arquivo índice `shared/README.md` e `shared/modules/README.md` consolida e explica o papel de cada módulo.

