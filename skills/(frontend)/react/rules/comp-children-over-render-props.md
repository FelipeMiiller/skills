# Impact: MEDIUM — `children` para composição estrutural; `render props` só quando passam dados

## Por que importa

`renderHeader={() => <X />}` exige assinatura de callback, não compõe naturalmente, e é menos legível que JSX aninhado.

## Padrão

```tsx
// ❌ Render props — verboso, sem composição natural
function Composer({ renderHeader, renderFooter, renderActions }) {
  return (
    <form>
      {renderHeader?.()}
      <Input />
      {renderFooter?.()}
      {renderActions?.()}
    </form>
  )
}
<Composer
  renderHeader={() => <CustomHeader />}
  renderFooter={() => <Footer><Formatting /><Submit /></Footer>}
/>

// ✅ Children — composição natural com JSX
function ComposerFrame({ children }) {
  return <form>{children}</form>
}

function ComposerFooter({ children }) {
  return <footer className="flex">{children}</footer>
}

<Composer.Frame>
  <Composer.Header />
  <Composer.Input />
  <Composer.Footer>
    <Composer.Formatting />
    <Composer.Submit />
  </Composer.Footer>
</Composer.Frame>
```

## Quando render props são aceitáveis

```tsx
// Render prop para passar dados ao filho — faz sentido
<List
  data={items}
  renderItem={({ item, index }) => <Item item={item} index={index} />}
/>
```

## Regra

| Situação | Solução |
|----------|---------|
| Composição de estrutura estática | `children` JSX |
| Pai precisa passar dados ao filho | `renderItem`, `renderSection` |
| Slot customizável simples | Compound components |
| Estado compartilhado | Context + provider |

## Referência

`references/components.md` — Composition Patterns
