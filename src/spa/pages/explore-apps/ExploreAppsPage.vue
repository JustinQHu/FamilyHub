<script setup>
import { onMounted, ref } from 'vue'
import { addFamilyApp, getAppCatalog, getFamilyMembers } from '@/services/familyApps.js'
import AppAccessFields from '@/components/shared/AppAccessFields.vue'
import { t } from '@/services/i18n.js'

const props = defineProps({ isOwner: { type: Boolean, default: false } })
const catalog = ref([])
const names = ref({})
const access = ref({})
const members = ref([])
const error = ref('')
const loading = ref(true)
const adding = ref('')
const templateKeys = {
  'activity-planner': ['nav.planner', 'home.plannerDesc'],
  'sound-space': ['nav.sound', 'home.soundDesc'],
  'baby-sound-space': ['nav.babySound', 'home.babySoundDesc']
}

function templateName(app) {
  return templateKeys[app.id] ? t(templateKeys[app.id][0]) : app.name
}

function templateDescription(app) {
  return templateKeys[app.id] ? t(templateKeys[app.id][1]) : ''
}

onMounted(async () => {
  try {
    const [available, familyMembers] = await Promise.all([
      getAppCatalog(), props.isOwner ? getFamilyMembers() : Promise.resolve([])
    ])
    catalog.value = available
    members.value = familyMembers
    for (const app of catalog.value) {
      names.value[app.id] = templateName(app)
      access.value[app.id] = { mode: 'all', memberIds: [] }
    }
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : t('common.somethingWrong')
  } finally {
    loading.value = false
  }
})

async function add(app) {
  adding.value = app.id
  error.value = ''
  try {
    const { mode, memberIds } = access.value[app.id]
    await addFamilyApp(app.id, names.value[app.id], {
      accessMode: mode, memberIds: mode === 'selected' ? memberIds : []
    })
    window.location.assign('/app')
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : t('common.somethingWrong')
    adding.value = ''
  }
}
</script>

<template>
  <main class="store">
    <h1>{{ t('store.title') }}</h1>
    <p>{{ t('store.intro') }}</p>
    <p v-if="loading" role="status">{{ t('app.loading') }}</p>
    <p v-if="error" role="alert" class="error">{{ error }}</p>
    <p v-if="!isOwner">{{ t('store.ownerOnly') }}</p>
    <div class="catalog">
      <article v-for="app in catalog" :key="app.id">
        <h2>{{ templateName(app) }}</h2>
        <p>{{ templateDescription(app) }}</p>
        <form v-if="isOwner" @submit.prevent="add(app)">
          <label :for="`name-${app.id}`">{{ t('store.instanceName') }}</label>
          <input :id="`name-${app.id}`" v-model.trim="names[app.id]" required maxlength="100">
          <AppAccessFields v-model:mode="access[app.id].mode" v-model:member-ids="access[app.id].memberIds"
            :members="members" :group="`access-${app.id}`" />
          <button type="submit" :disabled="Boolean(adding) || !names[app.id]">{{ t('store.add') }}</button>
        </form>
      </article>
    </div>
  </main>
</template>

<style scoped>
.store { max-width: 900px; margin: 0 auto; padding: 2.5rem 0 4rem; }
h1, h2 { color: var(--color-heading); }
p { color: var(--color-text-muted); }
.catalog { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; margin-top: 2rem; }
article { padding: 1.5rem; border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); }
form { display: grid; gap: .6rem; margin-top: 1rem; }
label { font-weight: 700; }
input, button { min-height: 44px; padding: .6rem .8rem; border-radius: 10px; font: inherit; }
input { border: 1px solid var(--color-border-strong); background: var(--color-surface-soft); color: var(--color-text); }
button { border: 0; background: #4658cb; color: white; font-weight: 800; cursor: pointer; }
button:disabled { opacity: .6; cursor: wait; }
.error { color: #a23550; }
</style>
