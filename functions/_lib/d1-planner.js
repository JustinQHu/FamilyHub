import { validatePlannerState } from './planner-state.js'

function database(env) {
  if (!env.DB || typeof env.DB.prepare !== 'function') {
    throw new Error('The planner D1 database is not configured.')
  }
  return env.DB
}

function parseRow(row) {
  if (!row) {
    throw new Error('The planner D1 database is not initialized. Import a verified backup before enabling D1.')
  }
  let state
  try {
    state = validatePlannerState(JSON.parse(row.state_json))
  } catch (cause) {
    throw new Error('The planner D1 database contains invalid data.', { cause })
  }
  if (state.updatedAt !== row.updated_at) {
    throw new Error('The planner D1 database has inconsistent revision data.')
  }
  return state
}

export async function loadPlannerState(env) {
  const row = await database(env).prepare(
    'SELECT state_json, updated_at FROM planner_state WHERE id = 1'
  ).first()
  return { state: parseRow(row) }
}

export async function savePlannerState(env, input, expectedUpdatedAt) {
  const submittedState = validatePlannerState({
    version: 1,
    pendingItems: input.pendingItems,
    completedItems: input.completedItems,
    selectedItem: input.selectedItem ?? null,
    updatedAt: null
  })
  const { state: currentState } = await loadPlannerState(env)
  if (currentState.updatedAt !== expectedUpdatedAt) {
    return { conflict: true, state: currentState }
  }

  const nextState = {
    ...submittedState,
    updatedAt: new Date(Math.max(
      Date.now(),
      (currentState.updatedAt ? Date.parse(currentState.updatedAt) : 0) + 1
    )).toISOString()
  }
  const row = await database(env).prepare(
    'UPDATE planner_state SET state_json = ?, updated_at = ? WHERE id = 1 AND updated_at IS ? RETURNING state_json, updated_at'
  ).bind(JSON.stringify(nextState), nextState.updatedAt, expectedUpdatedAt).first()

  if (!row) return { conflict: true, state: (await loadPlannerState(env)).state }
  return { conflict: false, state: parseRow(row) }
}
