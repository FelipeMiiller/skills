# Zod-only Validation (sem class-validator)

> Como usar `nestjs-zod` + `@Z` decorators em todos os bounded contexts.
> A regra é: **Zod é a única fonte de validação**. Sem `class-validator`.

## Dependências

```json
{
  "dependencies": {
    "zod": "^3.25",
    "nestjs-zod": "^4.0"
  }
}
```

> ⚠️ **NÃO** instale `class-validator` nem `class-transformer`. Removidos do
> stack em 2026-08-29.

## Pipe global (em `src/main.ts`)

```ts
import { ZodValidationPipe } from "nestjs-zod";
app.useGlobalPipes(new ZodValidationPipe());
```

Único pipe global. Não combine com `ValidationPipe` do Nest (este requer
`class-validator`).

## Schema no controller

```ts
import { Z } from "nestjs-zod";
import { z } from "zod";
import { Body, Controller, Post } from "@nestjs/common";

export const CreateUserSchema = z.object({
  email: z.string().email(),
  password: z.string().min(8),
  name: z.string().min(2),
});

export type CreateUserDto = z.infer<typeof CreateUserSchema>;

@Controller("users")
export class UserController {
  @Post()
  create(@Z("body") body: CreateUserDto) {
    // body já está validado e tipado
    return this.userService.create(body);
  }
}
```

> O `@Z("body")` aplica o schema automaticamente. Sem ele, o body
> seria `unknown`.

## Schema com query + params

```ts
export const ListUsersSchema = z.object({
  page: z.coerce.number().int().min(1).default(1),
  pageSize: z.coerce.number().int().min(1).max(100).default(20),
  role: z.enum(["admin", "operator", "consumer"]).optional(),
});

export type ListUsersQuery = z.infer<typeof ListUsersSchema>;

@Controller("users")
export class UserController {
  @Get()
  list(@Z("query") query: ListUsersQuery) {
    return this.userService.list(query);
  }
}
```

## Swagger integration

O `nestjs-zod` gera automaticamente os schemas Swagger a partir do Zod:

```ts
import { ApiProperty } from "@nestjs/swagger";

// Opcionalmente, adicione @ApiProperty para melhorar a documentação
class CreateUserBody {
  @ApiProperty({ example: "user@example.com" })
  email!: string;
  @ApiProperty({ example: "StrongP@ss123" })
  password!: string;
  @ApiProperty({ example: "João da Silva" })
  name!: string;
}
```

Ou use `zod-to-openapi` (skill `nextjs-seo` recomenda):

```ts
import { extendZodWithOpenApi } from "zod-to-openapi";
extendZodWithOpenApi(z);
```

## Tratamento de erros de validação

`nestjs-zod` lança `ZodError` automaticamente. Configure um exception
filter global:

```ts
// src/common/filters/zod-exception.filter.ts
import { ArgumentsHost, Catch, ExceptionFilter, HttpStatus } from "@nestjs/common";
import { ZodError } from "zod";
import { Response } from "express";

@Catch(ZodError)
export class ZodExceptionFilter implements ExceptionFilter {
  catch(exception: ZodError, host: ArgumentsHost) {
    const ctx = host.switchToHttp();
    const response = ctx.getResponse<Response>();

    response.status(HttpStatus.BAD_REQUEST).json({
      statusCode: HttpStatus.BAD_REQUEST,
      message: "Validation failed",
      errors: exception.flatten().fieldErrors,
    });
  }
}
```

Registre no `main.ts`:

```ts
app.useGlobalFilters(new ZodExceptionFilter());
```

## Compartilhamento de schemas

Schemas Zod vivem em `src/<bounded-context>/contracts/` e são
**importados literalmente** pelo frontend:

```ts
// src/identity/contracts/user.schema.ts
export const UserSchema = z.object({
  id: z.string().ulid(),
  email: z.string().email(),
  name: z.string(),
  role: z.enum(["admin", "operator", "consumer"]),
  createdAt: z.string().datetime(),
});

export type UserDto = z.infer<typeof UserSchema>;
```

Frontend importa o mesmo schema via `packages/types` (skill `bff-nextjs`
§ "HTTP routes do BFF"):

```ts
// packages/types/src/user.ts
export { UserSchema, type UserDto } from "@/server/modules/identity/contracts/user.schema";
```

## Anti-patterns

❌ Misturar `class-validator` e `Zod` no mesmo projeto — escolha um
❌ `app.useGlobalPipes(new ValidationPipe(...))` — usar só `ZodValidationPipe`
❌ Validar manualmente no service (`if (!body.email) throw ...`) — Zod no pipe global já garante
❌ Schema duplicado (DTO + Zod) — usar só Zod + `z.infer<>` para o tipo
❌ `@Body()` sem `@Z(...)` — body chega como `unknown`, sem validação