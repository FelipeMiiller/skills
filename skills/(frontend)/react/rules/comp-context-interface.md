# Impact: HIGH — Defina interface genérica `{ state, actions, meta }` para dependency injection

## Por que importa

UI acoplada a um hook específico (`useChannelComposerState`) não é reutilizável. Interface genérica = qualquer provider pode implementar — a mesma UI funciona com estado local, Zustand, ou sync server.

## Padrão

```tsx
// Interface genérica — contrato entre UI e provider
interface ComposerState {
  input: string
  attachments: Attachment[]
  isSubmitting: boolean
}

interface ComposerActions {
  update: (updater: (s: ComposerState) => ComposerState) => void
  submit: () => void
}

interface ComposerMeta {
  inputRef: React.RefObject<HTMLInputElement>
}

interface ComposerContextValue {
  state: ComposerState
  actions: ComposerActions
  meta: ComposerMeta
}

// UI consome a interface, não a implementação
function ComposerInput() {
  const { state, actions: { update }, meta } = use(ComposerContext)
  return (
    <input
      ref={meta.inputRef}
      value={state.input}
      onChange={e => update(s => ({ ...s, input: e.target.value }))}
    />
  )
}

// Provider A: estado local (ephemeral)
function ForwardProvider({ children }) {
  const [state, setState] = useState(initialState)
  return (
    <ComposerContext value={{
      state,
      actions: { update: setState, submit: forwardMessage },
      meta: { inputRef }
    }}>
      {children}
    </ComposerContext>
  )
}

// Provider B: estado global synced (channel)
function ChannelProvider({ channelId, children }) {
  const { state, update, submit } = useGlobalChannel(channelId)
  return (
    <ComposerContext value={{
      state, actions: { update, submit }, meta: { inputRef }
    }}>
      {children}
    </ComposerContext>
  )
}
```

## Mesma UI, providers diferentes

```tsx
// Funciona com ForwardProvider (estado local)
<ForwardProvider>
  <Composer.Frame>
    <Composer.Input />
    <Composer.Submit />
  </Composer.Frame>
</ForwardProvider>

// Funciona com ChannelProvider (estado global)
<ChannelProvider channelId="abc">
  <Composer.Frame>
    <Composer.Input />
    <Composer.Submit />
  </Composer.Frame>
</ChannelProvider>
```

## Regra

- Interface define `state`, `actions`, `meta` — provider implementa
- UI não sabe se estado vem de `useState`, Zustand ou server sync
- Trocar provider = trocar comportamento sem mudar UI

## Referência

`references/components.md` — Compound Components
