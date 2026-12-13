import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, writeFileSync, chmodSync, readdirSync, readFileSync, unlinkSync, rmdirSync, existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const script = fileURLToPath(new URL('../../scripts/deploy/backup.sh', import.meta.url))

function fixture(t) {
  const directory = mkdtempSync(join(tmpdir(), 'familyhub-backup-test-'))
  const docker = join(directory, 'docker')
  writeFileSync(join(directory, '.env.production'), '')
  writeFileSync(join(directory, 'docker-compose.production.yml'), '')
  writeFileSync(docker, `#!/bin/sh
case "$*" in
  *pg_dump*) test "$FAIL_DUMP" != 1 || exit 1; printf 'fake dump' ;;
  *pg_restore*) test "$FAIL_RESTORE" != 1 || exit 1; grep -q 'fake dump' ;;
  *"volume ls"*) printf '%s' "$EXISTING_VOLUME" ;;
  *) exit 1 ;;
esac
`)
  chmodSync(docker, 0o755)
  t.after(() => {
    const backups = join(directory, 'backups')
    if (existsSync(backups)) {
      for (const file of readdirSync(backups)) unlinkSync(join(backups, file))
      rmdirSync(backups)
    }
    for (const file of readdirSync(directory)) unlinkSync(join(directory, file))
    rmdirSync(directory)
  })
  return directory
}

function run(directory, extra = {}) {
  return spawnSync('bash', [script, directory], {
    encoding: 'utf8',
    env: { ...process.env, PATH: `${directory}:${process.env.PATH}`, BOOTSTRAP: 'false',
      BACKUP_NAME: '123-1', IMAGE_TAG: 'sha', ...extra }
  })
}

test('writes a verified backup and removes partial backups on failure', t => {
  const directory = fixture(t)
  assert.equal(run(directory).status, 0)
  assert.equal(readFileSync(join(directory, 'backups', 'familyhub-123-1.dump'), 'utf8'), 'fake dump')
  assert.notEqual(run(directory, { FAIL_RESTORE: '1', BACKUP_NAME: 'failure' }).status, 0)
  assert.deepEqual(readdirSync(join(directory, 'backups')), ['familyhub-123-1.dump'])
})

test('bootstrap refuses an existing Compose file or default volume', t => {
  const directory = fixture(t)
  assert.notEqual(run(directory, { BOOTSTRAP: 'true' }).status, 0)
  unlinkSync(join(directory, 'docker-compose.production.yml'))
  assert.notEqual(run(directory, { BOOTSTRAP: 'true', EXISTING_VOLUME: 'familyhub_postgres_data' }).status, 0)
  assert.equal(run(directory, { BOOTSTRAP: 'true' }).status, 0)
})
