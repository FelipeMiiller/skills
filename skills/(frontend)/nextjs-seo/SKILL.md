---
name: nextjs-seo
description: Technical SEO for public Next.js App Router surfaces — Metadata API, Open Graph/Twitter, sitemap.ts, robots.ts, canonical/hreflang, JSON-LD, content intent/E-E-A-T, internal linking, Core Web Vitals, accessibility, Search Console measurement. Use when the user asks "add SEO to my Next.js project", "make my site rank on Google", "why isn't Google indexing my pages", "adicionar SEO", "não está indexando", "aparecer no Google", or mentions metadata/sitemap/robots/Open Graph/dados estruturados/Search Console/canonical duplicado in a Next.js context. Do NOT use for backoffice/admin/authenticated app SEO (gate below), app organization/rendering strategy (use frontend-architecture), UI components (use react), server modules (use nextjs-bff), or non-Next.js SEO.
metadata:
  author: Felipe Miiller
  version: '1.2.0'
---

# Next.js SEO

Production-correct technical SEO via the official Metadata API, grounded
in Google Search Central guidance. Inspect first: `app/` shape, route
groups, `[locale]`, existing metadata/sitemap/robots, Next version in
`package.json` (App Router assumed; Pages Router differs). Read the
installed version's docs before version-specific advice.

## Gate — public surface only, never backoffice

SEO applies **only** to public, indexable surfaces (marketing, blog,
storefront, docs, landing pages — typically a `(public)` route group).
Backoffice, admin, dashboard, account, checkout, and any authenticated
or personalized route is **never** an SEO target:

- No sitemap entries, no JSON-LD, no OG investment there.
- Keep it out of the index: auth guard + `robots: { index: false,
  follow: false }` metadata on that segment (or `X-Robots-Tag: noindex`
  header). `robots.ts` disallow alone does **not** de-index (it blocks
  crawling, and a linked URL can still surface) and is not security —
  private content needs real authentication.
- Same for staging/preview environments: `noindex` by environment, never
  ship a preview that competes with production.
- If asked to "add SEO" to a backoffice, stop, explain the gate, and
  offer the public surface instead. Offer help in this lane after the
  redirect (e.g. noindex/auth hardening of the private segment).

## Workflow

1. Classify routes: public/indexable vs private/noindex (gate above).
   One canonical URL per piece of content; decide https/www/trailing
   slash once and enforce with redirects.
2. `metadataBase` + global defaults in root layout (title template, OG/
   Twitter, robots) — `references/metadata-templates.md`. Metadata only
   works in Server Components; never export both `metadata` and
   `generateMetadata` from one segment.
3. Per-page metadata: static export, or `generateMetadata()` when values
   depend on params/data. Unique title/description per indexable page;
   canonical self-referencing; hreflang reciprocal when multilingual.
4. Content before tags: search intent, helpful people-first content,
   E-E-A-T signals, heading outline, internal linking — no orphan
   indexable pages. `references/seo-playbook.md`.
5. `app/sitemap.ts` from real routes/data, **only canonical, indexable,
   200 URLs**; accurate `lastModified`. Never hand-written XML in
   `public/` when routes are dynamic. `references/sitemap-robots-templates.md`.
6. `app/robots.ts` referencing the real sitemap: manage crawl waste
   (facets, internal search, sort/filter combos), never block JS/CSS/
   image assets, never accidental `disallow: '/'`.
7. JSON-LD structured data, correct `@type`, visible-content only,
   safely escaped — `references/structured-data-templates.md`.
   Eligibility is not a guarantee and not a ranking shortcut.
8. Images/media: `next/image` with dimensions/`sizes`, descriptive alt
   (empty for decorative), OG image 1200x630 — static file convention
   `opengraph-image` or dynamic `opengraph-image.tsx` + `ImageResponse`.
9. Rendering/status honesty: indexable content, links (`<a href>`),
   metadata and JSON-LD in server HTML; real 404/410 for missing,
   301/308 for moves, no soft-404 shells, no redirect chains.
