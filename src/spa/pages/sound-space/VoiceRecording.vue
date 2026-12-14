<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { deleteVoiceRecording, encodeVoiceWav, loadVoiceRecording, saveVoiceRecording } from '@/services/voiceRecording.js'
import { t } from '@/services/i18n.js'

const props = defineProps({
  appId: { type: String, required: true },
  active: { type: Boolean, default: true },
  disabled: { type: Boolean, default: false }
})
const emit = defineEmits(['availability', 'busy', 'select', 'deleted', 'error'])
const available = ref(false)
const state = ref('loading')
const message = ref('')
let disposed = false
let generation = 0
let microphone
let captureContext
let captureNode
let limitTimer
let chunks = []
let sampleCount = 0

function setState(value) {
  state.value = value
  emit('busy', !['idle', 'unavailable'].includes(value))
}

function setAvailable(value) {
  available.value = value
  emit('availability', value)
}

function releaseMicrophone() {
  clearTimeout(limitTimer)
  microphone?.getTracks().forEach(track => track.stop())
  microphone = null
  captureNode?.disconnect()
  captureNode = null
  if (captureContext) {
    const context = captureContext
    captureContext = null
    void context.close().catch(() => {
      if (!disposed) emit('error', t('baby.voiceReleaseError'))
    })
  }
}

function cancelCapture() {
  generation++
  releaseMicrophone()
  if (!disposed && state.value !== 'loading' && state.value !== 'saving') setState('idle')
}

async function startRecording() {
  const AudioContext = window.AudioContext || window.webkitAudioContext
  if (!navigator.mediaDevices?.getUserMedia || !AudioContext || !window.AudioWorkletNode) {
    emit('error', t('baby.voiceUnsupported'))
    return
  }
  const version = ++generation
  setState('requesting')
  message.value = ''
  emit('error', '')
  try {
    const captured = await navigator.mediaDevices.getUserMedia({ audio: true })
    if (disposed || !props.active || version !== generation) {
      captured.getTracks().forEach(track => track.stop())
      return
    }
    microphone = captured
    for (const track of captured.getAudioTracks()) {
      track.addEventListener('ended', () => {
        if (!disposed && version === generation && ['requesting', 'recording'].includes(state.value)) {
          cancelCapture()
          emit('error', t('baby.voiceRecordError'))
        }
      })
    }
    const context = new AudioContext()
    captureContext = context
    await context.audioWorklet.addModule('/voice-capture-worklet.js')
    if (disposed || !props.active || version !== generation) return
    await context.resume()
    if (disposed || !props.active || version !== generation) return
    chunks = []
    sampleCount = 0
    const node = new AudioWorkletNode(context, 'voice-capture')
    captureNode = node
    node.onprocessorerror = () => {
      if (disposed || version !== generation) return
      cancelCapture()
      setState('idle')
      emit('error', t('baby.voiceRecordError'))
    }
    node.port.onmessage = async event => {
      if (disposed || version !== generation) return
      if (event.data !== 'stopped') {
        const samples = event.data
        const remaining = context.sampleRate * 60 - sampleCount
        if (remaining > 0) {
          chunks.push(samples.subarray(0, remaining))
          sampleCount += Math.min(samples.length, remaining)
        }
        if (remaining <= samples.length && state.value === 'recording') stopRecording()
        return
      }
      releaseMicrophone()
      try {
        if (sampleCount <= context.sampleRate * 0.2) throw new Error('Recording too short')
        const blob = encodeVoiceWav(chunks, context.sampleRate)
        await saveVoiceRecording(props.appId, blob)
        if (!disposed) {
          setAvailable(true)
          setState('idle')
          message.value = t('baby.voiceSaved')
          emit('select')
        }
      } catch {
        if (!disposed) {
          setState('idle')
          emit('error', t('baby.voiceSaveError'))
        }
      }
    }
    context.createMediaStreamSource(captured).connect(node).connect(context.destination)
    setState('recording')
    limitTimer = setTimeout(stopRecording, 60_000)
  } catch {
    releaseMicrophone()
    if (!disposed && version === generation) {
      setState('idle')
      emit('error', t('baby.voiceMicError'))
    }
  }
}

