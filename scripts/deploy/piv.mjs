import { pathToFileURL } from 'node:url'

export function validateOrigin(value) {
  const url = new URL(value)
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)
  if ((url.protocol !== 'https:' && !(local && url.protocol === 'http:')) ||
      url.username || url.password || url.pathname !== '/' || url.search || url.hash) {
    throw new Error('PIV URL must be an HTTPS origin without credentials or a path')
  }
  return url.origin
}

async function request(origin, path) {
  return fetch(new URL(path, origin), {
    redirect: 'error',
    signal: AbortSignal.timeout(10000),
    headers: { 'Cache-Control': 'no-cache' }
  })
}

async function json(response, expectedStatus) {
  if (response.status !== expectedStatus) throw new Error(`Unexpected HTTP status: ${response.status}`)
  return response.json()
}

export async function verifyDeployment(mode, url, expectedSha) {
  const origin = validateOrigin(url)
  const health = await json(await request(origin, '/api/health'), 200)
  if (health.status !== 'ok') throw new Error('Backend health response is invalid')

  if (mode === 'backend') {
    const account = await json(await request(origin, '/api/account'), 401)
    if (account.detail !== 'Invalid backend credentials.') throw new Error('Backend API-key protection check failed')
  } else if (mode === 'spa') {
    if (!/^[a-f0-9]{40}$/.test(expectedSha || '')) throw new Error('Expected deployment SHA is invalid')
    const build = await json(await request(origin, '/build-info.json'), 200)
    if (build.sha !== expectedSha) throw new Error('Worker is serving a different revision')
    for (const path of ['/', '/login']) {
      const response = await request(origin, path)
      if (response.status !== 200 || !response.headers.get('content-type')?.includes('text/html')) {
        throw new Error(`SPA route ${path} failed`)
      }
      const html = await response.text()
      const asset = html.match(/<script[^>]+src="([^"]+\.js)"/)?.[1]
      if (!html.includes('<div id="app"></div>') || !asset) throw new Error(`SPA route ${path} returned invalid HTML`)
      const assetUrl = new URL(asset, origin)
      if (assetUrl.origin !== origin) throw new Error('SPA asset is not same-origin')
      const assetResponse = await request(origin, assetUrl.pathname)
      if (assetResponse.status !== 200 || !assetResponse.headers.get('content-type')?.includes('javascript') ||
          !(await assetResponse.text()).trim()) throw new Error('SPA JavaScript asset failed')
    }
    const account = await json(await request(origin, '/api/account'), 401)
    if (account.detail !== 'Not authenticated') throw new Error('Worker-to-backend authentication check failed')
  } else {
    throw new Error('Unknown PIV mode')
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const mode = process.argv[2]
  const url = process.env.PIV_URL
  validateOrigin(url)
  if (mode !== 'validate') {
    let lastError
    for (let attempt = 1; attempt <= 6; attempt++) {
      try {
        await verifyDeployment(mode, url, process.env.EXPECTED_SHA)
        console.log(`${mode} post-deployment verification passed`)
        lastError = null
        break
      } catch (error) {
        lastError = error
        console.error(`PIV attempt ${attempt} failed: ${error.message}`)
        if (attempt < 6) await new Promise(resolve => setTimeout(resolve, 5000))
      }
    }
    if (lastError) process.exitCode = 1
  }
}
