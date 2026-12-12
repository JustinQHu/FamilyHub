import assert from 'node:assert/strict'
import test from 'node:test'
import {
  FEATURE_FLAGS,
  isPlannerPersistenceEnabled
} from '../functions/_lib/feature-flags.js'

test('both features are enabled by default to preserve current behavior', () => {
  assert.equal(FEATURE_FLAGS.passcodeProtectionEnabled, true)
  assert.equal(FEATURE_FLAGS.plannerPersistenceEnabled, true)
  assert.equal(isPlannerPersistenceEnabled(), true)
})

test('planner persistence cannot be enabled without passcode protection', () => {
  assert.equal(isPlannerPersistenceEnabled({
    passcodeProtectionEnabled: false,
    plannerPersistenceEnabled: true
  }), false)
  assert.equal(isPlannerPersistenceEnabled({
    passcodeProtectionEnabled: true,
    plannerPersistenceEnabled: false
  }), false)
})
