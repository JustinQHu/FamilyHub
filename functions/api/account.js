import {
  AccountError, accountConfig, accountCookie, accountInfo, accountSession, confirmLink,
  createFamily, deleteSession, inspectLink, inviteMember, isAccountMode, requestLink, switchFamily
} from '../_lib/accounts.js'
import { jsonResponse } from '../_lib/http.js'

function failure(error) {
  if (error instanceof AccountError) return jsonResponse({ error: error.message }, error.status)
  console.error('[FamilyHub] Account request failed:', error instanceof Error ? error.message : 'Unknown error')
  return jsonResponse({ error: 'The account service is temporarily unavailable.' }, 503)
}

async function readBody(request) {
  const reader = request.body?.getReader()
  if (!reader) throw new AccountError('Request was not valid JSON.')
  const chunks = []
  let length = 0
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    length += value.length
    if (length > 4096) {
      await reader.cancel()
      throw new AccountError('Request is too large.', 413)
    }
    chunks.push(value)
  }
  const bytes = new Uint8Array(length)
  let offset = 0
  for (const chunk of chunks) {
    bytes.set(chunk, offset)
    offset += chunk.length
  }
  try {
    return JSON.parse(new TextDecoder().decode(bytes))
  } catch {
    throw new AccountError('Request was not valid JSON.')
  }
}

export async function onRequestGet({ request, env }) {
  if (!isAccountMode(env)) return jsonResponse({ mode: 'legacy' })
  try {
    const config = accountConfig(env)
    const session = await accountSession(request, config.db)
    return jsonResponse(session
      ? { mode: 'accounts', authenticated: true, account: await accountInfo(config.db, session) }
      : { mode: 'accounts', authenticated: false })
  } catch (error) {
    return failure(error)
  }
}

export async function onRequestPost({ request, env }) {
  if (!isAccountMode(env)) return jsonResponse({ error: 'Account mode is not enabled.' }, 404)
  try {
    const config = accountConfig(env)
    if (request.headers.get('Origin') !== config.origin) throw new AccountError('Request origin was rejected.', 403)
    if (request.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') {
      throw new AccountError('Expected a JSON request.', 415)
    }
    const body = await readBody(request)
    if (!body || typeof body !== 'object' || Array.isArray(body)) throw new AccountError('Invalid request.')

    if (body.action === 'request-link') {
      await requestLink(request, env, config, body.email)
    } else if (body.action === 'inspect-link') {
      return jsonResponse({ link: await inspectLink(config, body.token) })
    } else if (body.action === 'confirm-link') {
      const token = await confirmLink(request, config, body.token)
      return jsonResponse({ authenticated: true }, 200, { 'Set-Cookie': accountCookie(token, request) })
    } else {
      const session = await accountSession(request, config.db)
      if (body.action === 'logout') {
        if (session) await deleteSession(config.db, session)
        return jsonResponse({ authenticated: false }, 200, { 'Set-Cookie': accountCookie('', request, true) })
      }
      if (!session) throw new AccountError('Please sign in again.', 401)
      if (body.action === 'create-family') await createFamily(config.db, session, body.name)
      else if (body.action === 'switch-family') await switchFamily(config.db, session, body.familyId)
      else if (body.action === 'invite') {
        if (!session.activeFamily || body.familyId !== session.activeFamily.id) {
          throw new AccountError('The active family changed. Reload before sending an invitation.', 409)
        }
        await inviteMember(env, config, session, body.email)
      } else throw new AccountError('Unknown account action.')
    }
    return jsonResponse({ ok: true })
  } catch (error) {
    return failure(error)
  }
}
