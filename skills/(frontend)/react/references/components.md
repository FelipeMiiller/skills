# Components

> **Este arquivo é a referência canônica de componentes** para qualquer
> projeto que use esta skill React. Toda decisão de UI (Server vs Client,
> shadcn/ui, `cn()`, loading/erro/empty, acessibilidade, naming) começa
> aqui.
>
> **Regra padrão**: componentes vêm do **shadcn/ui** (importados de
> `@/components/ui/`). **Nunca** recriar componente que já existe no
> shadcn. Quando uma regra deste arquivo parecer genérica demais para o
> projeto, promova o detalhe para o `SHARED_CONTEXT.md` do projeto —
> **não duplique** a regra neste arquivo.

---

## 0. Onde mora o componente

Placement é decisão de `frontend-architecture` (árvore canônica dela
vence qualquer path antigo neste arquivo). Resumo do que esta skill
assume:

| Tipo de componente | Onde |
| --- | --- |
| shadcn/ui gerado (primitivos, intocados) | `src/components/ui/` |
| Reutilizável próprio sem domínio | `src/components/shared/` |
| Domínio compartilhado (promovido na 2ª rota) | `src/components/domain/<domain>/` |
| Providers globais (Query > GlobalDialog > Toaster) | `src/components/providers/` |
| Host do dialog global | `src/components/dialogs/` |
| Específico de uma rota (local-first) | `src/layouts/<route>/components/` |
| Regra de negócio da rota (fora do JSX) | `src/layouts/<route>/business/` |

Componente consome hook; nunca importa service de `communication/` nem
o wrapper de fetch.

---

## 1. Server vs Client Components (App Router)

- **Server Component** (default): no event handlers, no hooks, no browser APIs. Renders on server.
- **Client Component** (`'use client'`): needs event handlers, `useState`, `useEffect`, browser APIs.

```typescript
// ✅ Server Component — default, no directive needed
export async function CompanyCard({ cnpj }: { cnpj: string }) {
  const data = await getCompany(cnpj);  // direct async call ok
  return <div>{data.name}</div>;
}

// ✅ Client Component — only when necessary
'use client';
export function SearchInput({ onSearch }: { onSearch: (v: string) => void }) {
  const [value, setValue] = useState('');
  return <input value={value} onChange={e => { setValue(e.target.value); onSearch(e.target.value); }} />;
}
```

Push `'use client'` boundary as far down the tree as possible.

## 2. shadcn/ui — Compose, Don't Recreate (DEFAULT)

> **Esta é a regra padrão**. Componentes vêm do **shadcn/ui** salvo
> decisão explícita em contrário (registrada no `SHARED_CONTEXT.md` do
> projeto).

**Sempre** importar de `@/components/ui/`. **Nunca** recriar componente
que já existe no shadcn. Compor via slots/context é preferível a criar
uma variação paralela.

```typescript
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogTitle } from '@/components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
```

### Quando criar componente novo (não-shadcn)

Antes de criar, confirmar:

1. **Não existe** equivalente em `@/components/ui/` que pode ser
   importado/compor.
2. **Não está documentado** neste arquivo (`components.md`) como padrão
   a ser seguido.
3. **Não há regra** em `SKILL.md` ou em outras `references/` que cubra
   o caso.
4. **Não existe no catálogo público do shadcn/ui** — sempre que o
   componente necessário não estiver instalado localmente, **antes de
   criar um wrapper próprio**, conferir no site oficial se ele já tem
   um equivalente. Endereços úteis:
   - Catálogo base: <https://ui.shadcn.com/docs/components/base>
   - Catálogo padrão: <https://ui.shadcn.com/docs/components>
   - Registry público (alternativas mantidas pela comunidade):
     <https://ui.shadcn.com/r>

   Se o componente existir lá, instalá-lo via `npx shadcn@latest add
   <componente>` (CLI do projeto já configurado). Só criar wrapper
   próprio se nenhum shadcn atender e a regra 1–3 também passar.

Se as 4 condições passam:

- **Reusable cross-feature sem domínio** → `src/components/shared/`
  (ex.: `src/components/shared/data-table.tsx`); com domínio →
  `src/components/domain/<domain>/`.
- **Feature-specific (1 rota)** → criar em
  `src/layouts/<route>/components/{ComponentName}.tsx`.

Convenções:

- PascalCase, um componente por arquivo, file name = component name.
- Client-first em telas do app; Server só SEO/público (placement: `frontend-architecture`).
- Tailwind + `cn()` para styling.
- Loading/error/empty tratados.
- ARIA + foco visível + HTML semântico.
- Teste co-localizado em `__test__/`.

## 3. Styling — Tailwind + `cn()`

```typescript
import { cn } from '@/lib/utils';

// ✅ Conditional classes with cn()
<div className={cn('base-class', isActive && 'active-class', size === 'lg' && 'large-class')} />
// ❌ No inline styles
<div style={{ color: 'red' }} />
```

## 4. Loading & Error States

```typescript
// Always handle all states
const { data, isLoading, isError, error } = useQuery(...);

if (isLoading) return <Skeleton className="h-48 w-full" />;
if (isError) return <p className="text-destructive">{error.message}</p>;
if (!data) return <p>Nenhum dado encontrado.</p>;

return <DataTable data={data} />;
```

