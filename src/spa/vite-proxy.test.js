import assert from 'node:assert/strict'
import { createServer as createHttpServer } from 'node:http'
import { once } from 'node:events'
import test from 'node:test'
import { createServer } from 'vite'

test('Vite injects the server-side backend key for API and docs requests', async () => {
  const upstream = createHttpServer((request, response) => {
    response.setHeader('Content-Type', 'application/json')
    response.end(JSON.stringify({ path: request.url, key: request.headers['x-familyhub-api-key'] }))
  })
  upstream.listen(0, '127.0.0.1')
  await once(upstream, 'listening')
  const previousUrl = process.env.BACKEND_URL
  const previousKey = process.env.BACKEND_API_KEY
  process.env.BACKEND_URL = `http://127.0.0.1:${upstream.address().port}`
  process.env.BACKEND_API_KEY = 'vite-test-key'
  let vite
  try {
    vite = await createServer({
      configFile: new URL('./vite.config.js', import.meta.url).pathname,
      server: { host: '127.0.0.1', port: 0 },
      logLevel: 'silent'
    })
    await vite.listen()
    const url = `http://127.0.0.1:${vite.httpServer.address().port}`
    for (const path of ['/api/account', '/docs', '/openapi.json']) {
      const response = await fetch(url + path, { headers: { 'X-FamilyHub-API-Key': 'spoofed' } })
      assert.deepEqual(await response.json(), { path, key: 'vite-test-key' })
    }
    delete process.env.BACKEND_API_KEY
    const response = await fetch(url + '/api/account', { headers: { 'X-FamilyHub-API-Key': 'spoofed' } })
    assert.deepEqual(await response.json(), { path: '/api/account' })
  } finally {
    if (vite) await vite.close()
    upstream.close()
    if (previousUrl === undefined) delete process.env.BACKEND_URL
    else process.env.BACKEND_URL = previousUrl
    if (previousKey === undefined) delete process.env.BACKEND_API_KEY
    else process.env.BACKEND_API_KEY = previousKey
  }
})
