# rendering-usetransition-loading

**Impact: MEDIUM | proper loading UX**

## Use useTransition for Loading State

```tsx
import { useTransition } from 'react'

function Tabs() {
  const [isPending, startTransition] = useTransition()
  const [tab, setTab] = useState('home')

  return (
    <>
      <TabBar
        active={tab}
        onChange={tab => startTransition(() => setTab(tab))}
      />
      {isPending ? <Skeleton /> : <Content tab={tab} />}
    </>
  )
}
```
