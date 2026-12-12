import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { after, before, beforeEach, test } from 'node:test'
import { getPlatformProxy } from 'wrangler'
import { loadPlannerState, savePlannerState } from '../functions/_lib/d1-planner.js'
import { onRequestGet, onRequestPut } from '../functions/api/planner.js'
import { familyPlannerImportSql, parseD1Export, plannerImportSql, verifyD1Backup } from '../scripts/planner-backup.js'

let proxy
let env
const state = {
  version: 1,
  pendingItems: [{ name: "Grandma's picnic", count: 2 }],
  completedItems: [{ name: 'Museum', count: 3 }],
  selectedItem: "Grandma's picnic",
  updatedAt: '2026-12-03T12:00:00.000Z'
}

before(async () => {
  proxy = await getPlatformProxy({ configPath: 'tests/fixtures/wrangler.d1.jsonc', persist: false })
  env = proxy.env
  await env.DB.prepare(await readFile(new URL('../migrations/0001_planner_state.sql', import.meta.url), 'utf8')).run()
})

after(async () => {
  if (proxy) await proxy.dispose()
})

beforeEach(async () => {
  await env.DB.exec('DELETE FROM planner_state')
})

test('D1 requires a binding and an explicit initial import', async () => {
  await assert.rejects(loadPlannerState({}), /D1 database is not configured/)
  await assert.rejects(loadPlannerState(env), /not initialized/)
  const response = await onRequestGet({ env })
  assert.equal(response.status, 502)
  assert.match((await response.json()).error, /not initialized/)
  const invalidBackend = await onRequestGet({ env: { ...env, PLANNER_STORAGE: 'unknown' } })
  assert.equal(invalidBackend.status, 502)
  assert.match((await invalidBackend.json()).error, /backend is not configured correctly/)
})

test('a planner with a null imported revision can be updated', async () => {
  await env.DB.exec(plannerImportSql({ ...state, updatedAt: null }))
  const saved = await savePlannerState(env, state, null)
  assert.equal(saved.conflict, false)
  assert.ok(saved.state.updatedAt)
})

test('imported data can be loaded and concurrent stale writes cannot overwrite each other', async () => {
  await env.DB.exec(plannerImportSql(state))
  assert.deepEqual((await loadPlannerState(env)).state, state)
  const change = name => ({
    pendingItems: [{ name, count: 0 }],
    completedItems: state.completedItems,
    selectedItem: name,
    expectedUpdatedAt: state.updatedAt
  })
  const request = body => new Request('https://familyhub.example/api/planner', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  })
  const responses = await Promise.all([
    onRequestPut({ env, request: request(change('Park')) }),
    onRequestPut({ env, request: request(change('Library')) })
  ])
  assert.deepEqual(responses.map(response => response.status).sort(), [200, 409])
  const current = (await loadPlannerState(env)).state
  assert.ok(['Park', 'Library'].includes(current.selectedItem))
  assert.ok(Date.parse(current.updatedAt) > Date.parse(state.updatedAt))
  assert.equal((await onRequestGet({ env })).status, 200)
  const stale = await savePlannerState(env, change('Other'), state.updatedAt)
  assert.equal(stale.conflict, true)
  assert.deepEqual(stale.state, current)
})

test('verified backups restore the exact planner into an empty D1 database', async () => {
  await env.DB.exec(plannerImportSql(state))
  const exported = await env.DB.prepare('SELECT state_json, updated_at FROM planner_state WHERE id = 1').all()
  const backup = parseD1Export([exported])
  assert.deepEqual(backup, state)
  verifyD1Backup([exported], backup)
  await assert.rejects(env.DB.exec(plannerImportSql(backup)))
  assert.deepEqual((await loadPlannerState(env)).state, state)

  const restore = await getPlatformProxy({ configPath: 'tests/fixtures/wrangler.d1.jsonc', persist: false })
  try {
    await restore.env.DB.prepare(await readFile(new URL('../migrations/0001_planner_state.sql', import.meta.url), 'utf8')).run()
    await restore.env.DB.exec(plannerImportSql(backup))
    assert.deepEqual((await loadPlannerState(restore.env)).state, state)
  } finally {
    await restore.dispose()
  }
})

test('invalid backups and inconsistent revisions are rejected', async () => {
  assert.throws(() => plannerImportSql({ ...state, pendingItems: [{ name: '', count: 0 }] }), /invalid activity/)
  assert.throws(() => parseD1Export([{ success: true, results: [] }]), /exactly one planner row/)
  assert.throws(() => parseD1Export([{
    success: true,
    results: [{ state_json: JSON.stringify(state), updated_at: null }]
  }]), /inconsistent revision/)
  assert.throws(() => verifyD1Backup([{
    success: true,
    results: [{ state_json: JSON.stringify(state), updated_at: state.updatedAt }]
  }], { ...state, completedItems: [] }), /does not match/)
})

test('family import restores an empty planner but refuses to overwrite a modified one', async () => {
  const tenant = await getPlatformProxy({ configPath: 'tests/fixtures/wrangler.d1.jsonc', persist: false })
  try {
    const schema = await readFile(new URL('../migrations/0002_accounts_and_families.sql', import.meta.url), 'utf8')
    for (const statement of schema.split(';').map(part => part.trim()).filter(Boolean)) {
      await tenant.env.DB.prepare(statement).run()
    }
    const familyId = '00000000-0000-4000-8000-000000000001'
    await tenant.env.DB.prepare('INSERT INTO families (id, name, created_at) VALUES (?, ?, ?)')
      .bind(familyId, 'Test family', 1).run()
    const empty = { version: 1, pendingItems: [], completedItems: [], selectedItem: null, updatedAt: null }
    await tenant.env.DB.prepare('INSERT INTO family_planners (family_id, state_json, updated_at) VALUES (?, ?, NULL)')
      .bind(familyId, JSON.stringify(empty)).run()
    await tenant.env.DB.prepare(familyPlannerImportSql(state, familyId)).run()
    const query = () => tenant.env.DB.prepare('SELECT state_json, updated_at FROM family_planners WHERE family_id = ?')
      .bind(familyId).all()
    verifyD1Backup([await query()], state)
    await assert.rejects(tenant.env.DB.prepare(familyPlannerImportSql({ ...state, completedItems: [] }, familyId)).run())
    verifyD1Backup([await query()], state)
    assert.throws(() => familyPlannerImportSql(state, "bad'id"), /UUID/)
  } finally {
    await tenant.dispose()
  }
})
