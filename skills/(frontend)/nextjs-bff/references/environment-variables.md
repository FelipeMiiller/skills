# Environment Variables

## .env Files

```
.env                 # Defaults for all environments (git-ignored)
.env.local          # Local overrides (git-ignored)
.env.development    # Development-specific (git-ignored)
.env.production     # Production-specific (git-ignored)
.env.test           # Test-specific (git-ignored)
```

**Never commit `.env` files with real secrets.** Only commit `.env.example`.

```bash
# .env.example (commit this)
DATABASE_URL=
API_BASE_URL=https://api.example.com
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

```bash
# .env.local (don't commit)
DATABASE_URL=postgresql://user:pass@localhost:5432/mydb
API_BASE_URL=https://api-staging.example.com
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

## Public Variables

Variables prefixed with `NEXT_PUBLIC_` are exposed to the client.

```bash
NEXT_PUBLIC_APP_URL=https://app.example.com
NEXT_PUBLIC_API_URL=https://api.example.com
NEXT_PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX
```

```typescript
// Access in any component
const baseUrl = process.env.NEXT_PUBLIC_APP_URL;
```

**Only use `NEXT_PUBLIC_` for values needed in the browser.** Server-only values should never be prefixed.

## Server Variables

Server-only (never exposed to client):

```bash
DATABASE_URL=postgresql://user:pass@db:5432/mydb
API_KEY=sk-live-xxxxx
JWT_SECRET=your-secret-here
NEXTAUTH_SECRET=nextauth-secret
```

```typescript
// In Server Components, API routes, or BFF
const dbUrl = process.env.DATABASE_URL;
```

## In Next.js API Routes / BFF

```typescript
// app/api/{resource}/route.ts
export async function GET() {
  const apiKey = process.env.API_KEY;
  if (!apiKey) {
    throw new Exception(500, 'API key not configured');
  }

  const resp = await fetch(`${process.env.API_BASE_URL}/{resource}`, {
    headers: { Authorization: `Bearer ${apiKey}` },
  });
  return NextResponse.json(resp.json());
}
```

## Validation with Zod

```typescript
// lib/config.ts
import { z } from 'zod';

const envSchema = z.object({
  DATABASE_URL: z.string().url(),
  API_BASE_URL: z.string().url(),
  API_KEY: z.string().min(1),
  NODE_ENV: z.enum(['development', 'test', 'production']),
  NEXT_PUBLIC_APP_URL: z.string().url(),
});

const parsed = envSchema.safeParse(process.env);

if (!parsed.success) {
  throw new Error(`Invalid environment variables: ${parsed.error}`);
}

export const env = parsed.data;
```

## Docker / Docker Compose

```yaml
# docker-compose.yml
services:
  web:
    environment:
      - NODE_ENV=production
      - DATABASE_URL=postgresql://user:pass@db:5432/mydb
      - API_KEY=${API_KEY}  # from host environment
    env_file:
      - .env.production
```

```bash
# .env.production (on server)
DATABASE_URL=postgresql://user:pass@db:5432/mydb
API_KEY=sk-live-real-key
```

## Vercel Environment Variables

```bash
# Set via CLI
vercel env add DATABASE_URL
vercel env add API_KEY production

# Or via dashboard: Settings → Environment Variables
# Can set per environment (Production / Preview / Development)
```

## Anti-Patterns

```typescript
// ❌ Accessing undefined env vars without fallback
const apiKey = process.env.API_KEY;  // undefined if not set — might fail silently

// ✅ Use Zod validation or explicit fallbacks
const apiKey = process.env.API_KEY!;  // Assert it's set (validated at startup)
if (!apiKey) throw new Error('API_KEY is required');

// ❌ Using NEXT_PUBLIC_ for sensitive data
NEXT_PUBLIC_SECRET_KEY=super-secret  // ❌ Exposed to browser!

// ❌ Hardcoding in code
const apiKey = 'sk-live-xxxxx';  // ❌ Never hardcode!

// ✅ From environment
const apiKey = process.env.API_KEY;  // ✅
```

## Rules

- **Never commit `.env`** with real values — only `.env.example`
- **`NEXT_PUBLIC_`** prefix exposes to client — use only for public config
- Server-only vars without prefix stay server-side
- Use Zod to validate env vars at startup — fail fast on misconfiguration
- Different `.env` files for dev/staging/prod
- In Vercel, set env vars in dashboard — they get injected at build/run time
- `NEXT_PUBLIC_` vars must be known at build time — can't change after deploy
