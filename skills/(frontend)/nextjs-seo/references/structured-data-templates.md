# JSON-LD structured data

Structured data doesn't move rankings directly, but it's what unlocks rich results (star ratings, breadcrumbs, product price/availability) in Google's SERP — which raises click-through rate on the ranking you already have. Most developers skip this; it's cheap to add and worth doing.

## How to inject it safely in Next.js (App Router, Server Component)

```tsx
// components/JsonLd.tsx
export function JsonLd({ data }: { data: Record<string, unknown> }) {
  return (
    <script
      type="application/ld+json"
      // Escape '<' so external strings cannot break out of the script tag;
      // JSON.stringify alone is NOT XSS-safe.
      dangerouslySetInnerHTML={{
        __html: JSON.stringify(data).replace(/</g, '\\u003c'),
      }}
    />
  );
}
```

Render it inside the relevant `page.tsx`, alongside the page content — one `<JsonLd>` per applicable schema type.

## 1. Article / BlogPosting (blog posts)

```tsx
<JsonLd
  data={{
    '@context': 'https://schema.org',
    '@type': 'BlogPosting',
    headline: post.title,
    description: post.excerpt,
    image: post.ogImage,
    datePublished: post.publishedAt,
    dateModified: post.updatedAt ?? post.publishedAt,
    author: { '@type': 'Person', name: post.author.name },
    publisher: {
      '@type': 'Organization',
      name: 'Your App',
      logo: { '@type': 'ImageObject', url: 'https://yourdomain.com/logo.png' },
    },
    mainEntityOfPage: { '@type': 'WebPage', '@id': `https://yourdomain.com/blog/${post.slug}` },
  }}
/>
```

## 2. WebApplication / SoftwareApplication (SaaS / web app landing page)

```tsx
<JsonLd
  data={{
    '@context': 'https://schema.org',
    '@type': 'WebApplication',
    name: 'Your App Name',
    description: 'What your app does in one sentence.',
    url: 'https://yourdomain.com',
    applicationCategory: 'UtilitiesApplication', // pick the closest schema.org category
    operatingSystem: 'Web',
    offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
    // Only include aggregateRating if you have REAL ratings data — fabricated
    // ratings violate Google's structured data guidelines and can trigger a
    // manual action penalty.
  }}
/>
```

## 3. Product (e-commerce)

```tsx
<JsonLd
  data={{
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: product.name,
    description: product.description,
    image: product.images,
    sku: product.sku,
    // Merchant listing: also add shippingDetails + hasMerchantReturnPolicy
    // when real; price/availability must match the visible page.
    offers: {
      '@type': 'Offer',
      url: `https://yourdomain.com/product/${product.slug}`,
      priceCurrency: product.currency,
      price: product.price,
      availability: product.inStock
        ? 'https://schema.org/InStock'
        : 'https://schema.org/OutOfStock',
    },
    ...(product.reviews?.length && {
      aggregateRating: {
        '@type': 'AggregateRating',
        ratingValue: product.avgRating,
        reviewCount: product.reviews.length,
      },
    }),
  }}
/>
```

## 4. BreadcrumbList (any deep page — improves SERP breadcrumb display)

```tsx
<JsonLd
  data={{
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: 'https://yourdomain.com' },
      { '@type': 'ListItem', position: 2, name: 'Blog', item: 'https://yourdomain.com/blog' },
      { '@type': 'ListItem', position: 3, name: post.title, item: `https://yourdomain.com/blog/${post.slug}` },
    ],
  }}
/>
```

## 5. FAQPage (legacy — no Google rich result anymore)

```tsx
<JsonLd
  data={{
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: faqs.map((faq) => ({
      '@type': 'Question',
      name: faq.question,
      acceptedAnswer: { '@type': 'Answer', text: faq.answer },
    })),
  }}
/>
```

## Rules to follow

- Only mark up content that's actually visible on the page — Google's structured data guidelines prohibit marking up content that doesn't appear to users.
- Never fabricate `aggregateRating`, prices, or availability — this is a common cause of manual actions.
- Validate with Google's Rich Results Test before shipping (`https://search.google.com/test/rich-results`) — Claude can't run this for the user, so mention it.
- One most-specific `@type` for the primary content, plus supporting types that describe real page parts (BreadcrumbList, Organization/WebSite on home) — never unrelated types stacked for coverage.
- Eligibility is not a guarantee and structured data is not a ranking shortcut; valid markup may still not display.
- FAQ/HowTo rich results no longer show in Google Search (FAQ stopped May 2026): existing FAQPage markup is harmless, but never add it expecting SERP space. Same for the retired sitelinks search box.
- Add `Organization`/`WebSite` on the home page and `LocalBusiness` for physical locations when real; keep name/logo/contact identical to the visible site.
