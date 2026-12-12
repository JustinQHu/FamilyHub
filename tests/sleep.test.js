import assert from 'node:assert/strict'
import test from 'node:test'
import { gainToDecibels, makeNoiseSamples, nextWakeTime, volumeToGain } from '../src/services/sleepAudio.js'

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
