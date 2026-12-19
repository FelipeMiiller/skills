# Error Boundaries — react-error-boundary

> [`react-error-boundary`](https://github.com/bvaughn/react-error-boundary)
> é a forma idiomática de isolar erros de render em sub-árvores React.
> Complementa (não substitui) o `error.tsx` do Next.js App Router.

## Por que usar?

| Abordagem | Granularidade | Quando usar |
|---|---|---|
| Next.js `error.tsx` (file convention) | Por **rota** (segmento) | Erro fatal na página inteira |
| `react-error-boundary` (`<ErrorBoundary>`) | Por **componente** (sub-tree) | Erro isolado de uma feature |
| Try/catch em event handler | Por **operação** | Submit de form, click handler |
| `useErrorBoundary()` hook | Propagar erro async p/ boundary | Promise, fetch assíncrono |

## Setup

```bash
yarn add react-error-boundary
```

```tsx
'use client';
import { ErrorBoundary, getErrorMessage } from 'react-error-boundary';

function FallbackUI({ error, resetErrorBoundary }: { error: Error; resetErrorBoundary: () => void }) {
  return (
    <div role="alert" className="rounded-md border border-destructive p-4">
      <h3 className="font-semibold">Algo deu errado.</h3>
      <pre className="text-sm text-muted-foreground mt-2">{getErrorMessage(error)}</pre>
      <button
        onClick={resetErrorBoundary}
        className="mt-3 text-sm font-medium text-primary underline"
      >
        Tentar novamente
      </button>
    </div>
  );
}

export function MyFeature() {
  return (
    <ErrorBoundary FallbackComponent={FallbackUI}>
      {/* ...feature components that may throw... */}
    </ErrorBoundary>
  );
}
```

## API principal

```tsx
<ErrorBoundary
  fallback={...}                    // JSX estático
  fallbackRender={({ error, resetErrorBoundary }) => ...}  // função
  FallbackComponent={...}           // componente externo
  onError={(error, info) => {...}}   // log/report
  onReset={() => {...}}             // resetar state local antes de retry
  resetKeys={[someKey]}              // resetar quando this key mudar
>
  {children}
</ErrorBoundary>
```

### `useErrorBoundary()` — propagar erros async

Para erros em **fetch/event handler** que não passam pelo boundary
(pelo boundary só captura erros de render):

```tsx
import { useErrorBoundary } from 'react-error-boundary';

function DeleteButton({ id }: { id: string }) {
  const showBoundary = useErrorBoundary();

  const handleClick = async () => {
    try {
      await fetch(`/api/items/${id}`, { method: 'DELETE' });
    } catch (err) {
      // Propaga para o ErrorBoundary pai
      showBoundary(err);
    }
  };

  return <button onClick={handleClick}>Excluir</button>;
}

function Item() {
  return (
    <ErrorBoundary FallbackComponent={FallbackUI}>
      <DeleteButton id="1" />
    </ErrorBoundary>
  );
}
```

## Patterns

### 1. Isolar uma feature dentro de uma página

```tsx
// src/app/(dashboard)/operacao/escalas/page.tsx
export default function EscalasPage() {
  return (
    <div>
      <PageHeader title="Escalas" />
      <ErrorBoundary FallbackComponent={EscalasFallback}>
        <SchedulesPanel />  {/* se isto quebrar, fallback renderiza */}
      </ErrorBoundary>
      <OtherFeature />
    </div>
  );
}
```

A página inteira continua funcional; só a seção de escalas cai no fallback.

### 2. Reset automático quando filtro muda

```tsx
function FilterableList({ filters }: { filters: Filters }) {
  return (
    <ErrorBoundary resetKeys={[JSON.stringify(filters)]} FallbackComponent={Fallback}>
      <List data={filters} />
    </ErrorBoundary>
  );
}
```

Quando `filters` mudar, o boundary **reseta automaticamente** e tenta
renderizar de novo — útil quando o erro foi causado por dados
incompatíveis com os filtros anteriores.

### 3. Reportar para Sentry / error tracker

```tsx
'use client';
import * as Sentry from '@sentry/nextjs';

function handleError(error: Error, info: { componentStack?: string }) {
  Sentry.captureException(error, {
    contexts: { react: { componentStack: info.componentStack } },
  });
}

<ErrorBoundary onError={handleError} FallbackComponent={FallbackUI}>
  {children}
</ErrorBoundary>
```

### 4. Boundary por rota de feature (co-localizado)

```tsx
// src/app/(dashboard)/operacao/clientes/components/clientes-panel.tsx
'use client';
import { ErrorBoundary } from 'react-error-boundary';

export function ClientesPanel() {
  return (
    <ErrorBoundary FallbackComponent={ClientesPanelFallback}>
      {/* formulário + lista */}
    </ErrorBoundary>
  );
}
```

## Boundary com Next.js `error.tsx`

```
src/app/
├── error.tsx                ← Next.js convention (rota-level)
├── (dashboard)/
│   ├── error.tsx            ← escopo do grupo
│   ├── operacao/
│   │   ├── error.tsx        ← escopo da rota
│   │   └── clientes/
│   │       └── components/  ← aqui entra react-error-boundary p/ sub-tree
```

| Erro acontece em... | Quem captura |
|---|---|
| Render do `page.tsx` | `error.tsx` da rota ou do grupo |
| Render de um `Component` específico dentro da página | `<ErrorBoundary>` no componente |
| Event handler (onClick, onSubmit) | Try/catch + `useErrorBoundary()` ou toast |
| Server Component que joga | `error.tsx` (sempre server-side) |

## Limitações

O `ErrorBoundary` **NÃO captura**:
- ❌ Server-side rendering errors (use `error.tsx`)
- ❌ Erros em event handlers (use try/catch + `useErrorBoundary`)
- ❌ Erros no próprio boundary
- ❌ Promises não tratadas (use `.catch()` ou `try/await`)
- ❌ Erros em async callbacks (setTimeout, requestAnimationFrame)

**React 19**: erros dentro de `useTransition().startTransition(...)`
alcançam o boundary automaticamente.

## Anti-patterns (PR blocker)

- ❌ Usar `<ErrorBoundary>` no **root** do app só para capturar tudo
 (use `error.tsx` no App Router).
- ❌ Boundary sem `FallbackComponent` ou `fallback` — UI fica branca.
- ❌ Capturar o erro mas não reportar (silencioso em prod).
- ❌ `ErrorBoundary` para erros de validação de form (use Zod + toast).
- ❌ Boundary dentro de listas longas (degrada performance).
- ❌ Re-throw sem reset (boundary entra em loop infinito).

## Testes

```tsx
import { render, screen } from '@testing-library/react';
import { ErrorBoundary } from 'react-error-boundary';

it('renders fallback when child throws', () => {
  const Bomb = ({ shouldThrow }: { shouldThrow: boolean }) => {
    if (shouldThrow) throw new Error('💥');
    return <div>OK</div>;
  };

  render(
    <ErrorBoundary fallbackRender={() => <div>Caught!</div>}>
      <Bomb shouldThrow />
    </ErrorBoundary>,
  );

  expect(screen.getByText('Caught!')).toBeInTheDocument();
});

it('resets boundary when resetKeys change', async () => {
  const { rerender } = render(
    <ErrorBoundary
      resetKeys={['a']}
      fallbackRender={({ resetErrorBoundary }) => (
        <button onClick={resetErrorBoundary}>retry</button>
      )}
    >
      <Bomb shouldThrow />
    </ErrorBoundary>,
  );
  expect(screen.getByText('retry')).toBeInTheDocument();

  rerender(
    <ErrorBoundary resetKeys={['b']} fallbackRender={...}>
      <Bomb shouldThrow={false} />
    </ErrorBoundary>,
  );
  expect(screen.getByText('OK')).toBeInTheDocument();
});
```

## Cross-references

- `references/components.md` — Server vs Client Components
- SKILL.md § Components — Co-localização (boundary fica em `components/`)
- `nextjs-bff/references/nextjs-app-router.md` — `error.tsx` + `global-error.tsx`
- `references/testing.md` — testar boundaries com filhos que explodem

## Resumo

- **`error.tsx`** (Next.js) = rota inteira caiu
- **`<ErrorBoundary>`** (react-error-boundary) = sub-tree explodiu, página sobrevive
- **`useErrorBoundary()`** = propaga erro async p/ boundary pai
- **`onError`** = reportar (Sentry, log)
- **`resetKeys`** = retry automático em mudança de prop