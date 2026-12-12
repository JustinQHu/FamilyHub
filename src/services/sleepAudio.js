export function volumeToGain(volume) {
  return (volume / 100) ** 2 * 0.3
}

export function gainToDecibels(gain) {
  return 20 * Math.log10(gain)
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
  // Blend the end into the beginning to prevent a click when the buffer loops.
  const fade = Math.min(Math.floor(sampleRate * 0.1), Math.floor(length / 2))
  for (let i = 0; i < fade; i++) {
    const weight = (i + 1) / fade
    samples[length - fade + i] = samples[length - fade + i] * (1 - weight) + samples[i] * weight
  }
  return samples
}

export function noiseToWav(samples, sampleRate, gain) {
  const buffer = new ArrayBuffer(44 + samples.length * 2)
  const view = new DataView(buffer)
  const writeText = (offset, text) => {
    for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i))
  }
  writeText(0, 'RIFF')
  view.setUint32(4, buffer.byteLength - 8, true)
  writeText(8, 'WAVE')
  writeText(12, 'fmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, sampleRate, true)
  view.setUint32(28, sampleRate * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  writeText(36, 'data')
  view.setUint32(40, samples.length * 2, true)
  for (let i = 0; i < samples.length; i++) {
    const sample = Math.max(-1, Math.min(1, samples[i] * gain))
    view.setInt16(44 + i * 2, Math.round(sample * (sample < 0 ? 32768 : 32767)), true)
  }
  return new Blob([buffer], { type: 'audio/wav' })
}
