import { createSessionToken, isValidAuthConfiguration, passcodeMatches, sessionCookie } from '../../_lib/auth.js'
import { jsonResponse } from '../../_lib/http.js'

export async function onRequestPost({ request, env }) {
  if (!isValidAuthConfiguration(env)) {
    return jsonResponse({ error: 'Passcode authentication is not configured in Cloudflare Pages.' }, 503)
  }

  const origin = request.headers.get('Origin')
  if (origin && origin !== new URL(request.url).origin) {
    return jsonResponse({ error: 'Sign-in request origin was rejected.' }, 403)
  }

  if (!request.headers.get('Content-Type')?.toLowerCase().startsWith('application/json')) {
    return jsonResponse({ error: 'Expected a JSON sign-in request.' }, 415)
  }

  const bodyText = await request.text()
  if (new TextEncoder().encode(bodyText).length > 1024) {
    return jsonResponse({ error: 'Sign-in request is too large.' }, 413)
  }

  let body
  try {
    body = JSON.parse(bodyText)
  } catch {
    return jsonResponse({ error: 'Sign-in request was not valid JSON.' }, 400)
  }

  if (!body || typeof body !== 'object' || typeof body.passcode !== 'string' || body.passcode.length > 256) {
    return jsonResponse({ error: 'Incorrect passcode.' }, 401)
  }

  if (!await passcodeMatches(body.passcode, env.PASSCODE)) {
    return jsonResponse({ error: 'Incorrect passcode.' }, 401)
  }

  const token = await createSessionToken(env.SESSION_SECRET)
  return jsonResponse(
    { authenticated: true },
    200,
    { 'Set-Cookie': sessionCookie(token, request) }
  )
}
