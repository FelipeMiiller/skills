#!/usr/bin/env python3
"""Deterministic fetch/boundary lint: component -> hook -> communication
service -> fetch wrapper, native fetch only.

Flags: axios anywhere; raw fetch( outside the wrapper (default allowlist:
services/fetch, infra/fetch legacy, fetch-client); scattered config —
API path/absolute URL/href literals and raw env reads outside config/
(a route, front or backend, changes in its registry only); boundary imports —
component importing communication service/fetch wrapper, hook importing
fetch wrapper, communication service importing hooks/components/React
Query, fetch wrapper importing domain/hooks/components.
Usage: lint_fetch.py [--wrapper SUBSTR]... [--json] PATH...
Exit 0 clean, 1 findings, 2 usage. Stdlib only."""
import argparse, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
EXT={".ts",".tsx",".js",".jsx",".mjs",".cjs"}
AXIOS=re.compile(r"""(?:from\s+|require\(\s*|import\(\s*)['"]axios['"]""")
FETCH=re.compile(r"(?<![\w$.])fetch\s*\(")
IMPORT=re.compile(r"""(?:from\s+|require\(\s*|import\(\s*|import\s+)['"]([^'"]+)['"]""")
def role(posix):
    if "services/fetch/" in posix or "infra/fetch/" in posix or posix.endswith("fetch-client.ts"): return "wrapper"
    if "/communication/" in posix or posix.startswith("communication/"): return "service"
    if "/hooks/" in posix or "/hooks-" in posix: return "hook"
    if "/components/" in posix or "/_components/" in posix or "/layouts/" in posix: return "component"
    if "/business/" in posix: return "business"
    return "other"
def boundary(r, target):
    tgt=target.replace("\\","/")
    is_wrapper="services/fetch" in tgt or "infra/fetch" in tgt or tgt.endswith("fetch-client")
    is_service="communication/" in tgt
    is_hook="/hooks/" in tgt or tgt.startswith("@/hooks") or "/use-" in tgt
    is_component="/components/" in tgt or "/_components/" in tgt
    if r=="component" and (is_service or is_wrapper):
        return "component must consume a hook, never communication service/fetch wrapper directly"
    if r=="hook" and is_wrapper:
        return "hook must consume communication service, never fetch wrapper directly"
    if r=="service" and (is_hook or is_component or "@tanstack/react-query" in tgt):
        return "communication service knows no React: no hooks/components/React Query imports"
    if r=="wrapper" and (is_service or is_hook or is_component):
        return "fetch wrapper is infrastructure: no domain/hook/component imports"
    if r=="business" and (is_service or is_wrapper or is_hook):
        return "business is pure: no fetch/service/hook imports"
    return None
API_PATH=re.compile(r"""['"`][^'"`]*?/api/""")
ABS_URL=re.compile(r"""['"`]https?://(?!www\.w3\.org/)""")
HREF=re.compile(r"""\b(?:href|to)\s*=\s*(?:\{\s*)?['"`]/""")
FETCHCLIENT_PATH=re.compile(r"""\bfetchClient\s*\(\s*['"`]/""")
ENV_READ=re.compile(r"\b(?:process\.env|import\.meta\.env)\b")
def in_config(posix):
    return "/config/" in posix or posix.startswith("config/")
def is_test(posix):
    return ".test." in posix or ".spec." in posix or "/__tests__/" in posix
PAGE_HOOK=re.compile(r"\b(useQuery|useMutation|useState|useEffect|useMemo|useCallback|useReducer)\s*\(")
def is_page(posix):
    # Route entry, both stacks: Next app/<route>/page.tsx (or legacy routes/)
    # and Vite route config src/routes.tsx / router.tsx / routes/index.tsx.
    # Both are thin mounts of layouts/<route>/; fat-entry rule applies alike.
    name=posix.rsplit("/",1)[-1]
    if name in ("page.tsx","page.jsx"): return True
    if name in ("routes.tsx","routes.jsx","router.tsx","router.jsx","routes.ts","router.ts"): return True
    return posix.endswith(("/routes/index.tsx","/routes/index.jsx","/router/index.tsx","/router/index.jsx"))