function stopRecording() {
  if (!captureNode || state.value !== 'recording') return
  setState('saving')
  microphone?.getTracks().forEach(track => track.stop())
  microphone = null
  clearTimeout(limitTimer)
  captureNode.port.postMessage('stop')
}

async function removeRecording() {
  if (!window.confirm(t('baby.voiceDeleteConfirm'))) return
  setState('saving')
  emit('error', '')
  try {
    await deleteVoiceRecording(props.appId)
    if (!disposed) {
      setAvailable(false)
      setState('idle')
      message.value = t('baby.voiceDeleted')
      emit('deleted')
    }
  } catch {
    if (!disposed) {
      setState('idle')
      emit('error', t('baby.voiceDeleteError'))
    }
  }
}

watch(() => props.active, active => {
  if (!active && ['requesting', 'recording'].includes(state.value)) {
    cancelCapture()
    message.value = t('baby.voiceInterrupted')
  }
})
function handleVisibility() {
  if (document.hidden && ['requesting', 'recording'].includes(state.value)) {
    cancelCapture()
    message.value = t('baby.voiceInterrupted')
  }
}
onMounted(async () => {
  document.addEventListener('visibilitychange', handleVisibility)
  try {
    const blob = await loadVoiceRecording(props.appId)
    if (!disposed) {
      setAvailable(Boolean(blob?.size))
      setState('idle')
    }
  } catch {
    if (!disposed) {
      setState('unavailable')
      emit('error', t('baby.voiceLoadError'))
    }
  }
})
onUnmounted(() => {
  disposed = true
  cancelCapture()
  document.removeEventListener('visibilitychange', handleVisibility)
})
</script>

<template>
  <div class="voice">
    <h3>{{ t('baby.voiceTitle') }}</h3>
    <p>{{ t('baby.voicePrivacy') }}</p>
    <p>{{ available ? t('baby.voiceAvailable') : t('baby.voiceEmpty') }}</p>
    <div class="voice-actions">
      <button v-if="state !== 'recording'" type="button" class="secondary" :disabled="disabled || state !== 'idle'" @click="startRecording">{{ t(available ? 'baby.voiceReplace' : 'baby.voiceRecord') }}</button>
      <button v-else type="button" @click="stopRecording">{{ t('baby.voiceStop') }}</button>
      <button v-if="available" type="button" class="secondary" :disabled="disabled || state !== 'idle'" @click="removeRecording">{{ t('baby.voiceDelete') }}</button>
    </div>
    <p v-if="state === 'requesting'">{{ t('baby.voiceRequesting') }}</p>
    <p v-if="state === 'recording'" role="status">{{ t('baby.voiceRecording') }}</p>
    <p v-if="state === 'saving'" role="status">{{ t('baby.voiceSaving') }}</p>
    <p v-if="message" role="status">{{ message }}</p>
  </div>
</template>

<style scoped>
.voice { margin-top: 1.2rem; padding: 1rem; border: 1px solid var(--color-border); border-radius: 12px; }
h3 { color: var(--color-heading); font-size: 1rem; }
p { margin: .4rem 0; color: var(--color-text-muted); font-size: .85rem; }
.voice-actions { display: flex; flex-wrap: wrap; gap: .6rem; margin-top: .75rem; }
button { min-height: 46px; padding: .65rem 1rem; border: 1px solid var(--color-primary); border-radius: 10px; background: var(--color-primary); color: white; font: inherit; font-weight: 700; cursor: pointer; }
button.secondary { border-color: var(--color-border-strong); background: var(--color-surface); color: var(--color-heading); }
button:disabled { opacity: .5; cursor: not-allowed; }
</style>
