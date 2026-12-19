
# Next.js SEO Optimizer

Implements complete, production-correct technical SEO for Next.js **App Router** projects using the official Next.js Metadata API. Based on Next.js docs and Google Search Central guidance (sources in `../NOTICE.md`; original field-report provenance still unconfirmed there). Generic content/linking/CWV/accessibility/measurement guidance: `seo-playbook.md`. Gate first: public indexable surfaces only — backoffice/admin/authenticated routes get `noindex` + auth, never SEO (see `../SKILL.md`).

## Workflow

1. **Inspect the project first.** Don't guess file locations. Look at:
   - `app/` structure: is there a `[locale]` segment (i18n)? A `layout.tsx` at root? Existing `page.tsx` files that need per-page metadata?
   - Is there already a `sitemap.ts`, `robots.ts`, or `metadata` export anywhere? Don't duplicate/conflict — extend what exists.
   - Package manager / Next.js version (`package.json`) — the Metadata API assumes Next.js 13.3+ App Router; confirm the project isn't on Pages Router (`pages/`), which needs a different approach (`next/head`, no file-convention sitemap/robots).
   - Real domain name, site name, and social image if the user has them; otherwise ask or use clear placeholders (`https://yourdomain.com`) and flag them.

2. **Implement in this order** (each is detailed in `references/`):
   1. `metadataBase` + global defaults in the root `app/layout.tsx` (title template, OG/Twitter defaults, robots defaults) — see `references/metadata-templates.md`
   2. Per-page/per-post metadata via `generateMetadata()` for dynamic routes, or a static `metadata` export for fixed pages — see `references/metadata-templates.md`
   3. `app/sitemap.ts` — dynamic, generated from actual routes/CMS data, not hand-written XML — see `references/sitemap-robots-templates.md`
   4. `app/robots.ts` — allow/disallow rules pointing at the sitemap — see `references/sitemap-robots-templates.md`
   5. JSON-LD structured data (Article/BlogPosting, WebApplication, Product, etc. — pick the right `@type`) — see `references/structured-data-templates.md`
   6. Canonical URLs and, if the project is multilingual, `hreflang` alternates — see `references/metadata-templates.md`
   7. Image optimization pass: confirm `next/image` is used for content images, `alt` text is present, and any OG/social image is 1200×630

3. **Verify before declaring done:**
   - Every `params`/`searchParams` access inside `generateMetadata` is `await`ed (Next.js 15+ requires this — accessing without `await` builds fine but throws at runtime on a real crawler hit, which de-indexes that URL)
   - `generateStaticParams` for dynamic routes includes **every locale** if the site is multilingual — a missing locale causes 500s in production for that combination
   - No two pages share an identical `<title>`/description (check a few routes, don't just trust the template)
   - `metadataBase` is set in the root layout so relative OG/Twitter image URLs resolve to absolute URLs
   - Child-page `openGraph`/`twitter` objects don't silently wipe parent defaults (Next.js does a **shallow merge** — if a child overrides `openGraph`, it must repeat any fields it still wants like `siteName`/`locale`, not just the one field being changed)
   - `robots.ts` actually references the real sitemap URL and doesn't accidentally block everything with a leftover `disallow: '/'`

4. **Tell the user what's left outside the codebase** — these matter as much as the code but Claude can't do them:
   - Submit the sitemap in Google Search Console (and Bing Webmaster Tools)
   - Request indexing for key pages
   - Set up Core Web Vitals monitoring (Search Console's Core Web Vitals report, or `next build` output / Lighthouse)

## Key production gotchas (don't skip these)

- **`await params` / `await searchParams` in `generateMetadata`** — omitting this compiles fine but throws at runtime when a crawler hits the page, causing a 500 and de-indexing. Always destructure after awaiting.
- **Shallow-merge trap**: layout metadata cascades to pages, but nested objects like `openGraph` are merged shallowly. A page that exports `openGraph: { title: 'Pricing' }` silently drops the parent's `siteName`/`locale`/`images` unless it repeats them.
- **`generateStaticParams` must cover every locale** for i18n sites, or `dynamicParams` behavior can serve unbuilt combinations at request time and error under load. Prefer `export const dynamicParams = false` once params are fully enumerated, to force build-time-only pages.
- **Relative URLs break social previews.** Without `metadataBase` set on the root layout, relative `openGraph.images` paths don't resolve to absolute URLs and previews break on Twitter/LinkedIn/Slack.
- **Sitemaps cap at 50,000 URLs per file.** Past that, use `generateSitemaps()` to split into multiple sitemap files (Next.js does *not* auto-generate a `sitemap-index.xml` for you — if you need one, write it as a route handler).
- **Don't hand-write a static `sitemap.xml`/`robots.txt` in `public/`** if the site has any dynamic routes (blog, CMS content, i18n) — it will silently go stale. Use the `sitemap.ts`/`robots.ts` file conventions instead, which regenerate from real data.

## Reference files

- `references/metadata-templates.md` — root layout defaults, `generateMetadata()` for dynamic pages, canonical URLs, hreflang/i18n metadata, common mistakes
- `references/sitemap-robots-templates.md` — `sitemap.ts` (static + CMS-driven + multi-locale + `generateSitemaps()` for large sites), `robots.ts`
- `references/structured-data-templates.md` — JSON-LD patterns for Article/BlogPosting, WebApplication/SoftwareApplication, Product, BreadcrumbList, and how to inject them safely

Read the relevant reference file(s) before writing code — they contain copy-pasteable, current templates aligned with the official Next.js Metadata API, not just the general idea.
