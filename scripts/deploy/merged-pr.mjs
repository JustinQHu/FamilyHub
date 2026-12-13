import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

export function isMergedPullRequest(pages, sha) {
  if (!Array.isArray(pages) || !pages.every(Array.isArray) || !/^[a-f0-9]{40}$/.test(sha)) {
    throw new Error('Invalid pull request lookup')
  }
  const pulls = pages.flat()
  if (pulls.some(pr => !pr || typeof pr.state !== 'string' || typeof pr.base?.ref !== 'string' ||
      !(typeof pr.merged_at === 'string' || pr.merged_at === null) ||
      !(typeof pr.merge_commit_sha === 'string' || pr.merge_commit_sha === null))) {
    throw new Error('Invalid pull request lookup')
  }
  return pulls.some(pr =>
    pr.state === 'closed' && pr.merged_at && pr.base.ref === 'main' && pr.merge_commit_sha === sha
  )
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const pages = JSON.parse(await readFile(process.argv[2], 'utf8'))
  console.log(isMergedPullRequest(pages, process.argv[3]))
}
