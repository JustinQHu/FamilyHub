import { jsonResponse } from './http.js'

const HOP_BY_HOP = ['connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization', 'te', 'trailer', 'transfer-encoding', 'upgrade', 'host', 'content-length']

export function isProxyMode(env) {
  return Boolean(env.BACKEND_URL)
}

function backendBase(env) {
  try {
    const url = new URL(env.BACKEND_URL)
    if (!['http:', 'https:'].includes(url.protocol)) return null
    return url
  } catch {
    return null
  }
}

// Forwards /api/* from the browser to the FastAPI backend so the SPA stays same-origin.
export async function proxyToBackend(request, env) {
  const base = backendBase(env)
  if (!base) return jsonResponse({ error: 'BACKEND_URL is not a valid http(s) URL.' }, 503)

  const incoming = new URL(request.url)
  const apiKey = env.BACKEND_API_KEY
  if (incoming.pathname !== '/api/health' && (typeof apiKey !== 'string' || !apiKey)) {
    console.error('[FamilyHub] BACKEND_API_KEY is not configured')
    return jsonResponse({ error: 'The FamilyHub service is not configured.' }, 503)
  }
  const safeMethod = ['GET', 'HEAD', 'OPTIONS'].includes(request.method)
  if (!safeMethod && request.headers.get('Origin') !== incoming.origin) {
    return jsonResponse({ error: 'Request origin was rejected.' }, 403)
  }

  const target = new URL(`${incoming.pathname}${incoming.search}`, base)
  const headers = new Headers(request.headers)
  for (const name of HOP_BY_HOP) headers.delete(name)
  headers.delete('X-FamilyHub-API-Key')
  if (apiKey) headers.set('X-FamilyHub-API-Key', apiKey)
  headers.set('X-Forwarded-Host', incoming.host)
  headers.set('X-Forwarded-Proto', incoming.protocol.replace(':', ''))
  const clientIp = request.headers.get('CF-Connecting-IP')
  if (clientIp) headers.set('X-Forwarded-For', clientIp)

  let upstream
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body: safeMethod ? undefined : request.body,
      redirect: 'manual'
    })
  } catch (error) {
    console.error('[FamilyHub] Backend proxy request failed:', error instanceof Error ? error.message : 'Unknown error')
    return jsonResponse({ error: 'The FamilyHub service is temporarily unavailable.' }, 502)
  }

  const response = new Response(upstream.body, upstream)
  response.headers.set('Cache-Control', 'private, no-store')
  return response
}
