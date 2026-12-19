# Next.js Middleware

## What It Does

Middleware runs before a request is completed. Use for:
- Authentication guards (redirect unauthenticated users)
- Authorization (check permissions)
- Rate limiting
- Request logging
- A/B testing

## Basic Pattern

```typescript
// middleware.ts — in project root (same level as package.json)
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export function middleware(request: NextRequest) {
  // Runs on every request matching the matcher
  const response = NextResponse.next();

  // Add headers
  response.headers.set('X-Custom-Header', 'value');

  return response;
}

// Only run middleware on specific paths
export const config = {
  matcher: ['/app/:path*', '/api/:path*'],
};
```

## Auth Guard

```typescript
// middleware.ts
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';
import { decodeToken } from '@/lib/auth/token';

const PUBLIC_PATHS = ['/', '/login', '/register', '/api/auth'];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Allow public paths
  if (PUBLIC_PATHS.some(path => pathname.startsWith(path))) {
    return NextResponse.next();
  }

  // Check for auth token
  const token = request.cookies.get('auth_token')?.value;

  if (!token) {
    const loginUrl = new URL('/login', request.url);
    loginUrl.searchParams.set('redirect', pathname);
    return NextResponse.redirect(loginUrl);
  }

  // Validate token
  const payload = decodeToken(token);
  if (!payload) {
    const response = NextResponse.redirect(new URL('/login', request.url));
    response.cookies.delete('auth_token');
    return response;
  }

  // Pass user data to the route via headers
  const response = NextResponse.next();
  response.headers.set('X-User-Id', payload.sub);
  response.headers.set('X-User-Email', payload.email);

  return response;
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
```

## Server-Side Auth in Route

```typescript
// app/(authenticated)/{feature}/page.tsx (Server Component)
export default async function ProtectedPage({ request }: { request: Request }) {
  // Read from middleware headers
  const userId = request.headers.get('X-User-Id');
  const userEmail = request.headers.get('X-User-Email');

  if (!userId) {
    redirect('/login');
  }

  return <Dashboard userId={userId} email={userEmail} />;
}
```

## Using NextAuth.js / Auth.js with Middleware

```typescript
// middleware.ts
import { auth } from '@/auth';
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export async function middleware(request: NextRequest) {
  const session = await auth();

  if (!session && request.nextUrl.pathname !== '/login') {
    const url = new URL('/login', request.url);
    url.searchParams.set('callbackUrl', request.nextUrl.pathname);
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/((?!api/auth|_next/static|_next/image|favicon.ico).*)'],
};
```

## Authorization — Role Check

```typescript
// middleware.ts
const ADMIN_PATHS = ['/admin', '/settings/users'];
const ADMIN_ROLES = ['admin', 'superadmin'];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Check admin routes
  if (ADMIN_PATHS.some(path => pathname.startsWith(path))) {
    const token = request.cookies.get('auth_token')?.value;
    const payload = decodeToken(token);

    if (!payload || !ADMIN_ROLES.includes(payload.role)) {
      return NextResponse.redirect(new URL('/403', request.url));
    }
  }

  return NextResponse.next();
}
```

## Rate Limiting in Middleware

```typescript
// lib/rate-limit.ts
const rateLimitStore = new Map<string, { count: number; last: number }>();

export function rateLimit(ip: string, limit = 100, window = 60000): boolean {
  const now = Date.now();
  const record = rateLimitStore.get(ip);

  if (!record || now - record.last > window) {
    rateLimitStore.set(ip, { count: 1, last: now });
    return true;
  }

  if (record.count >= limit) {
    return false;
  }

  record.count++;
  return true;
}

// middleware.ts
export function middleware(request: NextRequest) {
  const ip = request.ip ?? request.headers.get('x-forwarded-for') ?? 'unknown';

  if (!rateLimit(ip)) {
    return NextResponse.json(
      { error: 'Too many requests' },
      { status: 429, headers: { 'Retry-After': '60' } }
    );
  }

  return NextResponse.next();
}
```

## Conditional Headers

```typescript
export function middleware(request: NextRequest) {
  const response = NextResponse.next();

  // Add request ID
  const requestId = crypto.randomUUID();
  response.headers.set('X-Request-ID', requestId);

  // Add cache hints
  response.headers.set('Cache-Control', 'no-cache, no-store, must-revalidate');

  return response;
}
```

## Matcher Patterns

```typescript
export const config = {
  matcher: [
    // All paths except static files
    '/((?!_next/static|_next/image|favicon.ico).*)',

    // Specific routes
    '/app/:path*',
    '/admin/:path*',

    // API routes
    '/api/:path*',

    // Match root and single segments
    '/((?!.*\\..*).*)',  // matches paths without extensions (i.e. /about)
  ],
};
```

## Anti-Patterns

```typescript
// ❌ Heavy computation in middleware
export function middleware(request: NextRequest) {
  const result = await runHeavyMLModel(request);  // Too slow!
  return NextResponse.next();
}

// ❌ Reading body in middleware
export function middleware(request: NextRequest) {
  const body = await request.json();  // Can't read body twice!
  return NextResponse.next();
}

// ❌ No matcher — runs on ALL requests including static assets
export function middleware(request: NextRequest) {
  // This runs for /_next/... static files too — unnecessary
  return NextResponse.next();
}

// ✅ Always specify matcher
export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
};
```

## Rules

- Middleware runs on **every matched request** — keep it fast
- Use `config.matcher` to limit scope — never run on static assets
- Auth check in middleware → pass user data via response headers to Server Components
- Can't read request body in middleware (consumed once)
- `NextResponse.redirect()` vs `NextResponse.rewrite()` — redirect changes URL, rewrite hides it
- `NextResponse.next()` passes through to the route
