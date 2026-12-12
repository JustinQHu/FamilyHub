import assert from 'node:assert/strict'
import test from 'node:test'
import { isPlannerPersistenceEnabled, isAuthenticationRequired } from '../functions/_lib/feature-flags.js'

test('planner persistence is always enabled in simple mode', () => {
  const env = { DEPLOYMENT_MODE: 'simple' }
  assert.equal(isPlannerPersistenceEnabled(env), true)
})

test('planner persistence is always enabled in full mode', () => {
  const env = { DEPLOYMENT_MODE: 'full' }
  assert.equal(isPlannerPersistenceEnabled(env), true)
})

test('authentication is required in both deployment modes', () => {
  assert.equal(isAuthenticationRequired({ DEPLOYMENT_MODE: 'simple' }), true)
  assert.equal(isAuthenticationRequired({ DEPLOYMENT_MODE: 'full' }), true)
})

