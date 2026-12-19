
# Swagger Completo — NestJS

O Swagger é a fonte de verdade da API. Um OpenAPI YAML bem documentado permite que IAs e ferramentas de frontend (ex: openapi-fetch, Orval, Kiota) gerem clientes tipados automaticamente. **Quanto mais completo, melhor a integração.**

---

## Checklist de Cobertura

### `main.ts` — Configuração global
- [ ] `DocumentBuilder` com `.setTitle()`, `.setDescription()`, `.setVersion()`
- [ ] `.addServer('http://localhost:<PORT>', 'Local Development')`
- [ ] `.addBearerAuth(...)` se a API usar JWT
- [ ] `SwaggerModule.setup('api', app, document, { jsonDocumentUrl: '/api-json', yamlDocumentUrl: '/api-yaml' })`
- [ ] Description inclui links para `/api-json` e `/api-yaml`

### Controllers — Decorators obrigatórios
Cada endpoint **deve** ter:
- [ ] `@ApiOperation({ summary: '...' })` — descrição curta do que faz
- [ ] `@ApiResponse({ status: XXX, description: '...' })` — **todos** os status possíveis (200, 201, 204, 400, 401, 403, 404, 409)
- [ ] `@ApiBody({ type: XxxDto })` — em **todo** endpoint com `@Body()`
- [ ] `@ApiParam({ name: '...', type: String })` — em **todo** `@Param()`
- [ ] `@ApiQuery({ name: '...', ... })` — em **todo** `@Query()`
- [ ] `@ApiBearerAuth()` na classe ou no método se protegido por JWT
- [ ] `@ApiTags('nome-do-grupo')` na classe

### DTOs de Request — Cada campo deve ter:
- [ ] `@ApiProperty({ description: '...', example: ... })` — campos obrigatórios
- [ ] `@ApiPropertyOptional({ description: '...', example: ... })` — campos opcionais
- [ ] `example` com valor realista (não use "string" ou "number" genéricos)

### DTOs de Response — Cada campo deve ter:
- [ ] `@ApiProperty()` ou `@ApiPropertyOptional()` em todos os campos
- [ ] `type` correto (evitar `type: Object` — prefira classes concretas)
- [ ] Herança de `DefaultResponseDto` deve ter os campos base decorados

### `@ApiResponse` com tipo:
- [ ] Usar `type: XxxResponseDto` em respostas 200/201 para que o schema apareça no YAML
- [ ] Para listas usar `type: [XxxResponseDto]` ou `isArray: true`

---

## Padrões deste Projeto

### Estrutura de arquivos
```
packages/identity/<dominio>/http/
  rest/
    <nome>.controller.ts        ← decorators nos endpoints
  dto/
    request/
      create-xxx.dto.ts         ← @ApiProperty em todos os campos
      update-xxx.dto.ts         ← PartialType(@nestjs/swagger) p/ herdar
    response/
      xxx-response.dto.ts       ← @ApiProperty + @Expose()
```

### AuthResponseDto (tokens JWT)
```ts
import { ApiProperty } from '@nestjs/swagger';

export class AuthResponseDto {
  @ApiProperty({ example: 'eyJhbG...' })
  accessToken: string;

  @ApiProperty({ example: 'eyJhbG...' })
  refreshToken: string;
}
```

### Exemplo de controller completo
```ts
@Post()
@ApiOperation({ summary: 'Cria um recurso' })
@ApiBody({ type: CreateXxxDto })
@ApiResponse({ status: 201, type: XxxResponseDto, description: 'Criado com sucesso' })
@ApiResponse({ status: 400, description: 'Dados inválidos' })
@ApiResponse({ status: 409, description: 'Já existe' })
async create(@Body() dto: CreateXxxDto): Promise<XxxResponseDto> { ... }
```

### Exemplo de DTO de request
```ts
export class CreateXxxDto {
  @ApiProperty({ description: 'Nome do recurso', example: 'Meu Recurso', maxLength: 255 })
  @IsString()
  @IsNotEmpty()
  @MaxLength(255)
  readonly Name: string;

  @ApiPropertyOptional({ description: 'Descrição opcional', example: 'Detalhe adicional' })
  @IsString()
  @IsOptional()
  readonly Description?: string;
}
```

---

## Zod + Swagger (Standard Schema)

> **Regra (2026-09-02):** Como já usamos **Zod 3** para validação em todo o backend
> (skill `nestjs-modular-monolith` § 5.7.2 — Config Per Package with Zod),
> NOSSOS DTOs DEVEM usar Zod como source-of-truth, e o Swagger deve ser gerado
> a partir deles — não duplicar schema com `@ApiProperty` + `class-validator`.

### Por que Zod + Swagger

