# Impact: CRITICAL — Não use boolean props para personalizar comportamento; use composição

## Por que importa

Cada boolean prop dobra os estados possíveis. `isThread` + `isDMThread` + `isEditing` + `isForwarding` = 4 booleanos = 16 combinações, maioria impossível de representar. Composição elimina a complexidade condicional.

## Padrão

```tsx
// ❌ Boolean proliferation — cada boolean dobra estados
function Composer({ isThread, channelId, isEditing, isDMThread, dmId, isForwarding }) {
  return (
    <form>
      {isDMThread ? <AlsoSendDMField /> :
       isThread ? <AlsoSendChannelField /> : null}
      {isEditing ? <EditActions /> :
       isForwarding ? <ForwardActions /> : <DefaultActions />}
    </form>
  )
}

// ✅ Composição explícita — cada variante é um componente
function ThreadComposer({ channelId }) {
  return (
    <Composer.Frame>
      <Composer.Input />
      <AlsoSendToChannelField id={channelId} />
      <Composer.Footer>
        <Composer.Formatting />
        <Composer.Submit />
      </Composer.Footer>
    </Composer.Frame>
  )
}

function EditComposer() {
  return (
    <Composer.Frame>
      <Composer.Input />
      <Composer.Footer>
        <Composer.Formatting />
        <Composer.CancelEdit />
        <Composer.SaveEdit />
      </Composer.Footer>
    </Composer.Frame>
  )
}
```

## Regra

| Evitar | Preferir |
|--------|----------|
| `isThread`, `isEditing`, `isDMThread` | Componentes específicos por variante |
| Boolean + conditional render | Composição de componentes menores |
| Props que controlam o que renderiza | Componentes que escolhem o que montar |

Cada variante é autocontida, testável e não compartilha lógica condicional com outras.

## Referência

`references/components.md` — Compound Components
