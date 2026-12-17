import assert from 'node:assert/strict'
import test from 'node:test'
import {
  attachAudioStream, createBundledRecordingStream, createNoiseStream, createRecordedStream, makeNoiseSamples,
  nextWakeTime, normalizeSoundSettings, recordingSounds, sessionEndTime, volumeToGain
} from '../../src/spa/services/sleepAudio.js'
import { encodeVoiceWav } from '../../src/spa/services/voiceRecording.js'
import { appendPlaybackEvent, loadPlaybackEvents } from '../../src/spa/services/sleepPlaybackLog.js'

test('playback diagnostics opt-in is browser-local, defaults off, and follows storage changes', async () => {
  const saved = new Map()
  const storage = {
    getItem: key => saved.get(key) ?? null,
    setItem: (key, value) => saved.set(key, value)
  }
  const events = new EventTarget()
  globalThis.window = Object.assign(new EventTarget(), { localStorage: storage })
  let createPlaybackDiagnosticsPreference, playbackDiagnosticsKey
  try {
    ;({ createPlaybackDiagnosticsPreference, playbackDiagnosticsKey } = await import('../../src/spa/services/playbackDiagnosticsPreference.js'))
  } finally {
    delete globalThis.window
  }
  const preference = createPlaybackDiagnosticsPreference(() => storage, events)
  assert.equal(preference.enabled.value, false)
  preference.setEnabled(true)
  assert.equal(saved.get(playbackDiagnosticsKey), 'true')
  assert.equal(preference.enabled.value, true)
  assert.equal(createPlaybackDiagnosticsPreference(() => storage, new EventTarget()).enabled.value, true)

  saved.set(playbackDiagnosticsKey, 'false')
  events.dispatchEvent(Object.assign(new Event('storage'), { key: 'unrelated' }))
  assert.equal(preference.enabled.value, true)
  events.dispatchEvent(Object.assign(new Event('storage'), { key: playbackDiagnosticsKey }))
  assert.equal(preference.enabled.value, false)
  saved.set(playbackDiagnosticsKey, 'true')
  events.dispatchEvent(Object.assign(new Event('storage'), { key: null }))
  assert.equal(preference.enabled.value, true)
  preference.setEnabled(false)
  assert.equal(saved.get(playbackDiagnosticsKey), 'false')
})

test('playback diagnostics opt-in reports storage failures and stays off', async () => {
  const storage = {
    getItem: () => { throw new Error('Storage unavailable') },
    setItem: () => { throw new Error('Storage unavailable') }
  }
  globalThis.window = Object.assign(new EventTarget(), { localStorage: { getItem: () => null } })
  let createPlaybackDiagnosticsPreference
  try {
    ;({ createPlaybackDiagnosticsPreference } = await import('../../src/spa/services/playbackDiagnosticsPreference.js'))
  } finally {
    delete globalThis.window
  }
  const oldWarn = console.warn
  console.warn = () => {}
  try {
    const preference = createPlaybackDiagnosticsPreference(() => storage, new EventTarget())
    assert.equal(preference.enabled.value, false)
    assert.equal(preference.storageError.value, true)
    preference.setEnabled(true)
    assert.equal(preference.enabled.value, false)
    assert.equal(preference.storageError.value, true)
  } finally {
    console.warn = oldWarn
  }
})

test('playback diagnostics preserve an interruption before a later deadline check across reloads', () => {
  const saved = new Map()
  const storage = { getItem: key => saved.get(key) ?? null, setItem: (key, value) => saved.set(key, value) }
  const scheduledEnd = '2026-12-14T12:00:00.000Z'
  let events = appendPlaybackEvent([], 'audio-pause', { scheduledEnd }, new Date('2026-12-14T05:00:00Z'))
  events = appendPlaybackEvent(events, 'stopped', { reason: 'deadline-reached', scheduledEnd }, new Date('2026-12-14T13:00:00Z'))
  storage.setItem('sound-a', JSON.stringify(events))
  assert.deepEqual(loadPlaybackEvents(storage, 'sound-a'), events)
  assert.deepEqual(loadPlaybackEvents(storage, 'sound-b'), [])
  assert.equal(events[0].observedAt, '2026-12-14T05:00:00.000Z')
  assert.equal(events[1].observedAt, '2026-12-14T13:00:00.000Z')
  assert.equal(events[1].scheduledEnd, scheduledEnd)
})

