import assert from 'node:assert/strict'
import test from 'node:test'
import {
  babyRecordingSounds, createNatureStream, createNoiseStream, createRecordedStream, makeNoiseSamples, natureSounds, nextWakeTime,
  normalizeSoundSettings, sessionEndTime, volumeToGain
} from '../../src/spa/services/sleepAudio.js'
import { encodeVoiceWav } from '../../src/spa/services/voiceRecording.js'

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

test('nature recordings are valid saved settings and play with a seamless stereo loop', async (t) => {
  const saved = { bedtime: '22:00', wakeTime: '07:00', volume: 15, stopMode: 'continuous', durationMinutes: 30 }
  for (const noise of natureSounds) assert.equal(normalizeSoundSettings({ ...saved, noise }).noise, noise)
  const channels = [new Float32Array(1000).fill(0.1), new Float32Array(1000).fill(0.2)]
  const buffer = { duration: 1, sampleRate: 1000, length: 1000, numberOfChannels: 2, getChannelData: i => channels[i] }
  const destination = { stream: {} }
  const gain = { gain: {}, connect: target => assert.equal(target, destination) }
  const source = { connect: () => gain, start: () => { source.started = true } }
  const context = { decodeAudioData: async () => buffer, createBufferSource: () => source, createGain: () => gain }
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response(new Uint8Array([1])))
  const result = await createNatureStream(context, 'rain', 15, undefined, destination)
  assert.equal(fetchMock.mock.calls[0].arguments[0], '/sounds/rain.mp3')
  assert.equal(result.stream, destination.stream)
  assert.equal(source.loop, true)
  assert.equal(source.loopStart, 0.1)
  assert.equal(source.started, true)
  assert.equal(gain.gain.value, volumeToGain(15))
  for (const samples of channels) assert.equal(samples.at(-1), samples[99])
})

test('nature recording loading surfaces errors and aborts before starting audio', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response('', { status: 404 }))
  await assert.rejects(createNatureStream({}, 'rain', 15), /Could not load sound recording/)
  await assert.rejects(createNatureStream({}, '../bad', 15), /valid nature sound/)
  fetchMock.mock.mockImplementation(async () => new Response(new Uint8Array([1])))
  const controller = new AbortController()
  const context = {
    decodeAudioData: async () => { controller.abort(); return {} },
    createBufferSource: () => { throw new Error('must not start') }
  }
  await assert.rejects(createNatureStream(context, 'wind', 15, controller.signal), { name: 'AbortError' })
})

test('baby fan recording is saved and loaded as a local audio asset', async (t) => {
  const saved = { bedtime: '22:00', wakeTime: '07:00', volume: 5, stopMode: 'duration', durationMinutes: 30, noise: 'fan' }
  assert.ok(babyRecordingSounds.includes('fan'))
  assert.equal(normalizeSoundSettings(saved).noise, 'fan')
  const buffer = { duration: 1, sampleRate: 10, length: 10, numberOfChannels: 1, getChannelData: () => new Float32Array(10) }
  const destination = { stream: {} }
  const gain = { gain: {}, connect: () => destination }
  const source = { connect: () => gain, start: () => {} }
  const context = { decodeAudioData: async () => buffer, createBufferSource: () => source, createGain: () => gain }
  const fetchMock = t.mock.method(globalThis, 'fetch', async () => new Response(new Uint8Array([1])))
  await createNatureStream(context, 'fan', 5, undefined, destination)
  assert.equal(fetchMock.mock.calls[0].arguments[0], '/sounds/fan.wav')
})

test('new baby sounds and caregiver voice are valid saved settings', () => {
  const saved = { bedtime: '22:00', wakeTime: '07:00', volume: 5, stopMode: 'duration', durationMinutes: 30 }
  for (const noise of ['brown', 'wind', 'stream', 'lullaby', 'voice']) {
    assert.equal(normalizeSoundSettings({ ...saved, noise }).noise, noise)
  }
  for (const sound of ['stream', 'lullaby']) assert.ok(babyRecordingSounds.includes(sound))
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
