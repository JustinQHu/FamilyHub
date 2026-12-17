<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import VoiceRecording from './VoiceRecording.vue'
import {
  attachAudioStream, createBundledRecordingStream, createNoiseStream, createRecordedStream, recordingSounds, normalizeSoundSettings, sessionEndTime, volumeToGain
} from '@/services/sleepAudio.js'
import { loadVoiceRecording } from '@/services/voiceRecording.js'
import { appendPlaybackEvent, loadPlaybackEvents } from '@/services/sleepPlaybackLog.js'
import { playbackDiagnostics } from '@/services/playbackDiagnosticsPreference.js'
import { t } from '@/services/i18n.js'

const props = defineProps({
  appId: { type: String, default: '' },
  appName: { type: String, default: '' },
  legacySettings: { type: Boolean, default: false },
  baby: { type: Boolean, default: false },
  active: { type: Boolean, default: true }
})
const oldStorageKey = 'familyplanner-acoustic-sleep-v1'
const storageKey = props.appId ? `familyhub-sound-space-${props.appId}` : oldStorageKey
const diagnosticsKey = `${storageKey}-playback-log`
const playbackEvents = ref([])
const diagnosticsError = ref('')
const diagnosticsText = computed(() => JSON.stringify(playbackEvents.value, null, 2))
const diagnosticsEnabled = playbackDiagnostics.enabled
const settings = reactive({
  bedtime: '22:00', wakeTime: '07:00', noise: 'pink', volume: props.baby ? 5 : 15,
  stopMode: props.baby ? 'duration' : 'continuous', durationMinutes: 30
})
const form = ref(null)
const status = ref('')
const error = ref('')
const playing = ref(false)
const starting = ref(false)
const paused = ref(false)
const voiceAvailable = ref(false)
const voiceBusy = ref(props.baby)
const volumeGain = computed(() => volumeToGain(settings.volume))
let audio
let context
let source
let gain
let stream
let previousAudioSessionType
let stopAt
let timer
let disposed = false
let playbackVersion = 0
let loadController
const mediaActions = new Set()

function logPlayback(event, details = {}) {
  if (!diagnosticsEnabled.value) return
  playbackEvents.value = appendPlaybackEvent(playbackEvents.value, event, {
    scheduledEnd: stopAt?.toISOString() ?? null,
    scheduledEndLocal: stopAt?.toString() ?? null,
    visibility: document.visibilityState,
    audioPaused: audio?.paused ?? null,
    contextState: context?.state ?? null,
    contextTimeSeconds: context?.currentTime ?? null,
    ...details
  })
  try {
    localStorage.setItem(diagnosticsKey, JSON.stringify(playbackEvents.value))
  } catch (cause) {
    diagnosticsError.value = t('sleep.diagnosticsError')
    console.warn('Could not save playback diagnostics.', cause)
  }
}

function clearDiagnostics() {
  try {
    localStorage.removeItem(diagnosticsKey)
    playbackEvents.value = []
    diagnosticsError.value = ''
  } catch (cause) {
    diagnosticsError.value = t('sleep.diagnosticsError')
    console.warn('Could not clear playback diagnostics.', cause)
  }
}

function observePage(event) {
  logPlayback(event.type, { sessionActive: playing.value || starting.value })
  if (event.type === 'visibilitychange' || event.type === 'focus' || event.type === 'pageshow') checkStopTime()
}

function setMediaAction(action, handler) {
  try {
    navigator.mediaSession.setActionHandler(action, handler)
    if (handler) mediaActions.add(action)
    else mediaActions.delete(action)
  } catch (cause) {
    console.warn(`Media control "${action}" is unavailable.`, cause)
  }
}

function saveSettings() {
  if (!form.value.reportValidity()) return false
  let validSettings
  try {
    validSettings = normalizeSoundSettings(settings)
  } catch {
    error.value = t('sleep.err.check')
    return false
  }
  try {
    localStorage.setItem(storageKey, JSON.stringify(validSettings))
    error.value = ''
    return true
  } catch {
    error.value = t('sleep.err.storage')
    return false
  }
}

function saveSoundSettings() {
  if (saveSettings()) status.value = t('sleep.saved')
}

