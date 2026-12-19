#!/usr/bin/env python3
import sys; sys.path.insert(0, __file__.rsplit("/",1)[0])
from lint_js import lint
cases=[
 ("const x: any = y",1),("const x: unknown = y",0),
 ("// const x: any = y",0),("try{}catch(e){}",1),
 ("try{}catch(e){ log(e) }",0),
 ("const c = JSON.parse(JSON.stringify(o))",1),
 ("const c = structuredClone(o)",0),
 ("// @ts-ignore\nfoo()",1),
]
fails=[c for c,n in cases if len(lint(c))!=n]
print(f"{len(cases)-len(fails)}/{len(cases)} PASS"); sys.exit(1 if fails else 0)
