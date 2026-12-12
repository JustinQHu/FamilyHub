import assert from 'node:assert/strict'
import test from 'node:test'
import {
  discussionBody,
  EMPTY_PLANNER_STATE,
  parseDiscussionState,
  validatePlannerState
} from '../functions/_lib/planner-state.js'

test('Discussion state round-trips pending and completed activity counts', () => {
  const state = {
    version: 1,
    pendingItems: [{ name: 'Picnic', count: 2 }],
    completedItems: [{ name: 'Museum', count: 3 }],
    selectedItem: 'Picnic',
    updatedAt: '2026-12-03T12:00:00.000Z'
  }

  assert.deepEqual(parseDiscussionState(discussionBody(state)), state)
})

test('an empty Discussion starts with empty planner state', () => {
  assert.deepEqual(parseDiscussionState(''), EMPTY_PLANNER_STATE)
})

test('planner data from before the FamilyHub rename remains readable', () => {
  const legacyBody = `FamilyPlanner shared data\n\n\`\`\`json\n${JSON.stringify(EMPTY_PLANNER_STATE)}\n\`\`\``
  assert.deepEqual(parseDiscussionState(legacyBody), EMPTY_PLANNER_STATE)
})

test('planner data saved before spinner persistence loads with no selection', () => {
  const legacyState = {
    version: 1,
    pendingItems: [{ name: 'Picnic', count: 0 }],
    completedItems: [],
    updatedAt: null
  }

  assert.equal(parseDiscussionState(discussionBody(legacyState)).selectedItem, null)
})

test('invalid saved activity data is rejected rather than overwritten', () => {
  assert.throws(() => parseDiscussionState('Existing notes without planner data'), /no FamilyHub JSON block.*existing content is not overwritten/)
  assert.throws(() => parseDiscussionState('```json\n{bad json}\n```'), /malformed/)
  assert.throws(() => parseDiscussionState('```json\n{"todoItems":["Picnic"],"waitItems":[]}\n```'), /new Discussion title/)
  assert.throws(() => validatePlannerState({
    version: 1,
    pendingItems: [{ name: 'Picnic', count: -1 }],
    completedItems: [],
    updatedAt: null
  }), /invalid activity/)
  assert.throws(() => validatePlannerState({
    version: 1,
    pendingItems: [{ name: 'Picnic', count: 0 }],
    completedItems: [],
    selectedItem: 'Museum',
    updatedAt: null
  }), /selected spinner activity must match a pending activity/)
})
