# sitemap.ts and robots.ts (Next.js file conventions)

Source: Next.js official docs (`sitemap.(js|ts)`, `robots.(js|ts)`, `generateSitemaps`), cross-checked against real deployment reports.

Both live in `app/` and are served automatically at `/sitemap.xml` and `/robots.txt` — no manual XML, no `public/sitemap.xml` to keep in sync by hand.

## 1. Basic static sitemap

```ts
// app/sitemap.ts
import type { MetadataRoute } from 'next';

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    { url: 'https://yourdomain.com' },
    { url: 'https://yourdomain.com/about', lastModified: '2026-01-15' } // real content-change date,
    { url: 'https://yourdomain.com/blog', lastModified: latestPostDate },
  ];
}
```

## 2. CMS/DB-driven sitemap (recommended for any site with a blog or dynamic content)

Pull real routes at build/request time instead of hand-maintaining a list — this is the difference between a sitemap that's always correct and one that silently goes stale the moment someone adds a page.

```ts
// app/sitemap.ts
import type { MetadataRoute } from 'next';
import { getAllPosts } from '@/lib/posts'; // or your CMS/DB client

const baseUrl = 'https://yourdomain.com';

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const posts = await getAllPosts();

  const staticRoutes: MetadataRoute.Sitemap = ['', '/about', '/blog'].map((route) => ({
    url: `${baseUrl}${route}`,
    // lastModified only from real content dates; omit when unknown
  }));

  const postRoutes: MetadataRoute.Sitemap = posts.map((post) => ({
    url: `${baseUrl}/blog/${post.slug}`,
    lastModified: post.updatedAt ?? post.publishedAt,
  }));

  return [...staticRoutes, ...postRoutes];
}
```

Cache it if the underlying data doesn't change every request:

```ts
export const revalidate = 3600; // regenerate at most once an hour
```

## 3. Multi-locale sitemap

Emit every locale × route combination — a sitemap that only lists English URLs effectively tells Google the other languages don't exist.

```ts
// app/sitemap.ts
import type { MetadataRoute } from 'next';

const locales = ['en', 'fr', 'es', 'de'];
const baseUrl = 'https://yourdomain.com';
const routes = ['', '/pricing', '/blog'];

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const entries: MetadataRoute.Sitemap = [];

  for (const locale of locales) {
    for (const route of routes) {
      entries.push({
        url: `${baseUrl}/${locale}${route}`,
        // lastModified only from real content dates; omit when unknown
        alternates: {
          languages: Object.fromEntries(locales.map((l) => [l, `${baseUrl}/${l}${route}`])),
        },
      });
    }
  }

  const posts = await getAllPosts();
  for (const post of posts) {
    for (const locale of locales) {
      entries.push({
        url: `${baseUrl}/${locale}/blog/${post.slug}`,
        lastModified: post.updatedAt,
      });
    }
  }

  return entries;
}
```

## 4. Splitting large sitemaps (50,000 URL limit per file)

Sitemaps are capped at 50,000 URLs each. Past that, use `generateSitemaps()`:

```ts
// app/product/sitemap.ts
import type { MetadataRoute } from 'next';

export async function generateSitemaps() {
  const totalProducts = await getProductCount();
  const perSitemap = 50_000;
  const count = Math.ceil(totalProducts / perSitemap);
  return Array.from({ length: count }, (_, i) => ({ id: i }));
}

// Next 16+: id is Promise<string> (Next 15: plain value — check version)
export default async function sitemap(props: { id: Promise<string> }): Promise<MetadataRoute.Sitemap> {
  const id = Number(await props.id);
  const start = id * 50_000;
  const products = await getProducts({ offset: start, limit: 50_000 });
  return products.map((p) => ({
    url: `https://yourdomain.com/product/${p.slug}`,
    lastModified: p.updatedAt,
  }));
}
```
This serves each chunk at `/product/sitemap/0.xml`, `/product/sitemap/1.xml`, etc. Next.js does **not** auto-generate a `sitemap-index.xml` linking them — if the site needs one, write it manually as a route handler (`app/sitemap-index.xml/route.ts`) returning the appropriate XML.

## 5. robots.ts

```ts
// app/robots.ts
import type { MetadataRoute } from 'next';

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: '*',
        allow: '/',
        // Crawl traps only. Do NOT disallow segments that rely on
        // noindex (admin/private): blocking crawl hides the noindex.
        // Private = auth + noindex metadata; disallow != de-index.
        disallow: ['/api/', '/search', '/*?sort='],
      },
    ],
    sitemap: 'https://yourdomain.com/sitemap.xml',
  };
}
```

Double-check the final `disallow` list doesn't accidentally include `/` (that blocks the entire site from crawling) and that the `sitemap` URL is the real absolute production URL, not a leftover placeholder.

Rules that override template habits:

- Sitemap lists **only canonical, indexable, 200 URLs** — no redirects, no `noindex`, no private/backoffice/auth routes, no parameter variants. Signals must agree: canonical = sitemap = internal links.
- Google ignores `priority` and `changeFrequency`; keep or drop them, never tune them. `lastModified` must be the real content-change date — stamping build time on every URL teaches Google to ignore it.
- robots.txt controls **crawling**, not indexing: a disallowed URL can still appear in results if linked. To de-index, allow crawling and serve `noindex` (metadata or `X-Robots-Tag`). Never use robots.txt for canonicalization or as security for private content (auth does that).
- Never disallow JS/CSS/image asset paths the page needs to render.

## After deploying

Neither file gets you indexed by itself — submit `sitemap.xml` in Google Search Console (Sitemaps section) and Bing Webmaster Tools, then use "Request Indexing" for the most important pages instead of waiting for organic discovery.
