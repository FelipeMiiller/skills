# Impact: MEDIUM — Variantes explícitas são autocontidas e autodocumentadas

## Por que importa

`<Composer isThread isEditing={false} channelId="abc" showAttachments />` não diz nada. `ThreadComposer` + `EditComposer` + `ForwardComposer` deixa claro o que cada um faz.

## Padrão

```tsx
// ❌ Um componente, muitas combinações de boolean
<Composer
  isThread
  isEditing={false}
  channelId="abc"
  showAttachments
  showFormatting={false}
/>

// ✅ Variantes explícitas — cada uma diz o que é
<ThreadComposer channelId="abc" />
<EditMessageComposer messageId="xyz" />
<ForwardComposer messageId="123" />

// Implementação autocontida
function ThreadComposer({ channelId }) {
  return (
    <ThreadProvider channelId={channelId}>
      <Composer.Frame>
        <Composer.Input />
        <AlsoSendToChannelField channelId={channelId} />
        <Composer.Footer>
          <Composer.Formatting />
          <Composer.Submit />
        </Composer.Footer>
      </Composer.Frame>
    </ThreadProvider>
  )
}

function EditComposer({ messageId }) {
  return (
    <EditProvider messageId={messageId}>
      <Composer.Frame>
        <Composer.Input />
        <Composer.Footer>
          <Composer.Formatting />
          <Composer.CancelEdit />
          <Composer.SaveEdit />
        </Composer.Footer>
      </Composer.Frame>
    </EditProvider>
  )
}
```

## Regra

| Evitar | Preferir |
|--------|----------|
| `isThread`, `isEditing`, `isDM` props | `ThreadComposer`, `EditComposer`, `DMComposer` |
| Componentes com "modos" | Cada modo = componente próprio |
| Props booleanas combinadas | Provider + composição específicos |

Sem combinações booleanas impossíveis de representar. Cada variante testável independentemente.

## Referência

`references/components.md` — Component Variants