test('playback diagnostics retain only the latest 100 events and reject corrupt saved logs', () => {
  let events = []
  for (let i = 0; i < 105; i++) events = appendPlaybackEvent(events, 'context-state-change', { contextTimeSeconds: i })
  assert.equal(events.length, 100)
  assert.equal(events[0].contextTimeSeconds, 5)
  assert.equal(events.at(-1).contextTimeSeconds, 104)
  for (const saved of ['{', '{}', '[{"event":"stopped","observedAt":"invalid"}]']) {
    assert.throws(() => loadPlaybackEvents({ getItem: () => saved }, 'sound-a'))
  }
  assert.throws(() => loadPlaybackEvents({ getItem: () => { throw new Error('Storage unavailable') } }, 'sound-a'),
    /Storage unavailable/)
})

test('overnight schedule and diagnostic offsets use Eastern local time in winter and summer', () => {
  const originalTZ = process.env.TZ
  process.env.TZ = 'America/New_York'
  try {
    for (const [start, expectedEnd, offset] of [
      ['2026-12-13T21:30:00-05:00', '2026-12-14T12:00:00.000Z', -300],
      ['2026-07-13T21:30:00-04:00', '2026-07-14T11:00:00.000Z', -240]
    ]) {
      const now = new Date(start)
      const end = sessionEndTime({ stopMode: 'at-time', wakeTime: '07:00' }, now)
      assert.equal(end.toISOString(), expectedEnd)
      assert.equal((end - now) / 3600000, 9.5)
      const [entry] = appendPlaybackEvent([], 'start-requested', { scheduledEnd: end.toISOString() }, now)
      assert.equal(entry.timeZone, 'America/New_York')
      assert.equal(entry.utcOffsetMinutes, offset)
    }
  } finally {
    if (originalTZ === undefined) delete process.env.TZ
    else process.env.TZ = originalTZ
  }
})

test('attaching the existing stream after recording loads does not interrupt playback', () => {
  let assigned
  let assignments = 0
  const audio = {
    paused: true,
    get srcObject() { return assigned },
    set srcObject(value) {
      assignments++
      assigned = value
      this.paused = true
    }
  }
  const stream = {}
  attachAudioStream(audio, stream)
  audio.paused = false
  attachAudioStream(audio, stream)
  assert.equal(audio.paused, false)
  assert.equal(assignments, 1)

  const anotherStream = {}
  attachAudioStream(audio, anotherStream)
  assert.equal(audio.srcObject, anotherStream)
  assert.equal(assignments, 2)
})

test('wake time is the next occurrence, including the following day', () => {
  const now = new Date(2026, 11, 11, 22, 30)
  assert.deepEqual(nextWakeTime('23:00', now), new Date(2026, 11, 11, 23, 0))
  assert.deepEqual(nextWakeTime('07:00', now), new Date(2026, 11, 12, 7, 0))
  assert.deepEqual(nextWakeTime('22:30', now), new Date(2026, 11, 12, 22, 30))
  assert.throws(() => nextWakeTime('25:00', now), /valid wake time/)
})

test('existing sleep settings retain their scheduled stop when loaded', () => {
  const legacy = { bedtime: '22:00', wakeTime: '07:00', noise: 'brown', volume: 15 }
  assert.deepEqual(normalizeSoundSettings(legacy), {
    ...legacy, stopMode: 'at-time', durationMinutes: 30
  })
  assert.equal(normalizeSoundSettings({ ...legacy, stopMode: 'continuous', durationMinutes: 45 }).stopMode, 'continuous')
  assert.throws(() => normalizeSoundSettings({ ...legacy, stopMode: 'unknown' }), /Invalid sound settings/)
  assert.throws(() => normalizeSoundSettings({ ...legacy, durationMinutes: 0 }), /Invalid sound settings/)
})

test('sessions can play continuously, end after a duration, or stop at a chosen time', () => {
  const now = new Date(2026, 11, 11, 22, 30)
  assert.equal(sessionEndTime({ stopMode: 'continuous' }, now), null)
  assert.deepEqual(sessionEndTime({ stopMode: 'duration', durationMinutes: 45 }, now), new Date(2026, 11, 11, 23, 15))
  assert.deepEqual(sessionEndTime({ stopMode: 'at-time', wakeTime: '07:00' }, now), new Date(2026, 11, 12, 7, 0))
  assert.throws(() => sessionEndTime({ stopMode: 'duration', durationMinutes: 0 }, now), /valid session duration/)
  assert.throws(() => sessionEndTime({ stopMode: 'duration', durationMinutes: 1441 }, now), /valid session duration/)
})

