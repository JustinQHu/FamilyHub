import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { validateOrigin, verifyDeployment } from '../../scripts/deploy/piv.mjs'

const sha = 'a'.repeat(40)

async function serverFor(handler) {
  const server = createServer(handler)
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
  return { server, url: `http://127.0.0.1:${server.address().port}` }
}

function respond(res, status, contentType, body) {
  res.writeHead(status, { 'content-type': contentType })
  res.end(body)
}

test('backend verification checks health and API-key enforcement', async t => {
  const { server, url } = await serverFor((req, res) => {
    if (req.url === '/api/health') respond(res, 200, 'application/json', '{"status":"ok"}')
    else respond(res, 401, 'application/json', '{"detail":"Invalid backend credentials."}')
  })
  t.after(() => server.close())
  await verifyDeployment('backend', url)
})

test('SPA verification checks deployed revision, assets, routes and backend proxy', async t => {
  let version = sha
  let accountStatus = 401
  const { server, url } = await serverFor((req, res) => {
    if (req.url === '/api/health') respond(res, 200, 'application/json', '{"status":"ok"}')
    else if (req.url === '/api/account') respond(res, accountStatus, 'application/json', '{"detail":"Not authenticated"}')
    else if (req.url === '/build-info.json') respond(res, 200, 'application/json', JSON.stringify({ sha: version }))
    else if (req.url === '/assets/app.js') respond(res, 200, 'text/javascript', 'console.log("app")')
    else respond(res, 200, 'text/html', '<div id="app"></div><script src="/assets/app.js"></script>')
  })
  t.after(() => server.close())
  await verifyDeployment('spa', url, sha)
  version = 'b'.repeat(40)
  await assert.rejects(verifyDeployment('spa', url, sha), /different revision/)
  version = sha
  accountStatus = 503
  await assert.rejects(verifyDeployment('spa', url, sha), /Unexpected HTTP status/)
})

test('PIV rejects unsafe or incorrectly configured origins', () => {
  assert.throws(() => validateOrigin('http://example.com'), /HTTPS origin/)
  assert.throws(() => validateOrigin('https://user:password@example.com'), /HTTPS origin/)
  assert.throws(() => validateOrigin('https://example.com/some/path'), /HTTPS origin/)
})