function stopSound(message, reason = 'button-stop') {
  if (audio || playing.value || starting.value) logPlayback('stopped', { reason })
  clearTimeout(timer)
  playbackVersion++
  loadController?.abort()
  loadController = null
  if (audio) {
    const oldAudio = audio
    audio = null
    oldAudio.pause()
    oldAudio.srcObject = null
    oldAudio.removeAttribute('src')
    oldAudio.load()
  }
  if (source) {
    source.stop()
    source.disconnect()
    source = null
  }
  if (stream) {
    for (const track of stream.getTracks()) track.stop()
    stream = null
  }
  if (context) {
    const oldContext = context
    context = null
    oldContext.onstatechange = null
    void oldContext.close().catch(() => {
      error.value = t('sleep.err.release')
    })
  }
  gain = null
  if (previousAudioSessionType !== undefined) {
    try {
      navigator.audioSession.type = previousAudioSessionType
    } catch (cause) {
      console.warn('Could not restore the audio session type.', cause)
    }
    previousAudioSessionType = undefined
  }
  if ('mediaSession' in navigator) {
    navigator.mediaSession.playbackState = 'none'
    navigator.mediaSession.metadata = null
    for (const action of mediaActions) setMediaAction(action, null)
  }
  playing.value = false
  paused.value = false
  status.value = message
}

function checkStopTime() {
  if (!audio || !stopAt) return
  const remaining = stopAt.getTime() - Date.now()
  if (remaining <= 0) {
    const message = settings.stopMode === 'at-time' ? 'sleep.stoppedAtTime' : 'sleep.stoppedEnd'
    stopSound(t(diagnosticsEnabled.value ? `${message}Diagnostics` : message), 'deadline-reached')
  } else {
    clearTimeout(timer)
    timer = setTimeout(checkStopTime, Math.min(remaining, 60_000))
  }
}

function playingStatus() {
  return stopAt
    ? t('sleep.playingUntil', { time: stopAt.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) })
    : t('sleep.playing')
}

async function resumeSound() {
  if (!audio) return
  checkStopTime()
  if (!audio) return
  const currentAudio = audio
  const version = playbackVersion
  logPlayback('resume-requested')
  try {
    await Promise.all([context.resume(), currentAudio.play()])
    if (audio === currentAudio && version === playbackVersion && context.state === 'running') {
      paused.value = false
      status.value = playingStatus()
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = 'playing'
    }
  } catch {
    if (audio === currentAudio && version === playbackVersion) {
      logPlayback('resume-failed')
      paused.value = true
      error.value = t('sleep.err.resume')
    }
  }
}

