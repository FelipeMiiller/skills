# Server Actions

## What They Are

Server Actions are async functions that run on the server. They can be called from Client Components, Server Components, or forms.

```typescript
// app/actions.ts
'use server';

export async function createEntity(formData: FormData) {
  const name = formData.get('name') as string;
  await db.entity.create({ data: { name } });
  revalidatePath('/{resource}');
}
```

## Calling from Client Component

```tsx
'use client';

import { createCompany } from '@/app/actions';
import { useTransition } from 'react';

export function CreateCompanyForm() {
  const [isPending, startTransition] = useTransition();

  function handleSubmit(formData: FormData) {
    startTransition(() => {
      createCompany(formData);
    });
  }

  return (
    <form action={handleSubmit}>
      <input name="name" type="text" />
      <button type="submit" disabled={isPending}>
        {isPending ? 'Salvando...' : 'Salvar'}
      </button>
    </form>
  );
}
```

## With react-hook-form + Server Action

```tsx
'use client';

import { useActionState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { createEntity, CreateEntityState } from '@/app/actions';
import { EntityFormSchema, EntityFormData } from '@/types/schemas/entity.schema';

export function EntityForm() {
  const [state, formAction, isPending] = useActionState(CreateCompanyState, null);
  const form = useForm<CompanyFormData>({
    resolver: zodResolver(CompanyFormSchema),
  });

  return (
    <form action={form.handleSubmit((data) => {
      // Convert to FormData
      const formData = new FormData();
      Object.entries(data).forEach(([key, value]) => {
        if (value !== undefined) formData.append(key, String(value));
      });
      formAction(formData);
    })}>
      {/* ...form fields */}
    </form>
  );
}
```

## Server Action with Zod Validation

```typescript
// app/actions.ts
'use server';

import { EntityFormSchema, EntityFormData } from '@/types/schemas/entity.schema';
import { revalidatePath } from 'next/cache';
import { redirect } from 'next/navigation';

export type CreateCompanyState = {
  errors?: {
    name?: string[];
    cnpj?: string[];
  };
  message?: string;
} | null;

export async function createCompany(
  prevState: CreateCompanyState,
  formData: FormData
): Promise<CreateCompanyState> {
  // Validate
  const rawData: CompanyFormData = {
    name: formData.get('name') as string,
    cnpj: formData.get('cnpj') as string,
    email: formData.get('email') as string || undefined,
    website: formData.get('website') as string || undefined,
    active: formData.get('active') === 'on',
  };

  const parsed = CompanyFormSchema.safeParse(rawData);

  if (!parsed.success) {
    return {
      errors: parsed.error.flatten().fieldErrors,
    };
  }

  // Create
  await db.entity.create({ data: parsed.data });

  revalidatePath('/{resource}');
  redirect('/{resource}');  // Redirect after success
}
```

## Validation Errors in Form

```tsx
'use client';

import { useActionState } from 'react';
import { useForm } from 'react-hook-form';
import { createCompany, CreateCompanyState } from '@/app/actions';

export function CompanyForm() {
  const [state, formAction, isPending] = useActionState(createCompany, null);
  const form = useForm();

  return (
    <form action={formAction}>
      <input name="name" />
      {state?.errors?.name && (
        <p className="text-destructive">{state.errors.name[0]}</p>
      )}

      <input name="cnpj" />
      {state?.errors?.cnpj && (
        <p className="text-destructive">{state.errors.cnpj[0]}</p>
      )}

      <button type="submit" disabled={isPending}>
        {isPending ? 'Salvando...' : 'Salvar'}
      </button>

      {state?.message && (
        <p className="text-destructive">{state.message}</p>
      )}
    </form>
  );
}
```

## Calling from Server Component

```tsx
// app/{resource}/[id]/page.tsx — Server Component
import { getEntity } from '@/modules/{feature}/{feature}.service';
import { deleteEntity } from '@/app/actions';

export default async function EntityDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const entity = await getEntity(id);

  async function handleDelete() {
    'use server';  // Can define inline too
    await deleteEntity(id);
    redirect('/{resource}');
  }

  return (
    <div>
      <h1>{entity.name}</h1>
      <form action={handleDelete}>
        <button type="submit">Excluir</button>
      </form>
    </div>
  );
}
```

## Optimistic Updates

```tsx
'use client';

import { useOptimistic, useTransition } from 'react';
import { toggleLike } from '@/app/actions';

export function LikeButton({ initialLikes, isLiked }: { initialLikes: number; isLiked: boolean }) {
  const [isPending, startTransition] = useTransition();
  const [optimisticState, addOptimistic] = useOptimistic(
    { likes: initialLikes, liked: isLiked },
    (state, newLiked: boolean) => ({
      likes: state.likes + (newLiked ? 1 : -1),
      liked: newLiked,
    })
  );

  async function handleClick() {
    addOptimistic(!optimisticState.liked);  // Update UI immediately
    startTransition(() => toggleLike());
  }

  return (
    <button onClick={handleClick} disabled={isPending}>
      {optimisticState.liked ? '❤️' : '🤍'} {optimisticState.likes}
    </button>
  );
}
```

## Mutate with Optimistic Update

```tsx
'use client';

import { useQueryClient, useMutation, useQuery } from '@tanstack/react-query';
import { deleteCompany } from '@/app/actions';

export function useDeleteCompany() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: deleteEntity,
    onMutate: async (id) => {
      // Cancel outgoing queries
      await queryClient.cancelQueries({ queryKey: ['{resource}'] });

      // Snapshot previous value
      const previous = queryClient.getQueryData(['{resource}']);

      // Optimistically remove from cache
      queryClient.setQueryData(['{resource}'], (old: Entity[]) =>
        old.filter(c => c.id !== id)
      );

      return { previous };
    },
    onError: (_err, _id, context) => {
      // Rollback on error
      queryClient.setQueryData(['{resource}'], context?.previous);
    },
    onSettled: () => {
      // Refetch to ensure consistency
      queryClient.invalidateQueries({ queryKey: ['{resource}'] });
    },
  });
}
```

## Anti-Patterns

```typescript
// ❌ Returning sensitive data from Server Action
'use server';
export async function getUser() {
  return { password: user.passwordHash };  // ❌ Exposes password!
}

// ✅ Return only what's needed
return { id: user.id, email: user.email, name: user.name };

// ❌ Server Action with side effects not revalidated
'use server';
export async function createOrder(data: OrderData) {
  await db.order.create({ data });
  // Missing revalidatePath — UI won't update
}

// ✅ Always revalidate affected paths
await db.order.create({ data });
revalidatePath('/orders');
revalidateTag('orders');  // Or by tag

// ❌ Large payload in Server Action
createOrder({ items: hugeArray });  // Sends all data to server

// ✅ Pass ID and fetch in action
createOrder({ orderId: '123' });
```

## Rules

- `'use server'` at top of file or inline in function
- Validate all input with Zod — never trust client data
- `revalidatePath()` or `revalidateTag()` after mutations — otherwise UI stale
- `useTransition` or `useActionState` in Client Components
- Use `useOptimistic` for instant UI feedback
- Never expose sensitive data from Server Actions
- Server Actions are automatically serialized — no circular references
