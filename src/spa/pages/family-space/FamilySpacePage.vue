<script setup>
import { ref } from 'vue'
import { accountAction } from '@/services/account.js'
import { getFamilyMembers, updateAppAccess } from '@/services/familyApps.js'
import AppAccessFields from '@/components/shared/AppAccessFields.vue'
import { t } from '@/services/i18n.js'

const props = defineProps({
  account: { type: Object, required: true },
  apps: { type: Array, default: () => [] },
  busy: { type: Boolean, default: false },
  unsynced: { type: Boolean, default: false }
})
const emit = defineEmits(['navigate', 'access-updated'])

const familyName = ref('')
const showForm = ref(false)
const working = ref(false)
const error = ref('')
const members = ref([])
const membersReady = ref(true)
const accessApp = ref(null)
const accessMode = ref('all')
const memberIds = ref([])
const accessError = ref('')
const savingAccess = ref(false)

async function manageAccess(app) {
  accessError.value = ''
  membersReady.value = false
  try {
    members.value = await getFamilyMembers()
    accessApp.value = app.id
    accessMode.value = app.accessMode
    memberIds.value = [...app.memberIds]
  } catch (problem) {
    accessError.value = problem instanceof Error ? problem.message : t('common.somethingWrong')
  } finally {
    membersReady.value = true
  }
}

async function saveAccess() {
  savingAccess.value = true
  accessError.value = ''
  try {
    const updated = await updateAppAccess(accessApp.value, {
      accessMode: accessMode.value,
      memberIds: accessMode.value === 'selected' ? memberIds.value : []
    })
    emit('access-updated', updated)
    accessApp.value = null
  } catch (problem) {
    accessError.value = problem instanceof Error ? problem.message : t('common.somethingWrong')
  } finally {
    savingAccess.value = false
  }
}

async function submit(action, values) {
  working.value = true
  error.value = ''
  try {
    await accountAction(action, values)
    window.location.assign(action === 'logout' ? '/' : '/app')
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : t('common.somethingWrong')
    working.value = false
  }
}

function createFamily() {
  if (props.unsynced && !window.confirm(t('app.switchUnsynced'))) return
  void submit('create-family', { name: familyName.value })
}

function signOut() {
  if (props.unsynced && !window.confirm(t('app.signOutUnsynced'))) return
  void submit('logout')
}
</script>