async function startSound() {
  if (starting.value || playing.value || voiceBusy.value) return
  if (settings.noise === 'voice' && !voiceAvailable.value) {
    error.value = t('baby.voiceMissing')
    return
  }
  if (!form.value.reportValidity()) return
  saveSettings()
  starting.value = true
  status.value = t('sleep.starting')
  const version = playbackVersion
  try {
    stopAt = sessionEndTime(settings)
    logPlayback('start-requested', { sound: settings.noise, stopMode: settings.stopMode })
    const AudioContext = window.AudioContext || window.webkitAudioContext
    if (!AudioContext) throw new Error(t('sleep.err.unsupported'))
    const newAudio = new Audio()
    if (!('srcObject' in newAudio)) throw new Error(t('sleep.err.noContinuous'))
    audio = newAudio
    if (navigator.audioSession) {
      try {
        const oldType = navigator.audioSession.type
        navigator.audioSession.type = 'playback'
        previousAudioSessionType = oldType
      } catch (cause) {
        console.warn('Could not configure the audio session for background playback.', cause)
      }
    }
    context = new AudioContext()
    const newContext = context
    loadController = new AbortController()
    const signal = loadController.signal
    let noise
    let playbackStarted = false
    if (recordingSounds.includes(settings.noise) || settings.noise === 'voice') {
      const destination = newContext.createMediaStreamDestination()
      stream = destination.stream
      attachAudioStream(newAudio, stream)
      const playback = Promise.all([newContext.resume(), newAudio.play()])
      const recording = settings.noise === 'voice'
        ? loadVoiceRecording(props.appId).then(blob => {
          if (!blob?.size) throw new Error(t('baby.voiceMissing'))
          return blob.arrayBuffer()
        }).then(data => createRecordedStream(newContext, data, settings.volume, signal, destination))
        : createBundledRecordingStream(newContext, settings.noise, settings.volume, signal, destination)
      ;[noise] = await Promise.all([recording, playback])
      playbackStarted = true
    } else {
      noise = createNoiseStream(newContext, settings.noise, settings.volume)
    }
    if (disposed || version !== playbackVersion) {
      noise.source.stop()
      noise.source.disconnect()
      for (const track of noise.stream.getTracks()) track.stop()
      return
    }
    loadController = null
    source = noise.source
    gain = noise.gain
    stream = noise.stream
    attachAudioStream(newAudio, stream)
    newContext.onstatechange = () => {
      if (context === newContext) logPlayback('context-state-change')
      if (context === newContext && playing.value && newContext.state !== 'running') {
        status.value = t('sleep.interrupted')
        paused.value = true
      }
    }
    newAudio.onplay = () => {
      if (audio !== newAudio || newAudio.paused) return
      logPlayback('audio-play')
      paused.value = false
      status.value = playingStatus()
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = 'playing'
    }
    newAudio.onpause = () => {
      if (audio !== newAudio || !newAudio.paused) return
      logPlayback('audio-pause')
      paused.value = true
      status.value = stopAt ? t('sleep.pausedUntil') : t('sleep.paused')
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = 'paused'
    }
    newAudio.onerror = () => {
      if (audio !== newAudio) return
      stopSound('', 'audio-error')
      error.value = t('sleep.err.failed')
    }
    for (const event of ['waiting', 'stalled', 'ended']) {
      newAudio.addEventListener(event, () => {
        if (audio === newAudio) logPlayback(`audio-${event}`)
      })
    }
    if (!playbackStarted) await Promise.all([newContext.resume(), newAudio.play()])
    if (disposed || audio !== newAudio) return
    if (newContext.state !== 'running') throw new Error(t('sleep.err.cannotStart'))
    playing.value = true
    logPlayback('started')
    paused.value = newAudio.paused
    status.value = paused.value ? (stopAt ? t('sleep.pausedUntil') : t('sleep.paused')) : playingStatus()
    if ('mediaSession' in navigator) {
      if ('MediaMetadata' in window) {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: t(`sleep.${settings.noise}`),
          artist: t(props.baby ? 'nav.babySound' : 'sleep.artist')
        })
      }
      setMediaAction('play', () => void resumeSound())
      setMediaAction('pause', () => {
        logPlayback('media-pause')
        audio?.pause()
      })
      setMediaAction('stop', () => stopSound(t('sleep.stopped'), 'media-stop'))
      navigator.mediaSession.playbackState = paused.value ? 'paused' : 'playing'
    }
    checkStopTime()
  } catch (cause) {
    if (!disposed && version === playbackVersion) {
      stopSound('', 'start-error')
      error.value = cause instanceof Error ? cause.message : t('sleep.err.start')
    }
  } finally {
    starting.value = false
  }
}

function updateVolume() {
  if (gain) gain.gain.value = volumeGain.value
}

function updateVoiceAvailability(available) {
  voiceAvailable.value = available
}

function voiceDeleted() {
  if (settings.noise === 'voice') {
    settings.noise = 'pink'
    saveSettings()
  }
}

function selectVoice() {
  settings.noise = 'voice'
  saveSettings()
}

onMounted(() => {
  let diagnosticsInitialized = false
  watch(diagnosticsEnabled, enabled => {
    const event = diagnosticsInitialized ? 'diagnostics-enabled' : 'page-mounted'
    diagnosticsInitialized = true
    if (!enabled) {
      playbackEvents.value = []
      diagnosticsError.value = ''
      return
    }
    try {
      playbackEvents.value = loadPlaybackEvents(localStorage, diagnosticsKey)
    } catch (cause) {
      diagnosticsError.value = t('sleep.diagnosticsError')
      console.warn('Could not load playback diagnostics.', cause)
    }
    logPlayback(event)
  }, { immediate: true, flush: 'sync' })
  try {
    const saved = localStorage.getItem(storageKey)
      ?? (props.legacySettings ? localStorage.getItem(oldStorageKey) : null)
    if (saved !== null) {
      Object.assign(settings, normalizeSoundSettings(JSON.parse(saved)))
    }
  } catch {
    error.value = t('sleep.err.load')
  }
  document.addEventListener('visibilitychange', observePage)
  for (const event of ['focus', 'pagehide', 'pageshow']) window.addEventListener(event, observePage)
})
onUnmounted(() => {
  disposed = true
  document.removeEventListener('visibilitychange', observePage)
  for (const event of ['focus', 'pagehide', 'pageshow']) window.removeEventListener(event, observePage)
  stopSound('', 'component-unmounted')
})
</script>

