<script setup>
import { computed, onMounted, ref } from 'vue'
import AdminRangeSelect from './AdminRangeSelect.vue'
import AdminTrendChart from './AdminTrendChart.vue'
import {
  getAdminActivity,
  getAdminFamilies,
  getAdminOverview,
  getAdminPlanner,
  getAdminTrends,
  getAdminUsers
} from '@/services/adminMetrics.js'
import { formatErrorMessage } from '@/services/api.js'
import { t } from '@/services/i18n.js'

const metricDays = ref({ newUsers: 30, activeUsers: 30, activeFamilies: 30, plannerCompletions: 30 })
const metricLoading = ref({})
const metricErrors = ref({})
const trendDays = ref({ totalUsers: 30, totalFamilies: 30, activeUsers: 30, activeFamilies: 30 })
const plannerDays = ref(30)
const plannerLoading = ref(false)
const plannerError = ref('')
const overview = ref(null)
const trends = ref(null)
const trendError = ref('')
const planner = ref(null)
const users = ref([])
const families = ref([])
const activity = ref([])
// Per-section success flags: a failed request keeps the previous data, and
// sections that have never loaded stay hidden instead of claiming "no data".
const usersLoaded = ref(false)
const familiesLoaded = ref(false)
const activityLoaded = ref(false)
const loading = ref(true)
const forbidden = ref(false)
const error = ref('')
const busy = computed(() => loading.value || plannerLoading.value || Object.values(metricLoading.value).some(Boolean))

const charts = [
  { key: 'totalUsers', title: 'admin.totalUsersTrend', label: 'admin.totalUsers' },
  { key: 'totalFamilies', title: 'admin.totalFamiliesTrend', label: 'admin.totalFamilies' },
  { key: 'activeUsers', title: 'admin.activeUsersTrend', label: 'admin.activeUsers' },
  { key: 'activeFamilies', title: 'admin.activeFamiliesTrend', label: 'admin.activeFamilies' }
]

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString()
}

async function load() {
  loading.value = true
  // Settle sections independently so one failure does not discard the others.
  const windows = [...new Set([30, ...Object.values(metricDays.value)])]
  const [overviewResults, sectionResults] = await Promise.all([
    Promise.allSettled(windows.map(getAdminOverview)),
    Promise.allSettled([
      getAdminPlanner(plannerDays.value),
      getAdminUsers({ limit: 10 }),
      getAdminFamilies({ limit: 10 }),
      getAdminActivity({ limit: 10 }),
      getAdminTrends(365)
    ])
  ])
  const overviews = new Map(windows.map((days, index) => [days, overviewResults[index]]))
  const overviewResult = overviews.get(30)
  const [plannerResult, userResult, familyResult, activityResult, trendResult] = sectionResults
  if (overviewResult.status === 'fulfilled') {
    const updated = { ...overviewResult.value }
    const errors = {}
    for (const [key, days] of Object.entries(metricDays.value)) {
      const result = overviews.get(days)
      if (result.status === 'fulfilled') updated[key] = result.value[key]
      else errors[key] = formatErrorMessage(result.reason)
    }
    overview.value = updated
    metricErrors.value = errors
    forbidden.value = false
    error.value = ''
  } else if (overviewResult.reason?.status === 403) {
    forbidden.value = true
    error.value = ''
  } else {
    error.value = formatErrorMessage(overviewResult.reason)
  }
  if (plannerResult.status === 'fulfilled') {
    planner.value = plannerResult.value
    plannerError.value = ''
  } else {
    plannerError.value = formatErrorMessage(plannerResult.reason)
  }
  if (userResult.status === 'fulfilled') {
    users.value = userResult.value.users
    usersLoaded.value = true
  }
  if (familyResult.status === 'fulfilled') {
    families.value = familyResult.value.families
    familiesLoaded.value = true
  }
  if (activityResult.status === 'fulfilled') {
    activity.value = activityResult.value.entries
    activityLoaded.value = true
  }
  if (trendResult.status === 'fulfilled') {
    trends.value = trendResult.value.points
    trendError.value = ''
  } else {
    trends.value = null
    trendError.value = formatErrorMessage(trendResult.reason)
  }
  loading.value = false
}

