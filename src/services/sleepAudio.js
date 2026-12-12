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
  // Equal-power blending avoids a volume dip when unrelated noise segments overlap.
  const fade = Math.min(Math.floor(sampleRate * 0.1), Math.floor(length / 2))
  for (let i = 0; i < fade; i++) {
    const angle = (i + 1) / fade * Math.PI / 2
    samples[length - fade + i] = samples[length - fade + i] * Math.cos(angle) + samples[i] * Math.sin(angle)
  }
  return samples
}

export function createNoiseStream(context, type, volume) {
  const buffer = context.createBuffer(1, context.sampleRate * 20, context.sampleRate)
  buffer.copyToChannel(makeNoiseSamples(type, buffer.length, context.sampleRate), 0)
  const source = context.createBufferSource()
  source.buffer = buffer
  source.loop = true
  source.loopStart = 0.1
  const gain = context.createGain()
  gain.gain.value = volumeToGain(volume)
  const destination = context.createMediaStreamDestination()
  source.connect(gain).connect(destination)
  source.start()
  return { source, gain, stream: destination.stream }
}
