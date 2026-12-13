<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { accountAction } from '../services/account.js'
import { theme, setTheme } from '../services/theme.js'
import { LANGUAGES, locale, setLocale, t } from '../services/i18n.js'
import { getUnreadCount, getPreferences, savePreferences } from '../services/settings.js'
import { formatErrorMessage } from '../services/api.js'
import FamilySettingsDialog from './FamilySettingsDialog.vue'

const emit = defineEmits(['logout', 'family-updated'])
const props = defineProps({
  account: { type: Object, required: true },
  busy: { type: Boolean, default: false },
  unsynced: { type: Boolean, default: false }
})

const root = ref(null)
const open = ref(false)
const dialog = ref('') // '' | 'family' | 'invite'
const familyName = ref('')
const inviteEmail = ref('')
const working = ref(false)
const error = ref('')
const message = ref('')
const switchError = ref('')
const preferenceError = ref('')
const hasUnread = ref(false)
let notificationTimer

const label = computed(() => props.account.name || props.account.email)
const initial = computed(() => label.value.charAt(0).toUpperCase())
const roleLabel = (role) => (['owner', 'member'].includes(role) ? t(`role.${role}`) : role)
const canInvite = computed(() => props.account.activeFamily?.role === 'owner')

async function switchFamily(familyId) {
  if (familyId === props.account.activeFamily?.id) return
  if (props.unsynced && !window.confirm(t('app.switchUnsynced'))) return
  working.value = true
  try {
    await accountAction('switch-family', { familyId })
    window.location.reload()
  } catch (problem) {
    switchError.value = problem instanceof Error ? problem.message : t('profile.switchFailed')
    working.value = false
  }
}

function show(kind) {
  open.value = false
  error.value = message.value = ''
  dialog.value = kind
}

function closeOutside(event) {
  if (root.value && !root.value.contains(event.target)) open.value = false
}
function onKey(event) {
  if (event.key !== 'Escape') return
  open.value = false
  dialog.value = ''
}
onMounted(async () => {
  document.addEventListener('click', closeOutside)
  document.addEventListener('keydown', onKey)
  try {
    const preferences = await getPreferences()
    if (preferences.locale) setLocale(preferences.locale)
    if (preferences.theme) setTheme(preferences.theme)
  } catch (problem) {
    preferenceError.value = formatErrorMessage(problem)
  }
  notificationTimer = window.setInterval(refreshNotifications, 30000)
  await refreshNotifications()
})
onUnmounted(() => {
  document.removeEventListener('click', closeOutside)
  document.removeEventListener('keydown', onKey)
  window.clearInterval(notificationTimer)
})

async function refreshNotifications() {
  if (!props.account.activeFamily) return
  try {
    const result = await getUnreadCount()
    hasUnread.value = result.count > 0
  } catch (problem) {
    preferenceError.value = formatErrorMessage(problem)
  }
}

async function changePreference(field, value) {
  working.value = true
  preferenceError.value = ''
  try {
    await savePreferences({ [field]: value })
    if (field === 'theme') setTheme(value)
    else setLocale(value)
  } catch (problem) {
    preferenceError.value = formatErrorMessage(problem)
  } finally {
    working.value = false
  }
}

async function changeLanguage(event) {
  await changePreference('locale', event.target.value)
  event.target.value = locale.value
}

async function createFamily() {
  if (props.unsynced && !window.confirm(t('app.switchUnsynced'))) return
  working.value = true
  error.value = ''
  try {
    await accountAction('create-family', { name: familyName.value.trim() })
    window.location.assign('/app')
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : t('profile.createFailed')
    working.value = false
  }
}

async function invite() {
  working.value = true
  error.value = message.value = ''
  try {
    await accountAction('invite', { email: inviteEmail.value })
    message.value = t('profile.inviteSent')
    inviteEmail.value = ''
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : t('profile.inviteFailed')
  } finally {
    working.value = false
  }
}
</script>

