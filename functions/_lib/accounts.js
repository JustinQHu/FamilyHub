import { EMPTY_PLANNER_STATE } from './planner-state.js'

const SESSION_COOKIE = 'familyhub_session'
const SESSION_DURATION = 7 * 24 * 60 * 60 * 1000
const LINK_DURATION = 15 * 60 * 1000
const INVITATION_DURATION = 7 * 24 * 60 * 60 * 1000
const encoder = new TextEncoder()

export class AccountError extends Error {
  constructor(message, status = 400) {
    super(message)
    this.status = status
  }
}

export function accountDatabase(env) {
  const db = env.DB ?? env.familyhub
  if (!db || typeof db.prepare !== 'function') throw new AccountError('Account database is not configured.', 503)
  return db
}

export function accountConfig(env) {
  const db = accountDatabase(env)
  if (env.PLANNER_STORAGE !== 'd1') throw new AccountError('Account mode requires D1 planner storage.', 503)
  let url
  try {
    url = new URL(env.APP_ORIGIN)
  } catch {
    throw new AccountError('Account application origin is not configured.', 503)
  }
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)
  if ((!local && url.protocol !== 'https:') || (local && !['http:', 'https:'].includes(url.protocol)) ||
      url.username || url.password || url.pathname !== '/' || url.search || url.hash) {
    throw new AccountError('Account application origin is invalid.', 503)
  }
  if (typeof env.EMAIL_FROM !== 'string' || !env.EMAIL_FROM.trim() || typeof env.EMAIL?.send !== 'function') {
    throw new AccountError('Account email delivery is not configured.', 503)
  }
  return { db, origin: url.origin, from: env.EMAIL_FROM.trim() }
}

export const isAccountMode = (env) => env.AUTH_MODE === 'accounts'

function randomToken() {
  return Array.from(crypto.getRandomValues(new Uint8Array(32)), (byte) => byte.toString(16).padStart(2, '0')).join('')
}

async function digest(value) {
  const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', encoder.encode(value)))
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
}

function emailAddress(value) {
  if (typeof value !== 'string') throw new AccountError('Enter a valid email address.')
  const email = value.trim().toLowerCase()
  if (email.length > 254 || !/^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}$/i.test(email)) {
    throw new AccountError('Enter a valid email address.')
  }
  return email
}

function cookieValue(request) {
  return (request.headers.get('Cookie') ?? '').split(';')
    .map(part => part.trim())
    .find(part => part.startsWith(`${SESSION_COOKIE}=`))
    ?.slice(SESSION_COOKIE.length + 1)
}

export function accountCookie(token, request, clear = false) {
  const secure = new URL(request.url).protocol === 'https:' ? '; Secure' : ''
  return `${SESSION_COOKIE}=${clear ? '' : token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${clear ? 0 : SESSION_DURATION / 1000}${secure}`
}

export async function accountSession(request, db) {
  const token = cookieValue(request)
  if (!token || !/^[a-f0-9]{64}$/.test(token)) return null
  const tokenHash = await digest(token)
  const row = await db.prepare(`
    SELECT s.user_id, u.email, s.active_family_id, m.role, f.name AS family_name
    FROM family_sessions s
    JOIN users u ON u.id = s.user_id
    LEFT JOIN family_memberships m ON m.family_id = s.active_family_id AND m.user_id = s.user_id
    LEFT JOIN families f ON f.id = m.family_id
    WHERE s.token_hash = ? AND s.expires_at > ?
  `).bind(tokenHash, Date.now()).first()
  if (!row) return null
  return {
    tokenHash,
    userId: row.user_id,
    email: row.email,
    activeFamily: row.role ? { id: row.active_family_id, name: row.family_name, role: row.role } : null
  }
}

export async function accountInfo(db, session) {
  const result = await db.prepare(`
    SELECT f.id, f.name, m.role FROM families f
    JOIN family_memberships m ON m.family_id = f.id
    WHERE m.user_id = ? ORDER BY f.name, f.id
  `).bind(session.userId).all()
  return { email: session.email, activeFamily: session.activeFamily, families: result.results }
}

