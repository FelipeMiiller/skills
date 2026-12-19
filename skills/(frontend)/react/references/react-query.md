# React Query + Zod Pattern

> Canonical placement comes from `frontend-architecture`: schemas in
> `communication/<module>/`, requests in its service, the single fetch
> wrapper in `services/fetch/`, React Query hooks in `hooks/`, route
> registries in `config/`. Older paths below in preserved examples map
> to that tree; this reference owns Query *usage*, not placement.

## Standard Flow

1. **Schema + types** in `communication/<module>/<module>.schema.ts`
2. **Communication service** in `communication/<module>/<module>.service.ts`
   — calls the `services/fetch/` wrapper, Zod validates params/body/response
3. **QueryKeys factory** `xxxKeys` in the hook file that owns the queries
4. **Thin hook** in `hooks/` — only `useQuery`/`useMutation` config, no Zod, no `fetch`
5. **Component** — consumes hook, handles `isLoading`, `isError`, `data`

## 1. Schema & Types

```typescript
// communication/entities/entities.schema.ts
import { z } from 'zod';

export const EntitySchema = z.object({
  id: z.string(),
  name: z.string(),
  active: z.boolean(),
});

export const EntityListResponseSchema = z.object({
  success: z.boolean(),
  data: z.array(EntitySchema),
});

export type Entity = z.infer<typeof EntitySchema>;
export type EntityListResponse = z.infer<typeof EntityListResponseSchema>;
```

## 2. Communication service (validation here, not in hook)

```typescript
// communication/entities/entities.service.ts
export const getEntities = (): Promise<Entity[]> =>
  fetchClient(entitiesApiRoutes.list, {
    backend: 'entities-api',
    schema: EntityListResponseSchema, // Zod validation at this boundary
  }).then((response) => response.data);
```

Route paths come from the per-backend registry in `config/routes/`
(`frontend-architecture`); never hardcode a path/URL in the service.

## 3. QueryKeys factory (in the hook file)

```typescript
// hooks/use-entities.ts
export const entitiesKeys = {
  all: ['entities'] as const,
  lists: () => [...entitiesKeys.all, 'list'] as const,
  list: (filters: EntityFilters) => [...entitiesKeys.lists(), filters] as const,
  details: () => [...entitiesKeys.all, 'detail'] as const,
  detail: (id: string) => [...entitiesKeys.details(), id] as const,
};
```

- The factory lives **next to the hook that owns the queries** — never in
  `lib/constants`, never duplicated inline in components.
- Every variant extends `xxxKeys.all`, so one prefix invalidation
  refreshes lists and details together (see Rules).

## 4. Thin Hook

```typescript
// hooks/use-entities.ts
export function useEntities(filters: EntityFilters) {
  const { tenantId, isAuthReady } = useAuthContext();
  return useQuery({
    queryKey: entitiesKeys.list({ tenantId, ...filters }),
    queryFn: () => getEntities(filters), // service handles validation
    enabled: isAuthReady && Boolean(tenantId),
    staleTime: 2 * 60 * 1000,
    retry: 1,
  });
}

export function useUpdateEntity() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: updateEntity,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: entitiesKeys.all }),
  });
}
```

## 5. Component

```typescript
export function EntityList() {
  const { data, isLoading, isError, error } = useEntities();

  if (isLoading) return <Skeleton />;
  if (isError) return <ErrorMessage error={error} />;

  return <ul>{data?.map(e => <li key={e.id}>{e.name}</li>)}</ul>;
}
```

## Rules

- ❌ No `fetch()` inside hook. ❌ No Zod inside hook.
- ❌ Never inline query key strings and never a central `QueryKeys` in
  `lib/constants` — always the hook-file factory (`xxxKeys.*`).
- `enabled` gates conditional queries: required params
  (`enabled: !!id && id.length >= 3`) **and** auth/tenant readiness
  (`enabled: isAuthReady && Boolean(tenantId)`); include tenant/user in
  the key whenever the response is tenant/user-scoped, so caches never
  leak across tenants or sessions.
- Mutation: `useMutation` + invalidate by prefix on success —
  `invalidateQueries({ queryKey: xxxKeys.all })` refreshes every
  list/detail variant; narrow to `xxxKeys.lists()`/`detail(id)` only
  when the write provably touches just that variant. Never `refetch()`
  as the refresh mechanism after a write.

---

## Error Handling — fetch + service, NOT in hook

### Regra de ouro

> **Erro é tratado no `fetchClient` (camada de transporte) e nos services. Hooks são thin wrappers e NÃO tratam erros.**

### Onde o erro é tratado

| Camada | Responsabilidade |
|--------|----------------|
| `fetchClient` | Erros de **rede** (offline, CORS, DNS) + lanza `ApiError` tipado |
| `ApiError` | Erros **HTTP** (401, 403, 409, 500) + flag `sessionExpired` |
| `Service` | Erros de **negócio** (validação Zod, erros amigáveis) |
| `Hook` | ❌ NÃO trata erro — apenas passa `error` para o component |
| `Component` | Exibe `error` via toast/UI conforme necessidade |

