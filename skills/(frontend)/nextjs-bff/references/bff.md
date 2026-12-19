# BFF — Route → Controller → Service

## Request Lifecycle

```
HTTP Request
  → app/api/{feature}/route.ts          ← extracts params only
    → modules/{feature}/feature.controller.ts  ← validates, try/catch
      → modules/{feature}/feature.service.ts   ← calls external API
        → External API (FastAPI / APIM)
    → NextResponse.json(...)
```

## Layer Rules

### Route (`app/api/{feature}/route.ts`)
- Extracts path/query/body params. Delegates to controller.
- ❌ No business logic. ❌ No try/catch. ❌ No direct API calls.

### Controller (`modules/{feature}/feature.controller.ts`)
- Validates input with Zod. Calls service. Handles try/catch. Returns `NextResponse`.
- ❌ No direct external API calls.

### Service (`modules/{feature}/feature.service.ts`)
- Calls external APIs. Throws `Exception` on failure.
- ❌ No `NextResponse`. ❌ No response formatting.

## Error Handling — Always use `Exception`

```typescript
import { Exception } from '@/lib/exceptions/exceptions';
import HTTP_STATUS from '@/lib/constants/http-status-codes';

// In service — throw on failure
if (!config.apiKey) {
  throw new Exception(
    HTTP_STATUS.INTERNAL_SERVER_ERROR.code,
    'Erro interno. Consulte o administrador.',
    'Missing API key in environment',  // internal detail for logs
  );
}

// In controller — catch and format
try {
  const result = await service.execute(input);
  return NextResponse.json(result);
} catch (error) {
  if (error instanceof Exception) {
    return NextResponse.json({ message: error.message }, { status: error.statusCode });
  }
  return NextResponse.json({ message: 'Erro interno' }, { status: 500 });
}
```

❌ Never `throw new Error('...')` — always `throw new Exception(...)`.

## Zod Validation in Controller

```typescript
import { z } from 'zod';

const InputSchema = z.object({
  query: z.string().min(1),
  page: z.coerce.number().int().positive().default(1),
});

export async function handleGet(params: unknown) {
  const parsed = InputSchema.safeParse(params);
  if (!parsed.success) {
    throw new Exception(HTTP_STATUS.UNPROCESSABLE_ENTITY.code, 'Dados inválidos', parsed.error.message);
  }
  return service.execute(parsed.data);
}
```

## Code Example

```typescript
// app/api/{resource}/route.ts
export async function GET(request: NextRequest) {
  const query = request.nextUrl.searchParams.get('q');
  return controller.handleGet({ query });
}

// modules/{feature}/{feature}.controller.ts
export async function handleGet(params: unknown) {
  const { query } = InputSchema.parse(params);
  try {
    const data = await featureService.search(query);
    return NextResponse.json(data);
  } catch (error) {
    if (error instanceof Exception) {
      return NextResponse.json({ message: error.message }, { status: error.statusCode });
    }
    throw error;
  }
}

// modules/{feature}/{feature}.service.ts
export async function search(query: string) {
  const resp = await fetchClient({ input: `/items/${query}`, init: { method: 'GET' } }, EntitySchema);
  if (!resp) throw new Exception(HTTP_STATUS.NOT_FOUND.code, 'Recurso não encontrado');
  return resp;
}
```