async function rateLimit(db, key, limit, period, now = Date.now()) {
  const hashedKey = await digest(key)
  const row = await db.prepare(`
    INSERT INTO auth_rate_limits (key, window_start, attempts) VALUES (?, ?, 1)
    ON CONFLICT(key) DO UPDATE SET
      attempts = CASE WHEN window_start <= ? THEN 1 ELSE attempts + 1 END,
      window_start = CASE WHEN window_start <= ? THEN ? ELSE window_start END
    RETURNING attempts
  `).bind(hashedKey, now, now - period, now - period, now).first()
  if (row.attempts > limit) throw new AccountError('Too many requests. Please try again later.', 429)
}

async function sendLink(env, config, email, familyId, familyName) {
  const token = randomToken()
  const hash = await digest(token)
  await config.db.prepare('INSERT INTO email_tokens (token_hash, email, family_id, expires_at) VALUES (?, ?, ?, ?)')
    .bind(hash, email, familyId, Date.now() + (familyId ? INVITATION_DURATION : LINK_DURATION)).run()
  const link = `${config.origin}/#verify=${token}`
  try {
    await env.EMAIL.send({
      from: config.from,
      to: email,
      subject: familyId ? 'Your FamilyHub invitation' : 'Your FamilyHub sign-in link',
      text: `${familyId ? `You were invited to join ${familyName} on FamilyHub.` : 'Use this link to sign in or create your FamilyHub account.'}\n\n${link}\n\nThis link expires in ${familyId ? '7 days' : '15 minutes'}. If you did not request it, you can ignore this message.`
    })
  } catch (error) {
    await config.db.prepare('DELETE FROM email_tokens WHERE token_hash = ?').bind(hash).run()
    const code = typeof error?.code === 'string' && /^E_[A-Z_]+$/.test(error.code) ? error.code : 'unknown'
    console.error('[FamilyHub] Account email delivery failed:', code)
    throw new AccountError('Could not send the email. Please try again later.', 503)
  }
}

export async function requestLink(request, env, config, value) {
  const email = emailAddress(value)
  const ip = request.headers.get('CF-Connecting-IP') || 'local'
  await rateLimit(config.db, `signin-ip:${ip}`, 30, 15 * 60 * 1000)
  await rateLimit(config.db, `signin-email:${email}`, 6, 60 * 60 * 1000)
  const now = Date.now()
  await config.db.batch([
    config.db.prepare('DELETE FROM email_tokens WHERE expires_at <= ?').bind(now),
    config.db.prepare('DELETE FROM family_sessions WHERE expires_at <= ?').bind(now),
    config.db.prepare('DELETE FROM auth_rate_limits WHERE window_start < ?').bind(now - 24 * 60 * 60 * 1000)
  ])
  await sendLink(env, config, email, null, null)
}

export async function inspectLink(config, token) {
  if (typeof token !== 'string' || !/^[a-f0-9]{64}$/.test(token)) {
    throw new AccountError('This link is invalid or has expired.')
  }
  const row = await config.db.prepare(`
    SELECT t.email, f.name AS family_name FROM email_tokens t
    LEFT JOIN families f ON f.id = t.family_id
    WHERE t.token_hash = ? AND t.expires_at > ?
  `).bind(await digest(token), Date.now()).first()
  if (!row) throw new AccountError('This link is invalid, expired, or has already been used.')
  return { email: row.email, familyName: row.family_name }
}