test('each noise produces finite, distinct samples with a continuous loop boundary', () => {
  const samples = ['white', 'pink', 'brown'].map(type => {
    let seed = 7
    const random = () => {
      seed = (seed * 16807) % 2147483647
      return seed / 2147483647
    }
    return makeNoiseSamples(type, 2000, 1000, random)
  })

  for (const data of samples) {
    assert.ok(data.every(Number.isFinite))
    assert.equal(data.at(-1), data[99])
  }
  assert.notDeepEqual(samples[0], samples[1])
  assert.notDeepEqual(samples[1], samples[2])
  assert.throws(() => makeNoiseSamples('unknown', 10, 1000), /valid noise/)
})

test('noise crossfade maintains power instead of fading down at the loop', () => {
  let normalPower = 0
  let fadePower = 0
  for (let seed = 1; seed <= 200; seed++) {
    let state = seed
    const random = () => {
      state = (state * 16807) % 2147483647
      return state / 2147483647
    }
    const samples = makeNoiseSamples('white', 2000, 1000, random)
    for (let i = 40; i < 60; i++) {
      normalPower += samples[500 + i] ** 2
      fadePower += samples[1900 + i] ** 2
    }
  }
  assert.ok(fadePower / normalPower > 0.9 && fadePower / normalPower < 1.1)
})

test('noise plays as a continuously looping stream with adjustable gain', () => {
  const destination = { stream: {} }
  const gain = { gain: {}, connect: target => assert.equal(target, destination) }
  const source = {
    connect: target => {
      assert.equal(target, gain)
      return target
    },
    start: () => { source.started = true }
  }
  const context = {
    sampleRate: 1000,
    createBuffer: (channels, length, rate) => {
      assert.equal(channels, 1)
      assert.equal(rate, 1000)
      return { length, copyToChannel: samples => assert.equal(samples.length, length) }
    },
    createBufferSource: () => source,
    createGain: () => gain,
    createMediaStreamDestination: () => destination
  }
  const result = createNoiseStream(context, 'pink', 15)
  assert.equal(result.stream, destination.stream)
  assert.equal(result.gain.gain.value, volumeToGain(15))
  assert.equal(source.loop, true)
  assert.equal(source.loopStart, 0.1)
  assert.equal(source.started, true)
})

test('bundled recordings are valid saved settings and play with a seamless stereo loop', async (t) => {
  const saved = { bedtime: '22:00', wakeTime: '07:00', volume: 15, stopMode: 'continuous', durationMinutes: 30 }
  assert.deepEqual(recordingSounds, ['rain', 'ocean', 'waterfall', 'wind', 'stream', 'fan', 'lullaby'])
  for (const noise of recordingSounds) assert.equal(normalizeSoundSettings({ ...saved, noise }).noise, noise)
  const channels = [new Float32Array(1000).fill(0.1), new Float32Array(1000).fill(0.2)]
  const buffer = { duration: 1, sampleRate: 1000, length: 1000, numberOfChannels: 2, getChannelData: i => channels[i] }
  const destination = { stream: {} }
  const gain = { gain: {}, connect: target => assert.equal(target, destination) }
  const source = { connect: () => gain, start: (...args) => { source.startArgs = args } }
  const context = { decodeAudioData: async () => buffer, createBufferSource: () => source, createGain: () => gain }
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response(new Uint8Array([1])))
  const result = await createBundledRecordingStream(context, 'rain', 15, undefined, destination)
  assert.equal(fetchMock.mock.calls[0].arguments[0], '/sounds/rain.mp3')
  assert.equal(result.stream, destination.stream)
  assert.equal(source.loop, true)
  assert.equal(source.loopStart, 0.1)
  assert.deepEqual(source.startArgs, [0, 0])
  assert.equal(gain.gain.value, volumeToGain(15))
  for (const samples of channels) assert.equal(samples.at(-1), samples[99])
})