<template>
  <main class="sleep-page">
    <header>
      <p class="eyebrow">{{ t(baby ? 'baby.eyebrow' : 'sleep.eyebrow') }}</p>
      <h1>{{ appName || t(baby ? 'nav.babySound' : 'sleep.title') }}</h1>
      <p>{{ t(baby ? 'baby.intro' : 'sleep.intro') }}</p>
    </header>
    <div class="sleep-card">
      <form ref="form" @submit.prevent="saveSoundSettings">
        <p v-if="baby" class="baby-guidance">{{ t('baby.guidance') }} <a href="https://www.healthychildren.org/English/news/Pages/sounds-the-alarm-on-excessive-noise-and-risks-to-children.aspx" target="_blank" rel="noopener noreferrer">{{ t('baby.guidanceLink') }}</a></p>
        <section>
          <h2>{{ t('sleep.session') }}</h2>
          <fieldset :disabled="playing || starting">
            <legend>{{ t('sleep.whenStop') }}</legend>
            <label class="choice"><input v-model="settings.stopMode" type="radio" name="stop-mode" value="continuous"> <span><strong>{{ t('sleep.continuous') }}</strong><small>{{ t('sleep.continuousHint') }}</small></span></label>
            <label class="choice"><input v-model="settings.stopMode" type="radio" name="stop-mode" value="duration"> <span><strong>{{ t('sleep.duration') }}</strong><small>{{ t('sleep.durationHint') }}</small></span></label>
            <label class="choice"><input v-model="settings.stopMode" type="radio" name="stop-mode" value="at-time"> <span><strong>{{ t('sleep.atTime') }}</strong><small>{{ t('sleep.atTimeHint') }}</small></span></label>
          </fieldset>
          <div v-if="settings.stopMode === 'duration'" class="times session-detail">
            <label>{{ t('sleep.durationMinutes') }} <input v-model.number="settings.durationMinutes" type="number" min="1" max="1440" step="1" required :disabled="playing || starting"></label>
          </div>
          <div v-if="settings.stopMode === 'at-time'" class="session-detail">
            <div class="times">
              <label>{{ t('sleep.bedtime') }} <input v-model="settings.bedtime" type="time" required :disabled="playing || starting"></label>
              <label>{{ t('sleep.stopTime') }} <input v-model="settings.wakeTime" type="time" required :disabled="playing || starting"></label>
            </div>
            <p class="session-help">{{ t('sleep.bedtimeHelp') }}</p>
          </div>
        </section>
        <section>
          <h2>{{ t('sleep.background') }}</h2>
          <fieldset :disabled="playing || starting">
            <legend>{{ t('sleep.noiseGroup') }}</legend>
            <label class="choice"><input v-model="settings.noise" type="radio" name="noise" value="white" required> <span><strong>{{ t('sleep.white') }}</strong><small>{{ t('sleep.whiteHint') }}</small></span></label>
            <label class="choice"><input v-model="settings.noise" type="radio" name="noise" value="pink"> <span><strong>{{ t('sleep.pink') }}</strong><small>{{ t('sleep.pinkHint') }}</small></span></label>
            <label class="choice"><input v-model="settings.noise" type="radio" name="noise" value="brown"> <span><strong>{{ t('sleep.brown') }}</strong><small>{{ t('sleep.brownHint') }}</small></span></label>
          </fieldset>
          <fieldset class="nature" :disabled="playing || starting">
            <legend>{{ t('sleep.recordings') }}</legend>
            <label v-for="sound in recordingSounds" :key="sound" class="choice">
              <input v-model="settings.noise" type="radio" name="noise" :value="sound">
              <span><strong>{{ t(`sleep.${sound}`) }}</strong><small>{{ t(`sleep.${sound}Hint`) }}</small></span>
            </label>
            <label v-if="baby" class="choice">
              <input v-model="settings.noise" type="radio" name="noise" value="voice" :disabled="!voiceAvailable">
              <span><strong>{{ t('sleep.voice') }}</strong><small>{{ t('sleep.voiceHint') }}</small></span>
            </label>
          </fieldset>
          <VoiceRecording v-if="baby" :app-id="appId" :active="active" :disabled="playing || starting"
            @availability="updateVoiceAvailability" @busy="voiceBusy = $event" @select="selectVoice"
            @deleted="voiceDeleted" @error="error = $event" />
          <details class="credits">
            <summary>{{ t('sleep.credits') }}</summary>
            <ul>
              <li><a href="https://commons.wikimedia.org/wiki/File:Sound_of_light_rainfall.ogg" target="_blank" rel="noopener noreferrer">Sound of light rainfall</a> — Mijesty, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a></li>
              <li><a href="https://commons.wikimedia.org/wiki/File:Sea_waves.wav" target="_blank" rel="noopener noreferrer">Sea waves</a> — Ganesh Mohan T, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a></li>
              <li><a href="https://commons.wikimedia.org/wiki/File:Water_fall.ogg" target="_blank" rel="noopener noreferrer">Water fall</a> — Benzband, <a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 3.0</a></li>
              <li><a href="https://commons.wikimedia.org/wiki/File:Bourne_woods_windy_2020-05-05_0757.mp3" target="_blank" rel="noopener noreferrer">Bourne woods windy</a> — Robert EA Harvey, <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a></li>
              <li><a href="https://commons.wikimedia.org/wiki/File:Brook_sound.ogg" target="_blank" rel="noopener noreferrer">Brook sound</a> — TwoWings, <a href="https://creativecommons.org/licenses/by/3.0/" target="_blank" rel="noopener noreferrer">CC BY 3.0</a></li>
              <li><a href="https://commons.wikimedia.org/wiki/File:Sounds_made_by_a_fan.wav" target="_blank" rel="noopener noreferrer">Sounds made by a fan</a> — Doggo19292, <a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 3.0</a></li>
              <li><a href="https://commons.wikimedia.org/wiki/File:Lullaby_wound_up_clock_guten_abend_gute_nacht.ogg" target="_blank" rel="noopener noreferrer">Lullaby wound up clock</a> — stephan, <a href="https://commons.wikimedia.org/wiki/Template:PD-author" target="_blank" rel="noopener noreferrer">public domain</a></li>
            </ul>
            <p>{{ t('sleep.creditsChanges') }}</p>
          </details>
          <label class="volume">
            <span>{{ t('sleep.volume') }} <span class="volume-value" aria-hidden="true">{{ settings.volume }}%</span></span>
            <input v-model.number="settings.volume" type="range" min="0" max="100" step="1" :disabled="starting"
              :aria-valuetext="t('sleep.volumeText', { value: settings.volume })"
              aria-describedby="volume-help" @input="updateVolume" @change="playing && saveSettings()">
          </label>
          <p id="volume-help" class="volume-help">{{ t('sleep.volumeHelp') }}</p>
          <div v-if="!baby" class="volume-help">
            <p><strong>{{ t('sleep.guide') }}</strong> &mdash; {{ t('sleep.guideIntro') }}</p>
            <ul>
              <li><strong>{{ t('sleep.guideSleep') }}</strong> {{ t('sleep.guideSleepText') }}</li>
              <li><strong>{{ t('sleep.guideFocus') }}</strong> {{ t('sleep.guideFocusText') }}</li>
              <li><strong>{{ t('sleep.guideMeditation') }}</strong> {{ t('sleep.guideMeditationText') }}</li>
            </ul>
            <p>{{ t('sleep.guideNote') }} <a href="https://www.who.int/publications/i/item/a68672" target="_blank" rel="noopener noreferrer">{{ t('sleep.who') }}</a>.</p>
            <p>{{ t('sleep.dbaNote') }}</p>
          </div>
        </section>
        <div class="actions">
          <button type="submit" class="secondary" :disabled="playing || starting">{{ t('sleep.save') }}</button>
          <button type="button" :disabled="playing || starting || voiceBusy" @click="startSound">{{ t('sleep.start') }}</button>
          <button v-if="playing && paused" type="button" @click="resumeSound">{{ t('sleep.resume') }}</button>
          <button type="button" class="secondary" :disabled="!playing" @click="stopSound(t('sleep.stopped'))">{{ t('sleep.stop') }}</button>
        </div>
        <p v-if="status" class="status" role="status" aria-live="polite">{{ status }}</p>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </form>
      <details v-if="diagnosticsEnabled" class="diagnostics">
        <summary>{{ t('sleep.diagnostics') }}</summary>
        <p>{{ t('sleep.diagnosticsHelp') }}</p>
        <button type="button" class="secondary" @click="clearDiagnostics">{{ t('sleep.diagnosticsClear') }}</button>
        <pre>{{ diagnosticsText }}</pre>
      </details>
      <p v-if="diagnosticsEnabled && diagnosticsError" class="error" role="alert">{{ diagnosticsError }}</p>
      <p class="note">{{ t('sleep.note') }}</p>
    </div>
  </main>
