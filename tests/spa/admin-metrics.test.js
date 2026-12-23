import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import en from '../../src/spa/services/locales/en.js'
import zh from '../../src/spa/services/locales/zh.js'

const spaRoot = new URL('../../src/spa/', import.meta.url)

async function readSpa(path) {
  return readFile(new URL(path, spaRoot), 'utf8')
}

function placeholders(value) {
  return [...value.matchAll(/\{(\w+)\}/g)].map(match => match[1]).sort()
}

test('admin locale keys have en/zh parity', () => {
  assert.deepEqual(Object.keys(zh).sort(), Object.keys(en).sort())
  assert.ok(en['admin.empty'])
  assert.ok(zh['admin.empty'])
  assert.equal('admin.back' in en, false)
  assert.equal('admin.back' in zh, false)
  for (const key of Object.keys(en)) {
    assert.deepEqual(placeholders(zh[key]), placeholders(en[key]), key)
  }
})

test('every admin locale key used by the page exists in both locales', async () => {
  const page = await readSpa('pages/admin/AdminMetricsPage.vue')
  const keys = [...page.matchAll(/t\('([^']+)'/g)].map(match => match[1])
  assert.ok(keys.length > 0)
  for (const key of new Set(keys)) {
    assert.ok(key in en, `missing in en: ${key}`)
    assert.ok(key in zh, `missing in zh: ${key}`)
  }
  assert.ok('nav.admin' in en && 'nav.admin' in zh)
})

test('admin page renders inside the shell, including for family-less admins', async () => {
  const app = await readSpa('App.vue')
  const showShell = app.match(/const showShell = computed\(\(\) => (.+)\)\)/)?.[1] ?? ''
  assert.match(showShell, /'admin'/)
  assert.match(showShell, /hasFamily\.value/)
  assert.match(showShell, /mode\.value === 'accounts' && Boolean\(account\.value\) && currentPage\.value === 'admin'/)
  assert.equal(app.match(/<AdminMetricsPage v-if="currentPage === 'admin'" \/>/g)?.length, 1)
  assert.equal(app.includes('v-else-if="currentPage === \'admin\'"'), false)
  assert.ok(app.indexOf('<AdminMetricsPage') > app.indexOf('<div v-if="showShell" class="layout">'))
  // Unauthenticated admins go to /login; family-less admins are not redirected to /app.
  assert.match(app, /!account\.value && \['app', 'planner', 'sleep', 'store', 'missing-app', 'admin'\]\.includes\(page\)\) target = '\/login'/)
  assert.match(app, /!hasFamily\.value \|\| page === 'missing-app'\) && \['planner', 'sleep', 'store', 'missing-app'\]\.includes\(page\)\) target = '\/app'/)
})

test('empty states only render after a section request succeeds', async () => {
  const page = await readSpa('pages/admin/AdminMetricsPage.vue')
  assert.match(page, /v-for="table in tables" v-if="table\.loaded"/)
  assert.match(page, /v-if="!table\.rows\.length" class="empty"/)
  assert.match(page, /t\('admin\.empty'\)/)
  assert.match(page, /v-else class="table-wrap"/)
  assert.match(page, /usersLoaded\.value = true/)
  assert.match(page, /familiesLoaded\.value = true/)
  assert.match(page, /activityLoaded\.value = true/)
  assert.match(page, /loaded: Boolean\(planner\.value\)/)
  assert.equal(page.includes('admin.back'), false)
  assert.equal(page.includes('href="/app"'), false)
})
