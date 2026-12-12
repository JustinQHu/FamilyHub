import { readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { loadExistingPlannerState } from '../functions/_lib/github-discussion.js'
import { EMPTY_PLANNER_STATE, validatePlannerState } from '../functions/_lib/planner-state.js'

const quote = value => `'${value.replaceAll("'", "''")}'`

export function parseD1Export(value) {
  const rows = value?.[0]?.results
  if (!Array.isArray(value) || value.length !== 1 || value[0].success !== true ||
      !Array.isArray(rows) || rows.length !== 1 ||
      typeof rows[0].state_json !== 'string') {
    throw new Error('D1 export must contain exactly one planner row.')
  }
  const state = validatePlannerState(JSON.parse(rows[0].state_json))
  if (state.updatedAt !== rows[0].updated_at) {
    throw new Error('D1 export has inconsistent revision data.')
  }
  return state
}

export function plannerImportSql(value) {
  const state = validatePlannerState(value)
  const updatedAt = state.updatedAt === null ? 'NULL' : quote(state.updatedAt)
  return `INSERT INTO planner_state (id, state_json, updated_at) VALUES (1, ${quote(JSON.stringify(state))}, ${updatedAt});\n`
}

export function familyPlannerImportSql(value, familyId) {
  const state = validatePlannerState(value)
  if (typeof familyId !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(familyId)) {
    throw new Error('Family ID must be a UUID.')
  }
  const updatedAt = state.updatedAt === null ? 'NULL' : quote(state.updatedAt)
  return `INSERT INTO family_planners (family_id, state_json, updated_at) VALUES (${quote(familyId)}, ${quote(JSON.stringify(state))}, ${updatedAt}) ON CONFLICT(family_id) DO UPDATE SET state_json = CASE WHEN family_planners.state_json = ${quote(JSON.stringify(EMPTY_PLANNER_STATE))} AND family_planners.updated_at IS NULL THEN excluded.state_json ELSE NULL END, updated_at = excluded.updated_at;\n`
}

export function verifyD1Backup(result, backup) {
  const actual = parseD1Export(result)
  const expected = validatePlannerState(backup)
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error('D1 planner data does not match the backup.')
  }
}

async function writeNewFile(path, contents) {
  await writeFile(path, contents, { flag: 'wx', mode: 0o600 })
}

async function main(args) {
  const [command, input, output, ...extra] = args
  const singleArgument = ['export-github', 'prepare-empty'].includes(command)
  const familyImport = command === 'prepare-family-import'
  if ((familyImport ? extra.length !== 1 : extra.length !== 0) || !input || (!singleArgument && !output) ||
      (singleArgument && output) ||
      !['export-github', 'export-d1', 'prepare-import', 'prepare-family-import', 'prepare-empty', 'verify-d1'].includes(command)) {
    throw new Error('Usage: planner-backup.js export-github BACKUP.json | export-d1 D1-RESULT.json BACKUP.json | prepare-import BACKUP.json IMPORT.sql | prepare-family-import BACKUP.json FAMILY_ID IMPORT.sql | prepare-empty IMPORT.sql | verify-d1 D1-RESULT.json BACKUP.json')
  }

  if (command === 'export-github') {
    const { state } = await loadExistingPlannerState(process.env)
    await writeNewFile(input, `${JSON.stringify(state, null, 2)}\n`)
    console.log('Verified GitHub planner backup written.')
  } else if (command === 'export-d1') {
    const state = parseD1Export(JSON.parse(await readFile(input, 'utf8')))
    await writeNewFile(output, `${JSON.stringify(state, null, 2)}\n`)
    console.log('Verified D1 planner backup written.')
  } else if (command === 'prepare-import') {
    const state = JSON.parse(await readFile(input, 'utf8'))
    await writeNewFile(output, plannerImportSql(state))
    console.log('Import SQL written. It will fail rather than overwrite an existing planner.')
  } else if (command === 'prepare-family-import') {
    const state = JSON.parse(await readFile(input, 'utf8'))
    await writeNewFile(extra[0], familyPlannerImportSql(state, output))
    console.log('Family import SQL written. It will fail if the family planner is not empty.')
  } else if (command === 'prepare-empty') {
    await writeNewFile(input, plannerImportSql(EMPTY_PLANNER_STATE))
    console.log('Empty planner SQL written. It will fail rather than overwrite an existing planner.')
  } else {
    verifyD1Backup(JSON.parse(await readFile(input, 'utf8')), JSON.parse(await readFile(output, 'utf8')))
    console.log('D1 planner matches the verified backup.')
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  main(process.argv.slice(2)).catch(error => {
    console.error(error instanceof Error ? error.message : 'Planner backup failed.')
    process.exitCode = 1
  })
}
