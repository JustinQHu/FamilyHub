import assert from 'node:assert/strict'
import test from 'node:test'
import {
  createNoiseStream, gainToDecibels, makeNoiseSamples, nextWakeTime,
  normalizeSoundSettings, sessionEndTime, volumeToGain
} from '../src/services/sleepAudio.js'

test('volume displays digital gain in decibels, including mute', () => {
  assert.equal(gainToDecibels(volumeToGain(0)), -Infinity)
  assert.equal(gainToDecibels(volumeToGain(15)).toFixed(1), '-43.4')
  assert.equal(gainToDecibels(volumeToGain(100)).toFixed(1), '-10.5')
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
