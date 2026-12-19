# rendering-resource-hints

**Impact: MEDIUM | prefetch critical resources**

## Preload Critical Resources

```tsx
// In layout.tsx
import { Html, Head, Body, Main, NextScript } from 'next/document'

export default function Document() {
  return (
    <Html>
      <Head>
        {/* Preload critical fonts/styles */}
        <link rel="preload" href="/fonts/heading.woff2" as="font" crossOrigin="anonymous" />
        <link rel="preload" href="/hero-image.webp" as="image" />
        {/* DNS prefetch for external domains */}
        <link rel="dns-prefetch" href="https://api.example.com" />
      </Head>
      <Body>
        <Main />
        <NextScript />
      </Body>
    </Html>
  )
}
```