def scan(paths, wrappers):
    findings=[]
    files=[]
    for p in paths:
        p=Path(p)
        files += [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.suffix in EXT and "node_modules" not in f.parts)
    for f in files:
        if f.suffix not in EXT: continue
        posix=f.as_posix()
        in_wrapper=any(w in posix for w in wrappers)
        lines=f.read_text(encoding="utf-8",errors="ignore").splitlines()
        if is_page(posix) and len([l for l in lines if l.strip()])>60:
            findings.append({"file":posix,"line":1,"rule":"fat-page","message":"route entry over 60 lines: Next page.tsx / Vite routes config only mounts layouts/<route>/ components"})
        for i,line in enumerate(lines,1):
            code=re.split(r"(?<!:)//",line)[0]  # strip comment, keep https://
            if AXIOS.search(code):
                findings.append({"file":posix,"line":i,"rule":"no-axios","message":"axios is banned: native fetch through the single fetchClient wrapper only"})
            m=IMPORT.search(code)
            tgt=m.group(1) if m else ""
            domain=any(k in tgt for k in ("communication/","/business/","/hooks/","@/hooks","@tanstack/react-query","services/fetch")) or tgt.startswith("@/stores")
            if "/components/ui/" in posix and domain:
                findings.append({"file":posix,"line":i,"rule":"ui-reserved-shadcn","message":"components/ui is reserved for shadcn primitives: custom/domain components go to components/shared or layouts/<route>/components"})
            if "/components/shared/" in posix and domain:
                findings.append({"file":posix,"line":i,"rule":"shared-no-domain","message":"components/shared is domain-free reusable UI: no communication/business/hook/store imports"})
            if is_page(posix) and (PAGE_HOOK.search(code) or domain):
                findings.append({"file":posix,"line":i,"rule":"fat-page","message":"route entry only mounts the layout (same Vite+Next): move hooks/rules to layouts/<route>/components + business, data to hooks/"})
            if not in_config(posix) and not is_test(posix):
                if API_PATH.search(code) or FETCHCLIENT_PATH.search(code):
                    findings.append({"file":posix,"line":i,"rule":"scattered-api-path","message":"API path literal outside config/routes/<backend>.routes.ts: reference the backend route registry so a route change is one file"})
                if ABS_URL.search(code):
                    findings.append({"file":posix,"line":i,"rule":"scattered-url","message":"absolute URL literal outside config/: base URLs come from config/env.ts + config/backends.ts"})
                if HREF.search(code):
                    findings.append({"file":posix,"line":i,"rule":"scattered-href","message":"internal href literal outside config/front.routes.ts: consume the front route registry so a route change is one file"})
                if ENV_READ.search(code):
                    findings.append({"file":posix,"line":i,"rule":"env-outside-config","message":"raw env read outside config/env.ts: env is Zod-validated once in config (server: server/config)"})
            msg=boundary(role(posix), m.group(1)) if m else None
            if msg:
                findings.append({"file":posix,"line":i,"rule":"boundary","message":msg})
            elif FETCH.search(code) and not in_wrapper:
                findings.append({"file":posix,"line":i,"rule":"fetch-outside-wrapper","message":"raw fetch() outside the wrapper: call a domain service (fetchClient + Zod) from a hook instead"})
    return findings
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument("paths",nargs="+")
    ap.add_argument("--wrapper",action="append",default=[])
    ap.add_argument("--json",action="store_true")
    a=ap.parse_args(argv)
    for p in a.paths:
        if not Path(p).exists(): print(f"error: {p} not found",file=sys.stderr); return 2
    findings=scan(a.paths, a.wrapper or ["services/fetch","infra/fetch","fetch-client"])
    if a.json: print(json.dumps({"findings":findings},indent=2))
    else:
        for f in findings: print(f"{f['file']}:{f['line']} {f['rule']} {f['message']}")
        print(f"{len(findings)} finding(s)")
    return 1 if findings else 0
if __name__=="__main__": sys.exit(main())
