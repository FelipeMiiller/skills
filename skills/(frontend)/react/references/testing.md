# Testing — Vitest + Testing Library

> Cobre o lado **client-side**: component tests, hooks, TanStack Query,
> MSW para mock de API, faker para fixtures.
>
> O lado **server-side** (controller, Route Handler via supertest, drizzle)
> está em [`nextjs-bff/references/testing.md`](../../nextjs-bff/references/testing.md).

## Stack

| Camada | Tools |
| --- | --- |
| **Component / Hook** | Vitest + Testing Library + jsdom |
| **API mocks** | MSW (`msw/node`) |
| **Fixtures** | `@faker-js/faker` (dados realistas) |
| **Async user actions** | `@testing-library/user-event` |

## Setup

```bash
yarn add -D vitest @vitejs/plugin-react @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom @faker-js/faker msw
```

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    globals: true,
    include: ['src/**/*.test.{ts,tsx}', 'src/app/**/*.test.{ts,tsx}'],
  },
});
```

```typescript
// src/test/setup.ts
import '@testing-library/jest-dom';
import { faker } from '@faker-js/faker';

// Reset Faker seed entre tests (opcional — deterministic seeds em testes flaky)
faker.seed(0);

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn(), back: vi.fn() }),
  usePathname: () => '/',
  useSearchParams: () => new URLSearchParams(),
}));
```

## Component Tests

```tsx
// components/entity/entity-card.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { faker } from '@faker-js/faker';
import { EntityCard } from '@/components/entity/entity-card';

describe('EntityCard', () => {
  const name = faker.company.name();
  const identifier = faker.string.numeric(14);

  it('renders entity name', () => {
    render(<EntityCard name={name} identifier={identifier} />);

    expect(screen.getByText(name)).toBeInTheDocument();
    expect(screen.getByText(identifier)).toBeInTheDocument();
  });

  it('shows active badge when entity is active', () => {
    render(<EntityCard name={name} identifier={identifier} active />);
    expect(screen.getByText('Ativa')).toBeInTheDocument();
  });

  it('calls onClick with correct identifier', async () => {
    const onClick = vi.fn();
    const { user } = renderWithUser(
      <EntityCard name={name} identifier={identifier} onClick={onClick} />
    );

    await user.click(screen.getByRole('button', { name: /ver detalhes/i }));

    expect(onClick).toHaveBeenCalledWith(identifier);
  });
});
```

**faker para fixtures realistas:**

```tsx
// Mais comum — gera emails/nomes/uids/CPFs/CNPJs sem colisão entre tests
const email = faker.internet.email();
const cnpj = faker.string.numeric(14);            // '12345678000190'
const uuid = faker.string.uuid();
const name = faker.person.fullName();
const phone = faker.phone.number();
const date = faker.date.recent();
const address = {
  street: faker.location.street(),
  city: faker.location.city(),
  state: faker.location.state(),
  zip: faker.location.zipCode(),
};
```

## renderWithUser Helper

```typescript
// src/test/helpers.tsx
import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

export function renderWithUser(ui: React.ReactElement) {
  return {
    user: userEvent.setup(),
    ...render(ui),
  };
}
```

## Testing Hooks

```typescript
// hooks/use-counter.test.ts
import { describe, it, expect, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useCounter } from '@/hooks/use-counter';

describe('useCounter', () => {
  it('starts at 0', () => {
    const { result } = renderHook(() => useCounter());
    expect(result.current.count).toBe(0);
  });

  it('increments', () => {
    const { result } = renderHook(() => useCounter());

    act(() => {
      result.current.increment();
    });

    expect(result.current.count).toBe(1);
  });

  it('decrements', () => {
    const { result } = renderHook(() => useCounter({ initial: 5 }));

    act(() => {
      result.current.decrement();
    });

    expect(result.current.count).toBe(4);
  });
});
```

## Testing TanStack Query

```typescript
// hooks/use-{resource}.test.ts
import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useCompanies } from '@/hooks/use-{resource}';
import { server } from '@/test/server';
import { http, HttpResponse } from 'msw/node';

