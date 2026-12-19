#!/usr/bin/env python3
"""Deterministic Next.js SEO lint (stdlib only).

Flags: keywords meta; metadata/generateMetadata in 'use client' files;
both exports in one segment; un-awaited params/searchParams access in
generateMetadata files; sitemap priority/changeFrequency and
lastModified: new Date(); robots disallow '/'; static public/
sitemap.xml|robots.txt; JSON-LD JSON.stringify without '<' escape;
FAQPage/HowTo schema; <img> without alt; placeholder domains;
root layout openGraph without metadataBase.
Usage: lint_seo.py [--json] PATH...  Exit 0 clean, 1 findings, 2 usage.
"""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EXT={".ts",".tsx",".js",".jsx",".mjs",".cjs"}
RULES=[
 ("keywords-meta", re.compile(r"\bkeywords\s*:|name\s*=\s*['\"]keywords['\"]"),
  "meta keywords is ignored by Google: remove it, invest in title/content"),
 ("sitemap-priority", re.compile(r"\b(priority|changeFrequency)\s*:"),
  "Google ignores priority/changeFrequency: drop them from sitemap entries"),
 ("sitemap-fake-lastmodified", re.compile(r"lastModified\s*:\s*new Date\(\)"),
  "lastModified must be the real content-change date, never build time"),
 ("robots-disallow-all", re.compile(r"disallow\s*:\s*(\[\s*)?['\"]/['\"]"),
  "disallow '/' blocks the whole site from crawling"),
 ("retired-schema", re.compile(r"['\"](FAQPage|HowTo)['\"]"),
  "FAQ/HowTo rich results are retired: do not add for SERP space"),
 ("placeholder-domain", re.compile(r"yourdomain\.com|example\.com"),
  "placeholder domain left in SEO output: use the real production domain"),
]
def is_test(p): return ".test." in p or ".spec." in p or "/__tests__/" in p
def scan(paths):
    findings=[]; files=[]
    for raw in paths:
        p=Path(raw)
        if p.is_file(): files.append(p)
        elif p.is_dir():
            files+=sorted(f for f in p.rglob("*") if "node_modules" not in f.parts)
        else:
            print(f"no such path: {raw}",file=sys.stderr); return None
    for f in files:
        posix=f.as_posix()
        if f.name in ("sitemap.xml","robots.txt") and "/public/" in posix:
            findings.append({"file":posix,"line":1,"rule":"static-seo-file",
              "message":"static public/ sitemap/robots goes stale: use app/sitemap.ts + app/robots.ts"})
            continue
        if f.suffix not in EXT or is_test(posix): continue
        text=f.read_text(encoding="utf-8",errors="ignore")
        lines=text.splitlines()
        def add(line,rule,msg): findings.append({"file":posix,"line":line,"rule":rule,"message":msg})
        has_meta=bool(re.search(r"export\s+(const|let)\s+metadata\b",text))
        has_gen=bool(re.search(r"export\s+(async\s+)?function\s+generateMetadata\b",text))
        if re.search(r"^\s*['\"]use client['\"]",text,re.M) and (has_meta or has_gen):
            add(1,"metadata-in-client","metadata exports only work in Server Components")
        if has_meta and has_gen:
            add(1,"both-metadata-exports","one segment cannot export both metadata and generateMetadata")
        if has_gen:
            for name in ("params","searchParams"):
                if re.search(rf"\b{name}\.\w",text) and not re.search(rf"await\s+{name}\b|await\s+props\.{name}\b",text):
                    add(1,"unawaited-params",f"await {name} in generateMetadata (Next 15+ Promise); sync access throws on crawler hit")
        if "ld+json" in text and "JSON.stringify" in text and "u003c" not in text:
            add(1,"jsonld-unescaped","escape '<' when serializing JSON-LD; JSON.stringify alone is not XSS-safe")
        if re.search(r"app/layout\.(tsx|ts|jsx|js)$",posix) and "openGraph" in text and "metadataBase" not in text:
            add(1,"missing-metadatabase","root layout sets openGraph without metadataBase: relative OG URLs break")
        for i,line in enumerate(lines,1):
            code=re.split(r"(?<!:)//",line)[0]
            for rule,rx,msg in RULES:
                if rule=="sitemap-priority" and "sitemap" not in posix: continue
                if rule=="sitemap-fake-lastmodified" and "sitemap" not in posix: continue
                if rx.search(code): add(i,rule,msg)
            for m in re.finditer(r"<img\b[^>]*>",code):
                if "alt" not in m.group(0):
                    add(i,"img-no-alt","<img> without alt (empty alt='' only when decorative); prefer next/image")
    return findings
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--json",action="store_true")
    ap.add_argument("paths",nargs="+"); a=ap.parse_args()
    findings=scan(a.paths)
    if findings is None: return 2
    if a.json: print(json.dumps(findings,indent=2))
    else:
        for x in findings: print(f"{x['file']}:{x['line']} [{x['rule']}] {x['message']}")
        print(f"{len(findings)} finding(s)")
    return 1 if findings else 0
if __name__=="__main__": sys.exit(main())
