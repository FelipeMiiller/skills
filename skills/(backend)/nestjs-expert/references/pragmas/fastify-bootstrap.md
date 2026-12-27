> **Legacy note (merged skill):** Felipe no longer uses the Fastify
> adapter. Default is `@nestjs/platform-node` (`NodeAdapter`); Express and Fastify are legacy only (
> Nest >= 12.3). This reference is preserved for existing Fastify projects;
> translate plugin/middleware specifics to Express equivalents in new code.

# Fastify Bootstrap — `src/main.ts`

> Referência do `main.ts` da the project. Versão
> estável em 2026-08-29, com Fastify 5 + Zod 3 + Swagger 12.

## Versão completa (referência)

```ts
import "reflect-metadata";

import { NestFactory } from "@nestjs/core";
import {
  FastifyAdapter,
  NestFastifyApplication,
} from "@nestjs/platform-fastify";
import helmet from "@fastify/helmet";
import cors from "@fastify/cors";
import cookie from "@fastify/cookie";
import compress from "@fastify/compress";
import { Logger } from "@nestjs/common";
import { DocumentBuilder, SwaggerModule } from "@nestjs/swagger";
import { ZodValidationPipe } from "nestjs-zod";

import { AppModule } from "./app.module.js";

async function bootstrap() {
  const adapter = new FastifyAdapter({
    logger: false,
    trustProxy: true,
  });

  const app = await NestFactory.create<NestFastifyApplication>(
    AppModule,
    adapter,
    { bufferLogs: true },
  );

  // Segurança e infra HTTP
  await app.register(helmet, { contentSecurityPolicy: false });
  await app.register(cors, { origin: true, credentials: true });
  await app.register(cookie);
  await app.register(compress);

  // Único pipe global: Zod (sem class-validator)
  app.useGlobalPipes(new ZodValidationPipe());

  // Swagger / OpenAPI
  const swaggerConfig = new DocumentBuilder()
    .setTitle("the project — API")
    .setDescription(
      "Backend NestJS monólito modular (Fastify + Zod + Drizzle).",
    )
    .setVersion("0.0.1")
    .addBearerAuth()
    .build();
  const document = SwaggerModule.createDocument(app, swaggerConfig);
  SwaggerModule.setup("docs", app, document);

  const port = Number(process.env.PORT ?? 3000);
  await app.listen(port, "0.0.0.0");

  Logger.log(
    `API ouvindo em http://localhost:${port} · Swagger em /docs`,
    "Bootstrap",
  );
}

void bootstrap();
```

## Decisões explicadas

### Fastify em vez de Express

- Performance 3-5x superior em benchmarks sintéticos
- Suporte nativo a `async/await`
- Schema validation integrado (vamos usar Zod como schema source)
- Ecosystem de plugins (`@fastify/helmet`, `@fastify/cors`, etc.)

### Helmet + CORS + Cookie + Compress

- **Helmet** com `contentSecurityPolicy: false` porque o Swagger UI
  precisa de inline scripts/styles. Ativar CSP apenas em produção após
  servir Swagger separadamente.
- **CORS** com `origin: true` (aceita qualquer origem) em dev. Em
  produção, restringir para os domínios conhecidos.
- **Cookie** para autenticação via `httpOnly` cookie (Phase 2 com auth).
- **Compress** para gzip automático em responses > 1KB.

### `ZodValidationPipe` único

- A skill `nestjs-modular-monolith` recomenda validação via Zod schemas.
- `nestjs-zod` provê `ZodValidationPipe` que valida `@Z Body()`,
  `@Z Query()`, `@Z Param()` automaticamente.
- **NÃO** usar `ValidationPipe` do `@nestjs/common` (requer `class-validator`).

### Swagger em `/docs`

- `@nestjs/swagger` gera OpenAPI 3.0 spec.
- `addBearerAuth()` prepara para autenticação JWT na Fase 2.
- `@fastify/static` é **obrigatório** para Fastify servir os assets
  do Swagger UI.

## Comandos para validar

```bash
yarn build
PORT=4000 node dist/main.js &

# Validar
curl -s http://localhost:3001/health
# → {"status":"ok","service":"app-backend","timestamp":"..."}

curl -s http://localhost:3001/
# → {"name":"app-backend","version":"0.0.1","docs":"/docs"}

curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3001/docs
# → 200

curl -s http://localhost:3001/docs-json | head -c 200
# → {"openapi":"3.0.0","paths":{"/health":...},"/":...}}

# Matar
pkill -f 'dist/main.js'
```

## Anti-patterns

❌ `await app.listen(port, 'localhost')` — em produção o container recebe
   requests em `0.0.0.0`, não `localhost`. Use sempre `'0.0.0.0'`.
❌ `useContainer(app.select(AppModule))` para DI custom — o Nest já cuida.
❌ `enableCors()` do `@nestjs/common` em vez de `@fastify/cors` — perdemos
   o ecosystem Fastify.
❌ Adicionar `class-validator` mesmo sem usar — aumenta o bundle.

## Próximas evoluções

- **Phase 2:** adicionar `@fastify/rate-limit` + `@fastify/helmet` com CSP ativo
- **Phase 3:** adicionar `@fastify/jwt` para autenticação stateless
- **Phase 4:** adicionar `@fastify/multipart` para upload de imagens