<template>
  <div ref="root" class="profile">
    <button type="button" class="chip" aria-haspopup="menu" :aria-expanded="open" @click="open = !open">
      <span class="avatar" aria-hidden="true">{{ initial }}</span>
      <span class="who"><strong>{{ label }}</strong><small v-if="account.name">{{ account.email }}</small></span>
      <span v-if="hasUnread" :aria-label="t('settings.unread')">●</span>
    </button>
    <div v-if="open" class="popover" role="menu">
      <div class="info">
        <span class="avatar large" aria-hidden="true">{{ initial }}</span>
        <strong>{{ account.name || t('profile.signedIn') }}</strong>
        <small>{{ account.email }}</small>
        <small v-if="account.activeFamily">{{ account.activeFamily.name }} · {{ roleLabel(account.activeFamily.role) }}</small>
      </div>
      <div v-if="account.families?.length > 1 || (!account.activeFamily && account.families?.length)" class="families" role="group" :aria-label="t('profile.switchFamilyLabel')">
        <small>{{ t('profile.switchFamily') }}</small>
        <button v-for="family in account.families" :key="family.id" type="button" role="menuitemradio"
          :aria-checked="family.id === account.activeFamily?.id" :disabled="working || busy" @click="switchFamily(family.id)">
          <span>{{ family.name }}</span><span v-if="family.id === account.activeFamily?.id" aria-hidden="true">✓</span>
        </button>
        <p v-if="switchError" class="error" role="alert">{{ switchError }}</p>
      </div>
      <button type="button" role="menuitem" @click="show('family')">{{ account.activeFamily ? t('profile.createAnother') : t('profile.createFamily') }}</button>
      <button v-if="canInvite" type="button" role="menuitem" @click="show('invite')">{{ t('profile.invite', { family: account.activeFamily.name }) }}</button>
      <button type="button" role="menuitem" @click="show('settings')">{{ t('settings.settings') }}</button>
      <button v-if="account.activeFamily" type="button" role="menuitem" @click="show('notifications')">{{ t('settings.notifications') }}{{ hasUnread ? ' •' : '' }}</button>
      <button v-if="canInvite" type="button" role="menuitem" @click="show('audit')">{{ t('settings.audit') }}</button>
      <button type="button" role="menuitemcheckbox" :disabled="working" :aria-checked="theme === 'dark'" class="theme" @click="changePreference('theme', theme === 'dark' ? 'light' : 'dark')">
        <span>{{ t('profile.darkMode') }}</span>
        <span class="switch" :class="{ on: theme === 'dark' }" aria-hidden="true"><i></i></span>
      </button>
      <label class="lang">
        <span>{{ t('profile.language') }}</span>
        <select :value="locale" :disabled="working" @change="changeLanguage">
          <option v-for="language in LANGUAGES" :key="language.code" :value="language.code">{{ language.label }}</option>
        </select>
      </label>
      <p v-if="preferenceError" class="preference-error" role="alert">{{ preferenceError }}</p>
      <button type="button" role="menuitem" class="danger" :disabled="busy" @click="emit('logout')">{{ t('nav.logout') }}</button>
    </div>

    <Teleport to="body">
      <div v-if="dialog === 'family' || dialog === 'invite'" class="backdrop" @click.self="dialog = ''">
        <form v-if="dialog === 'family'" class="modal" role="dialog" aria-modal="true" aria-labelledby="pm-title" @submit.prevent="createFamily">
          <h2 id="pm-title">{{ account.activeFamily ? t('profile.createAnother') : t('profile.createFamily') }}</h2>
          <label for="pm-family">{{ t('profile.familyName') }}</label>
          <input id="pm-family" v-model="familyName" maxlength="100" required autofocus>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <div class="buttons">
            <button type="button" class="cancel" @click="dialog = ''">{{ t('common.cancel') }}</button>
            <button type="submit" :disabled="working">{{ t('profile.createFamilySubmit') }}</button>
          </div>
        </form>
        <form v-else class="modal" role="dialog" aria-modal="true" aria-labelledby="pm-title" @submit.prevent="invite">
          <h2 id="pm-title">{{ t('profile.inviteTitle', { family: account.activeFamily.name }) }}</h2>
          <label for="pm-email">{{ t('profile.email') }}</label>
          <input id="pm-email" v-model="inviteEmail" type="email" maxlength="254" autocomplete="off" placeholder="name@example.com" required autofocus>
          <p v-if="message" class="ok" role="status">{{ message }}</p>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <div class="buttons">
            <button type="button" class="cancel" @click="dialog = ''">{{ t('common.close') }}</button>
            <button type="submit" :disabled="working">{{ t('profile.sendInvite') }}</button>
          </div>
        </form>
      </div>
    </Teleport>
    <FamilySettingsDialog v-if="['settings', 'notifications', 'audit'].includes(dialog)" :account="account" :section="dialog"
      @close="dialog = ''" @family-updated="emit('family-updated', $event)" @notifications-changed="refreshNotifications" />
  </div>
</template>

