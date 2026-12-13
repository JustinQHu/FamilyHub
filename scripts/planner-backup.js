import { writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { loadExistingPlannerState } from '../functions/_lib/github-discussion.js'

async function writeNewFile(path, contents) {
  await writeFile(path, contents, { flag: 'wx', mode: 0o600 })
}

async function main(args) {
  const [command, input, ...extra] = args
  if (command !== 'export-github' || !input || extra.length) {
    throw new Error('Usage: planner-backup.js export-github BACKUP.json')
  }

  const { state } = await loadExistingPlannerState(process.env)
  await writeNewFile(input, `${JSON.stringify(state, null, 2)}\n`)
  console.log('Verified GitHub planner backup written.')
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  main(process.argv.slice(2)).catch(error => {
    console.error(error instanceof Error ? error.message : 'Planner backup failed.')
    process.exitCode = 1
  })
}
