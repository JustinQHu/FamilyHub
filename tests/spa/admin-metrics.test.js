import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import { pathToFileURL } from 'node:url'
import en from '../../src/spa/services/locales/en.js'
import zh from '../../src/spa/services/locales/zh.js'

const spaRoot = new URL('../../src/spa/', import.meta.url)
const require = createRequire(new URL('package.json', spaRoot))
const { parse, compileScript } = require('@vue/compiler-sfc')
const { createSSRApp, createRenderer, nextTick } = require('vue')
const { renderToString } = require('@vue/server-renderer')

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

test('admin page and chart locale keys exist in both locales', async () => {
  for (const path of ['pages/admin/AdminMetricsPage.vue', 'pages/admin/AdminTrendChart.vue', 'pages/admin/AdminRangeSelect.vue']) {
    const source = await readSpa(path)
    const keys = [...source.matchAll(/(?:t\(|(?:title|label): )'(admin\.[^']+)'/g)].map(match => match[1])
    assert.ok(keys.length > 0)
    for (const key of new Set(keys)) {
      assert.ok(key in en, `missing in en: ${key}`)
      assert.ok(key in zh, `missing in zh: ${key}`)
    }
  }
})

test('admin page renders inside the shell, including for family-less admins', async () => {
  const app = await readSpa('App.vue')
  assert.match(app, /path === '\/admin' \|\| path === '\/admin\/'/)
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

test('main navigation excludes admin while keeping the regular links', async () => {
  const { descriptor } = parse(await readSpa('App.vue'))
  const template = descriptor.template.content.match(/<nav\b[\s\S]*?<\/nav>/)?.[0]
  assert.ok(template)
  for (const mode of ['accounts', 'legacy']) {
    const app = createSSRApp({
      template,
      setup: () => ({ mode, currentPage: 'admin', t: key => key, navigate: () => {} })
    })
    const html = await renderToString(app)
    assert.doesNotMatch(html, /href="\/admin\/?"/)
    assert.match(html, mode === 'accounts' ? /href="\/store"/ : /href="\/planner\/"/)
  }
})

test('renders populated and empty sections while hiding sections that failed to load', async () => {
  const page = await readSpa('pages/admin/AdminMetricsPage.vue')
  const { descriptor } = parse(page)
  const app = createSSRApp({
    template: descriptor.template.content,
    components: { AdminTrendChart: { template: '<div />' }, AdminRangeSelect: { template: '<div />' } },
    setup: () => ({
      t: key => key,
      busy: false,
      loading: false,
      forbidden: false,
      error: '',
      metricDays: {},
      metricLoading: {},
      metricErrors: {},
      plannerDays: 30,
      plannerLoading: false,
      plannerError: '',
      trendError: '',
      trends: null,
      overview: { generatedAt: '2026-01-01T00:00:00Z' },
      formatDate: value => value,
      statCards: [{ key: 'totalUsers', label: 'admin.totalUsers', value: 2 }],
      tables: [
        { title: 'populated', loaded: true, columns: ['column'], rows: [{ key: 'row', cells: ['value'] }] },
        { title: 'empty', loaded: true, columns: [], rows: [] },
        { title: 'not-loaded', loaded: false, columns: [], rows: [] }
      ]
    })
  })
  const html = await renderToString(app)
  assert.match(html, /populated/)
  assert.match(html, /<td[^>]*>value<\/td>/)
  assert.match(html, /empty/)
  assert.match(html, /admin\.empty/)
  assert.doesNotMatch(html, /not-loaded/)
})

test('trend chart plots both series and exposes exact daily values', async () => {
  const source = await readSpa('pages/admin/AdminTrendChart.vue')
  const { descriptor } = parse(source)
  const vueUrl = pathToFileURL(require.resolve('vue')).href
  const script = compileScript(descriptor, { id: 'trend-test', inlineTemplate: true }).content
    .replace(/from ['"]vue['"]/g, `from '${vueUrl}'`)
    .replace("import { t } from '@/services/i18n.js'", 'const t = key => key')
    .replace("import AdminRangeSelect from './AdminRangeSelect.vue'", "const AdminRangeSelect = { template: '<div />' }")
  const { default: chart } = await import(`data:text/javascript,${encodeURIComponent(script)}`)
  const app = createSSRApp(chart, {
    title: 'Totals',
    days: 3,
    points: [
      { date: '2049-12-31', totalUsers: 99, totalFamilies: 99 },
      { date: '2050-01-01', totalUsers: 0, totalFamilies: 1 },
      { date: '2050-01-02', totalUsers: 2, totalFamilies: 0 },
      { date: '2050-01-03', totalUsers: 1, totalFamilies: 2 }
    ],
    series: [
      { key: 'totalUsers', label: 'Total users' },
      { key: 'totalFamilies', label: 'Total families' }
    ]
  })
  const html = await renderToString(app)
  assert.match(html, /points="42,150 313,12 584,81"/)
  assert.match(html, /points="42,81 313,150 584,12"/)
  assert.match(html, /admin\.viewTrendData/)
  assert.match(html.replace(/<!--.*?-->/g, ''), /2050-01-02<\/th><td[^>]*>2<\/td><td[^>]*>0<\/td>/)
  assert.doesNotMatch(html, /2049-12-31/)
})

test('metric, chart and planner ranges stay independent across failures and refresh', async () => {
  const { descriptor } = parse(await readSpa('pages/admin/AdminMetricsPage.vue'))
  const vueUrl = pathToFileURL(require.resolve('vue')).href
  const rangeStub = `import { h as stubH } from '${vueUrl}'
const AdminRangeSelect = {
  props: ['modelValue', 'metric', 'disabled'], emits: ['update:modelValue'],
  render() {
    return stubH('select', {
      'data-metric': this.metric, 'data-days': this.modelValue, disabled: this.disabled,
      onChange: event => this.$emit('update:modelValue', Number(event.target.value))
    })
  }
}`
  const chartStub = `const AdminTrendChart = {
  props: ['title', 'days'], emits: ['update:days'],
  render() {
    return stubH('select', {
      'data-metric': this.title, 'data-days': this.days,
      onChange: event => this.$emit('update:days', Number(event.target.value))
    })
  }
}`
  const script = compileScript(descriptor, { id: 'admin-interaction-test', inlineTemplate: true }).content
    .replace(/from ['"]vue['"]/g, `from '${vueUrl}'`)
    .replace("import AdminRangeSelect from './AdminRangeSelect.vue'", rangeStub)
    .replace("import AdminTrendChart from './AdminTrendChart.vue'", chartStub)
    .replace(/import \{[^}]+\} from '@\/services\/adminMetrics\.js'/,
      'const { getAdminActivity, getAdminFamilies, getAdminOverview, getAdminPlanner, getAdminTrends, getAdminUsers } = globalThis.__adminMetricsTest')
    .replace("import { formatErrorMessage } from '@/services/api.js'", 'const formatErrorMessage = error => error.message')
    .replace("import { t } from '@/services/i18n.js'", 'const t = key => key')
  const node = (type, text = '') => ({ type, text, props: {}, children: [], parent: null })
  const renderer = createRenderer({
    createElement: type => node(type),
    createText: text => node('#text', text),
    createComment: text => node('#comment', text),
    setText: (el, text) => { el.text = text },
    setElementText: (el, text) => { el.text = text; el.children = [] },
    parentNode: el => el.parent,
    nextSibling: el => el.parent?.children[el.parent.children.indexOf(el) + 1] ?? null,
    insert(el, parent, anchor) {
      if (el.parent) el.parent.children.splice(el.parent.children.indexOf(el), 1)
      const index = anchor ? parent.children.indexOf(anchor) : -1
      parent.children.splice(index < 0 ? parent.children.length : index, 0, el)
      el.parent = parent
    },
    remove(el) {
      if (el.parent) el.parent.children.splice(el.parent.children.indexOf(el), 1)
      el.parent = null
    },
    patchProp: (el, key, _old, value) => { el.props[key] = value }
  })
  let failOverview90 = false
  globalThis.__adminMetricsTest = {
    getAdminOverview: async days => {
      if (days === 90 && failOverview90) throw new Error('metric failed')
      return {
        generatedAt: '2026-01-01T00:00:00Z', totalUsers: 500, totalFamilies: 200,
        newUsers: days, activeUsers: days + 100, activeFamilies: days + 200,
        plannerCompletions: days + 300, activeSessions: 1, pendingEmailCodes: 0
      }
    },
    getAdminPlanner: async days => ({
      topItems: [{ itemId: 'item', description: `planner-${days}`, completionCount: days }]
    }),
    getAdminUsers: async () => ({ users: [] }),
    getAdminFamilies: async () => ({ families: [] }),
    getAdminActivity: async () => ({ entries: [] }),
    getAdminTrends: async () => ({ points: [] })
  }
  const root = node('root')
  let app
  const settle = async () => { await new Promise(resolve => setImmediate(resolve)); await nextTick() }
  const descendants = el => [el, ...el.children.flatMap(descendants)]
  const text = el => el.text + el.children.map(text).join('')
  const range = metric => descendants(root).find(el => el.props['data-metric'] === metric)
  const card = label => descendants(root).find(el => el.props.class === 'card' && text(el).includes(label))
  const change = async (metric, days) => {
    range(metric).props.onChange({ target: { value: String(days) } })
    await settle()
  }

  try {
    const { default: page } = await import(`data:text/javascript,${encodeURIComponent(script)}`)
    app = renderer.createApp(page)
    app.mount(root)
    await settle()
    await change('admin.newUsers', 7)
    assert.match(text(card('admin.newUsers')), /7/)
    assert.match(text(card('admin.activeUsers')), /130/)
    await change('admin.topItems', 90)
    assert.match(text(root), /planner-90/)
    await change('admin.totalUsersTrend', 7)
    await change('admin.totalFamiliesTrend', 90)
    assert.equal(range('admin.totalUsersTrend').props['data-days'], 7)
    assert.equal(range('admin.totalFamiliesTrend').props['data-days'], 90)

    failOverview90 = true
    await change('admin.newUsers', 90)
    assert.match(text(card('admin.newUsers')), /metric failed/)
    assert.doesNotMatch(text(card('admin.newUsers')), /7/)
    assert.match(text(card('admin.activeUsers')), /130/)

    descendants(root).find(el => el.type === 'button').props.onClick()
    await settle()
    assert.match(text(card('admin.newUsers')), /metric failed/)
    assert.match(text(card('admin.activeUsers')), /130/)

    failOverview90 = false
    descendants(root).find(el => el.type === 'button').props.onClick()
    await settle()
    assert.match(text(card('admin.newUsers')), /90/)
    assert.match(text(card('admin.activeUsers')), /130/)
    assert.match(text(root), /planner-90/)
    assert.equal(range('admin.totalUsersTrend').props['data-days'], 7)
    assert.equal(range('admin.totalFamiliesTrend').props['data-days'], 90)
  } finally {
    app?.unmount()
    delete globalThis.__adminMetricsTest
  }
})
