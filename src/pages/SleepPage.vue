<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import {
  createNoiseStream, normalizeSoundSettings, sessionEndTime, volumeToGain
} from '../services/sleepAudio.js'

const storageKey = 'familyplanner-acoustic-sleep-v1'
const settings = reactive({
  bedtime: '22:00', wakeTime: '07:00', noise: 'pink', volume: 15,
  stopMode: 'continuous', durationMinutes: 30
})
const form = ref(null)
const status = ref('')
const error = ref('')
const playing = ref(false)
const starting = ref(false)
const paused = ref(false)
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
const mediaActions = new Set()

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
    error.value = 'Check the duration and sleep schedule before saving your settings.'
    return false
  }
  try {
    localStorage.setItem(storageKey, JSON.stringify(validSettings))
    error.value = ''
    return true
  } catch {
    error.value = 'Could not save settings on this device. Check your browser storage permissions.'
    return false
  }
}

function saveSoundSettings() {
  if (saveSettings()) status.value = 'Sound settings saved on this device.'
}

function stopSound(message) {
  clearTimeout(timer)
  playbackVersion++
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
      error.value = 'Could not release the audio device. Reload the page if audio continues.'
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
    stopSound(settings.stopMode === 'at-time' ? 'Sound stopped at your chosen time.' : 'Sound stopped at the end of your session.')
  } else {
    clearTimeout(timer)
    timer = setTimeout(checkStopTime, Math.min(remaining, 60_000))
  }
}

function playingStatus() {
  return stopAt
    ? `Sound playing until ${stopAt.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}.`
    : 'Sound playing until you stop it.'
}

async function resumeSound() {
  if (!audio) return
  checkStopTime()
  if (!audio) return
  const currentAudio = audio
  const version = playbackVersion
  try {
    await Promise.all([context.resume(), currentAudio.play()])
    if (audio === currentAudio && version === playbackVersion && context.state === 'running') {
      paused.value = false
      status.value = playingStatus()
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = 'playing'
    }
  } catch {
    if (audio === currentAudio && version === playbackVersion) {
      paused.value = true
      error.value = 'Could not resume audio. Select Resume sound to try again.'
    }
  }
}

async function startSound() {
  if (starting.value || playing.value || !form.value.reportValidity()) return
  saveSettings()
  starting.value = true
  status.value = 'Starting sound...'
  try {
    stopAt = sessionEndTime(settings)
    const AudioContext = window.AudioContext || window.webkitAudioContext
    if (!AudioContext) throw new Error('Audio playback is not supported in this browser.')
    const newAudio = new Audio()
    if (!('srcObject' in newAudio)) throw new Error('Continuous audio is not supported in this browser.')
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
    const noise = createNoiseStream(newContext, settings.noise, settings.volume)
    source = noise.source
    gain = noise.gain
    stream = noise.stream
    newAudio.srcObject = stream
    newContext.onstatechange = () => {
      if (context === newContext && playing.value && newContext.state !== 'running') {
        status.value = 'Audio is interrupted by your browser or device. Select Resume sound to try again.'
        paused.value = true
      }
    }
    newAudio.onplay = () => {
      if (audio !== newAudio || newAudio.paused) return
      paused.value = false
      status.value = playingStatus()
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = 'playing'
    }
    newAudio.onpause = () => {
      if (audio !== newAudio || !newAudio.paused) return
      paused.value = true
      status.value = stopAt ? 'Sound paused. Resume it before your session ends.' : 'Sound paused.'
      if ('mediaSession' in navigator) navigator.mediaSession.playbackState = 'paused'
    }
    newAudio.onerror = () => {
      if (audio !== newAudio) return
      stopSound('')
      error.value = 'Audio playback failed. Start the sound again to retry.'
    }
    await Promise.all([newContext.resume(), newAudio.play()])
    if (disposed || audio !== newAudio) return
    if (newContext.state !== 'running') throw new Error('Audio could not start. Check your browser and device settings.')
    playing.value = true
    status.value = playingStatus()
    if ('mediaSession' in navigator) {
      if ('MediaMetadata' in window) {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: `${settings.noise[0].toUpperCase()}${settings.noise.slice(1)} noise`,
          artist: 'Sound Space'
        })
      }
      setMediaAction('play', () => void resumeSound())
      setMediaAction('pause', () => audio?.pause())
      setMediaAction('stop', () => stopSound('Sound stopped.'))
      navigator.mediaSession.playbackState = 'playing'
    }
    checkStopTime()
  } catch (cause) {
    stopSound('')
    error.value = cause instanceof Error ? cause.message : 'Could not start audio playback.'
  } finally {
    starting.value = false
  }
}

function updateVolume() {
  if (gain) gain.gain.value = volumeGain.value
}

onMounted(() => {
  try {
    const saved = localStorage.getItem(storageKey)
    if (saved !== null) {
      Object.assign(settings, normalizeSoundSettings(JSON.parse(saved)))
    }
  } catch {
    error.value = 'Could not load saved sound settings. Check your browser storage or save your settings again.'
  }
  document.addEventListener('visibilitychange', checkStopTime)
  window.addEventListener('focus', checkStopTime)
})
onUnmounted(() => {
  disposed = true
  document.removeEventListener('visibilitychange', checkStopTime)
  window.removeEventListener('focus', checkStopTime)
  stopSound('')
})
</script>

