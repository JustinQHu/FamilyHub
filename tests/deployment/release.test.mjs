import test from 'node:test'
import assert from 'node:assert/strict'
import { chmodSync, mkdtempSync, readFileSync, readdirSync, rmdirSync, unlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const script = fileURLToPath(new URL('../../scripts/deploy/release.sh', import.meta.url))
const sha = 'a'.repeat(40)

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), 'familyhub-release-test-'))
  const gh = join(dir, 'gh')
  const git = join(dir, 'git')
  writeFileSync(gh, `#!/bin/sh
echo "gh $*" >> "$CALLS"
case "$*" in
  *releases/tags*) case "$SCENARIO" in existing) exit 0 ;; error) echo 'HTTP 500' >&2; exit 1 ;; *) echo 'HTTP 404' >&2; exit 1 ;; esac ;;
  *commits/*) echo "\${REMOTE_SHA:-$DEPLOY_SHA}" ;;
  "release create"*) exit 0 ;;
  *) exit 1 ;;
esac
`)
  writeFileSync(git, `#!/bin/sh
echo "git $*" >> "$CALLS"
case "$1" in
  show-ref) test "$SCENARIO" = tag ;;
  rev-list) echo "\${TAG_SHA:-$DEPLOY_SHA}" ;;
  tag|push) exit 0 ;;
  *) exit 1 ;;
esac
`)
  chmodSync(gh, 0o755)
  chmodSync(git, 0o755)
  t.after(() => {
    for (const file of readdirSync(dir)) unlinkSync(join(dir, file))
    rmdirSync(dir)
  })
  return dir
}

function run(dir, extra = {}) {
  const calls = join(dir, 'calls')
  const result = spawnSync('bash', [script], { encoding: 'utf8', env: {
    ...process.env, PATH: `${dir}:${process.env.PATH}`, RUNNER_TEMP: dir, CALLS: calls,
    GH_REPO: 'owner/repo', APP_VERSION: '1.2.0', DEPLOY_SHA: sha, ...extra
  } })
  return { result, calls: readFileSync(calls, 'utf8') }
}

test('creates a tag for the deployed commit before creating a verified release', t => {
  const { result, calls } = run(fixture(t))
  assert.equal(result.status, 0, result.stderr)
  assert.match(calls, new RegExp(`git tag 1\\.2\\.0 ${sha}`))
  assert.match(calls, /git push origin refs\/tags\/1\.2\.0/)
  assert.match(calls, /gh release create 1\.2\.0 --verify-tag/)
})

test('skips an existing release and fails closed on API or tag mismatch', t => {
  const dir = fixture(t)
  const existing = run(dir, { SCENARIO: 'existing' })
  assert.equal(existing.result.status, 0)
  assert.doesNotMatch(existing.calls, /release create/)
  writeFileSync(join(dir, 'calls'), '')
  const error = run(dir, { SCENARIO: 'error' })
  assert.notEqual(error.result.status, 0)
  assert.doesNotMatch(error.calls, /git tag|release create/)
  writeFileSync(join(dir, 'calls'), '')
  const mismatch = run(dir, { SCENARIO: 'tag', TAG_SHA: 'b'.repeat(40) })
  assert.notEqual(mismatch.result.status, 0)
  assert.doesNotMatch(mismatch.calls, /release create/)
})
