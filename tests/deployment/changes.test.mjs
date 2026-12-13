import test from 'node:test'
import assert from 'node:assert/strict'
import { classifyChanges } from '../../scripts/deploy/changes.mjs'
import { deploymentBaseline } from '../../scripts/deploy/recovery.mjs'
import { isMergedPullRequest } from '../../scripts/deploy/merged-pr.mjs'

test('only accepts the merge commit of a PR merged into main', () => {
  const sha = 'a'.repeat(40)
  const merged = { state: 'closed', merged_at: '2026-01-01T00:00:00Z', base: { ref: 'main' }, merge_commit_sha: sha }
  assert.equal(isMergedPullRequest([[], [merged]], sha), true)
  assert.equal(isMergedPullRequest([[]], sha), false)
  assert.equal(isMergedPullRequest([[{ ...merged, state: 'open' }]], sha), false)
  assert.equal(isMergedPullRequest([[{ ...merged, merged_at: null }]], sha), false)
  assert.equal(isMergedPullRequest([[{ ...merged, base: { ref: 'other' } }]], sha), false)
  assert.equal(isMergedPullRequest([[{ ...merged, merge_commit_sha: 'b'.repeat(40) }]], sha), false)
  assert.throws(() => isMergedPullRequest({}, sha), /Invalid pull request lookup/)
  assert.throws(() => isMergedPullRequest([[{}]], sha), /Invalid pull request lookup/)
})

test('selects backend, SPA, both, or neither based on changes', () => {
  assert.deepEqual(classifyChanges(['src/backend/app/main.py']), { backend: true, spa: false })
  assert.deepEqual(classifyChanges(['functions/_middleware.js']), { backend: false, spa: true })
  assert.deepEqual(classifyChanges(['APP_VERSION']), { backend: true, spa: true })
  assert.deepEqual(classifyChanges(['README.md', 'docs/guide.md']), { backend: false, spa: false })
  assert.deepEqual(classifyChanges(['unknown-config']), { backend: true, spa: true })
})

test('handles paths on both sides of a rename', () => {
  assert.deepEqual(classifyChanges(['src/spa/app.js', 'src/backend/app.js']), { backend: true, spa: true })
})

test('recovers both deployments after failures or manual deployments', () => {
  const previous = { head_sha: 'a'.repeat(40), conclusion: 'success', updated_at: '2026-01-02T00:00:00Z' }
  const jobs = [{ name: 'Determine deployment targets', conclusion: 'success' }]
  assert.equal(deploymentBaseline([previous], [], jobs), previous.head_sha)
  assert.equal(deploymentBaseline([], [], []), null)
  assert.equal(deploymentBaseline([{ ...previous, conclusion: 'failure' }], [], jobs), null)
  assert.equal(deploymentBaseline([previous], [], [{ ...jobs[0], conclusion: 'skipped' }]), null)
  assert.equal(deploymentBaseline([previous], [{ status: 'completed', updated_at: '2026-01-03T00:00:00Z' }], jobs), null)
  assert.throws(() => deploymentBaseline([previous], [{ status: 'in_progress' }], jobs), /manual production deployment/)
})