---

### Validação de parâmetros com Zod + `showZodValidationErrors`

Antes de fazer a chamada HTTP, valide os parâmetros de entrada com Zod. Se falhar, mostre os erros como toasts individuais.

```typescript
// Service — validação Zod dos parâmetros de entrada
import { showZodValidationErrors, formatZodIssues } from '@/lib/validators';

export const authService = {
  async signIn(input: unknown) {
    // 1. Validar input com Zod
    const parsed = signInSchema.safeParse(input);
    if (!parsed.success) {
      // Mostrar cada erro como toast individual
      showZodValidationErrors(parsed.error);
      throw new ApiError('validation', 400, 'Parâmetros inválidos');
    }

    // 2. Chamar fetchClient com dados validados
    return fetchClient<SignInResponse>(
      authApiRoutes.signin,
      { method: 'POST', body: parsed.data, schema: signInResponseSchema },
    );
  },
};
```

**Por que no service, não no hook?**
- Reutilizável entre diferentes hooks/callers
- Mantém hook thin (sem lógica de validação)
- Centraliza validação em um lugar

**Por que `showZodValidationErrors`?**
- Cada erro é exibido como toast separado (não um blob de texto)
- Ordenação estável: erros de formulário primeiro, depois erros por campo (`field: msg`)
- Usa o mesmo `iterateZodMessages` que `formatZodIssues` para consistência

### Exemplo: Component com toast de erro

```typescript
// Component — responsáveis por mostrar erro ao usuário
export function EntityList() {
  const { data, isLoading, isError, error } = useEntities();

  // TanStack Query lança erro → component exibe toast
  useEffect(() => {
    if (isError && error) {
      notifications.error('Erro ao carregar', error.message);
    }
  }, [isError, error]);

  if (isLoading) return <Skeleton />;

  return <ul>{data?.map(e => <li key={e.id}>{e.name}</li>)}</ul>;
}
```

### Exemplo: Service com erro amigável

```typescript
// Service — trata erro e lança ApiError com mensagem amigável
export const authService = {
  async signIn(input: SignInInput) {
    try {
      const response = await fetchClient<SignInResponse>(
        authApiRoutes.signin,
        { method: 'POST', body: input, schema: signInResponseSchema },
      );
      return response;
    } catch (error) {
      if (error instanceof ApiError && error.sessionExpired) {
        // Erro de sessão — já tratado globalmente pelo QueryCache.onError
        throw error;
      }
      // Transforma erro genérico em erro amigável
      throw new ApiError(error.kind, error.status, 'E-mail ou senha incorretos');
    }
  },
};
```

### Exemplo: fetchClient com toast de rede

```typescript
// fetch-client.ts — trata erro de rede e mostra toast
try {
  response = await fetch(url, { credentials: 'include' });
} catch (cause) {
  notifications.error('Sem conexão com o servidor', 'Verifique sua internet.');
  throw new ApiError('network', 0, friendlyMessage, { cause });
}
```

### Anti-patterns

❌ **NO hook error handling:**

```typescript
// ❌ ERRADO — hook tratando erro
export function useEntities() {
  const { notify } = useNotifications();
  return useQuery({
    queryFn: async () => {
      try {
        return await GetEntities();
      } catch (error) {
        notify.error('Erro ao carregar'); // ❌ MUITO ANTIGO
        throw error;
      }
    },
  });
}
```

❌ **NO service sem erro amigável:**

```typescript
// ❌ ERRADO — service propagando erro cru
export const authService = {
  async signIn(input) {
    return fetchClient(authApiRoutes.signin, { body: input, schema });
    // ❌ Erro HTTP 401 vira "Unauthorized" genérico
  },
};
```

✅ **Hook thin, error no component:**

```typescript
// ✅ CERTO — hook não trata erro
export function useEntities() {
  return useQuery({ queryFn: () => GetEntities() }); // thin
}
```

✅ **Component com toast:**

```typescript
// ✅ CERTO — component decide como exibir erro
export function EntityList() {
  const { data, isLoading, isError, error } = useEntities();

  useEffect(() => {
    if (isError) notifications.error('Falha ao carregar', error?.message);
  }, [isError, error]);

  // ...
}
```

### ApiError — tipagem de erros

```typescript
// fetch-client.ts
export class ApiError extends Error {
  readonly status: number;
  readonly kind: 'network' | 'http' | 'schema';
  readonly detail: unknown;
  readonly sessionExpired: boolean; // true se status === 401
}

// Uso no component
const { error } = useEntities();
if (error instanceof ApiError && error.sessionExpired) {
  router.replace('/login?expired=1');
}
```
