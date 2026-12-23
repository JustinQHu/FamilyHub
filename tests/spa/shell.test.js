import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import { pathToFileURL } from 'node:url'
import en from '../../src/spa/services/locales/en.js'
import zh from '../../src/spa/services/locales/zh.js'

const spaRoot = new URL('../../src/spa/', import.meta.url)
const require = createRequire(new URL('package.json', spaRoot))
const { parse } = require('@vue/compiler-sfc')
const { createSSRApp } = require('vue')
const { renderToString } = require('@vue/server-renderer')

test('version indicator displays the release version accessibly in both locales', async () => {
  const source = await readFile(new URL('App.vue', spaRoot), 'utf8')
  const version = (await readFile(new URL('../../APP_VERSION', spaRoot), 'utf8')).trim()
  const { descriptor } = parse(source)
  const template = descriptor.template.content.match(/<div class="system-version"[\s\S]*?<\/div>/)?.[0]
  assert.ok(template)

  for (const [locale, mode] of [[en, 'accounts'], [zh, 'legacy']]) {
    const app = createSSRApp({
      template,
      setup: () => ({
        mode,
        appVersion: version,
        t: (key, values) => locale[key].replace('{version}', values.version)
      })
    })
    const html = await renderToString(app)
    assert.ok(html.includes(`aria-label="${locale['nav.version'].replace('{version}', version)}"`))
    assert.ok(html.includes(`v${version}`))
    assert.match(html, /tabindex="0"/)
  }
})

test('Vite serves the release file as the version module', async () => {
  const { createServer } = await import(pathToFileURL(require.resolve('vite')).href)
  const vite = await createServer({
    root: spaRoot.pathname,
    configFile: new URL('vite.config.js', spaRoot).pathname,
    server: { middlewareMode: true },
    logLevel: 'silent'
  })
  try {
    const app = await vite.transformRequest('/App.vue')
    const versionUrl = app.code.match(/import releaseVersion from "([^"]+)"/)?.[1]
    assert.ok(versionUrl)
    const versionModule = await vite.transformRequest(versionUrl)
    const value = versionModule.code.match(/^export default ("(?:\\.|[^"\\])*")/)?.[1]
    assert.ok(value)
    assert.equal(JSON.parse(value), await readFile(new URL('../../APP_VERSION', spaRoot), 'utf8'))
  } finally {
    await vite.close()
  }
})
