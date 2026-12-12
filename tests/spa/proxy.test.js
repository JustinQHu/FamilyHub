import assert from 'node:assert/strict'
import test from 'node:test'
import { onRequest as middleware } from '../../functions/_middleware.js'

const env = { BACKEND_URL: 'https://api.example.com' }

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
      headers: { Origin: 'https://app.example', Cookie: 'session_token=old', 'Content-Type': 'application/json' },
      body: '{"a":1}'
    }))
    assert.equal(response.status, 200)
    assert.match(response.headers.get('Set-Cookie'), /session_token=abc/)
    assert.equal(calls[0].url, 'https://api.example.com/api/auth/complete?x=1')
    assert.equal(calls[0].init.headers.get('Cookie'), 'session_token=old')
    assert.equal(calls[0].init.headers.get('X-Forwarded-Host'), 'app.example')
    assert.equal(calls[0].init.headers.has('host'), false)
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
