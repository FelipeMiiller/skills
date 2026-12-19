# Metadata templates (Next.js App Router)

Source: Next.js official Metadata API docs (`generateMetadata`, static `metadata` export, file-conventions), cross-checked against real-world implementation reports.

## 1. Root layout — global defaults + metadataBase

Always set `metadataBase` here. Every relative image URL in `openGraph`/`twitter` across the app resolves against it.

```tsx
// app/layout.tsx
import type { Metadata } from 'next';

export const metadata: Metadata = {
  metadataBase: new URL('https://yourdomain.com'),
  title: {
    default: 'Your App — Tagline that describes what you do',
    template: '%s | Your App',
  },
  description:
    'A unique, honest summary of this page, written as a snippet pitch.',
  authors: [{ name: 'Your Name', url: 'https://yourdomain.com' }],
  openGraph: {
    title: 'Your App — Tagline',
    description: 'Same compelling description, reused for social sharing.',
    url: 'https://yourdomain.com',
    siteName: 'Your App',
    locale: 'en_US',
    type: 'website',
    images: [{ url: '/og-image.png', width: 1200, height: 630, alt: 'Your App preview' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Your App — Tagline',
    description: 'Compelling description for Twitter/X cards.',
    images: ['/og-image.png'],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
};
```

Do not add a `keywords` meta — Google ignores it. Metadata exports only work in Server Components, and one segment cannot export both `metadata` and `generateMetadata`. File-convention metadata (`opengraph-image`, `icon`) takes precedence over object fields.

Use this **static** `metadata` export at the root — it doesn't depend on runtime data. Only reach for `generateMetadata()` when the title/description/canonical genuinely depends on params, `searchParams`, or a fetched record.

## 2. Dynamic per-page metadata (blog post, product, etc.)

```tsx
// app/blog/[slug]/page.tsx
import type { Metadata, ResolvingMetadata } from 'next';

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata(
  { params }: Props,
  parent: ResolvingMetadata,
): Promise<Metadata> {
  const { slug } = await params; // MUST await — see gotcha below
  const post = await getPostBySlug(slug);

  if (!post) {
    // No metadata-only "not found": the page itself must call
    // notFound() (real 404), else this is a soft-404 200 shell.
    return { title: 'Post Not Found', robots: { index: false, follow: false } };
  }

  // Extend (don't blindly replace) parent OG images if you want a fallback
  const previousImages = (await parent).openGraph?.images ?? [];

  return {
    title: post.title,
    description: post.excerpt,
    alternates: {
      canonical: `https://yourdomain.com/blog/${slug}`,
    },
    openGraph: {
      title: post.title,
      description: post.excerpt,
      url: `https://yourdomain.com/blog/${slug}`,
      type: 'article',
      publishedTime: post.publishedAt,
      images: post.ogImage ? [post.ogImage, ...previousImages] : previousImages,
    },
    twitter: {
      card: 'summary_large_image',
      title: post.title,
      description: post.excerpt,
      images: post.ogImage ? [post.ogImage] : undefined,
    },
  };
}
```

### Gotcha: always `await` params/searchParams

```tsx
// BAD — builds fine, throws at RUNTIME on first real request (Next.js 15+)
export async function generateMetadata({ params }: Props) {
  const slug = params.slug; // params is a Promise — this is a bug
}

// GOOD
export async function generateMetadata({ params }: Props) {
  const { slug } = await params;
}
```
A runtime 500 on a page a crawler is currently visiting can get that URL de-indexed. Always await.

## 3. Canonical URLs

Compute canonicals from a single source of truth (don't hand-type them per page). Strip query params and trailing slashes so you don't create duplicate-content signals:

```tsx
alternates: {
  canonical: `https://yourdomain.com/blog/${slug}`,
},
```

## 4. Multilingual / i18n SEO (hreflang + locale-aware sitemap entries)

```tsx
// app/[locale]/layout.tsx
export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;

  return {
    alternates: {
      canonical: `https://yourdomain.com/${locale}`,
      languages: {
        en: '/en',
        fr: '/fr',
        es: '/es',
        de: '/de',
        'x-default': '/en', // fallback for unmatched languages — don't forget this
      },
    },
    openGraph: {
      locale: locale === 'en' ? 'en_US' : locale, // OG locale is ll_CC, not bare language
      // repeat siteName/images/type here too — see shallow-merge gotcha below
    },
  };
}
```

### Gotcha: shallow merge across layouts

Next.js merges metadata from root → leaf layouts → page, but nested objects like `openGraph` are merged **shallowly** (key-by-key at the top level of that object, not deep-merged). If the root layout sets:

```tsx
openGraph: { siteName: 'Your App', locale: 'en_US', images: [...] }
```

and a child page does:

```tsx
openGraph: { title: 'Pricing' } // this REPLACES the whole openGraph object
```

...the child's `openGraph` no longer has `siteName`, `locale`, or `images` — they're gone, not merged in. If a page needs to override just one field, either repeat every field it still wants, or build a small local helper that spreads sensible defaults before applying overrides.

## 5. Rule of thumb: static vs dynamic

- Title/description/canonical known at build time (marketing pages, docs, static landing pages) → static `metadata` export.
- Title/description depends on a URL param, database record, or CMS entry (blog posts, products, user profiles) → `generateMetadata()`.
