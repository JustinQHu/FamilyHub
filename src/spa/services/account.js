const API_URL = import.meta.env.VITE_API_URL || ''

async function responseJson(response) {
  let result
  try {
    result = await response.json()
  } catch {
    throw new Error('The account service returned an invalid response.')
  }
  if (!response.ok) throw new Error(result.error || `Account request failed (${response.status}).`)
  return result
}

export async function getAccount() {
  return responseJson(await fetch(`${API_URL}/api/account`, { headers: { Accept: 'application/json' } }))
}

export async function accountAction(action, values = {}) {
  return responseJson(await fetch(`${API_URL}/api/account`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ action, ...values })
  }))
}
