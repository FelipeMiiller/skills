#!/usr/bin/env python3
import subprocess, sys, tempfile
from pathlib import Path
SCRIPT=Path(__file__).with_name("lint_fetch.py")
def run(files):
    with tempfile.TemporaryDirectory() as d:
        for name,content in files.items():
            p=Path(d)/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content)
        r=subprocess.run([sys.executable,str(SCRIPT),d],capture_output=True,text=True)
        return r.returncode, r.stdout
cases=[
 ("clean service via wrapper+registry", {"src/communication/products/products.service.ts":"import {fetchClient} from '@/services/fetch';\nimport {productsRoutes} from '@/config/routes/products-api.routes';\nexport const list=()=>fetchClient(productsRoutes.products.list,{backend:'productsApi'});"}, 0),
 ("wrapper itself may fetch", {"src/infra/fetch/fetch-client.ts":"export const fetchClient=(u)=>fetch(u);"}, 0),
 ("axios import flagged", {"src/services/x.ts":"import axios from 'axios';"}, 1),
 ("axios require flagged", {"src/x.js":"const a=require('axios');"}, 1),
 ("raw fetch in component flagged", {"src/components/List.tsx":"useEffect(()=>{fetch('/api/products')},[]);"}, 1),
 ("raw fetch in hook flagged", {"src/hooks/useProducts.ts":"export const q=()=>fetch('/products');"}, 1),
 ("comment mention ignored", {"src/x.ts":"// never use fetch( here\nexport const a=1;"}, 0),
 ("refetch not flagged", {"src/x.ts":"query.refetch();"}, 0),
 ("canonical tree clean", {"src/services/fetch/fetch-client.ts":"export const f=(u)=>fetch(u);",
   "src/communication/products/products.service.ts":"import {fetchClient} from '@/services/fetch';",
   "src/hooks/use-products.ts":"import {productsService} from '@/communication/products';",
   "src/layouts/products/components/List.tsx":"import {useProducts} from '@/hooks/use-products';"}, 0),
 ("component imports service flagged", {"src/layouts/products/components/List.tsx":"import {s} from '@/communication/products';"}, 1),
 ("component imports wrapper flagged", {"src/components/List.tsx":"import {fetchClient} from '@/services/fetch';"}, 1),
 ("hook imports wrapper flagged", {"src/hooks/use-products.ts":"import {fetchClient} from '@/services/fetch';"}, 1),
 ("service imports hook flagged", {"src/communication/products/products.service.ts":"import {useProducts} from '@/hooks/use-products';"}, 1),
 ("service imports react-query flagged", {"src/communication/products/products.service.ts":"import {useQuery} from '@tanstack/react-query';"}, 1),
 ("wrapper imports domain flagged", {"src/services/fetch/fetch-client.ts":"import {s} from '@/communication/products';"}, 1),
 ("ui domain component flagged", {"src/components/ui/ProductCard.tsx":"import {useProducts} from '@/hooks/use-products';"}, 1),
 ("ui shadcn primitive clean", {"src/components/ui/button.tsx":"export const Button=()=>null;"}, 0),
 ("shared domain import flagged", {"src/components/shared/DataTable.tsx":"import {s} from '@/communication/products';"}, 1),
 ("shared reusable clean", {"src/components/shared/DataTable.tsx":"export const DataTable=({rows})=>null;"}, 0),
 ("fat page hook flagged", {"src/routes/products/page.tsx":"export default function Page(){const q=useQuery();return null;}"}, 1),
 ("fat page long flagged", {"src/routes/products/page.tsx":"\n".join("export const x%d=1;"%i for i in range(70))}, 1),
 ("thin page clean", {"src/routes/products/page.tsx":"import {ProductTable} from '@/layouts/products/components/ProductTable';\nexport default function Page(){return <ProductTable/>;}"}, 0),
 ("next thin app page clean", {"src/app/products/page.tsx":"import {ProductsLayout} from '@/layouts/products/ProductsLayout';\nexport default function Page(){return <ProductsLayout/>;}"}, 0),
 ("next fat app page hook flagged", {"src/app/products/page.tsx":"export default function Page(){const q=useQuery();return null;}"}, 1),
 ("next fat app page domain import flagged", {"src/app/products/page.tsx":"import {s} from '@/communication/products';\nexport default function Page(){return null;}"}, 1),
 ("vite thin routes config clean", {"src/routes.tsx":"import {ProductsLayout} from '@/layouts/products/ProductsLayout';\nimport {appRoutes} from '@/config/front.routes';\nexport const routes=[{path:appRoutes.products.href,element:<ProductsLayout/>}];"}, 0),
 ("vite fat routes config hook flagged", {"src/routes.tsx":"export const routes=()=>{const q=useQuery();return [];}; "}, 1),
 ("vite fat router config domain flagged", {"src/router.tsx":"import {s} from '@/communication/products';\nexport const router=[];"}, 1),
 ("vite fat routes config long flagged", {"src/routes.tsx":"\n".join("export const x%d=1;"%i for i in range(70))}, 1),
 ("next _components service import flagged", {"src/app/products/_components/List.tsx":"import {s} from '@/communication/products';"}, 1),
 ("api path literal in service flagged", {"src/communication/products/products.service.ts":"import {fetchClient} from '@/services/fetch';\nexport const list=()=>fetchClient('/api/products');"}, 1),
 ("fetchClient path literal flagged", {"src/communication/products/products.service.ts":"import {fetchClient} from '@/services/fetch';\nexport const list=()=>fetchClient('/products');"}, 1),
 ("template api path flagged", {"src/communication/products/products.service.ts":"export const u=(id)=>`/api/products/${id}`;"}, 1),
 ("absolute url literal flagged", {"src/communication/billing/billing.service.ts":"export const u='https://billing.example.com/invoices';"}, 1),
 ("href literal flagged", {"src/layouts/orders/components/Nav.tsx":"export const N=()=><a href=\"/orders\">Orders</a>;"}, 1),
 ("env read outside config flagged", {"src/communication/products/products.service.ts":"export const u=process.env.NEXT_PUBLIC_PRODUCTS_API_URL;"}, 1),
 ("vite env read outside config flagged", {"src/hooks/use-products.ts":"export const u=import.meta.env.VITE_API_URL;"}, 1),
 ("config registry clean", {"src/config/env.ts":"export const u=process.env.NEXT_PUBLIC_BILLING_API_URL;",
   "src/config/routes/billing-api.routes.ts":"export const billingRoutes={invoices:{list:'/api/invoices',findById:(id)=>`/api/invoices/${encodeURIComponent(id)}`}} as const;",
   "src/config/front.routes.ts":"export const appRoutes={orders:{href:'/orders',label:'Orders'}} as const;",
   "src/config/backends.ts":"export const backends={billingApi:{baseUrl:'https://billing.example.com'}} as const;"}, 0),
 ("registry consumption clean", {"src/communication/billing/billing.service.ts":"import {fetchClient} from '@/services/fetch';\nimport {billingRoutes} from '@/config/routes/billing-api.routes';\nexport const list=()=>fetchClient(billingRoutes.invoices.list,{backend:'billingApi'});",
   "src/layouts/orders/components/Nav.tsx":"import {appRoutes} from '@/config/front.routes';\nexport const N=()=><a href={appRoutes.orders.href}>Orders</a>;"}, 0),
 ("svg xmlns not flagged", {"src/components/shared/Icon.tsx":"export const I=()=><svg xmlns=\"http://www.w3.org/2000/svg\"/>;"}, 0),
 ("test file literal exempt", {"src/communication/products/products.service.test.ts":"export const u='/api/products';"}, 0),
]
fails=0
for name,files,want in cases:
    code,out=run(files)
    ok=(code==want); fails+=0 if ok else 1
    print(("PASS" if ok else "FAIL"),name,"exit",code)
print(f"{len(cases)-fails}/{len(cases)} passed")
sys.exit(1 if fails else 0)
