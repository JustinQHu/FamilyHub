import { errorMessage, jsonResponse } from '../_lib/http.js'
import { isPlannerPersistenceEnabled } from '../_lib/feature-flags.js'
import * as github from '../_lib/github-discussion.js'
import * as d1 from '../_lib/d1-planner.js'
import { accountDatabase, isAccountMode } from '../_lib/accounts.js'

function plannerStorage(env) {
  const backend = env.PLANNER_STORAGE ?? 'github'
  if (backend === 'github') return github
  if (backend === 'd1') return d1
  throw new Error('The planner storage backend is not configured correctly.')
}

function persistenceDisabledResponse() {
  return jsonResponse({ error: 'Planner persistence is disabled by feature configuration.' }, 503)
}

function activeFamily(context) {
  const family = context.data?.account?.activeFamily
  if (!family) return null
  if (context.request.headers.get('X-Family-ID') !== family.id) return null
  return family
}

export async function onRequestGet(context) {
  const { env } = context
  if (!isPlannerPersistenceEnabled()) return persistenceDisabledResponse()

  try {
    if (isAccountMode(env)) {
      const family = activeFamily(context)
      if (!family) return jsonResponse({ error: 'The active family changed. Reload to continue.', conflict: true }, 409)
      const result = await d1.loadFamilyPlannerState(accountDatabase(env), family.id)
      return jsonResponse({ state: result.state })
    }
    const result = await plannerStorage(env).loadPlannerState(env)
    return jsonResponse({ state: result.state })
  } catch (error) {
    return jsonResponse({ error: `Could not load planner data: ${errorMessage(error)}` }, 502)
  }
}

export async function onRequestPut(context) {
  const { request, env } = context
  if (!isPlannerPersistenceEnabled()) return persistenceDisabledResponse()

  if (!request.headers.get('Content-Type')?.toLowerCase().startsWith('application/json')) {
    return jsonResponse({ error: 'Expected a JSON planner update.' }, 415)
  }

  const body = await request.text()
  if (new TextEncoder().encode(body).length > 60000) {
    return jsonResponse({ error: 'Planner update is too large.' }, 413)
  }

  let input
  try {
    input = JSON.parse(body)
  } catch {
    return jsonResponse({ error: 'Planner update was not valid JSON.' }, 400)
  }

  if (
    !input
    || typeof input !== 'object'
    || (input.expectedUpdatedAt !== null && typeof input.expectedUpdatedAt !== 'string')
  ) {
    return jsonResponse({ error: 'Planner update has an invalid format.' }, 400)
  }

  try {
    let result
    if (isAccountMode(env)) {
      const family = activeFamily(context)
      if (!family) return jsonResponse({ error: 'The active family changed. Reload to continue.', conflict: true }, 409)
      result = await d1.saveFamilyPlannerState(accountDatabase(env), family.id, input, input.expectedUpdatedAt)
    } else {
      result = await plannerStorage(env).savePlannerState(env, input, input.expectedUpdatedAt)
    }
    if (result.conflict) {
      return jsonResponse({
        error: 'Planner data changed in another session. Reload the latest shared data before saving again.',
        conflict: true,
        state: result.state
      }, 409)
    }
    return jsonResponse({ state: result.state })
  } catch (error) {
    const message = errorMessage(error)
    const status = /invalid|duplicate|unsupported|no more than|too large/i.test(message) ? 400 : 502
    return jsonResponse({ error: `Could not save planner data: ${message}` }, status)
  }
}