<template>
  <div class="app-home">
    <header>
      <p class="eyebrow">{{ t('home.eyebrow') }}</p>
      <h1>{{ account.name ? t('home.helloName', { name: account.name }) : t('home.hello') }}</h1>
      <p v-if="account.activeFamily">{{ t('home.welcome', { family: account.activeFamily.name }) }}</p>
    </header>

    <section v-if="account.activeFamily" class="tiles" :aria-label="t('home.tools')">
      <article v-for="app in apps" :key="app.id" class="tile">
        <a :href="`/apps/${encodeURIComponent(app.id)}`">
          <strong>{{ app.name }}</strong>
          <span>{{ t(app.template === 'activity-planner' ? 'home.plannerDesc' : app.template === 'baby-sound-space' ? 'home.babySoundDesc' : 'home.soundDesc') }}</span>
        </a>
        <template v-if="account.activeFamily.role === 'owner'">
          <button v-if="accessApp !== app.id" type="button" class="secondary" :disabled="!membersReady" @click="manageAccess(app)">{{ t('access.manage') }}</button>
          <form v-else @submit.prevent="saveAccess">
            <AppAccessFields v-model:mode="accessMode" v-model:member-ids="memberIds"
              :members="members" :group="`manage-${app.id}`" />
            <button type="submit" :disabled="savingAccess">{{ t('access.save') }}</button>
            <button type="button" class="secondary" :disabled="savingAccess" @click="accessApp = null">{{ t('common.cancel') }}</button>
          </form>
        </template>
      </article>
      <p v-if="!apps.length">{{ t('home.emptyApps') }}</p>
    </section>
    <p v-if="accessError" class="error" role="alert">{{ accessError }}</p>

    <section v-if="account.invitations?.length" class="card invites" aria-labelledby="invites-heading">
      <h2 id="invites-heading">{{ t('home.invitesTitle') }}</h2>
      <ul>
        <li v-for="invite in account.invitations" :key="invite.id">
          <span><strong>{{ invite.familyName }}</strong><small>{{ t('home.invitedBy', { name: invite.invitedBy }) }}</small></span>
          <button type="button" :disabled="working || busy" @click="submit('join-family', { invitationId: invite.id })">{{ t('home.join') }}</button>
        </li>
      </ul>
    </section>

    <section v-if="!account.activeFamily" class="card" aria-labelledby="setup-heading">
      <h2 id="setup-heading">{{ t('home.startTitle') }}</h2>
      <p v-if="!account.activeFamily">
        {{ t('home.startBody', { email: account.email }) }}
      </p>
      <button v-if="!showForm" type="button" :disabled="working || busy" @click="showForm = true">{{ t('profile.createFamily') }}</button>
      <form v-else @submit.prevent="createFamily">
        <label for="family-name">{{ t('profile.familyName') }}</label>
        <input id="family-name" v-model="familyName" maxlength="100" :placeholder="t('profile.familyName')" required autofocus>
        <button type="submit" :disabled="working || busy">{{ t('profile.createFamilySubmit') }}</button>
        <button type="button" class="secondary" @click="showForm = false">{{ t('common.cancel') }}</button>
      </form>
      <button v-if="!account.activeFamily" type="button" class="secondary" :disabled="working || busy" @click="signOut">{{ t('home.signOut') }}</button>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </section>
  </div>
</template>

<style scoped>
.invites ul { display: grid; gap: .75rem; margin: 1rem 0 0; padding: 0; list-style: none; }
.invites li { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.invites li span { display: grid; } .invites small { color: var(--color-text-muted); }
.invites li button { width: auto; margin: 0; padding: 0 1.2rem; }
.app-home { max-width: 900px; margin: 0 auto; padding: 2.5rem 0 4rem; }
.eyebrow { color: var(--color-primary-ink); font-size: .75rem; font-weight: 850; letter-spacing: .14em; }
h1 { margin: .4rem 0; color: var(--color-heading); font-size: clamp(2rem, 4vw, 3rem); letter-spacing: -.045em; }
header > p:not(.eyebrow) { color: var(--color-text-muted); font-size: 1.1rem; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; margin-top: 2rem; }
.tile { display: grid; gap: .5rem; padding: 1.5rem; border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); box-shadow: 0 12px 32px #22345810; text-decoration: none; }
.tile:hover { border-color: var(--color-border-strong); }
.tile a { display: grid; gap: .5rem; text-decoration: none; }
.tile strong { color: var(--color-heading); font-size: 1.2rem; } .tile span { color: var(--color-text-muted); }
.card { max-width: 430px; margin-top: 2rem; padding: 1.75rem; border: 1px solid var(--color-border); border-radius: 22px; background: var(--color-surface); }
h2 { margin: 0; color: var(--color-heading); } .card p { color: var(--color-text-muted); }
label { display: block; margin: 1.2rem 0 .4rem; color: var(--color-text); font-weight: 700; }
input, button { width: 100%; min-height: 48px; border-radius: 10px; font: inherit; }
input { padding: .7rem .8rem; border: 1px solid var(--color-border-strong); background: var(--color-surface-soft); }
button { margin-top: .8rem; border: 0; background: #4658cb; color: #fff; font-weight: 800; cursor: pointer; }
button.secondary { background: var(--color-surface-mute); color: var(--color-text); }
button:disabled { opacity: .6; cursor: wait; }
.error { color: #a23550; }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 3px; }
</style>