10. Core Web Vitals + accessibility pass (playbook): LCP/INP/CLS field
    thresholds, semantic landmarks, `lang`, heading order, link text.
11. Measure outside the codebase: Search Console (sitemap submission,
    URL Inspection, Page indexing, Enhancements, Performance, CWV
    report), Rich Results Test, Bing Webmaster Tools. Tell the user;
    do not skip. No tool guarantees indexing or ranking.

Full workflow and gotchas: `references/seo-overview.md`.
Generic SEO (intent, E-E-A-T, linking, CWV, a11y, measurement):
`references/seo-playbook.md`.

## Production gotchas (verify before done)

- `await params`/`searchParams` in `generateMetadata` (Next 15+): missing
  await builds fine, throws on crawler hit, de-indexes the URL.
- Shallow merge: child `openGraph` replaces parent fields it omits
  (siteName/locale/images) — repeat what must survive. File-convention
  metadata (`opengraph-image`) takes precedence over object fields.
- `generateStaticParams` covers every locale, or 500s in production.
- No duplicate titles/descriptions; `metadataBase` set so relative OG
  URLs resolve absolute. `keywords` meta does nothing for Google — skip.
- Canonical is a strong hint, not a directive: keep canonical, sitemap,
  internal links and redirects pointing at the same URL, or Google may
  pick another. Canonical target must be 200 and indexable.
- hreflang: every version lists itself + all others (reciprocal), valid
  language/region codes, `x-default`, canonical in the same language.
  One URL per language; never serve languages by cookie/`Accept-Language`
  on one URL, never auto-redirect by guessed language.
- robots.txt controls crawling, `noindex` controls indexing. To remove
  a page: allow crawling + `noindex` (blocking crawl hides the noindex).
- Sitemaps cap at 50,000 URLs / 50 MB per file: `generateSitemaps()` to
  split. Next 16+: the sitemap `id` prop is `Promise<string>` — await and
  `Number()` it (Next 15 passed a plain value); check installed version. Google ignores `priority`/`changeFrequency`; fake `lastModified`
  (build date on every URL) teaches Google to ignore it.
- Faceted/filter/sort/search URLs: canonical to the clean category or
  `noindex`, and keep crawl traps out of robots-allowed space.
- JSON-LD: escape `<` when serializing (`JSON.stringify` alone is not
  XSS-safe with external data); never fabricate ratings/prices/reviews;
  FAQ/HowTo markup earns no Google rich result anymore — do not add it
  for SERP space.

## Deterministic gate

Run `scripts/lint_seo.py <src>` before done (tests:
`scripts/test_lint_seo.py`). It flags: `keywords` meta, metadata exports
in `'use client'` files, both `metadata` + `generateMetadata` in one
segment, un-awaited `params`/`searchParams` access, sitemap
`priority`/`changeFrequency` and `lastModified: new Date()`,
`disallow: '/'`, static `public/sitemap.xml`/`robots.txt`, unescaped
JSON-LD `JSON.stringify`, FAQPage/HowTo schema, `<img>` without `alt`,
placeholder domains, root layout OG without `metadataBase`.

## Handoffs (by name)

- Rendering strategy (Server only for SEO) / organization -> `frontend-architecture`
- Components, performance rules -> `react`
- Server modules, auth guards behind the gate -> `nextjs-bff`
- E2E proof of metadata/sitemap routes -> `qa-frontend-playwright`

## Examples

- "Blog not indexed" -> check public/private gate, robots disallow,
  sitemap presence/freshness, awaited params, canonical consistency,
  then Search Console URL Inspection + submission.
- "Add SEO to the store" -> metadataBase + per-product generateMetadata +
  Product JSON-LD (real price/availability) + dynamic sitemap from
  catalog + internal links from categories; checkout/account noindex.
- "Add SEO to our admin panel" -> gate: refuse SEO there, explain
  noindex + auth, offer the public site instead.

## Error handling

- Missing domain/site name/social image: use clear placeholders and flag
  them; never invent a production domain silently.
- Existing metadata/sitemap found: extend, never duplicate/conflict.
- Private/backoffice target: apply the gate, do not half-optimize it.