| Abordagem | Problema |
|---|---|
| `class-validator` + `@ApiProperty` | **2 fontes de verdade** — drift entre runtime e OpenAPI |
| `zod` schema + converter | **1 fonte de verdade** — Zod é usado em runtime E pelo Swagger |

### Abordagem 1 — Standard Schema nativo (recomendado)

A partir do NestJS 11+, os decorators de rota aceitam schemas compatíveis com
[Standard Schema](https://standardschema.dev/) via a opção `schema`. Se a sua
biblioteca de validação implementa `~standard.jsonSchema`, o Nest converte
automaticamente — **zero configuração extra**.

```ts
import { z } from 'zod';
import { Body, Controller, Post } from '@nestjs/common';
import { ApiOperation } from '@nestjs/swagger';

const createUserSchema = z.object({
  name: z.string().min(1).max(255),
  email: z.string().email(),
  age: z.number().int().positive().optional(),
  role: z.enum(['admin', 'user']).default('user'),
});

@Controller('users')
export class UsersController {
  @Post()
  @ApiOperation({ summary: 'Cria um usuário' })
  create(
    @Body({ schema: createUserSchema }) dto: z.infer<typeof createUserSchema>,
  ) {
    return this.usersService.create(dto);
  }
}
```

**Resultado:** o schema Zod aparece automaticamente no OpenAPI gerado.

### Abordagem 2 — `zod-openapi` (componentes compartilhados)

Para projetos que precisam **componentes reutilizáveis** no OpenAPI (definições
hoisted para `$ref`), use `zod-openapi`:

```bash
yarn add -D zod-openapi
```

```ts
// main.ts
import { createSchema } from 'zod-openapi';
import type { SwaggerDocumentOptions } from '@nestjs/swagger';

const documentOptions: SwaggerDocumentOptions = {
  standardSchemaConverter: (schema, { schemaType }) => {
    const converted = createSchema(schema as never, {
      io: schemaType,                    // 'input' | 'output'
      openapiVersion: '3.0.0',
    });
    return {
      schema: converted.schema,
      components: converted.components,  // ← hoisted $ref definitions
    };
  },
};

const documentFactory = () =>
  SwaggerModule.createDocument(app, config, documentOptions);
```

### Abordagem 3 — Suporte multi-biblioteca (Zod + Valibot)

Se você mistura bibliotecas, **sempre** discrimine pelo vendor antes de chamar
o converter — passar schema errado throws em runtime:

```ts
import { createSchema } from 'zod-openapi';
import { toJsonSchema } from '@valibot/to-json-schema';

function hasVendor(schema: unknown, vendor: string): boolean {
  return (
    !!schema &&
    typeof schema === 'object' &&
    (schema as { '~standard'?: { vendor?: string } })['~standard']?.vendor === vendor
  );
}

const documentOptions: SwaggerDocumentOptions = {
  standardSchemaConverter: (schema, { schemaType }) => {
    if (hasVendor(schema, 'zod')) {
      const c = createSchema(schema as never, { io: schemaType, openapiVersion: '3.0.0' });
      return { schema: c.schema, components: c.components };
    }
    if (hasVendor(schema, 'valibot')) {
      return {
        schema: toJsonSchema(schema as never, {
          target: 'openapi-3.0',
          typeMode: schemaType,
        }),
      };
    }
    return undefined;  // ← fallback para conversão nativa do Nest
  },
};
```

### IMPORTANTE: `schemaType` importa!

| Posição | Tipo | Quando |
|---|---|---|
| Request body / query / params | `input` | O que o cliente envia |
| Response body | `output` | O que o handler retorna após parsing |

Se seu schema tem `.transform()` ou `.default()`, o shape **muda** entre input e output.
**Passe `schemaType` direto** ao converter — não hardcode `'input'`.

### Migração de `class-validator` → Zod

```ts
// ❌ ANTES (2 fontes de verdade)
export class CreateUserDto {
  @ApiProperty({ example: 'Felipe' })
  @IsString() @IsNotEmpty() @MaxLength(255)
  readonly name!: string;

  @ApiPropertyOptional({ example: 'felipe@x.com' })
  @IsEmail() @IsOptional()
  readonly email?: string;
}

// ✅ DEPOIS (1 fonte de verdade)
export const CreateUserSchema = z.object({
  name: z.string().min(1).max(255),
  email: z.string().email().optional(),
});
export type CreateUserDto = z.infer<typeof CreateUserSchema>;
```

### Quando usar `class-validator` ainda

Em código legado ou libs de terceiros que dependem de `@Type(() => ...)`, manter
`class-validator` + `@ApiProperty` é aceitável — mas isso é dívida técnica a ser
paga.

---

## Processo de Auditoria

Ao verificar se o Swagger está completo:

1. **Liste todos os controllers** com `file_search('packages/**/*.controller.ts')`
2. Para cada controller, verifique:
   - Todos os `@Body()` têm `@ApiBody`?
   - Todos os `@Param()` têm `@ApiParam`?
   - Todos os `@Query()` têm `@ApiQuery`?
   - Todos os endpoints têm `@ApiOperation` e `@ApiResponse` para cada status?
3. **Liste todos os DTOs de request/response** com `file_search('packages/**/dto/**/*.dto.ts')`
4. Para cada DTO, verifique se todos os campos têm `@ApiProperty` ou `@ApiPropertyOptional`
5. Verifique o `main.ts`: `.addServer()`, `.addBearerAuth()`, `jsonDocumentUrl`, `yamlDocumentUrl`

---

## Geração do YAML para IA / Frontend

O arquivo YAML é servido automaticamente em `/api-yaml` quando configurado no `main.ts`.

Para baixar e salvar localmente (útil para CI ou consumo por ferramentas):
```bash
curl http://localhost:3005/api-yaml -o openapi.yaml
```

Ferramentas que consomem o YAML gerado:
- **Orval** — gera hooks React (TanStack Query) + tipos TypeScript
- **openapi-fetch** — cliente fetch tipado
- **Kiota** — cliente SDK multiplatform (Microsoft)
- **openapi-generator** — múltiplos targets

---

## Erros Comuns

| Sintoma no Swagger UI | Causa | Correção |
|---|---|---|
| `properties: {}` em DTO | Campos sem `@ApiProperty` | Adicionar `@ApiProperty` em todos os campos |
| Request body ausente | `@Body()` sem `@ApiBody` | Adicionar `@ApiBody({ type: XxxDto })` |
| Schema `{}` na resposta | `@ApiResponse` sem `type:` | Adicionar `type: XxxResponseDto` |
| Parâmetro não aparece | `@Param()` sem `@ApiParam` | Adicionar `@ApiParam({ name: '...' })` |
| Endpoint sem descrição | Sem `@ApiOperation` | Adicionar `@ApiOperation({ summary: '...' })` |
| Servidor errado na UI | Sem `.addServer()` | Adicionar no `DocumentBuilder` |

---

## Auditoria Automatizada

Este skill inclui um script de auditoria que valida automaticamente a completude dos DTOs:

```bash
# Rodar do diretório raiz do monorepo
bash .agents/skills/swagger-complete/scripts/audit-dtos.sh

# Modo strict (exit code 1 se houver pendências)
bash .agents/skills/swagger-complete/scripts/audit-dtos.sh --strict

# Auditar um path específico
bash .agents/skills/swagger-complete/scripts/audit-dtos.sh packages/identity/authentication
```

### O que o script verifica

Para cada `@ApiProperty` / `@ApiPropertyOptional`:

| Atributo | Obrigatório | Notas |
|----------|-------------|-------|
| `description` | ✅ | Descrição legível humana |
| `example` | ✅ | Valor realista (não `"string"`, `"number"`, `"uuid"`) |
| `format` | ⚠️ | `email`, `uri`, `uuid`, `date-time`, `password` quando aplicável |
| `enum` | ⚠️ | Lista de valores quando aplicável |
| `maxLength` / `minLength` | ⚠️ | Para strings |
| `minimum` / `maximum` | ⚠️ | Para numbers (latitude/longitude, etc.) |

### Exceções automáticas

- **Campos boolean** (example: `true` ou `false`) — não exigem `format` ou `bounds`
- **Tokens JWT** (description contém "JWT") — não exigem `format` ou `bounds`
- **Enums** — `enum:` substitui `format` e bounds
- **UUIDs** com `format: 'uuid'` — não precisam de length bounds (tamanho fixo)

### Saída do script

```
✓ packages/.../auth-response.dto.ts              fields= 2 desc:0 ex:0 fmt:0 bound:0 generic:0
⚠ packages/.../create-address.dto.ts            fields=12 desc:0 ex:9 fmt:11 bound:2 generic:0

══════════════════════════════════════════════════════════════════════
  Resumo
══════════════════════════════════════════════════════════════════════
Arquivos auditados:        20
Campos totais:             73
Arquivos com pendências:   3

Faltam:
  description:             0
  example:                 12
  format/enum/type:        15
  maxLength/minimum/...:   5
  examples genéricos:      0

Score de completude:       78%
```

### Arquivos relacionados

```
.agents/skills/swagger-complete/
├── SKILL.md              ← Este arquivo
└── scripts/
    └── audit-dtos.sh     ← Script de auditoria automatizada
```