// Wrap with QueryClient provider
function wrapper({ children }: { children: React.ReactNode }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

describe('useCompanies', () => {
  it('returns {resource} on success', async () => {
    const { result } = renderHook(() => useCompanies(), { wrapper });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toHaveLength(2);
  });

  it('handles error', async () => {
    server.use(
      http.get('/api/{resource}', () => HttpResponse.error())
    );

    const { result } = renderHook(() => useCompanies(), { wrapper });

    await waitFor(() => {
      expect(result.current.isError).toBe(true);
    });
  });
});
```

## MSW Setup for API Mocking

```bash
yarn add -D msw
yarn dlx msw init public/ --save
```

```typescript
// src/test/server.ts
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';
import { faker } from '@faker-js/faker';
import { beforeAll, afterAll, afterEach } from 'vitest';

export const server = setupServer(
  http.get('/api/companies', () =>
    HttpResponse.json({
      data: [
        { id: faker.string.uuid(), name: faker.company.name(), cnpj: faker.string.numeric(14) },
        { id: faker.string.uuid(), name: faker.company.name(), cnpj: faker.string.numeric(14) },
      ],
    })
  ),
  http.get('/api/companies/:id', ({ params }) =>
    HttpResponse.json({
      data: { id: params.id, name: faker.company.name(), cnpj: faker.string.numeric(14) },
    })
  ),
);

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterAll(() => server.close());
afterEach(() => server.resetHandlers());
```

## Testing BFF Layer

```typescript
// modules/{feature}/{feature}.controller.test.ts
import { describe, it, expect } from 'vitest';
import { handleGet } from '@/modules/{feature}/{feature}.controller';
import { Exception } from '@/lib/exceptions/exceptions';

describe('{Feature}Controller', () => {
  it('returns entities for valid id', async () => {
    const result = await handleGet({ id: '12345678' });
    expect(result).toHaveProperty('data');
  });

  it('throws on invalid identifier length', async () => {
    await expect(handleGet({ identifier: '123' })).rejects.toThrow(Exception);
  });
});
```

## Testing Forms

```tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EntityForm } from '@/components/forms/entity-form';

describe('EntityForm', () => {
  it('shows validation error on invalid name', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(<EntityForm onSubmit={onSubmit} />);

    const nameInput = screen.getByLabelText(/nome/i);
    await user.click(nameInput);
    await user.keyboard('A');  // too short
    await user.tab();  // blur to trigger validation

    expect(screen.getByText(/pelo menos 2 caracteres/i)).toBeInTheDocument();
  });

  it('calls onSubmit with form data', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(<EntityForm onSubmit={onSubmit} />);

    await user.type(screen.getByLabelText(/nome/i), 'Test Entity');
    await user.type(screen.getByLabelText(/identifier/i), '12345678000190');
    await user.click(screen.getByRole('button', { name: /salvar/i }));

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({ name: 'Test Entity', identifier: '12345678000190' })
      );
    });
  });
});
```

## Test Coverage Targets

| Layer | Target |
| --- | --- |
| Hooks | 80–90% |
| Components (UI) | 60–80% |
| BFF Controllers/Services | 80–90% |
| Utilities | 90%+ |

**Coverage ≠ quality** — test behavior, not implementation.

## Anti-Patterns

```tsx
// ❌ Testing implementation details
const wrapper = shallow(<EntityCard />);
expect(wrapper.find('div').first().props().className).toContain('p-4');

// ✅ Testing rendered output
expect(screen.getByText('Test Entity')).toBeInTheDocument();

// ❌ No test for error state
// Always test happy path AND error/loading states

// ❌ Snapshot tests for dynamic content
// Snapshots break constantly for no value

// ❌ Testing library internals
// Don't test that React Query refetches — test the UX outcome
```

## Rules

- Test behavior, not implementation
- `screen.getBy*` over `container.querySelector`
- Use `userEvent` over `fireEvent` — simulates real user behavior
- Mock external dependencies (API calls) with MSW
- Always test: loading, error, empty, and success states
- Co-locate tests: `entity-card.test.tsx` next to `entity-card.tsx`