export async function confirmLink(request, config, token) {
  if (typeof token !== 'string' || !/^[a-f0-9]{64}$/.test(token)) {
    throw new AccountError('This link is invalid or has expired.')
  }
  const ip = request.headers.get('CF-Connecting-IP') || 'local'
  await rateLimit(config.db, `confirm-ip:${ip}`, 60, 15 * 60 * 1000)
  const consumed = await config.db.prepare(
    'DELETE FROM email_tokens WHERE token_hash = ? AND expires_at > ? RETURNING email, family_id'
  ).bind(await digest(token), Date.now()).first()
  if (!consumed) throw new AccountError('This link is invalid, expired, or has already been used.')

  const userId = crypto.randomUUID()
  await config.db.prepare('INSERT INTO users (id, email, created_at) VALUES (?, ?, ?) ON CONFLICT(email) DO NOTHING')
    .bind(userId, consumed.email, Date.now()).run()
  const user = await config.db.prepare('SELECT id FROM users WHERE email = ?').bind(consumed.email).first()
  const firstFamily = consumed.family_id ? null : await config.db.prepare(
    'SELECT family_id FROM family_memberships WHERE user_id = ? ORDER BY family_id LIMIT 1'
  ).bind(user.id).first()
  const activeFamilyId = consumed.family_id ?? firstFamily?.family_id ?? null
  const sessionToken = randomToken()
  const sessionHash = await digest(sessionToken)
  const operations = []
  if (consumed.family_id) {
    operations.push(config.db.prepare(
      "INSERT INTO family_memberships (family_id, user_id, role) VALUES (?, ?, 'member') ON CONFLICT(family_id, user_id) DO NOTHING"
    ).bind(consumed.family_id, user.id))
  }
  operations.push(config.db.prepare(
    'INSERT INTO family_sessions (token_hash, user_id, active_family_id, expires_at) VALUES (?, ?, ?, ?)'
  ).bind(sessionHash, user.id, activeFamilyId, Date.now() + SESSION_DURATION))
  await config.db.batch(operations)
  return sessionToken
}

export async function createFamily(db, session, value) {
  if (typeof value !== 'string' || !value.trim() || value.trim().length > 100 || /[\u0000-\u001f\u007f]/.test(value)) {
    throw new AccountError('Enter a family name of up to 100 characters.')
  }
  await rateLimit(db, `families:${session.userId}`, 10, 24 * 60 * 60 * 1000)
  const id = crypto.randomUUID()
  const state = JSON.stringify(EMPTY_PLANNER_STATE)
  await db.batch([
    db.prepare('INSERT INTO families (id, name, created_at) VALUES (?, ?, ?)').bind(id, value.trim(), Date.now()),
    db.prepare("INSERT INTO family_memberships (family_id, user_id, role) VALUES (?, ?, 'owner')").bind(id, session.userId),
    db.prepare('INSERT INTO family_planners (family_id, state_json, updated_at) VALUES (?, ?, NULL)').bind(id, state),
    db.prepare('UPDATE family_sessions SET active_family_id = ? WHERE token_hash = ?').bind(id, session.tokenHash)
  ])
}

export async function switchFamily(db, session, id) {
  if (typeof id !== 'string' || id.length > 100) throw new AccountError('Choose a family.')
  const updated = await db.prepare(`
    UPDATE family_sessions SET active_family_id = ?
    WHERE token_hash = ? AND EXISTS (
      SELECT 1 FROM family_memberships WHERE family_id = ? AND user_id = ?
    ) RETURNING active_family_id
  `).bind(id, session.tokenHash, id, session.userId).first()
  if (!updated) throw new AccountError('You do not belong to that family.', 403)
}

export async function inviteMember(env, config, session, value) {
  if (!session.activeFamily || session.activeFamily.role !== 'owner') {
    throw new AccountError('Only a family owner can send invitations.', 403)
  }
  const email = emailAddress(value)
  await rateLimit(config.db, `invite-user:${session.userId}`, 20, 60 * 60 * 1000)
  await rateLimit(config.db, `invite-email:${email}`, 6, 60 * 60 * 1000)
  await sendLink(env, config, email, session.activeFamily.id, session.activeFamily.name)
}

export async function deleteSession(db, session) {
  await db.prepare('DELETE FROM family_sessions WHERE token_hash = ?').bind(session.tokenHash).run()
}
