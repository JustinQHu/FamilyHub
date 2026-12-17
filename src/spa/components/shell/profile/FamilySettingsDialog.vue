<script setup>
import { onMounted, ref } from 'vue'
import { t, locale } from '@/services/i18n.js'
import { formatErrorMessage } from '@/services/api.js'
import { getPreferences, savePreferences, getFamilySettings, saveFamilySettings, getAudit, getNotifications, readNotification } from '@/services/settings.js'
import { playbackDiagnostics } from '@/services/playbackDiagnosticsPreference.js'

const props = defineProps({ account: { type: Object, required: true }, section: { type: String, required: true } })
const emit = defineEmits(['close', 'family-updated', 'notifications-changed'])
const family = ref(null)
const preferences = ref(null)
const events = ref([])
const offset = ref(0)
const error = ref('')
const message = ref('')
const busy = ref(false)
const { enabled: diagnosticsEnabled, storageError: diagnosticsPreferenceError, setEnabled: setDiagnosticsEnabled } = playbackDiagnostics

function updateDiagnostics(event) {
  setDiagnosticsEnabled(event.target.checked)
  event.target.checked = diagnosticsEnabled.value
}

async function load() {
  busy.value = true
  error.value = ''
  try {
    if (props.section === 'settings') {
      preferences.value = await getPreferences()
      if (props.account.activeFamily) family.value = await getFamilySettings()
    } else {
      if (!family.value) family.value = await getFamilySettings()
      events.value = []
      events.value = await (props.section === 'audit' ? getAudit(offset.value) : getNotifications(offset.value))
    }
  } catch (problem) {
    error.value = formatErrorMessage(problem)
  } finally {
    busy.value = false
  }
}

async function saveUserSettings() {
  busy.value = true
  error.value = message.value = ''
  try {
    await savePreferences({
      familyNotifications: preferences.value.familyNotifications,
      plannerNotifications: preferences.value.plannerNotifications
    })
    message.value = t('settings.saved')
  } catch (problem) {
    error.value = formatErrorMessage(problem)
  } finally {
    busy.value = false
  }
}

async function saveFamily() {
  busy.value = true
  error.value = message.value = ''
  try {
    const updated = await saveFamilySettings(family.value)
    emit('family-updated', updated)
    message.value = t('settings.saved')
  } catch (problem) {
    error.value = formatErrorMessage(problem)
  } finally {
    busy.value = false
  }
}

async function markRead(event) {
  busy.value = true
  error.value = ''
  try {
    await readNotification(event.id)
    event.read = true
    emit('notifications-changed')
  } catch (problem) {
    error.value = formatErrorMessage(problem)
  } finally {
    busy.value = false
  }
}

function page(delta) {
  offset.value = Math.max(0, offset.value + delta)
  load()
}

function displayDate(value) {
  return new Intl.DateTimeFormat(locale.value === 'zh' ? 'zh-CN' : 'en', {
    dateStyle: 'medium', timeStyle: 'short', timeZone: family.value?.timezone || 'UTC'
  }).format(new Date(value))
}

onMounted(load)
</script>

<template>
  <Teleport to="body">
    <div class="backdrop" @click.self="emit('close')">
      <section class="modal" role="dialog" aria-modal="true" aria-labelledby="settings-title">
        <h2 id="settings-title">{{ t(`settings.${section}`) }}</h2>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <p v-if="message" role="status">{{ message }}</p>
        <template v-if="section === 'settings'">
          <template v-if="preferences">
          <form v-if="family" @submit.prevent="saveFamily">
            <label>{{ t('settings.familyName') }}
              <input v-model="family.name" maxlength="255" required :disabled="account.activeFamily.role !== 'owner'">
            </label>
            <label>{{ t('settings.timezone') }}
              <input v-model="family.timezone" maxlength="100" required placeholder="America/New_York" :disabled="account.activeFamily.role !== 'owner'">
            </label>
            <button v-if="account.activeFamily.role === 'owner'" type="submit" :disabled="busy">{{ t('settings.saveFamily') }}</button>
          </form>
          <form @submit.prevent="saveUserSettings">
            <h3>{{ t('settings.notificationPreferences') }}</h3>
            <label class="check"><input v-model="preferences.familyNotifications" type="checkbox"> {{ t('settings.familyNotifications') }}</label>
            <label class="check"><input v-model="preferences.plannerNotifications" type="checkbox"> {{ t('settings.plannerNotifications') }}</label>
            <button type="submit" :disabled="busy">{{ t('settings.saveNotifications') }}</button>
          </form>
          </template>
          <section aria-labelledby="diagnostics-settings-title">
            <h3 id="diagnostics-settings-title">{{ t('settings.diagnostics') }}</h3>
            <label class="check"><input type="checkbox" :checked="diagnosticsEnabled" @change="updateDiagnostics"> {{ t('settings.enablePlaybackDiagnostics') }}</label>
            <p>{{ t('settings.playbackDiagnosticsHelp') }}</p>
            <p v-if="diagnosticsPreferenceError" class="error" role="alert">{{ t('settings.playbackDiagnosticsError') }}</p>
          </section>
        </template>
        <template v-else-if="section !== 'settings'">
          <p v-if="!busy && !events.length">{{ t('settings.empty') }}</p>
          <ul class="events">
            <li v-for="event in events" :key="event.id">
              <strong>{{ event.actor }}</strong> · {{ t(`event.${event.action}`) }}
              <small>{{ displayDate(event.createdAt) }}</small>
              <button v-if="section === 'notifications' && !event.read" type="button" :disabled="busy" @click="markRead(event)">{{ t('settings.markRead') }}</button>
            </li>
          </ul>
          <div class="pager">
            <button type="button" :disabled="busy || offset === 0" @click="page(-20)">{{ t('settings.previous') }}</button>
            <button type="button" :disabled="busy || events.length < 20" @click="page(20)">{{ t('settings.next') }}</button>
          </div>
        </template>
        <p v-if="busy" role="status">{{ t('app.loading') }}</p>
        <button type="button" class="close" @click="emit('close')">{{ t('common.close') }}</button>
      </section>
    </div>
  </Teleport>
</template>

<style scoped>
.backdrop { position: fixed; inset: 0; z-index: 60; display: grid; place-items: center; padding: 1rem; background: #0f172a99; }
.modal { width: min(100%, 34rem); max-height: 90vh; overflow-y: auto; padding: 1.5rem; border-radius: 18px; background: var(--color-surface); color: var(--color-text); }
h2, h3 { color: var(--color-heading); }
label:not(.check) { display: grid; gap: .3rem; margin: .8rem 0; font-weight: 700; }
input:not([type="checkbox"]) { padding: .6rem; border: 1px solid var(--color-border-strong); border-radius: 8px; background: var(--color-surface-soft); color: var(--color-text); font: inherit; }
.check { display: block; margin: .6rem 0; }
button { padding: .5rem .8rem; border: 0; border-radius: 8px; background: var(--color-secondary-soft); color: var(--color-secondary); font: inherit; font-weight: 700; cursor: pointer; }
button:disabled { opacity: .5; cursor: default; }
.close { margin-top: 1rem; }
.error { color: var(--color-danger); }
.events { list-style: none; padding: 0; }
.events li { padding: .7rem 0; border-bottom: 1px solid var(--color-border); }
.events small { display: block; color: var(--color-text-muted); }
.pager { display: flex; gap: .5rem; }
</style>
