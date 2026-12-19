# Impact: HIGH — Levantar estado para provider permite siblings acessarem sem prop drilling

## Por que importa

Componente com estado interno: como botão fora do `Composer.Frame` chama `submit`? Prop drilling, `useEffect` para sync, ou `ref` — todos hacks. Provider resolve: siblings acessam contexto sem estar aninhados visualmente.

## Padrão

```tsx
// ❌ Estado preso dentro — sibling não acessa
function ForwardMessageComposer() {
  const [state, setState] = useState(initialState)
  return (
    <Composer.Frame>
      <Composer.Input />
    </Composer.Frame>
  )
}

function ForwardMessageDialog() {
  return (
    <Dialog>
      <ForwardMessageComposer />
      <MessagePreview />       {/* precisa do estado */}
      <ForwardButton />       {/* precisa chamar submit */}
    </Dialog>
  )
}

// ✅ Estado no provider — siblings acessam contexto
function ForwardProvider({ children }) {
  const [state, setState] = useState(initialState)
  const inputRef = useRef(null)
  return (
    <ComposerContext value={{
      state, actions: { update: setState, submit: forwardMessage }, meta: { inputRef }
    }}>
      {children}
    </ComposerContext>
  )
}

function ForwardMessageDialog() {
  return (
    <ForwardProvider>
      <Dialog>
        <Composer.Frame>
          <Composer.Input />
        </Composer.Frame>
        <MessagePreview />     {/* acessa state.input */}
        <ForwardButton />     {/* acessa actions.submit */}
      </Dialog>
    </ForwardProvider>
  )
}

// Acessa contexto mesmo fora do Composer.Frame
function ForwardButton() {
  const { actions } = use(ComposerContext)
  return <Button onPress={actions.submit}>Forward</Button>
}
```

## Alternativas que não funcionam

| Abordagem | Problema |
|-----------|----------|
| `useEffect` sync state up | Re-renders em cascata, código frágil |
| `ref` no submit | Leitura de estado é race condition |
| Prop drilling 5 níveis | Componentes intermediários poluídos |
| **Provider com contexto** | **Siblings acessam sem aninhamento** |

## Regra

- Provider = fonte de verdade do estado
- Componentes não precisam estar aninhados visualmente para acessar contexto
- `Composer.Frame` é só a moldura visual — o provider que importa

## Referência

`references/state-management.md` — Context Providers