async function changeMetricRange(key, days) {
  metricDays.value[key] = days
  metricLoading.value[key] = true
  metricErrors.value[key] = ''
  try {
    const result = await getAdminOverview(days)
    overview.value = { ...overview.value, [key]: result[key] }
  } catch (reason) {
    if (reason?.status === 403) forbidden.value = true
    metricErrors.value[key] = formatErrorMessage(reason)
  } finally {
    metricLoading.value[key] = false
  }
}

async function changePlannerRange(days) {
  plannerDays.value = days
  plannerLoading.value = true
  plannerError.value = ''
  try {
    planner.value = await getAdminPlanner(days)
  } catch (reason) {
    if (reason?.status === 403) forbidden.value = true
    plannerError.value = formatErrorMessage(reason)
  } finally {
    plannerLoading.value = false
  }
}

const statCards = computed(() => overview.value ? [
  'totalUsers', 'newUsers', 'activeUsers', 'totalFamilies',
  'activeFamilies', 'plannerCompletions', 'activeSessions', 'pendingEmailCodes'
].map(key => ({ key, label: `admin.${key}`, value: overview.value[key] })) : [])

const tables = computed(() => [
  {
    title: 'admin.recentUsers', loaded: usersLoaded.value,
    columns: ['admin.email', 'admin.name', 'admin.families', 'admin.lastActive'],
    rows: users.value.map(user => ({ key: user.id, cells: [user.email, user.name || '—', user.familyCount, formatDate(user.lastActiveAt)] }))
  },
  {
    title: 'admin.recentFamilies', loaded: familiesLoaded.value,
    columns: ['admin.family', 'admin.members', 'admin.plannerItems', 'admin.completions', 'admin.lastActivity'],
    rows: families.value.map(family => ({ key: family.id, cells: [family.name, family.memberCount, family.plannerItemCount, family.completionCount, formatDate(family.lastActivityAt)] }))
  },
  {
    title: 'admin.topItems', isPlanner: true,
    loaded: Boolean(planner.value || plannerError.value || plannerLoading.value),
    columns: ['admin.item', 'admin.category', 'admin.completions'],
    rows: (planner.value?.topItems ?? []).map(item => ({ key: item.itemId, cells: [item.description, item.category || '—', item.completionCount] }))
  },
  {
    title: 'admin.recentActivity', loaded: activityLoaded.value,
    columns: ['admin.action', 'admin.family', 'admin.actor', 'admin.when'],
    rows: activity.value.map(entry => ({ key: entry.id, cells: [entry.action, entry.familyName || '—', entry.actorEmail || entry.actorId, formatDate(entry.createdAt)] }))
  }
])

onMounted(load)
</script>

