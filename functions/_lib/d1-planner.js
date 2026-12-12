import { validatePlannerState } from './planner-state.js'

function database(env) {
  const db = env.DB ?? env.familyhub
  if (!db || typeof db.prepare !== 'function') {
    throw new Error('The planner D1 database is not configured.')
  }
  return db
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

async function loadFromDatabase(db, familyId) {
  const query = familyId
    ? db.prepare('SELECT state_json, updated_at FROM family_planners WHERE family_id = ?').bind(familyId)
    : db.prepare('SELECT state_json, updated_at FROM planner_state WHERE id = 1')
  const row = await query.first()
  return { state: parseRow(row) }
}

async function saveToDatabase(db, familyId, input, expectedUpdatedAt) {
  const submittedState = validatePlannerState({
    version: 1,
    pendingItems: input.pendingItems,
    completedItems: input.completedItems,
    selectedItem: input.selectedItem ?? null,
    updatedAt: null
  })
  const { state: currentState } = await loadFromDatabase(db, familyId)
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
  const query = familyId
    ? db.prepare('UPDATE family_planners SET state_json = ?, updated_at = ? WHERE family_id = ? AND updated_at IS ? RETURNING state_json, updated_at')
      .bind(JSON.stringify(nextState), nextState.updatedAt, familyId, expectedUpdatedAt)
    : db.prepare('UPDATE planner_state SET state_json = ?, updated_at = ? WHERE id = 1 AND updated_at IS ? RETURNING state_json, updated_at')
      .bind(JSON.stringify(nextState), nextState.updatedAt, expectedUpdatedAt)
  const row = await query.first()

  if (!row) return { conflict: true, state: (await loadFromDatabase(db, familyId)).state }
  return { conflict: false, state: parseRow(row) }
}

export const loadPlannerState = async (env) => loadFromDatabase(database(env), null)
export const savePlannerState = async (env, input, expectedUpdatedAt) => saveToDatabase(database(env), null, input, expectedUpdatedAt)
export const loadFamilyPlannerState = (db, familyId) => loadFromDatabase(db, familyId)
export const saveFamilyPlannerState = (db, familyId, input, expectedUpdatedAt) => saveToDatabase(db, familyId, input, expectedUpdatedAt)
