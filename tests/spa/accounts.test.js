import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { after, before, test } from 'node:test'
import { getPlatformProxy } from 'wrangler'
import { onRequest as middleware } from '../functions/_middleware.js'
import { onRequestGet as accountGet, onRequestPost as accountPost } from '../functions/api/account.js'
import { onRequestGet as plannerGet, onRequestPut as plannerPut } from '../functions/api/planner.js'

const origin = 'https://familyhub.example'
const messages = []
let proxy
let env

before(async () => {
  proxy = await getPlatformProxy({ configPath: 'tests/fixtures/wrangler.d1.jsonc', persist: false })
  const schema = await readFile(new URL('../migrations/0002_accounts_and_families.sql', import.meta.url), 'utf8')
  for (const statement of schema.split(';').map(part => part.trim()).filter(Boolean)) {
    await proxy.env.DB.prepare(statement).run()
  }
  env = {
    ...proxy.env,
    AUTH_MODE: 'accounts',
    PLANNER_STORAGE: 'd1',
    APP_ORIGIN: origin,
    EMAIL_FROM: 'noreply@example.com',
    EMAIL: { send: async message => messages.push(message) }
  }
})

after(async () => {
  if (proxy) await proxy.dispose()
})

function request(path, { method = 'GET', body, cookie, familyId, requestOrigin = origin } = {}) {
  const headers = {}
  if (cookie) headers.Cookie = cookie
  if (familyId) headers['X-Family-ID'] = familyId
  if (method !== 'GET') {
    headers.Origin = requestOrigin
    headers['Content-Type'] = 'application/json'
  }
  return new Request(`${origin}${path}`, { method, headers, body: body && JSON.stringify(body) })
}

async function post(action, values = {}, cookie, requestOrigin = origin) {
  return accountPost({ env, request: request('/api/account', {
    method: 'POST', cookie, requestOrigin, body: { action, ...values }
  }) })
}

async function info(cookie) {
  return (await accountGet({ env, request: request('/api/account', { cookie }) })).json()
}

async function signIn(email, familyInvite = false) {
  if (!familyInvite) assert.equal((await post('request-link', { email })).status, 200)
  const message = messages.at(-1)
  assert.equal(message.to, email)
  const token = message.text.match(/#verify=([a-f0-9]{64})/)[1]
  const verified = await post('confirm-link', { token })
  assert.equal(verified.status, 200)
  const cookie = verified.headers.get('Set-Cookie').split(';')[0]
  return { cookie, token }
}

async function planner(method, cookie, familyId, body) {
  const context = {
    env,
    request: request('/api/planner', { method, cookie, familyId, body }),
    data: {}
  }
  context.next = () => method === 'GET' ? plannerGet(context) : plannerPut(context)
  return middleware(context)
}

test('account request validation fails without sending any email', async () => {
  assert.equal((await post('request-link', { email: 'invalid' })).status, 400)
  assert.equal((await post('request-link', { email: 'test@example.com' }, null, 'https://attacker.example')).status, 403)
  assert.equal((await post('confirm-link', { token: 'invalid' })).status, 400)
  assert.equal((await post('inspect-link', { token: 'invalid' })).status, 400)
  assert.equal((await post('create-family', { name: 'Family' })).status, 401)
  assert.equal((await post('request-link', { email: 'a'.repeat(5000) })).status, 413)
  assert.equal(messages.length, 0)
})

test('verified accounts, invitations and family planners remain isolated', async () => {
  assert.equal((await planner('GET')).status, 401)
  assert.equal((await post('request-link', { email: 'alice@example.com' }, null, 'https://attacker.example')).status, 403)
  const alice = await signIn('alice@example.com')
  assert.equal((await post('confirm-link', { token: alice.token })).status, 400)
  assert.equal((await info(alice.cookie)).account.email, 'alice@example.com')
  assert.equal((await post('create-family', { name: 'Alpha' }, alice.cookie)).status, 200)
  const alpha = (await info(alice.cookie)).account.activeFamily
  assert.equal(alpha.role, 'owner')

  const initial = await planner('GET', alice.cookie, alpha.id)
  assert.equal(initial.status, 200)
  const initialState = (await initial.json()).state
  const saved = await planner('PUT', alice.cookie, alpha.id, {
    ...initialState, pendingItems: [{ name: 'Alpha picnic', count: 0 }], expectedUpdatedAt: initialState.updatedAt
  })
  assert.equal(saved.status, 200)

  assert.equal((await post('invite', { familyId: alpha.id, email: 'bob@example.com' }, alice.cookie)).status, 200)
  const bob = await signIn('bob@example.com', true)
  const bobInfo = (await info(bob.cookie)).account
  assert.equal(bobInfo.activeFamily.id, alpha.id)
  assert.equal(bobInfo.activeFamily.role, 'member')
  assert.equal((await post('invite', { familyId: alpha.id, email: 'eve@example.com' }, bob.cookie)).status, 403)
  assert.equal((await planner('GET', bob.cookie, alpha.id)).status, 200)
  assert.equal((await post('create-family', { name: 'Beta' }, bob.cookie)).status, 200)
  const beta = (await info(bob.cookie)).account.activeFamily
  assert.notEqual(beta.id, alpha.id)
  assert.equal((await planner('GET', bob.cookie, alpha.id)).status, 409)
  assert.equal((await planner('GET', alice.cookie, beta.id)).status, 409)
  assert.equal((await post('switch-family', { familyId: beta.id }, alice.cookie)).status, 403)
  const betaState = (await (await planner('GET', bob.cookie, beta.id)).json()).state
  assert.deepEqual(betaState.pendingItems, [])
  assert.equal((await post('switch-family', { familyId: alpha.id }, bob.cookie)).status, 200)
  const alphaState = (await (await planner('GET', bob.cookie, alpha.id)).json()).state
  assert.deepEqual(alphaState.pendingItems, [{ name: 'Alpha picnic', count: 0 }])
  assert.equal((await planner('PUT', bob.cookie, beta.id, { ...betaState, expectedUpdatedAt: null })).status, 409)
  assert.equal((await post('logout', {}, bob.cookie)).status, 200)
  assert.equal((await planner('GET', bob.cookie, alpha.id)).status, 401)
})

test('expired links are rejected and failed delivery is not reported as success', async () => {
  assert.equal((await post('request-link', { email: 'expired@example.com' })).status, 200)
  const token = messages.at(-1).text.match(/#verify=([a-f0-9]{64})/)[1]
  await env.DB.prepare('UPDATE email_tokens SET expires_at = 0').run()
  assert.equal((await post('confirm-link', { token })).status, 400)

  const failingEnv = { ...env, EMAIL: { send: async () => { throw new Error('test delivery failure') } } }
  const originalError = console.error
  console.error = () => {}
  try {
    const response = await accountPost({
      env: failingEnv,
      request: request('/api/account', { method: 'POST', body: { action: 'request-link', email: 'failed@example.com' } })
    })
    assert.equal(response.status, 503)
    assert.match((await response.json()).error, /Could not send/)
  } finally {
    console.error = originalError
  }
})
