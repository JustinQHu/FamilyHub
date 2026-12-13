<script setup>
import { ref, watch } from 'vue'
import { apiClient, formatErrorMessage } from '../services/api.js'
import { getFamilySettings } from '../services/settings.js'
import { locale, t } from '../services/i18n.js'

const props = defineProps({ appId: { type: String, required: true } })
const open = ref(false)
const summary = ref(null)
const history = ref([])
const timezone = ref('UTC')
const offset = ref(0)
const busy = ref(false)
const error = ref('')

async function load() {
  busy.value = true
  error.value = ''
  try {
    const app = encodeURIComponent(props.appId)
    const [stats, entries, settings] = await Promise.all([
      apiClient.get(`/api/planner/stats/summary?app_id=${app}`),
      apiClient.get(`/api/planner/history?app_id=${app}&limit=20&offset=${offset.value}`),
      getFamilySettings()
    ])
    summary.value = stats
    history.value = entries
    timezone.value = settings.timezone
  } catch (problem) {
    summary.value = null
    history.value = []
    error.value = formatErrorMessage(problem)
  } finally {
    busy.value = false
  }
}

function toggle() {
  open.value = !open.value
  if (open.value) { offset.value = 0; load() }
}

function page(delta) {
  offset.value = Math.max(0, offset.value + delta)
  load()
}

function displayDate(value) {
  return new Intl.DateTimeFormat(locale.value === 'zh' ? 'zh-CN' : 'en', {
    dateStyle: 'medium', timeStyle: 'short', timeZone: timezone.value
  }).format(new Date(value))
}

watch(() => props.appId, () => { offset.value = 0; if (open.value) load() })
</script>

<template>
  <section class="statistics">
    <button type="button" :aria-expanded="open" @click="toggle">{{ t('statistics.title') }}</button>
    <div v-if="open">
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button v-if="error" type="button" :disabled="busy" @click="load">{{ t('statistics.refresh') }}</button>
      <p v-if="busy" role="status">{{ t('app.loading') }}</p>
      <template v-if="summary">
        <p>{{ t('statistics.totals', { items: summary.totalItems, completed: summary.completedItems, completions: summary.totalCompletions }) }}</p>
        <h3>{{ t('statistics.popular') }}</h3>
        <p v-if="!summary.popularItems.length">{{ t('settings.empty') }}</p>
        <ul><li v-for="item in summary.popularItems" :key="item.id">{{ item.description }} — {{ item.count }}</li></ul>
        <h3>{{ t('statistics.members') }}</h3>
        <p v-if="!summary.members.length">{{ t('settings.empty') }}</p>
        <ul><li v-for="member in summary.members" :key="member.id">{{ member.name }} — {{ member.count }}</li></ul>
        <h3>{{ t('statistics.history') }}</h3>
        <p v-if="!history.length">{{ t('settings.empty') }}</p>
        <ul><li v-for="entry in history" :key="entry.id">{{ entry.description }} · {{ entry.member }} · {{ displayDate(entry.completedAt) }}</li></ul>
        <div class="actions">
          <button type="button" :disabled="busy || offset === 0" @click="page(-20)">{{ t('settings.previous') }}</button>
          <button type="button" :disabled="busy || history.length < 20" @click="page(20)">{{ t('settings.next') }}</button>
          <button type="button" :disabled="busy" @click="load">{{ t('statistics.refresh') }}</button>
        </div>
      </template>
    </div>
  </section>
</template>

<style scoped>
.statistics { margin-top: 1.5rem; padding: 1rem; border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-surface); color: var(--color-text); }
h3 { margin-top: 1rem; color: var(--color-heading); }
ul { padding-left: 1.5rem; }
button { padding: .5rem .8rem; border: 0; border-radius: 8px; background: var(--color-secondary-soft); color: var(--color-secondary); font: inherit; font-weight: 700; cursor: pointer; }
button:disabled { opacity: .5; cursor: default; }
.actions { display: flex; flex-wrap: wrap; gap: .5rem; }
.error { color: var(--color-danger); }
</style>
