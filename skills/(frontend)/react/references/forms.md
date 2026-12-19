# Forms — react-hook-form + Zod + shadcn

## Setup

```bash
uv add react-hook-form @hookform/resolvers zod
```

## Zod Schema (validation lives here)

```typescript
// src/types/schemas/entity.schema.ts
import { z } from 'zod';

export const EntityFormSchema = z.object({
  name: z
    .string()
    .min(2, 'Nome deve ter pelo menos 2 caracteres')
    .max(200, 'Nome deve ter no máximo 200 caracteres'),
  identifier: z
    .string()
    .length(14, 'Identifier deve ter 14 dígitos')
    .regex(/^\d+$/, 'Identifier deve conter apenas números'),
  email: z.string().email('Email inválido').optional().or(z.literal('')),
  website: z.string().url('URL inválida').optional().or(z.literal('')),
  active: z.boolean().default(true),
});

export type EntityFormData = z.infer<typeof EntityFormSchema>;
```

## Form Component (Client)

```tsx
// components/forms/entity-form.tsx
'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { useRouter } from 'next/navigation';
import { useTransition } from 'react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { useToast } from '@/hooks/use-toast';

import { EntityFormSchema, EntityFormData } from '@/types/schemas/entity.schema';

interface EntityFormProps {
  initialData?: Partial<EntityFormData>;
  onSubmit: (data: EntityFormData) => Promise<void>;
}

export function EntityForm({ initialData, onSubmit }: EntityFormProps) {
  const router = useRouter();
  const { toast } = useToast();
  const [isPending, startTransition] = useTransition();

  const form = useForm<EntityFormData>({
    resolver: zodResolver(EntityFormSchema),
    defaultValues: {
      name: initialData?.name ?? '',
      identifier: initialData?.identifier ?? '',
      email: initialData?.email ?? '',
      website: initialData?.website ?? '',
      active: initialData?.active ?? true,
    },
  });

  function handleSubmit(values: EntityFormData) {
    startTransition(async () => {
      try {
        await onSubmit(values);
        toast({ title: 'Salvo com sucesso!' });
        router.push('/{resource}');
      } catch {
        toast({ title: 'Erro ao salvar', variant: 'destructive' });
      }
    });
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-6">
        <FormField
          control={form.control}
          name="name"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Nome *</FormLabel>
              <FormControl>
                <Input placeholder="Nome da empresa" {...field} />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="identifier"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Identifier *</FormLabel>
              <FormControl>
                <Input placeholder="00000000000000" {...field} />
              </FormControl>
              <FormDescription>14 dígitos sem pontuação</FormDescription>
              <FormMessage />
            </FormItem>
          )}
        />

        <div className="grid gap-4 md:grid-cols-2">
          <FormField
            control={form.control}
            name="email"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Email</FormLabel>
                <FormControl>
                  <Input type="email" placeholder="contato@empresa.com" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="website"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Website</FormLabel>
                <FormControl>
                  <Input placeholder="https://empresa.com" {...field} />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        <FormField
          control={form.control}
          name="active"
          render={({ field }) => (
            <FormItem className="flex flex-row items-start space-x-3 space-y-0">
              <FormControl>
                <Checkbox
                  checked={field.value}
                  onCheckedChange={field.onChange}
                />
              </FormControl>
              <div className="space-y-1 leading-none">
                <FormLabel>Empresa ativa</FormLabel>
                <FormDescription>
                  Empresas inativas não aparecem nas listagens públicas.
                </FormDescription>
              </div>
            </FormItem>
          )}
        />

        <div className="flex gap-4">
          <Button type="submit" disabled={isPending}>
            {isPending ? 'Salvando...' : 'Salvar'}
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
            disabled={isPending}
          >
            Cancelar
          </Button>
        </div>
      </form>
    </Form>
  );
}
```

## Page Using the Form (Server)

```tsx
// app/{resource}/new/page.tsx
import { createEntity } from '@/modules/{feature}/{feature}.actions';

export default function NewEntityPage() {
  return (
    <div className="container max-w-2xl py-8">
      <h1 className="text-2xl font-bold mb-6">Novo Recurso</h1>
      <EntityForm onSubmit={createEntity} />
    </div>
  );
}
```

## With Server Action

```tsx
// modules/{feature}/{feature}.actions.ts
'use server';

import { EntityFormSchema, EntityFormData } from '@/types/schemas/entity.schema';
import { revalidatePath } from 'next/cache';

export async function createEntity(data: EntityFormData) {
  const parsed = EntityFormSchema.safeParse(data);
  if (!parsed.success) {
    throw new Error(parsed.error.message);
  }

  await db.entity.create({ data: parsed.data });
  revalidatePath('/{resource}');
}
```

## useTransition vs useActionState

```tsx
// Next.js 14.3+ — useActionState
import { useActionState } from 'react';
import { createEntity } from '@/modules/{feature}/{feature}.actions';

const [state, formAction, isPending] = useActionState(createEntity, null);

// In form
<form action={formAction}>
```

```tsx
// Next.js < 14.3 — useTransition (still works)
const [isPending, startTransition] = useTransition();
```

## Field Array (dynamic rows)

```tsx
// src/types/schemas/invoice.schema.ts
export const InvoiceFormSchema = z.object({
  customerId: z.string().min(1, 'Selecione o cliente'),
  items: z
    .array(
      z.object({
        productId: z.string(),
        quantity: z.number().min(1),
        price: z.number().min(0),
      })
    )
    .min(1, 'Adicione pelo menos um item'),
});
```

```tsx
// In form
const { fields, append, remove } = useFieldArray({
  control: form.control,
  name: 'items',
});

{fields.map((field, index) => (
  <div key={field.id} className="flex gap-4">
    <FormField
      control={form.control}
      name={`items.${index}.quantity`}
      render={({ field }) => (
        <FormItem>
          <FormControl>
            <Input type="number" {...field} />
          </FormControl>
        </FormItem>
      )}
    />
    <Button type="button" variant="ghost" onClick={() => remove(index)}>
      Remover
    </Button>
  </div>
))}

<Button type="button" onClick={() => append({ productId: '', quantity: 1, price: 0 })}>
  Adicionar item
</Button>
```

## Anti-Patterns

```tsx
// ❌ Validation in component, not in Zod
const [errors, setErrors] = useState({});
function validate() {
  if (!name) setErrors({ name: 'Required' });
}

// ✅ Zod schema — validation lives in types/schemas
const form = useForm({ resolver: zodResolver(EntityFormSchema) });

// ❌ Uncontrolled inputs with react-hook-form
<Input value={value} onChange={e => setValue(e.target.value)} />

// ✅ Controlled via register or Controller
<Input {...form.register('name')} />
<FormField control={form.control} name="name" render={({ field }) => <Input {...field} />} />

// ❌ Disabled submit without feedback
<Button disabled={isSubmitting} />

// ✅ Loading state in button
<Button type="submit" disabled={isPending}>
  {isPending ? <Loader className="mr-2 h-4 w-4 animate-spin" /> : null}
  Salvar
</Button>
```

## Rules

- Zod schema is the source of truth — never duplicate validation logic
- `useTransition` for async form submission (Server Actions)
- Form state (`isValid`, `isDirty`) to enable/disable submit button
- `useActionState` (Next.js 14.3+) over `useTransition` for form actions
- Accessible: `aria-invalid` via `aria-invalid` prop or `aria-describedby` pointing to error message
- Show loading state during submission — never disable without feedback