<template>
  <main class="sleep-page">
    <header>
      <p class="eyebrow">Make space for you</p>
      <h1>Sound Space</h1>
      <p>Find your background sound for focus, meditation, naps, sleep, or a moment to unwind.</p>
    </header>
    <div class="sleep-card">
      <form ref="form" @submit.prevent="saveSoundSettings">
        <section>
          <h2>Your session</h2>
          <fieldset :disabled="playing || starting">
            <legend>When should the sound stop?</legend>
            <label class="choice"><input v-model="settings.stopMode" type="radio" name="stop-mode" value="continuous"> <span><strong>When I stop it</strong><small>Play continuously</small></span></label>
            <label class="choice"><input v-model="settings.stopMode" type="radio" name="stop-mode" value="duration"> <span><strong>After a duration</strong><small>For a timed session</small></span></label>
            <label class="choice"><input v-model="settings.stopMode" type="radio" name="stop-mode" value="at-time"> <span><strong>At a set time</strong><small>For a sleep schedule</small></span></label>
          </fieldset>
          <div v-if="settings.stopMode === 'duration'" class="times session-detail">
            <label>Duration (minutes) <input v-model.number="settings.durationMinutes" type="number" min="1" max="1440" step="1" required :disabled="playing || starting"></label>
          </div>
          <div v-if="settings.stopMode === 'at-time'" class="session-detail">
            <div class="times">
              <label>Bedtime <input v-model="settings.bedtime" type="time" required :disabled="playing || starting"></label>
              <label>Stop time <input v-model="settings.wakeTime" type="time" required :disabled="playing || starting"></label>
            </div>
            <p class="session-help">Bedtime is for reference only; start the sound yourself.</p>
          </div>
        </section>
        <section>
          <h2>Background sound</h2>
          <fieldset :disabled="playing || starting">
            <legend>Choose a noise</legend>
            <label class="choice"><input v-model="settings.noise" type="radio" name="noise" value="white" required> <span><strong>White noise</strong><small>Even and airy</small></span></label>
            <label class="choice"><input v-model="settings.noise" type="radio" name="noise" value="pink"> <span><strong>Pink noise</strong><small>Soft and balanced</small></span></label>
            <label class="choice"><input v-model="settings.noise" type="radio" name="noise" value="brown"> <span><strong>Brown noise</strong><small>Deep and gentle</small></span></label>
          </fieldset>
          <label class="volume">
            <span>App volume <span class="volume-value" aria-hidden="true">{{ settings.volume }}%</span></span>
            <input v-model.number="settings.volume" type="range" min="0" max="100" step="1" :disabled="starting"
              :aria-valuetext="`${settings.volume} percent`"
              aria-describedby="volume-help" @input="updateVolume" @change="playing && saveSettings()">
          </label>
          <p id="volume-help" class="volume-help">App volume is not a measured sound level.</p>
          <div class="volume-help">
            <p><strong>Listening guide</strong> &mdash; start low and use the quietest comfortable setting.</p>
            <ul>
              <li><strong>Sleep and naps:</strong> around 30 dBA or less for a quiet room.</li>
              <li><strong>Focus:</strong> around 35 dBA or less for a quiet background.</li>
              <li><strong>Meditation and relaxation:</strong> keep it soft; 30&ndash;35 dBA is a quiet-room reference.</li>
            </ul>
            <p>These are approximate room-noise references, not proven ideal sound levels. Don’t raise the volume to reach them. See the <a href="https://www.who.int/publications/i/item/a68672" target="_blank" rel="noopener noreferrer">WHO noise guidelines</a>.</p>
            <p>dBA is the sound level at your listening position, including background noise. This app cannot measure it: the slider is not a dB meter. Use a sound level meter; phone meter apps are estimates and cannot accurately measure headphones.</p>
          </div>
        </section>
        <div class="actions">
          <button type="submit" class="secondary" :disabled="playing || starting">Save settings</button>
          <button type="button" :disabled="playing || starting" @click="startSound">Start sound</button>
          <button v-if="playing && paused" type="button" @click="resumeSound">Resume sound</button>
          <button type="button" class="secondary" :disabled="!playing" @click="stopSound('Sound stopped.')">Stop sound</button>
        </div>
        <p v-if="status" class="status" role="status" aria-live="polite">{{ status }}</p>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </form>
      <p class="note">Settings are saved only in this browser on this device. Start the sound yourself. Sound can continue when you switch pages or lock your screen. Keep the app open: browser or device restrictions may interrupt playback or delay stopping. This is not an alarm.</p>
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
fieldset { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .6rem; padding: 0; border: 0; }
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
@media (max-width: 700px) { fieldset { grid-template-columns: 1fr; } }
@media (max-width: 520px) { .sleep-page { padding-top: 1.5rem; } }
@media (max-width: 400px) { .times { grid-template-columns: 1fr; } }
</style>