</template>

<style scoped>
.sleep-page { width: min(100%, 52rem); margin: 0 auto; padding: 3rem 0; color: var(--color-text); }
header { margin-bottom: 2rem; }
.eyebrow { color: var(--color-primary-hover); font-size: .74rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
h1 { color: var(--color-heading); font-size: clamp(2rem, 4vw, 2.75rem); font-weight: 850; letter-spacing: -.04em; }
header p:last-child, .note { color: var(--color-text-muted); }
.sleep-card { padding: clamp(1.25rem, 3vw, 2rem); border: 1px solid var(--color-border); border-radius: 20px; background: var(--color-surface); box-shadow: var(--shadow-panel); }
section + section { margin-top: 2rem; padding-top: 1.75rem; border-top: 1px solid var(--color-border); }
h2 { margin-bottom: .75rem; color: var(--color-heading); font-size: 1.12rem; font-weight: 800; }
.times { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
.times label { display: grid; gap: .4rem; color: var(--color-text-muted); font-size: .9rem; font-weight: 700; }
input[type="time"], input[type="number"] { width: 100%; min-height: 48px; padding: .65rem .8rem; border: 1px solid var(--color-border-strong); border-radius: 10px; color: var(--color-heading); background: var(--color-surface-soft); font: inherit; }
.session-detail { margin-top: 1rem; }
.session-help { margin-top: .5rem; color: var(--color-text-muted); font-size: .85rem; }
.baby-guidance { margin-bottom: 1.5rem; color: var(--color-text-muted); font-size: .9rem; }
fieldset { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .6rem; padding: 0; border: 0; }
.nature, .credits { margin-top: 1.2rem; }
.credits { color: var(--color-text-muted); font-size: .82rem; }
.credits summary { cursor: pointer; }
.credits ul { padding-left: 1.25rem; }
legend { margin-bottom: .6rem; color: var(--color-text-muted); font-size: .9rem; }
.choice { display: flex; align-items: center; gap: .7rem; min-width: 0; padding: 1rem .75rem; border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-surface-soft); cursor: pointer; }
.choice:has(input:checked) { border-color: var(--color-primary); background: var(--color-primary-soft); }
.choice span { display: grid; }
.choice strong { color: var(--color-heading); font-weight: 700; }
small { color: var(--color-text-muted); }
.volume { display: grid; gap: .4rem; margin-top: 1.5rem; font-weight: 700; }
.volume-value { float: right; color: var(--color-primary-ink); font-weight: 700; }
.volume-help { color: var(--color-text-muted); font-size: .82rem; }
.volume-help p { margin-top: .5rem; }
.volume-help ul { margin: .4rem 0; padding-left: 1.25rem; }
input[type="range"] { width: 100%; }
input { accent-color: var(--color-primary); }
.actions { display: flex; flex-wrap: wrap; gap: .6rem; margin-top: 2rem; }
button { min-height: 46px; padding: .65rem 1rem; border: 1px solid var(--color-primary); border-radius: 10px; background: var(--color-primary); color: white; font: inherit; font-weight: 700; cursor: pointer; }
button:hover:not(:disabled) { background: var(--color-primary-hover); }
button.secondary { border-color: var(--color-border-strong); background: var(--color-surface); color: var(--color-heading); }
button.secondary:hover:not(:disabled) { background: var(--color-surface-soft); }
button:disabled { opacity: .5; cursor: not-allowed; }
.status, .error { margin: .8rem 0 0; }
.error { color: var(--color-danger); }
.note { margin: 1.5rem 0 0; padding-top: 1.25rem; border-top: 1px solid var(--color-border); font-size: .85rem; }
.diagnostics { margin-top: 1.5rem; color: var(--color-text-muted); font-size: .85rem; }
.diagnostics summary { cursor: pointer; }
.diagnostics pre { max-height: 24rem; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; }
@media (max-width: 700px) { fieldset { grid-template-columns: 1fr; } }
@media (max-width: 520px) { .sleep-page { padding-top: 1.5rem; } }
@media (max-width: 400px) { .times { grid-template-columns: 1fr; } }
</style>
