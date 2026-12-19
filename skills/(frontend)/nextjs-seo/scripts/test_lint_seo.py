#!/usr/bin/env python3
import subprocess, sys, tempfile
from pathlib import Path
LINT=Path(__file__).with_name("lint_seo.py")
CASES=[
 ("clean","app/layout.tsx","export const metadata={metadataBase:new URL('https://loja.com.br'),openGraph:{title:'x'}}\n",[]),
 ("keywords","app/page.tsx","export const metadata={keywords:['a']}\n",["keywords-meta"]),
 ("client","app/page.tsx","'use client'\nexport const metadata={title:'x'}\n",["metadata-in-client"]),
 ("both","app/page.tsx","export const metadata={}\nexport async function generateMetadata(){return{}}\n",["both-metadata-exports"]),
 ("unawaited","app/blog/[slug]/page.tsx","export async function generateMetadata({params}){return{title:params.slug}}\n",["unawaited-params"]),
 ("awaited","app/blog/[slug]/page.tsx","export async function generateMetadata({params}){const{slug}=await params;return{title:slug}}\n",[]),
 ("sitemap","app/sitemap.ts","export default function sitemap(){return[{url:'https://loja.com.br',lastModified:new Date(),priority:1,changeFrequency:'daily'}]}\n",["sitemap-priority","sitemap-fake-lastmodified"]),
 ("robots-all","app/robots.ts","export default function robots(){return{rules:{userAgent:'*',disallow:'/'}}}\n",["robots-disallow-all"]),
 ("static","public/sitemap.xml","<urlset/>\n",["static-seo-file"]),
 ("jsonld","app/page.tsx","export default function P(){return <script type='application/ld+json' dangerouslySetInnerHTML={{__html:JSON.stringify({})}}/>}\n",["jsonld-unescaped"]),
 ("jsonld-ok","app/page.tsx","export default function P(){return <script type='application/ld+json' dangerouslySetInnerHTML={{__html:JSON.stringify({}).replace(/</g,'\\\\u003c')}}/>}\n",[]),
 ("faq","app/page.tsx","const d={'@type':'FAQPage'}\n",["retired-schema"]),
 ("img","app/page.tsx","export default function P(){return <img src='/a.png'/>}\n",["img-no-alt"]),
 ("img-alt","app/page.tsx","export default function P(){return <img src='/a.png' alt=''/>}\n",[]),
 ("placeholder","app/sitemap.ts","export default function sitemap(){return[{url:'https://yourdomain.com'}]}\n",["placeholder-domain"]),
 ("no-base","app/layout.tsx","export const metadata={openGraph:{images:['/og.png']}}\n",["missing-metadatabase"]),
]
fails=0
for name,rel,content,expect in CASES:
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/rel; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(content)
        r=subprocess.run([sys.executable,str(LINT),d],capture_output=True,text=True)
        got=[e for e in expect if f"[{e}]" in r.stdout]
        ok=got==expect and (r.returncode==(1 if expect else 0))
        print(("PASS " if ok else "FAIL ")+name, r.stdout.strip().splitlines()[-1:] if not ok else "")
        fails+=0 if ok else 1
print(f"{len(CASES)-fails}/{len(CASES)}")
sys.exit(1 if fails else 0)
