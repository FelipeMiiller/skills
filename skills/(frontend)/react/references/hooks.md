# Hooks

## useGlobalDialog — Centralized Modal System

Single dialog instance for the whole app. Use instead of per-component state.

Canonical home (placement: `frontend-architecture`): the host component
lives in `components/dialogs/`, its provider mounts in
`components/providers/` (order: Query > GlobalDialog > Toaster), and
routes open it through this typed API/store — never mount a second host,
never an inline `<Dialog>` in a page for create/edit flows. Dialog
*content* (forms) stays route-local in `layouts/<route>/components/`. The
API name is `useGlobalDialog` everywhere; do not invent aliases.

```typescript
import { useGlobalDialog } from '@/components/dialogs/use-global-dialog';

export function MyComponent() {
  const { open, confirm } = useGlobalDialog();

  // Open any content in dialog
  const handleOpen = () => open({
    title: 'Detalhes',
    children: <DetailView />,
    size: 'lg',  // 'default' | 'lg' | 'xl'
  });

  // Confirm dialog with callbacks
  const handleDelete = () => confirm({
    title: 'Excluir registro?',
    description: 'Esta ação não pode ser desfeita.',
    confirmText: 'Excluir',
    variant: 'destructive',
    onConfirm: () => deleteItem(id),
  });

  return (
    <>
      <Button onClick={handleOpen}>Ver detalhes</Button>
      <Button variant="destructive" onClick={handleDelete}>Excluir</Button>
    </>
  );
}
```

Mount `<GlobalDialog />` once, via `components/providers/`, at the root layout.

## useSession — Authenticated User

```typescript
import { useSession } from '@/hooks/useSession';

const { session, isLoading, signOut, helpers } = useSession();

// session.user.email, session.user.name, session.user.department.acronym
// helpers.hasPermission('feature.read')
```

## useBrowserStorage — SSR-safe Storage

```typescript
import { useBrowserStorage } from '@/hooks/useBrowserStorage';

// sessionStorage (default) or localStorage
const [value, setValue] = useBrowserStorage<string>('key', 'defaultValue');
const [persist, setPersist] = useBrowserStorage<string>('key', '', { storage: 'local' });
```

Handles SSR safely — no `window is not defined` errors.

## Custom Hooks — Conventions

- Name: `use*` prefix always.
- One responsibility per hook.
- React Query hooks live in `src/hooks/` with their `xxxKeys` factory (placement: `frontend-architecture`).
- Return named object `{ data, isLoading, error, ... }` — not array (except when mimicking useState).
- Extract complex logic from components into custom hooks — keep components declarative.

```typescript
// ✅ Good — hook encapsulates logic
function useCompanySearch(term: string) {
  const { data, isLoading } = useQuery({ queryKey: companiesKeys.search(term), queryFn: () => searchCompanies(term), enabled: term.length >= 3 });
  const filtered = useMemo(() => data?.filter(active), [data]);
  return { results: filtered, isLoading };
}

// ❌ Bad — all logic inside component
function SearchPage() {
  const [term, setTerm] = useState('');
  const { data } = useQuery(...);
  const filtered = useMemo(...);
  // ...
}
```
