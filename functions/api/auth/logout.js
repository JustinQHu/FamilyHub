import { clearedSessionCookie } from '../../_lib/auth.js'
import { jsonResponse } from '../../_lib/http.js'

export async function onRequestPost({ request }) {
  const origin = request.headers.get('Origin')
  if (origin && origin !== new URL(request.url).origin) {
    return jsonResponse({ error: 'Sign-out request origin was rejected.' }, 403)
  }

  return jsonResponse(
    { authenticated: false },
    200,
    { 'Set-Cookie': clearedSessionCookie(request) }
  )
}
