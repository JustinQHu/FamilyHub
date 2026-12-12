import assert from 'node:assert/strict'
import test from 'node:test'
import { readFile } from 'node:fs/promises'
import {
  createSessionToken,
  hasValidSession,
  passcodeMatches,
  sessionCookie
} from '../functions/_lib/auth.js'
import { onRequest as middleware } from '../functions/_middleware.js'
import { onRequestPost as login } from '../functions/api/auth/login.js'

const sessionSecret = 'a-session-secret-with-at-least-thirty-two-characters'
const testPasscode = 'family-planner-code'
const authEnv = {
  PASSCODE: testPasscode,
  SESSION_SECRET: sessionSecret
}

test('app entry pages expose the large favicon for browser favorites', async () => {
  for (const path of ['../index.html', '../planner/index.html', '../sleep/index.html']) {
    const html = await readFile(new URL(path, import.meta.url), 'utf8')
    assert.match(html, /rel="icon" type="image\/png" href="\/apple-touch-icon-v5\.png" sizes="180x180"/)
  }
  const icon = await readFile(new URL('../public/apple-touch-icon-v5.png', import.meta.url))
  assert.equal(icon.readUInt32BE(16), 180)
  assert.equal(icon.readUInt32BE(20), 180)
})

test('home and planner entry points have appropriate titles', async () => {
  const home = await readFile(new URL('../index.html', import.meta.url), 'utf8')
  const planner = await readFile(new URL('../planner/index.html', import.meta.url), 'utf8')
  assert.match(home, /<title>FamilyHub \| Make room for what matters<\/title>/)
  assert.match(planner, /<title>Activity Planner \| FamilyHub<\/title>/)
})

test('session tokens validate only when signed and not expired', async () => {
  const now = 1_800_000_000_000
  const token = await createSessionToken(sessionSecret, now)
  const request = new Request('https://planner.example/', {
    headers: { Cookie: `familyplanner_session=${token}` }
  })

  assert.equal(await hasValidSession(request, sessionSecret, now), true)
  assert.equal(await hasValidSession(request, 'a-different-secret-with-more-than-thirty-two-chars', now), false)
  assert.equal(await hasValidSession(request, sessionSecret, now + 9 * 60 * 60 * 1000), false)
  assert.equal(await hasValidSession(new Request('https://planner.example/'), sessionSecret, now), false)
})

test('passcode login issues an HttpOnly secure session cookie', async () => {
  const request = new Request('https://planner.example/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Origin: 'https://planner.example'
    },
    body: JSON.stringify({ passcode: authEnv.PASSCODE })
  })

  const response = await login({ request, env: authEnv })
  assert.equal(response.status, 200)
  assert.match(response.headers.get('Set-Cookie'), /HttpOnly/)
  assert.match(response.headers.get('Set-Cookie'), /Secure/)

  const invalidRequest = new Request('https://planner.example/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ passcode: 'incorrect' })
  })
  const invalidResponse = await login({ request: invalidRequest, env: authEnv })
  assert.equal(invalidResponse.status, 401)
  assert.equal(invalidResponse.headers.has('Set-Cookie'), false)
})

test('middleware protects both app pages and allows authenticated access', async () => {
  const request = new Request('https://planner.example/')
  const publicFavicon = await middleware({
    request: new Request('https://planner.example/favicon.svg'),
    env: {},
    next: async () => new Response('<svg/>', {
      headers: { 'Content-Type': 'image/svg+xml' }
    })
  })
  assert.equal(publicFavicon.status, 200)
  assert.equal(await publicFavicon.text(), '<svg/>')

  const publicFaviconIco = await middleware({
    request: new Request('https://planner.example/favicon.ico'),
    env: {},
    next: async () => new Response('ico', {
      headers: { 'Content-Type': 'image/x-icon' }
    })
  })
  assert.equal(publicFaviconIco.status, 200)
  assert.equal(await publicFaviconIco.text(), 'ico')

  for (const path of ['/favicon-32x32-v5.png', '/apple-touch-icon-v5.png']) {
    const response = await middleware({
      request: new Request(`https://planner.example${path}`),
      env: {},
      next: async () => new Response('png', {
        headers: { 'Content-Type': 'image/png' }
      })
    })
    assert.equal(response.status, 200)
    assert.equal(await response.text(), 'png')
  }

  for (const path of ['/', '/planner/', '/sleep/', '/assets/app.js']) {
    const response = await middleware({
      request: new Request(`https://planner.example${path}`),
      env: authEnv,
      next: async () => new Response('protected app')
    })
    assert.equal(response.status, 200)
    const loginPage = await response.text()
    assert.match(loginPage, /Welcome to FamilyHub/)
    assert.match(loginPage, /href="\/favicon\.svg\?v=5"/)
    assert.match(loginPage, /href="\/favicon-32x32-v5\.png"/)
    assert.match(loginPage, /href="\/apple-touch-icon-v5\.png"/)
    assert.match(loginPage, /Log in with the shared family passcode/)
    assert.match(loginPage, /Activity Planner and Sound Space/)
    assert.match(loginPage, /window\.location\.reload\(\)/)
    assert.match(response.headers.get('Content-Security-Policy'), /frame-ancestors 'none'/)
    assert.match(response.headers.get('Content-Security-Policy'), /img-src 'self'/)
  }

  const missingConfig = await middleware({
    request,
    env: {},
    next: async () => new Response('protected app')
  })
  assert.equal(missingConfig.status, 503)

  const apiResponse = await middleware({
    request: new Request('https://planner.example/api/planner'),
    env: authEnv,
    next: async () => new Response('protected data')
  })
  assert.equal(apiResponse.status, 401)

  const token = await createSessionToken(sessionSecret)
  for (const path of ['/', '/planner/', '/sleep/', '/assets/app.js']) {
    const requestWithSession = new Request(`https://planner.example${path}`, {
      headers: { Cookie: sessionCookie(token, request) }
    })
    const allowedResponse = await middleware({
      request: requestWithSession,
      env: authEnv,
      next: async () => new Response('protected app')
    })
    assert.equal(await allowedResponse.text(), 'protected app')
    assert.match(allowedResponse.headers.get('Content-Security-Policy'), /frame-ancestors 'none'/)
    assert.match(allowedResponse.headers.get('Content-Security-Policy'), /media-src 'self' blob:/)
  }
})

test('middleware normalizes the planner route', async () => {
  const response = await middleware({
    request: new Request('https://planner.example/planner'),
    env: authEnv,
    next: async () => new Response('unexpected')
  })

  assert.equal(response.status, 308)
  assert.equal(response.headers.get('Location'), 'https://planner.example/planner/')
})

test('middleware normalizes the sleep route', async () => {
  const redirect = await middleware({
    request: new Request('https://planner.example/sleep'),
    env: {},
    next: async () => new Response('unexpected')
  })
  assert.equal(redirect.status, 308)
  assert.equal(redirect.headers.get('Location'), 'https://planner.example/sleep/')

})

test('passcode comparison rejects mismatches', async () => {
  assert.equal(await passcodeMatches('same-passcode', 'same-passcode'), true)
  assert.equal(await passcodeMatches('different', 'same-passcode'), false)
})
