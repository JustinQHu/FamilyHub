import { hasValidSession, isValidAuthConfiguration } from './_lib/auth.js'
import { accountConfig, accountSession, isAccountMode } from './_lib/accounts.js'
import { FEATURE_FLAGS } from './_lib/feature-flags.js'
import { jsonResponse } from './_lib/http.js'

const LOGIN_PAGE = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="color-scheme" content="light">
    <link rel="icon" type="image/x-icon" href="/favicon.ico?v=5" sizes="64x64">
    <link rel="icon" type="image/png" href="/favicon-32x32-v5.png" sizes="32x32">
    <link rel="icon" type="image/svg+xml" href="/favicon.svg?v=5" sizes="any">
    <link rel="apple-touch-icon" href="/apple-touch-icon-v5.png" sizes="180x180">
    <title>Log in | FamilyHub</title>
    <style>
      * { box-sizing: border-box; }
      body {
        display: grid; min-height: 100vh; margin: 0; padding: 1rem;
        place-items: center; color: #29364e;
        background: radial-gradient(circle at 85% 0%, #dfe6fd, transparent 30rem),
          radial-gradient(circle at 10% 100%, #dff3f3, transparent 28rem), #f3f6fc;
        font: 16px/1.5 Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      }
      main {
        width: min(100%, 27rem); padding: clamp(1.75rem, 6vw, 2.5rem); border: 1px solid #dce4f0;
        border-radius: 22px; background: #fff; box-shadow: 0 18px 48px #22345814;
      }
      .brand-mark {
        display: grid; width: 42px; height: 42px; margin-bottom: 1.5rem; place-items: center;
        border-radius: 12px; background: linear-gradient(135deg, #85d9d8, #a9a7f5);
        color: #182440; font-size: 1.2rem; font-weight: 900;
      }
      h1 { margin: 0 0 .4rem; color: #17233c; font-size: 1.8rem; letter-spacing: -.04em; line-height: 1.2; }
      p { color: #5b6980; }
      label { display: block; margin: 1.5rem 0 .4rem; color: #29364e; font-weight: 700; }
      input, button { width: 100%; min-height: 48px; border-radius: 10px; font: inherit; }
      input { padding: .7rem .8rem; border: 1px solid #c4d0e1; background: #f5f7fc; color: #17233c; }
      button { margin-top: .8rem; border: 0; background: #4658cb; color: white; font-weight: 800; cursor: pointer; }
      button:hover:not(:disabled) { background: #3748b3; }
      button:disabled { cursor: wait; opacity: .7; }
      #message { min-height: 1.5em; margin-bottom: 0; color: #a23550; }
      :focus-visible { outline: 3px solid #7485ed; outline-offset: 2px; }
    </style>
  </head>
  <body>
    <main>
      <span class="brand-mark" aria-hidden="true">F</span>
      <h1>Welcome to FamilyHub</h1>
      <p>Log in with the shared family passcode to access Activity Planner and Sound Space.</p>
      <form id="login-form">
        <label for="passcode">Passcode</label>
        <input id="passcode" name="passcode" type="password" autocomplete="current-password" required autofocus>
        <button id="submit" type="submit">Log in</button>
        <p id="message" role="status" aria-live="polite"></p>
      </form>
    </main>
    <script>
      const form = document.getElementById('login-form');
      const input = document.getElementById('passcode');
      const button = document.getElementById('submit');
      const message = document.getElementById('message');
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        button.disabled = true;
        message.textContent = '';
        try {
          const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ passcode: input.value })
          });
          if (!response.ok) {
            const result = await response.json().catch(() => ({}));
            message.textContent = result.error || 'Unable to sign in. Check the passcode and try again.';
            input.value = '';
            input.focus();
            return;
          }
          window.location.reload();
        } catch {
          message.textContent = 'Could not reach the sign-in service. Check your connection and try again.';
        } finally {
          button.disabled = false;
        }
      });
    </script>
  </body>
</html>`

async function addSecurityHeaders(response) {
  const headers = new Headers(response.headers)
  headers.set('X-Content-Type-Options', 'nosniff')
  headers.set('X-Frame-Options', 'DENY')
  headers.set('Referrer-Policy', 'no-referrer')
  headers.set(
    'Content-Security-Policy',
    "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self' data:"
  )
  if (headers.get('Content-Type')?.startsWith('text/html')) {
    headers.set('Cache-Control', 'private, no-store')
  }
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers
  })
}

export async function onRequest(context) {
  const { request, env } = context
  const pathname = new URL(request.url).pathname

  if (pathname === '/planner') {
    return Response.redirect(new URL('/planner/', request.url), 308)
  }

  if (pathname === '/sleep') {
    return Response.redirect(new URL('/sleep/', request.url), 308)
  }

  if (['/favicon.svg', '/favicon.ico', '/favicon-32x32-v5.png', '/apple-touch-icon-v5.png'].includes(pathname)) {
    return addSecurityHeaders(await context.next())
  }

  if (env.AUTH_MODE && !['accounts', 'legacy'].includes(env.AUTH_MODE)) {
    return jsonResponse({ error: 'Authentication mode is not configured correctly.' }, 503)
  }

  if (isAccountMode(env)) {
    if (!FEATURE_FLAGS.passcodeProtectionEnabled || !FEATURE_FLAGS.plannerPersistenceEnabled) {
      return jsonResponse({ error: 'Account mode requires authentication and planner persistence.' }, 503)
    }
    if (!pathname.startsWith('/api/')) return addSecurityHeaders(await context.next())
    let config
    try {
      config = accountConfig(env)
    } catch (error) {
      return jsonResponse({ error: error.message }, 503)
    }
    if (!['GET', 'HEAD', 'OPTIONS'].includes(request.method) && request.headers.get('Origin') !== config.origin) {
      return jsonResponse({ error: 'Request origin was rejected.' }, 403)
    }
    if (pathname === '/api/account') return addSecurityHeaders(await context.next())
    let session
    try {
      session = await accountSession(request, config.db)
    } catch (error) {
      console.error('[FamilyHub] Could not validate account session:', error instanceof Error ? error.message : 'Unknown error')
      return jsonResponse({ error: 'The account service is temporarily unavailable.' }, 503)
    }
    if (!session) return jsonResponse({ error: 'Please sign in again.' }, 401)
    context.data ??= {}
    context.data.account = session
    return addSecurityHeaders(await context.next())
  }

  if (pathname === '/api/auth/login') {
    if (!FEATURE_FLAGS.passcodeProtectionEnabled) {
      return jsonResponse({ error: 'Passcode protection is disabled.' }, 404)
    }
    return context.next()
  }

  if (!FEATURE_FLAGS.passcodeProtectionEnabled) {
    if (pathname.startsWith('/api/')) {
      return jsonResponse({ error: 'API access is disabled when passcode protection is off.' }, 404)
    }
    return addSecurityHeaders(await context.next())
  }

  if (!isValidAuthConfiguration(env)) {
    if (pathname.startsWith('/api/')) {
      return jsonResponse({ error: 'Passcode authentication is not configured in Cloudflare Pages.' }, 503)
    }
    return new Response('FamilyHub authentication is not configured in Cloudflare Pages.', {
      status: 503,
      headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store' }
    })
  }

  if (await hasValidSession(request, env.SESSION_SECRET)) {
    return addSecurityHeaders(await context.next())
  }

  if (pathname.startsWith('/api/')) {
    return jsonResponse({ error: 'Your session has expired. Reload the page to sign in again.' }, 401)
  }
  return new Response(LOGIN_PAGE, {
    status: 200,
    headers: {
      'Content-Type': 'text/html; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'X-Frame-Options': 'DENY',
      'Referrer-Policy': 'no-referrer',
      'Content-Security-Policy': "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    }
  })
}