## 5. Accessibility

- ARIA labels on icon-only buttons: `aria-label="Buscar"`, `aria-hidden="true"` on decorative icons.
- `focus:ring-2 focus:ring-ring focus:ring-offset-2` on interactive elements.
- Semantic HTML: `<nav>`, `<main>`, `<article>`, `<section>`.
- Responsive tables: wrap in `<div className="overflow-x-auto">`.

## 6. Component Naming

- PascalCase for components: `SearchSection`, `CompanyCard`.
- One component per file. File name matches component name.
- **Feature components** in `src/layouts/<route>/components/`.
- **Cross-feature reusable** in `src/components/shared/` (sem domínio)
  or `src/components/domain/<domain>/` (com domínio).
- **shadcn/ui** in `src/components/ui/` (primitivos, intocados).

---

## 7. Data Table — shadcn/ui base + TanStack Table (PADRÃO)

> **Esta é a única forma aceitável de renderizar tabelas de dados no
> app.** Toda lista paginada/filtrada/ordenada passa por aqui.

### Stack

| Camada | Pacote |
| --- | --- |
| UI primitiva | `@/components/ui/table` (shadcn/ui) |
| Lógica de tabela | `@tanstack/react-table` v8+ |
| Wrapper pronto | `@/components/shared/data-table` (`<DataTable<TData, TValue>>`) |

Componentes já instalados no projeto: `Table`, `TableHeader`,
`TableBody`, `TableRow`, `TableHead`, `TableCell` (shadcn/ui base);
`@tanstack/react-table` (`useReactTable`, `flexRender`,
`getCoreRowModel`, `getPaginationRowModel`, `getSortedRowModel`,
`getFilteredRowModel`).

### Quando usar

- Qualquer lista de **registros persistidos** (clientes,
  colaboradores, postos, escalas, etc.).
- Listas que precisam de **ordenação** por coluna ou **filtro
  global** (busca textual).
- Listas com **paginação client-side** (padrão `pageSize = 8`).

### Quando NÃO usar

- Tabelas de configuração estática (matriz de permissões, tabela de
  features) → `<Table>` puro do shadcn, sem TanStack.
- Visualização de log/stream (use lista virtualizada).

### API canônica

```tsx
'use client';

import { DataTable } from '@/components/data-table';
import type { ColumnDef } from '@tanstack/react-table';

type Client = { id: string; legalName: string; status: 'active' | 'inactive' };

const columns: ColumnDef<Client>[] = [
  { accessorKey: 'legalName', header: 'Razão social', enableSorting: true },
  { accessorKey: 'status', header: 'Status', enableSorting: false },
  {
    id: 'actions',
    header: '',
    cell: ({ row }) => <RowActionsMenu id={row.original.id} />,
  },
];

export function ClientsPanel({ data }: { data: Client[] }) {
  return (
    <DataTable
      columns={columns}
      data={data}
      filterPlaceholder="Buscar clientes..."
      toolbar={<NewClientButton />}
    />
  );
}
```

### Regras de coluna

| Regra | Por quê |
| --- | --- |
| `enableSorting: true` por padrão | Cabeçalho clicável consistente |
| `accessorKey` (string) quando possível | TS infere o tipo da célula |
| Coluna `actions` SEMPRE última | Convenção visual |
| Datas/valores com formatação dedicada no `cell` | Não confiar no `toString()` default |
| Status enums → `<Badge variant="...">` | Não texto puro |

### Wrapper `<DataTable>` — invariantes

- `pageSize = 8` por padrão; aceite override via prop.
- `globalFilterFn: 'includesString'` (case-insensitive contains).
- Empty state: `<TableCell colSpan>` com `emptyMessage` prop.
- Toolbar: slot `toolbar` para botão "Novo" (ver §8 — GlobalDialog).

→ Documentação upstream:

- [shadcn/ui base — Data Table](https://ui.shadcn.com/docs/components/base/data-table)
- [TanStack Table ](https://tanstack.com/table/)

---

## 8. Global Dialog + Tabs para cadastro (cross-ref: forms.md)

> **Esta é a única forma aceitável de criar/editar registros.** Não use
> `<Dialog>` inline na página; abra via store global (zustand) e monte
> o conteúdo do dialog em `src/layouts/<route>/components/forms/`.

Padrão detalhado em [`forms.md`](forms.md) §8 — GlobalDialog + Tabs
para formulários de cadastro. Resumo:

- API/store: `useGlobalDialog()` de
  `src/components/dialogs/use-global-dialog` (host em
  `components/dialogs/`, provider em `components/providers/`; placement:
  `frontend-architecture`).
- Conteúdo: `XxxForm` em
  `src/layouts/<route>/components/forms/` recebe
  `open({ title, content: <XxxForm /> })`.
- Multi-tipo: quando a mesma rota cadastra **tipos diferentes**
  (ex.: pessoa física + jurídica, ou colaborador + usuário), use
  `<Tabs>` dentro do Dialog para separar formulários sem proliferar
  rotas.

→ Documentação upstream:

- [shadcn/ui base — Dialog](https://ui.shadcn.com/docs/components/base/dialog)
- [shadcn/ui base — Tabs](https://ui.shadcn.com/docs/components/base/tabs)