<template>
  <main class="admin-metrics">
    <header>
      <h1>{{ t('admin.title') }}</h1>
      <div class="controls">
        <button type="button" :disabled="busy" @click="load">{{ t('admin.refresh') }}</button>
      </div>
    </header>

    <p v-if="loading" class="status" role="status">{{ t('admin.loading') }}</p>
    <p v-else-if="forbidden" class="status error" role="alert">{{ t('admin.forbidden') }}</p>
    <p v-else-if="error" class="status error" role="alert">{{ error }}</p>

    <template v-else-if="overview">
      <section class="cards" aria-label="Overview">
        <div v-for="card in statCards" :key="card.key" class="card">
          <span>{{ t(card.label) }}</span>
          <AdminRangeSelect v-if="card.key in metricDays" :model-value="metricDays[card.key]"
            :metric="t(card.label)" :disabled="metricLoading[card.key]"
            @update:model-value="changeMetricRange(card.key, $event)" />
          <p v-if="metricLoading[card.key]" class="metric-status" role="status">{{ t('admin.loading') }}</p>
          <p v-else-if="metricErrors[card.key]" class="metric-error" role="alert">{{ metricErrors[card.key] }}</p>
          <strong v-else>{{ card.value }}</strong>
        </div>
      </section>

      <p v-if="trendError" class="status error" role="alert">{{ t('admin.trendsFailed', { error: trendError }) }}</p>
      <template v-else-if="trends">
        <p class="trend-note">{{ t('admin.trendNote') }}</p>
        <div class="trend-charts">
          <AdminTrendChart v-for="chart in charts" :key="chart.key" :title="t(chart.title)" :points="trends"
            :series="[{ key: chart.key, label: t(chart.label) }]" :days="trendDays[chart.key]"
            @update:days="trendDays[chart.key] = $event" />
        </div>
      </template>

      <template v-for="table in tables" :key="table.title">
        <section v-if="table.loaded" class="panel">
          <div class="panel-heading">
            <h2>{{ t(table.title) }}</h2>
            <AdminRangeSelect v-if="table.isPlanner" :model-value="plannerDays" :metric="t(table.title)"
              :disabled="plannerLoading" @update:model-value="changePlannerRange" />
          </div>
          <p v-if="table.isPlanner && plannerLoading" class="empty" role="status">{{ t('admin.loading') }}</p>
          <p v-else-if="table.isPlanner && plannerError" class="metric-error" role="alert">{{ plannerError }}</p>
          <p v-else-if="!table.rows.length" class="empty">{{ t('admin.empty') }}</p>
          <div v-else class="table-wrap">
            <table>
              <thead><tr><th v-for="column in table.columns" :key="column">{{ t(column) }}</th></tr></thead>
              <tbody>
                <tr v-for="row in table.rows" :key="row.key">
                  <td v-for="(cell, index) in row.cells" :key="index">{{ cell }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>

      <p class="generated">{{ t('admin.generatedAt', { date: formatDate(overview.generatedAt) }) }}</p>
    </template>
  </main>
</template>

<style scoped>
.admin-metrics { padding: 2.5rem 0 4rem; }
h1 { margin: 0; color: var(--color-heading); font-size: clamp(2rem, 4vw, 3rem); font-weight: 850; letter-spacing: -.045em; }
h2 { margin: 0 0 1rem; color: var(--color-heading); font-weight: 800; }
header { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; justify-content: space-between; }
.controls { display: flex; flex-wrap: wrap; gap: .75rem; align-items: center; }
button { min-height: 44px; padding: .6rem .8rem; border-radius: 10px; font: inherit; }
button { border: 0; background: var(--color-primary); color: #fff; font-weight: 800; cursor: pointer; }
button:hover:not(:disabled) { background: var(--color-primary-hover); }
button:disabled { opacity: .6; cursor: wait; }
.status { margin-top: 1.5rem; padding: 1rem; border-radius: 10px; color: var(--color-text-muted); }
.status.error { color: var(--color-danger); background: var(--color-danger-soft); border: 1px solid var(--color-danger-border); }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: 1rem; margin-top: 2rem; }
.trend-note { margin: 1.5rem 0 .75rem; color: var(--color-text-muted); }
.trend-charts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr)); gap: 1rem; }
.card, .panel { border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); box-shadow: var(--shadow-panel); }
.card { display: flex; flex-direction: column; gap: .25rem; padding: 1.25rem 1.5rem; }
.card span { color: var(--color-text-muted); font-weight: 700; }
.card strong { color: var(--color-heading); font-size: 1.5rem; font-weight: 850; }
.metric-status, .metric-error { margin: .25rem 0 0; overflow-wrap: anywhere; }
.metric-status { color: var(--color-text-muted); }
.metric-error { color: var(--color-danger); }
.panel { margin-top: 1.5rem; padding: 1.5rem; }
.panel-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .75rem; margin-bottom: 1rem; }
.panel-heading h2 { margin: 0; }
.empty { color: var(--color-text-muted); }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: .6rem .5rem; text-align: left; border-bottom: 1px solid var(--color-border); }
th { color: var(--color-text-muted); font-size: .85rem; font-weight: 800; }
td { color: var(--color-text); overflow-wrap: anywhere; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover td { background: var(--color-surface-soft); }
.generated { margin-top: 1.5rem; color: var(--color-text-muted); }
</style>
