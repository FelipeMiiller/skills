# Generic SEO playbook (any public Next.js surface)

Own-words synthesis of official guidance (sources in `../NOTICE.md`):
Google Search Central, Next.js docs, schema.org, web.dev. Ideas only —
no copied text. Apply only behind the public-surface gate in `SKILL.md`.

## 1. Intent and content quality (before any tag)

- One primary intent per indexable URL (informational, navigational,
  transactional, local). If two pages chase the same intent/query, merge
  or differentiate — cannibalization is a content bug, not a tag bug.
- Helpful, reliable, people-first: answer the real question completely,
  with first-hand experience where claimed. Commodity rewrites of other
  pages add nothing; unique data, examples, tests, or point of view do.
- E-E-A-T as evidence, not decoration: Experience (used/visited/tested),
  Expertise (qualified author, reviewed where YMYL — health, money,
  legal, safety), Authoritativeness (cited by others, consistent entity),
  Trust (accurate, dated, corrected, contact/about transparency).
  Show author + bio link, published/updated dates (update only on real
  change), sources for claims, editorial/review policy where relevant.
- AI-assisted content is judged on quality, not production method;
  mass-produced ranking-first content is spam policy territory.
- Freshness: review, update, or delete stale pages; redirect merged or
  removed content to the closest equivalent, else honest 404/410.

## 2. Page structure, headings, accessibility

- Unique, concise, descriptive `<title>`; meta description written as a
  snippet pitch (Google may rewrite it; it is not a ranking input).
- One clear `h1` stating the topic; `h2`/`h3` outline in order, no
  skipped levels for styling. Headings describe sections for scanners
  and assistive tech alike.
- Semantic HTML: `header/nav/main/article/section/footer`, lists for
  lists, tables for tabular data. Content in the DOM as text — not only
  in images, canvas, CSS `content`, or video without transcript.
- `<html lang>` correct per locale; visible language matches the URL's
  declared language; one language per page.
