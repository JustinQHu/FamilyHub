<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  getAdminActivity,
  getAdminFamilies,
  getAdminOverview,
  getAdminPlanner,
  getAdminUsers
} from '@/services/adminMetrics.js'
import { formatErrorMessage } from '@/services/api.js'
import { t } from '@/services/i18n.js'

const days = ref(30)
const overview = ref(null)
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

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString()
}

async function load() {
  loading.value = true
  // Settle each section independently: a failed request keeps the
  // previously loaded section instead of discarding all five.
  const [overviewResult, plannerResult, userResult, familyResult, activityResult] =
    await Promise.allSettled([
      getAdminOverview(days.value),
      getAdminPlanner(days.value),
      getAdminUsers({ limit: 10 }),
      getAdminFamilies({ limit: 10 }),
      getAdminActivity({ limit: 10 })
    ])
  if (overviewResult.status === 'fulfilled') {
    overview.value = overviewResult.value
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
  loading.value = false
}

const statCards = computed(() => overview.value ? [
  ['admin.totalUsers', overview.value.totalUsers],
  ['admin.newUsers', overview.value.newUsers],
  ['admin.activeUsers', overview.value.activeUsers],
  ['admin.totalFamilies', overview.value.totalFamilies],
  ['admin.activeFamilies', overview.value.activeFamilies],
  ['admin.plannerCompletions', overview.value.plannerCompletions],
  ['admin.activeSessions', overview.value.activeSessions],
  ['admin.pendingEmailCodes', overview.value.pendingEmailCodes]
] : [])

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
    title: 'admin.topItems', loaded: Boolean(planner.value),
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
        <label>
          {{ t('admin.window') }}
          <select v-model.number="days" @change="load">
            <option :value="7">7</option>
            <option :value="30">30</option>
            <option :value="90">90</option>
            <option :value="365">365</option>
          </select>
        </label>
        <button type="button" :disabled="loading" @click="load">{{ t('admin.refresh') }}</button>
      </div>
    </header>

    <p v-if="loading" class="status" role="status">{{ t('admin.loading') }}</p>
    <p v-else-if="forbidden" class="status error" role="alert">{{ t('admin.forbidden') }}</p>
    <p v-else-if="error" class="status error" role="alert">{{ error }}</p>

    <template v-else-if="overview">
      <section class="cards" aria-label="Overview">
        <div v-for="[label, value] in statCards" :key="label" class="card"><span>{{ t(label) }}</span><strong>{{ value }}</strong></div>
      </section>

      <template v-for="table in tables" :key="table.title">
        <section v-if="table.loaded" class="panel">
          <h2>{{ t(table.title) }}</h2>
          <p v-if="!table.rows.length" class="empty">{{ t('admin.empty') }}</p>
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
.controls label { display: inline-flex; align-items: center; gap: .5rem; color: var(--color-text); font-weight: 700; }
select, button { min-height: 44px; padding: .6rem .8rem; border-radius: 10px; font: inherit; }
select { border: 1px solid var(--color-border-strong); background: var(--color-surface-soft); color: var(--color-text); cursor: pointer; }
button { border: 0; background: var(--color-primary); color: #fff; font-weight: 800; cursor: pointer; }
button:hover:not(:disabled) { background: var(--color-primary-hover); }
button:disabled { opacity: .6; cursor: wait; }
.status { margin-top: 1.5rem; padding: 1rem; border-radius: 10px; color: var(--color-text-muted); }
.status.error { color: var(--color-danger); background: var(--color-danger-soft); border: 1px solid var(--color-danger-border); }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: 1rem; margin-top: 2rem; }
.card, .panel { border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); box-shadow: var(--shadow-panel); }
.card { display: flex; flex-direction: column; gap: .25rem; padding: 1.25rem 1.5rem; }
.card span { color: var(--color-text-muted); font-weight: 700; }
.card strong { color: var(--color-heading); font-size: 1.5rem; font-weight: 850; }
.panel { margin-top: 1.5rem; padding: 1.5rem; }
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
