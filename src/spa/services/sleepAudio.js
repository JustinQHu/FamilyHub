export const recordingSounds = ['rain', 'ocean', 'waterfall', 'wind', 'stream', 'fan', 'lullaby']
const noiseSounds = ['white', 'pink', 'brown']

export function attachAudioStream(audio, stream) {
  if (audio.srcObject !== stream) audio.srcObject = stream
}

export function volumeToGain(volume) {
  return (volume / 100) ** 2 * 0.3
}

export function nextWakeTime(wakeTime, now = new Date()) {
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(wakeTime)) {
    throw new Error('Enter a valid wake time.')
  }
  const [hours, minutes] = wakeTime.split(':').map(Number)
  const wake = new Date(now)
  wake.setHours(hours, minutes, 0, 0)
  if (wake <= now) {
    wake.setDate(wake.getDate() + 1)
  }
  return wake
}

export function normalizeSoundSettings(value) {
  const stopMode = value?.stopMode === undefined ? 'at-time' : value.stopMode
  const durationMinutes = value?.durationMinutes === undefined ? 30 : value.durationMinutes
  if (!value || typeof value !== 'object' ||
      !/^([01]\d|2[0-3]):[0-5]\d$/.test(value.bedtime) ||
      !/^([01]\d|2[0-3]):[0-5]\d$/.test(value.wakeTime) ||
      !['continuous', 'duration', 'at-time'].includes(stopMode) ||
      !Number.isInteger(durationMinutes) || durationMinutes < 1 || durationMinutes > 1440 ||
      ![...noiseSounds, ...recordingSounds, 'voice'].includes(value.noise) ||
      !Number.isInteger(value.volume) || value.volume < 0 || value.volume > 100) {
    throw new Error('Invalid sound settings.')
  }
  return {
    bedtime: value.bedtime, wakeTime: value.wakeTime, noise: value.noise,
    volume: value.volume, stopMode, durationMinutes
  }
}

export function sessionEndTime(settings, now = new Date()) {
  if (settings.stopMode === 'continuous') return null
  if (settings.stopMode === 'at-time') return nextWakeTime(settings.wakeTime, now)
  if (settings.stopMode === 'duration' && Number.isInteger(settings.durationMinutes) &&
      settings.durationMinutes >= 1 && settings.durationMinutes <= 1440) {
    return new Date(now.getTime() + settings.durationMinutes * 60_000)
  }
  throw new Error('Choose a valid session duration.')
}

export function makeNoiseSamples(type, length, sampleRate, random = Math.random) {
  if (!['white', 'pink', 'brown'].includes(type)) throw new Error('Choose a valid noise.')
  const samples = new Float32Array(length)
  let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0, brown = 0
  for (let i = 0; i < length; i++) {
    const white = random() * 2 - 1
    if (type === 'pink') {
      b0 = 0.99886 * b0 + white * 0.0555179
      b1 = 0.99332 * b1 + white * 0.0750759
      b2 = 0.96900 * b2 + white * 0.1538520
      b3 = 0.86650 * b3 + white * 0.3104856
      b4 = 0.55000 * b4 + white * 0.5329522
      b5 = -0.7616 * b5 - white * 0.0168980
      samples[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.11
      b6 = white * 0.115926
    } else if (type === 'brown') {
      brown = (brown + 0.02 * white) / 1.02
      samples[i] = brown * 3.5
    } else {
      samples[i] = white * 0.5
    }
  }
  // Equal-power blending avoids a volume dip when unrelated noise segments overlap.
  const fade = Math.min(Math.floor(sampleRate * 0.1), Math.floor(length / 2))
  for (let i = 0; i < fade; i++) {
    const angle = (i + 1) / fade * Math.PI / 2
    samples[length - fade + i] = samples[length - fade + i] * Math.cos(angle) + samples[i] * Math.sin(angle)
  }
  return samples
}

function playBuffer(context, buffer, volume, destination = context.createMediaStreamDestination(), offset = 0) {
  const source = context.createBufferSource()
  source.buffer = buffer
  source.loop = true
  source.loopStart = offset + 0.1
  if (offset > 0) source.loopEnd = buffer.duration
  const gain = context.createGain()
  gain.gain.value = volumeToGain(volume)
  source.connect(gain).connect(destination)
  source.start(0, offset)
  return { source, gain, stream: destination.stream }
}

export function createNoiseStream(context, type, volume) {
  const buffer = context.createBuffer(1, context.sampleRate * 20, context.sampleRate)
  buffer.copyToChannel(makeNoiseSamples(type, buffer.length, context.sampleRate), 0)
  return playBuffer(context, buffer, volume)
}

export async function createBundledRecordingStream(context, type, volume, signal, destination) {
  if (!recordingSounds.includes(type)) throw new Error('Choose a valid sound recording.')
  const response = await fetch(`/sounds/${type}.${type === 'fan' ? 'wav' : 'mp3'}`, { signal })
  if (!response.ok) throw new Error(`Could not load sound recording (${response.status}).`)
  return createRecordedStream(context, await response.arrayBuffer(), volume, signal, destination, type === 'wind' ? 2 : 0)
}

export async function createRecordedStream(context, data, volume, signal, destination, offset = 0) {
  const buffer = await context.decodeAudioData(data)
  if (signal?.aborted) throw new DOMException('Sound loading cancelled.', 'AbortError')
  if (buffer.duration <= offset + 0.2) throw new Error('Sound recording is too short.')
  const fade = Math.floor(buffer.sampleRate * 0.1)
  const start = Math.floor(offset * buffer.sampleRate)
  for (let channel = 0; channel < buffer.numberOfChannels; channel++) {
    const samples = buffer.getChannelData(channel)
    for (let i = 0; i < fade; i++) {
      const angle = (i + 1) / fade * Math.PI / 2
      samples[buffer.length - fade + i] = samples[buffer.length - fade + i] * Math.cos(angle) + samples[start + i] * Math.sin(angle)
    }
  }
  return playBuffer(context, buffer, volume, destination, offset)
}
