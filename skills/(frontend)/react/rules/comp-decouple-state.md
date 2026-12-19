# Impact: MEDIUM — Provider sabe como gerenciar estado; UI só consome a interface

## Por que importa

Se a UI sabe que usa `useGlobalChannel()` e `useChannelSync()`, trocar para Zustand ou server mutations exige mudar cada componente. Provider encapsula a implementação — UI permanece intacta.

## Padrão

```tsx
// ❌ UI conhece a implementação do estado
function ChannelComposer({ channelId }) {
  const state = useGlobalChannelState(channelId)  // implementação vazou
  const { submit, updateInput } = useChannelSync(channelId)
  return (
    <Composer.Frame>
      <Composer.Input
        value={state.input}
        onChange={text => sync.updateInput(text)}
      />
    </Composer.Frame>
  )
}

// ✅ Provider encapsula a implementação — UI limpa
function ChannelProvider({ channelId, children }) {
  const { state, update, submit } = useGlobalChannel(channelId)  // só aqui
  return (
    <ComposerContext value={{ state, actions: { update, submit }, meta: { inputRef }}}>
      {children}
    </ComposerContext>
  )
}

function ChannelComposer() {  // só sabe do contexto
  return (
    <Composer.Frame>
      <Composer.Input />
      <Composer.Submit />
    </Composer.Frame>
  )
}
```

## Providers diferentes, mesma UI

```tsx
// Local state — formulário efêmero
function ForwardProvider({ children }) {
  const [state, setState] = useState(initialState)
  return (
    <ComposerContext value={{
      state, actions: { update: setState, submit: forwardMessage }, meta
    }}>
      {children}
    </ComposerContext>
  )
}

// Global synced — canal real
function ChannelProvider({ channelId, children }) {
  const { state, update, submit } = useGlobalChannel(channelId)
  return (
    <ComposerContext value={{
      state, actions: { update, submit }, meta
    }}>
      {children}
    </ComposerContext>
  )
}
```

## Regra

- Provider = única camada que sabe de `useState`, Zustand, server mutations
- UIComponents = puramente consumem `{ state, actions, meta }`
- Trocar implementação = trocar só o provider

## Referência

`references/state-management.md` — State Architecture
