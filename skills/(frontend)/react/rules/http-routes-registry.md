# http-routes-registry

**Impact: CRITICAL | PR blocker**

## Never hardcode API paths or call `fetch` outside `fetchClient`

Todos os endpoints HTTP ficam centralizados, um arquivo por backend, em
`src/config/routes/<backend>.routes.ts` (placement/config:
`frontend-architecture`). Toda chamada HTTP no cliente passa pelo wrapper
único `src/services/fetch/`, a partir do service em
`src/communication/<module>/`. Hooks e componentes **não** importam
`fetch`, **não** concatenam path e **não** validam Zod.

```typescript
// ❌ Path hardcoded + fetch direto em hook/componente
function useEntity(id: string) {
  return useQuery({
    queryKey: ['entity', id],
    queryFn: async () => {
      const r = await fetch(`/api/{resource}/${id}?include=detail`);
      const body = z.object({ data: entitySchema }).parse(await r.json());
      return body.data;
    },
  });
}

// ✅ Endpoint no registry do backend, wrapper no service, hook thin
export const entityService = {
  findById: (id: string, query?: { include?: 'detail' }) =>
    fetchClient(entityApiRoutes.findById(id), {
      backend: 'entity-api',
      schema: entityResponseSchema,
      query,
    }),
};

function useEntity(id: string) {
  return useQuery({
    queryKey: entitiesKeys.detail(id), // factory no arquivo do hook
    queryFn: () => entityService.findById(id),
  });
}
```

## Rules

| Rule | Severity |
|---|---|
| ❌ `fetch()` em hook/componente | PR blocker |
| ❌ `'/api/...' + id` (concat manual de path) | PR blocker |
| ❌ `'?a=' + a + '&b=' + b` (concat de query) | PR blocker |
| ❌ Validação Zod no hook | PR blocker |
| ❌ Path com `:id` literal | PR blocker |
| ❌ Importar registry de rotas API em componente/hook (só no service de `communication/`) | PR blocker |
| ❌ Misturar rotas API (`config/routes/`) com `appRoutes` (UI) | PR blocker |
| ✅ Endpoint registrado em `config/routes/<backend>.routes.ts` | required |
| ✅ Path com id = função `(id: string) => '/api/.../${encodeURIComponent(id)}'` | required |
| ✅ Chamadas via `fetchClient` com `schema` Zod | required |
| ✅ Query params via campo `query` (não concatenação) | required |
| ✅ `as const` no registry do backend | required |

## Reference

→ `frontend-architecture` (config/registries, placement) +
[references/react-query.md](../references/react-query.md) (uso no hook).