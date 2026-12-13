import assert from 'node:assert/strict'
import test from 'node:test'
import { onRequest as middleware } from '../../functions/_middleware.js'
import { createSessionToken } from '../../functions/_lib/auth.js'
import { onRequestGet as getPlanner } from '../../functions/api/planner.js'

const env = { BACKEND_URL: 'https://api.example.com', BACKEND_API_KEY: 'test-backend-api-key' }

function run(request, extraEnv = env) {
  return middleware({ request, env: extraEnv, next: async () => new Response('static', { status: 200 }) })
}

test('proxy mode forwards /api requests with cookies to the backend', async () => {
  const calls = []
  const realFetch = globalThis.fetch
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), init })
    const headers = new Headers({ 'Content-Type': 'application/json' })
    headers.append('Set-Cookie', 'session_token=abc; HttpOnly; Path=/')
    return new Response('{"ok":true}', { status: 200, headers })
  }
  try {
    const response = await run(new Request('https://app.example/api/auth/complete?x=1', {
      method: 'POST',
      headers: { Origin: 'https://app.example', Cookie: 'session_token=old', 'Content-Type': 'application/json', 'X-FamilyHub-API-Key': 'attacker' },
      body: '{"a":1}'
    }))
    assert.equal(response.status, 200)
    assert.match(response.headers.get('Set-Cookie'), /session_token=abc/)
    assert.equal(calls[0].url, 'https://api.example.com/api/auth/complete?x=1')
    assert.equal(calls[0].init.headers.get('Cookie'), 'session_token=old')
    assert.equal(calls[0].init.headers.get('X-FamilyHub-API-Key'), 'test-backend-api-key')
    assert.equal(calls[0].init.headers.get('X-Forwarded-Host'), 'app.example')
    assert.equal(calls[0].init.headers.has('host'), false)
  } finally {
    globalThis.fetch = realFetch
  }
})

test('missing backend key fails closed except for health', async () => {
  const realFetch = globalThis.fetch
  const calls = []
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), init })
    return Response.json({ status: 'ok' })
  }
  try {
    const config = { BACKEND_URL: 'https://api.example.com' }
    const denied = await run(new Request('https://app.example/api/account'), config)
    assert.equal(denied.status, 503)
    assert.equal(calls.length, 0)
    const health = await run(new Request('https://app.example/api/health', {
      headers: { 'X-FamilyHub-API-Key': 'attacker' }
    }), config)
    assert.equal(health.status, 200)
    assert.equal(calls[0].init.headers.has('X-FamilyHub-API-Key'), false)
  } finally {
    globalThis.fetch = realFetch
  }
})

test('proxy mode rejects cross-origin state-changing requests', async () => {
  const realFetch = globalThis.fetch
  globalThis.fetch = async () => { throw new Error('must not reach backend') }
  try {
    const response = await run(new Request('https://app.example/api/auth/start', {
      method: 'POST',
      headers: { Origin: 'https://evil.example' },
      body: '{}'
    }))
    assert.equal(response.status, 403)
  } finally {
    globalThis.fetch = realFetch
  }
})

test('proxy mode returns 502 when the backend is unreachable and serves static pages otherwise', async () => {
  const realFetch = globalThis.fetch
  globalThis.fetch = async () => { throw new Error('down') }
  try {
    assert.equal((await run(new Request('https://app.example/api/account'))).status, 502)
    const page = await run(new Request('https://app.example/'))
    assert.equal(await page.text(), 'static')
    assert.equal(page.headers.get('X-Frame-Options'), 'DENY')
  } finally {
    globalThis.fetch = realFetch
  }
})

test('proxy mode forwards account requests even when old account mode is configured', async () => {
  const realFetch = globalThis.fetch
  let target
  globalThis.fetch = async (url) => {
    target = String(url)
    return Response.json({ mode: 'accounts' })
  }
  try {
    const response = await run(new Request('https://app.example/api/account'), {
      ...env, AUTH_MODE: 'accounts', PLANNER_STORAGE: 'd1'
    })
    assert.equal(target, 'https://api.example.com/api/account')
    assert.deepEqual(await response.json(), { mode: 'accounts' })
  } finally {
    globalThis.fetch = realFetch
  }
})

test('old account mode without a backend fails closed', async () => {
  const response = await run(new Request('https://app.example/api/account'), { AUTH_MODE: 'accounts' })
  assert.equal(response.status, 503)
  assert.match((await response.json()).error, /FastAPI backend/)
})

test('legacy authenticated sessions still discover legacy mode', async () => {
  const secret = 'a-session-secret-with-at-least-thirty-two-characters'
  const token = await createSessionToken(secret)
  const request = new Request('https://app.example/api/account', {
    headers: { Cookie: `familyplanner_session=${token}` }
  })
  const response = await run(request, { PASSCODE: 'family-planner-code', SESSION_SECRET: secret })
  assert.equal(response.status, 200)
  assert.deepEqual(await response.json(), { mode: 'legacy' })

  const unauthenticated = await run(new Request('https://app.example/api/account'), {
    PASSCODE: 'family-planner-code', SESSION_SECRET: secret
  })
  assert.equal(unauthenticated.status, 401)
})

test('removed D1 planner storage does not fall back to GitHub', async () => {
  const response = await getPlanner({ env: { PLANNER_STORAGE: 'd1' } })
  assert.equal(response.status, 502)
  assert.match((await response.json()).error, /storage backend is not configured correctly/)
})
