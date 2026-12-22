<script setup>
import { onMounted, ref } from 'vue'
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
  if (plannerResult.status === 'fulfilled') planner.value = plannerResult.value
  if (userResult.status === 'fulfilled') users.value = userResult.value.users
  if (familyResult.status === 'fulfilled') families.value = familyResult.value.families
  if (activityResult.status === 'fulfilled') activity.value = activityResult.value.entries
  loading.value = false
}

onMounted(load)
</script>

<template>
  <main class="admin-metrics">
    <p class="back"><a href="/app">← {{ t('admin.back') }}</a></p>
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

    <p v-if="loading" role="status">{{ t('admin.loading') }}</p>
    <p v-else-if="forbidden" role="alert">{{ t('admin.forbidden') }}</p>
    <p v-else-if="error" role="alert">{{ error }}</p>

    <template v-else-if="overview">
      <section class="cards" aria-label="Overview">
        <div class="card"><span>{{ t('admin.totalUsers') }}</span><strong>{{ overview.totalUsers }}</strong></div>
        <div class="card"><span>{{ t('admin.newUsers') }}</span><strong>{{ overview.newUsers }}</strong></div>
        <div class="card"><span>{{ t('admin.activeUsers') }}</span><strong>{{ overview.activeUsers }}</strong></div>
        <div class="card"><span>{{ t('admin.totalFamilies') }}</span><strong>{{ overview.totalFamilies }}</strong></div>
        <div class="card"><span>{{ t('admin.activeFamilies') }}</span><strong>{{ overview.activeFamilies }}</strong></div>
        <div class="card"><span>{{ t('admin.plannerCompletions') }}</span><strong>{{ overview.plannerCompletions }}</strong></div>
        <div class="card"><span>{{ t('admin.activeSessions') }}</span><strong>{{ overview.activeSessions }}</strong></div>
        <div class="card"><span>{{ t('admin.pendingEmailCodes') }}</span><strong>{{ overview.pendingEmailCodes }}</strong></div>
      </section>

      <section>
        <h2>{{ t('admin.recentUsers') }}</h2>
        <table>
          <thead><tr><th>{{ t('admin.email') }}</th><th>{{ t('admin.name') }}</th><th>{{ t('admin.families') }}</th><th>{{ t('admin.lastActive') }}</th></tr></thead>
          <tbody>
            <tr v-for="user in users" :key="user.id">
              <td>{{ user.email }}</td><td>{{ user.name || '—' }}</td><td>{{ user.familyCount }}</td><td>{{ formatDate(user.lastActiveAt) }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section>
        <h2>{{ t('admin.recentFamilies') }}</h2>
        <table>
          <thead><tr><th>{{ t('admin.family') }}</th><th>{{ t('admin.members') }}</th><th>{{ t('admin.plannerItems') }}</th><th>{{ t('admin.completions') }}</th><th>{{ t('admin.lastActivity') }}</th></tr></thead>
          <tbody>
            <tr v-for="family in families" :key="family.id">
              <td>{{ family.name }}</td><td>{{ family.memberCount }}</td><td>{{ family.plannerItemCount }}</td><td>{{ family.completionCount }}</td><td>{{ formatDate(family.lastActivityAt) }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section v-if="planner">
        <h2>{{ t('admin.topItems') }}</h2>
        <table>
          <thead><tr><th>{{ t('admin.item') }}</th><th>{{ t('admin.category') }}</th><th>{{ t('admin.completions') }}</th></tr></thead>
          <tbody>
            <tr v-for="item in planner.topItems" :key="item.itemId">
              <td>{{ item.description }}</td><td>{{ item.category || '—' }}</td><td>{{ item.completionCount }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section>
        <h2>{{ t('admin.recentActivity') }}</h2>
        <table>
          <thead><tr><th>{{ t('admin.action') }}</th><th>{{ t('admin.family') }}</th><th>{{ t('admin.actor') }}</th><th>{{ t('admin.when') }}</th></tr></thead>
          <tbody>
            <tr v-for="entry in activity" :key="entry.id">
              <td>{{ entry.action }}</td><td>{{ entry.familyName || '—' }}</td><td>{{ entry.actorEmail || entry.actorId }}</td><td>{{ formatDate(entry.createdAt) }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <p class="generated">{{ t('admin.generatedAt', { date: formatDate(overview.generatedAt) }) }}</p>
    </template>
  </main>
</template>

<style scoped>
.admin-metrics { max-width: 72rem; margin: 0 auto; padding: 1.5rem; }
.back { margin: 0 0 1rem; }
.back a { color: inherit; }
header { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; justify-content: space-between; }
.controls { display: flex; gap: 0.75rem; align-items: center; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: 0.75rem; margin: 1.25rem 0; }
.card { border: 1px solid #ddd; border-radius: 0.5rem; padding: 0.75rem 1rem; display: flex; flex-direction: column; gap: 0.25rem; }
.card strong { font-size: 1.5rem; }
section { margin-top: 1.5rem; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 0.4rem 0.5rem; border-bottom: 1px solid #eee; }
.generated { color: #666; }
</style>