<style scoped>
.profile { position: relative; width: fit-content; margin-left: auto; }
.chip { display: flex; align-items: center; gap: .65rem; padding: .35rem .9rem .35rem .4rem; border: 1px solid var(--color-border); border-radius: 999px; background: var(--color-surface); font: inherit; text-align: left; cursor: pointer; }
.chip:hover { border-color: var(--color-border-strong); }
.avatar { display: grid; width: 36px; height: 36px; flex: none; place-items: center; border-radius: 50%; background: linear-gradient(135deg, #85d9d8, #a9a7f5); color: #182440; font-weight: 850; }
.avatar.large { width: 52px; height: 52px; margin-bottom: .4rem; font-size: 1.3rem; }
.who { display: grid; line-height: 1.25; min-width: 0; }
.who strong { color: var(--color-heading); font-size: .9rem; } .who small { color: var(--color-text-muted); font-size: .75rem; }
.popover { position: absolute; right: 0; top: calc(100% + .5rem); z-index: 20; display: grid; width: 18rem; padding: .5rem; border: 1px solid var(--color-border); border-radius: 16px; background: var(--color-surface); box-shadow: 0 18px 48px #22345826; }
.info { display: grid; justify-items: start; gap: .1rem; padding: .75rem .75rem 1rem; border-bottom: 1px solid var(--color-border); }
.info strong { color: var(--color-heading); } .info small { color: var(--color-text-muted); overflow-wrap: anywhere; }
.popover > button { padding: .75rem; border: 0; border-radius: 10px; background: none; color: var(--color-text); font: inherit; font-weight: 700; text-align: left; cursor: pointer; }
.popover > button.danger { margin-top: .25rem; border-top: 1px solid var(--color-border); border-radius: 0 0 10px 10px; color: var(--color-danger); }
.popover > button:disabled { opacity: .55; cursor: wait; }
.popover > button:hover:not(:disabled) { background: var(--color-surface-mute); }
.backdrop { position: fixed; inset: 0; z-index: 50; display: grid; place-items: center; padding: 1rem; background: #0f172a99; }
.modal { width: min(100%, 24rem); padding: 1.75rem; border-radius: 18px; background: var(--color-surface); box-shadow: 0 24px 60px #0f172a55; }
.modal h2 { margin: 0; color: var(--color-heading); font-size: 1.3rem; }
.modal label { display: block; margin: 1.2rem 0 .4rem; color: var(--color-text); font-weight: 700; }
.modal input { width: 100%; min-height: 44px; padding: .6rem; border: 1px solid var(--color-border-strong); border-radius: 10px; background: var(--color-surface-soft); color: var(--color-heading); font: inherit; }
.modal p { margin: .6rem 0 0; } .ok { color: #236a59; } .error { color: #a23550; }
.buttons { display: flex; gap: .6rem; margin-top: 1rem; }
.buttons button { flex: 1; min-height: 44px; border: 0; border-radius: 10px; background: #4658cb; color: #fff; font: inherit; font-weight: 800; cursor: pointer; }
.buttons button:hover:not(:disabled) { background: #3748b3; } .buttons button:disabled { opacity: .6; cursor: wait; }
.buttons .cancel { background: var(--color-surface-mute); color: var(--color-text); }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 2px; }
.lang { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: .5rem .75rem; font-weight: 700; color: var(--color-text); }
.lang select { padding: .35rem .5rem; border: 1px solid var(--color-border); border-radius: 8px; background: var(--color-surface-mute); color: var(--color-text); font: inherit; cursor: pointer; }
.popover > button.theme { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.switch { position: relative; width: 38px; height: 22px; flex: none; border-radius: 999px; background: var(--color-border-strong); transition: background .15s; }
.switch i { position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform .15s; }
.switch.on { background: var(--color-primary); } .switch.on i { transform: translateX(16px); }
.families { display: grid; padding: .4rem 0; border-bottom: 1px solid var(--color-border); }
.families small { padding: .4rem .75rem; color: var(--color-text-muted); font-size: .68rem; font-weight: 800; letter-spacing: .1em; }
.families button { display: flex; justify-content: space-between; gap: 1rem; padding: .6rem .75rem; border: 0; border-radius: 10px; background: none; color: var(--color-text); font: inherit; text-align: left; cursor: pointer; }
.families button:hover:not(:disabled) { background: var(--color-surface-mute); }
.families button[aria-checked="true"] { color: var(--color-heading); font-weight: 800; }
.families .error { margin: .2rem .75rem; color: var(--color-danger); font-size: .8rem; }
.preference-error { margin: .4rem .75rem; color: var(--color-danger); font-size: .8rem; }
</style>
