const API_URL = import.meta.env.VITE_API_URL || ''

async function responseJson(response) {
  let result
  try {
    result = await response.json()
  } catch {
    throw new Error('The account service returned an invalid response.')
  }
  if (!response.ok) {
    const detail = typeof result.detail === 'string' ? result.detail : ''
    const error = new Error(result.error || detail || `Account request failed (${response.status}).`)
    error.status = response.status
    throw error
  }
  return result
}

function postJson(path, body = {}) {
  return fetch(`${API_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify(body)
  })
}

// A 401 just means nobody is signed in yet, so the sign-in page should show.
export async function getAccount() {
  const response = await fetch(`${API_URL}/api/account`, { headers: { Accept: 'application/json' } })
  if (response.status === 401) return { mode: 'accounts', account: null }
  return responseJson(response)
}

export async function registerStart(email) {
  return responseJson(await postJson('/api/auth/register/start', { email }))
}

export async function registerVerify({ email, code }) {
  return responseJson(await postJson('/api/auth/register/verify', { email, code }))
}

export async function registerAccount({ email, code, name, password }) {
  return responseJson(await postJson('/api/auth/register', { email, code, name, password }))
}

export async function login({ email, password }) {
  return responseJson(await postJson('/api/auth/login', { email, password }))
}

const ACTION_ROUTES = {
  logout: () => ['/api/auth/logout', {}],
  'create-family': ({ name }) => ['/api/account/create-family', { name }],
  'switch-family': ({ familyId }) => ['/api/account/switch-family', { familyId }],
  'join-family': ({ invitationId }) => ['/api/account/join-family', { invitationId }],
  invite: ({ email }) => ['/api/account/invite-member', { email }]
}

export async function accountAction(action, values = {}) {
  const route = ACTION_ROUTES[action]
  if (!route) throw new Error(`Unknown account action: ${action}`)
  const [path, body] = route(values)
  return responseJson(await postJson(path, body))
}