- Accessibility overlaps SEO: descriptive link text (never "click
  here"), alt text conveying image purpose (empty `alt=""` decorative),
  sufficient contrast, visible focus, keyboard-operable controls,
  labels on form fields, no content reachable only by hover.
- Mobile parity: same content/links/metadata on mobile as desktop;
  responsive viewport; tap targets and readable type without zoom.

## 3. Internal linking and site architecture

- Every indexable page reachable by crawlable `<a href>` links from at
  least one other indexable page — sitemap-only pages are orphans.
- Link with descriptive, varied anchor text; image links get anchor
  meaning from `alt`. Buttons/`onClick` navigation is invisible to
  crawlers — use real anchors (Next `<Link>` renders one).
- Shallow depth for important pages; hub/category pages link down to
  items, items link back up and sideways to related items; breadcrumbs
  mirror the real hierarchy (and feed BreadcrumbList JSON-LD).
- Link to the canonical URL variant only. Fix broken internal links and
  links to redirected URLs; audit after route renames.
- External links: cite trustworthy sources; `rel="nofollow"` (or
  `ugc`/`sponsored`) for untrusted, user-generated, or paid links.

## 4. URLs, canonical, hreflang, duplicates

- Short, readable, stable URLs; words over ids where feasible; hyphens,
  lowercase; changing a URL means a permanent redirect map.
- Duplicate sources to hunt: http/https, www/non-www, trailing slash,
  query params (tracking, sort, filter, pagination, session), print/
  AMP-like variants, staging hosts, locale templates with untranslated
  body. Consolidate signals: redirect > `rel=canonical` > sitemap
  inclusion, all agreeing; internal links to the canonical.
- Pagination: self-canonical per page, crawlable next/prev anchors,
  indexable only if each page has unique value.
- Facets/filters/internal search: usually canonical-to-category or
  `noindex,follow` for thin combos; block true crawl traps in
  robots.txt; never canonicalize via robots.txt or the removal tool.
- hreflang cluster: distinct URL per language/region, reciprocal
  annotations including self, ISO language (+ region) codes,
  `x-default` fallback, canonical same-language, sitemap alternates
  matching the HTML annotations. Language switcher links for humans;
  no forced geo/language redirects (crawlers mostly arrive from one
  country without `Accept-Language`).

## 5. Crawl and index control

- robots.txt = crawl management (save crawl budget, keep traps out).
  `noindex` (meta or `X-Robots-Tag`, the latter also for PDFs/images)
  = index control. Removal needs crawl allowed so the noindex is seen.
- Never block CSS/JS/images the page needs to render; Google renders
  with headless Chromium and must see what users see.
- Status codes are signals: 200 indexable, 301/308 permanent move,
  302/307 temporary, 404/410 gone (no soft-404 200 shells), 401/403 or
  login redirect for private, 5xx fixed fast (sustained 5xx de-indexes).
- Server-render or pre-render indexable content/metadata/links; client
  rendering is a queue and a failure mode, and non-Google crawlers may
  not run JS at all. Dynamic rendering (bot-only HTML) is a workaround,
  not a strategy. Fragment (`#/`) routing does not create indexable URLs.
- Sitemap: canonical indexable 200s only, absolute URLs, honest
  `lastModified`, split at 50k URLs/50 MB with an index; submit in
  Search Console and watch the Sitemaps + Page indexing reports.

## 6. Structured data (schema.org via JSON-LD)

- Purpose: eligibility for rich results, never a guarantee, never a
  ranking shortcut. Mark up only visible page content; values must
  match the page (price, availability, dates, ratings).
- Small useful set by page type: `Organization`/`WebSite` (home),
  `Article`/`BlogPosting` (posts), `BreadcrumbList` (deep pages, ≥2
  items), `Product`+`Offer` (sellable product pages; merchant listing
  needs name/image/price/priceCurrency, shipping/returns recommended),
  `LocalBusiness` (physical presence, consistent name/address/phone),
  `SoftwareApplication`, `Event`, `JobPosting`, `VideoObject` when real.
- Reviews/ratings only from real, disclosed, on-page reviews; fake or
  incentivized-undisclosed reviews risk manual action.
- Retired expectations: FAQ and HowTo rich results no longer show in
  Google Search; sitelinks search box retired. Existing markup is
  harmless; do not add it for SERP features. No special markup is
  needed for AI Overviews/AI Mode — foundational SEO is the guidance.
- Validate: Rich Results Test (eligibility) + schema validator
  (vocabulary), then Search Console Enhancements after deploy.
- Serialize safely: escape `<` (e.g. replace with `\u003c`) so external
  strings cannot break out of the script element.

## 7. Images, video, media

- Descriptive filenames; `next/image` with explicit dimensions or
  `fill`+`sizes` (prevents CLS, serves responsive variants, lazy-loads
  below the fold). Hero/LCP image: eager + high fetch priority, never
  lazy; everything else lazy.
- Alt text: purpose in context, concise, no keyword stuffing, no
  "image of"; decorative = empty alt. Image links: alt is the anchor.
- OG/Twitter image 1200x630, absolute URL, per-page when share value is
  real (`opengraph-image.tsx` + `ImageResponse` for dynamic cards);
  favicon/app icons via file conventions (`icon`, `apple-icon`,
  `manifest`) so brand marks resolve everywhere.
- Video: poster, captions/transcript, `VideoObject` when the video is
  the page's main content; never autoplay with sound.

## 8. Core Web Vitals and performance

Field data (CrUX, 28-day, 75th percentile, mobile/desktop separate) is
the assessment; Lighthouse lab runs are for diagnosis.

| Metric | Good (p75) | Main Next.js levers |
|---|---|---|
| LCP | ≤ 2.5 s | SSR/SSG HTML, fast TTFB/CDN cache, hero image priority+preload, `next/font` self-hosted, minimal render-blocking |
| INP | ≤ 200 ms | less client JS, split bundles, defer third parties (`next/script` strategy), break long tasks, optimistic UI |
| CLS | ≤ 0.1 | image/embed dimensions, font fallback metrics, reserve space for banners/ads, no late-injected content above fold |

- Client-first app screens are fine behind login; public indexable
  routes ship server HTML and hydrate only interactive islands.
- Watch third-party tags (chat, analytics, A/B) — usual INP/CLS culprits.
  Budget JS per public route; measure with `web-vitals` RUM if needed.

## 9. Local and entity (when applicable)

- Physical business: Google Business Profile accurate, name/address/
  phone identical everywhere, `LocalBusiness` JSON-LD, location pages
  with genuinely local content (not city-name doorway clones).
- Entity consistency: same organization name/logo/`sameAs` profiles on
  site and structured data; about/contact pages reachable and indexable.

## 10. Measurement loop (Search Console first)

1. Verify property (domain-level), submit sitemap, check Page indexing
   reasons (excluded by noindex/robots/canonical choice, soft 404,
   crawled-not-indexed, duplicate without user canonical).
2. URL Inspection on templates (home, category, item, article): live
   test rendered HTML, Google-chosen canonical vs declared, structured
   data detected.
3. Performance report: queries/pages, CTR vs position, cannibalization
   (two URLs alternating for one query), decayed pages to refresh.
4. Enhancements + CWV reports; validate fixes, wait out the 28-day
   field window before judging CWV changes.
5. Analytics tied to outcomes (conversions, not just sessions); annotate
   deploys/migrations; compare like periods; expect hours-to-months
   latency for indexing changes — no "indexed in 48h" promises.
6. Also Bing Webmaster Tools (import from Search Console) — Bing feeds
   other surfaces; IndexNow optional for fast-changing catalogs.

## Anti-patterns (refuse or flag)

Keyword stuffing, doorway/cloaked pages, hidden text/links, bought or
exchanged links, fake reviews, scraped/spun content, exact-match anchor
schemes, `meta keywords` effort, priority/changefreq tuning, llms.txt
or "GEO hacks" sold as requirements, SEO on backoffice/auth surfaces,
guaranteed-ranking or guaranteed-indexing claims.
