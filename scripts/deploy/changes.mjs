import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

export function classifyChanges(files) {
  let backend = false
  let spa = false
  for (const file of files) {
    if (file.endsWith('.md') || file.startsWith('docs/')) continue
    if (file.startsWith('src/backend/') || file.startsWith('tests/backend/') ||
        file === 'pytest.ini' || file === '.github/workflows/deploy-backend.yml') {
      backend = true
    } else if (file.startsWith('src/spa/') || file.startsWith('tests/spa/') ||
        file.startsWith('functions/') || file.startsWith('public/') ||
        ['wrangler.jsonc', 'package.json', 'package-lock.json', '.nvmrc',
          '.github/workflows/deploy-cloudflare-workers.yml'].includes(file)) {
      spa = true
    } else {
      backend = true
      spa = true
    }
  }
  return { backend, spa }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const paths = (await readFile(process.argv[2], 'utf8')).split('\0').filter(Boolean)
  const result = classifyChanges(paths)
  console.log(`backend=${result.backend}\nspa=${result.spa}`)
}
