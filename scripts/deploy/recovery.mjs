import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

export function deploymentBaseline(automaticRuns, manualRuns, previousJobs) {
  if (!Array.isArray(automaticRuns) || !Array.isArray(manualRuns) || !Array.isArray(previousJobs)) {
    throw new Error('Invalid workflow history')
  }
  if (manualRuns.some(run => run.status !== 'completed')) {
    throw new Error('A manual production deployment is still running or queued')
  }
  const latest = [...automaticRuns].sort((a, b) => b.updated_at.localeCompare(a.updated_at))[0]
  if (!latest || latest.conclusion !== 'success') return null
  const detection = previousJobs.find(job => job.name === 'Determine deployment targets')
  if (!detection || detection.conclusion !== 'success') return null
  if (!/^[a-f0-9]{40}$/.test(latest.head_sha) || !latest.updated_at) {
    throw new Error('Invalid automatic deployment history')
  }
  if (manualRuns.some(run => !run.updated_at || run.updated_at > latest.updated_at)) return null
  return latest.head_sha
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const results = await Promise.all(process.argv.slice(2).map(async file => JSON.parse(await readFile(file, 'utf8'))))
  if (results.length !== 4 || results.some(result => !Array.isArray(result))) throw new Error('Invalid workflow history')
  const baseline = deploymentBaseline(results[0], [...results[1], ...results[2]], results[3])
  console.log(baseline || 'recover')
}