test('wind skips its quiet opening on start and on every seamless loop', async (t) => {
  const samples = new Float32Array(4000)
  for (let i = 2000; i < samples.length; i++) samples[i] = (i - 1999) / 4000
  const buffer = { duration: 4, sampleRate: 1000, length: 4000, numberOfChannels: 1, getChannelData: () => samples }
  const destination = { stream: {} }
  const gain = { gain: {}, connect: () => destination }
  const source = { connect: () => gain, start: (...args) => { source.startArgs = args } }
  const context = { decodeAudioData: async () => buffer, createBufferSource: () => source, createGain: () => gain }
  t.mock.method(globalThis, 'fetch', async () => new Response(new Uint8Array([1])))

  await createBundledRecordingStream(context, 'wind', 15, undefined, destination)
  assert.deepEqual(source.startArgs, [0, 2])
  assert.equal(source.loopStart, 2.1)
  assert.equal(source.loopEnd, 4)
  assert.equal(samples.at(-1), samples[2099])

  context.decodeAudioData = async () => ({ duration: 2.2 })
  await assert.rejects(createBundledRecordingStream(context, 'wind', 15, undefined, destination), /too short/)
})

test('recording loading surfaces errors and aborts before starting audio', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response('', { status: 404 }))
  await assert.rejects(createBundledRecordingStream({}, 'rain', 15), /Could not load sound recording/)
  await assert.rejects(createBundledRecordingStream({}, '../bad', 15), /valid sound recording/)
  fetchMock.mock.mockImplementation(async () => new Response(new Uint8Array([1])))
  const controller = new AbortController()
  const context = {
    decodeAudioData: async () => { controller.abort(); return {} },
    createBufferSource: () => { throw new Error('must not start') }
  }
  await assert.rejects(createBundledRecordingStream(context, 'wind', 15, controller.signal), { name: 'AbortError' })
})

test('fan recording is saved and loaded as a local audio asset', async (t) => {
  const saved = { bedtime: '22:00', wakeTime: '07:00', volume: 5, stopMode: 'duration', durationMinutes: 30, noise: 'fan' }
  assert.equal(normalizeSoundSettings(saved).noise, 'fan')
  const buffer = { duration: 1, sampleRate: 10, length: 10, numberOfChannels: 1, getChannelData: () => new Float32Array(10) }
  const destination = { stream: {} }
  const gain = { gain: {}, connect: () => destination }
  const source = { connect: () => gain, start: () => {} }
  const context = { decodeAudioData: async () => buffer, createBufferSource: () => source, createGain: () => gain }
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response(new Uint8Array([1])))
  await createBundledRecordingStream(context, 'fan', 5, undefined, destination)
  assert.equal(fetchMock.mock.calls[0].arguments[0], '/sounds/fan.wav')
})

test('new baby sounds and caregiver voice are valid saved settings', () => {
  const saved = { bedtime: '22:00', wakeTime: '07:00', volume: 5, stopMode: 'duration', durationMinutes: 30 }
  for (const noise of ['brown', 'wind', 'stream', 'lullaby', 'voice']) {
    assert.equal(normalizeSoundSettings({ ...saved, noise }).noise, noise)
  }
})

test('local recordings stop loading when cancelled and reject short audio', async () => {
  const controller = new AbortController()
  const context = { decodeAudioData: async () => { controller.abort(); return {} } }
  await assert.rejects(createRecordedStream(context, new ArrayBuffer(0), 5, controller.signal), { name: 'AbortError' })
  await assert.rejects(createRecordedStream({ decodeAudioData: async () => ({ duration: 0.2 }) }, new ArrayBuffer(0), 5),
    /too short/)
})

test('voice recording encodes mono PCM WAV and clips out-of-range samples', async () => {
  const blob = encodeVoiceWav([new Float32Array([-2, -0.5]), new Float32Array([0, 0.5, 2])], 48000)
  const bytes = await blob.arrayBuffer()
  const view = new DataView(bytes)
  assert.equal(blob.type, 'audio/wav')
  assert.equal(String.fromCharCode(...new Uint8Array(bytes, 0, 4)), 'RIFF')
  assert.equal(String.fromCharCode(...new Uint8Array(bytes, 8, 4)), 'WAVE')
  assert.equal(view.getUint32(24, true), 48000)
  assert.equal(view.getUint32(40, true), 10)
  assert.deepEqual([0, 1, 2, 3, 4].map(i => view.getInt16(44 + i * 2, true)),
    [-32768, -16384, 0, 16383, 32767])
})
