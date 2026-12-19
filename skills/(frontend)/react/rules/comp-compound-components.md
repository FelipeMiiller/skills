# Impact: HIGH — Estruture componentes complexos como compound components com contexto compartilhado

## Por que importa

Props drilling através de 5 níveis de componentes gera código frágil. Compound components com contexto permitem que qualquer subcomponente acesse estado sem props — e consumers montam exatamente o que precisam.

## Padrão

```tsx
// Contexto compartilhado
const ComposerContext = createContext<ComposerContextValue | null>(null)

function ComposerProvider({ children, state, actions, meta }) {
  return (
    <ComposerContext value={{ state, actions, meta }}>
      {children}
    </ComposerContext>
  )
}

// Subcomponentes consomem o contexto, não recebem props
function ComposerInput() {
  const { state, actions: { update }, meta } = use(ComposerContext)
  return (
    <TextInput
      ref={meta.inputRef}
      value={state.input}
      onChangeText={(text) => update(s => ({ ...s, input: text }))}
    />
  )
}

// Exportar como compound component
const Composer = {
  Provider: ComposerProvider,
  Frame: ({ children }) => <form>{children}</form>,
  Input: ComposerInput,
  Submit: () => {
    const { actions: { submit } } = use(ComposerContext)
    return <Button onPress={submit}>Send</Button>
  },
}

// Uso — consumer monta o que precisa
<Composer.Provider state={state} actions={actions} meta={meta}>
  <Composer.Frame>
    <Composer.Header />
    <Composer.Input />
    <Composer.Footer>
      <Composer.Formatting />
      <Composer.Submit />
    </Composer.Footer>
  </Composer.Frame>
</Composer.Provider>
```

## Estrutura do context value

| Parte | Conteúdo |
|-------|----------|
| `state` | Dados: `{ input, attachments, isSubmitting }` |
| `actions` | Updaters: `{ update, submit, clear }` |
| `meta` | Refs e dados externos: `{ inputRef }` |

## Regra

- Provider com `{ state, actions, meta }` — nunca passar hooks diretamente
- Cada subcomponente faz `use(ComposerContext)` (React 19) ou `useContext`
- Consumer monta as peças — componente pai não impõe estrutura

## Referência

`references/components.md` — Compound Components
