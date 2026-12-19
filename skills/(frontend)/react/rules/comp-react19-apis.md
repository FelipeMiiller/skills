# Impact: MEDIUM — React 19: `ref` é prop normal; `use()` substitui `useContext()`

## Por que importa

`forwardRef` é boilerplate desnecessário no React 19. `use()` é mais flexível que `useContext()` — pode ser chamado condicionalmente.

## Padrão

```tsx
// ❌ forwardRef no React 19 — desnecessário
const ComposerInput = forwardRef<TextInput, Props>((props, ref) => {
  return <TextInput ref={ref} {...props} />
})

// ✅ ref como prop normal
function ComposerInput({ ref, ...props }: Props & { ref?: React.Ref<HTMLInputElement> }) {
  return <TextInput ref={ref} {...props} />
}
```

## use() vs useContext()

```tsx
// ❌ useContext — não pode ser condicional
const value = useContext(MyContext)

// ✅ use — pode ser chamado condicionalmente
const value = use(MyContext)
```

## Regra

| API | Uso |
|-----|-----|
| `ref` como prop | `function Foo({ ref, ...props })` — sem `forwardRef` |
| Context | `use(MyContext)` em vez de `useContext(MyContext)` |
| Condicional com context | Só `use()` permite |

> ⚠️ **React 19+ only.** Mantenha `forwardRef`/`useContext` se suportar React 18.

## Referência

`references/components.md` — React 19 API Changes
