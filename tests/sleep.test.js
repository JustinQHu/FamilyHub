import assert from 'node:assert/strict'
import test from 'node:test'
import { gainToDecibels, makeNoiseSamples, nextWakeTime, noiseToWav, volumeToGain } from '../src/services/sleepAudio.js'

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

test('generated WAV contains mono PCM samples at the requested gain', async () => {
  const wav = noiseToWav(new Float32Array([-1, 0, 0.5, 1]), 44100, 0.3)
  const bytes = await wav.arrayBuffer()
  const view = new DataView(bytes)
  assert.equal(wav.type, 'audio/wav')
  assert.equal(Buffer.from(bytes, 0, 4).toString(), 'RIFF')
  assert.equal(view.getUint32(4, true), 44)
  assert.equal(Buffer.from(bytes, 8, 4).toString(), 'WAVE')
  assert.equal(view.getUint16(20, true), 1)
  assert.equal(view.getUint16(22, true), 1)
  assert.equal(view.getUint32(24, true), 44100)
  assert.equal(view.getUint16(34, true), 16)
  assert.equal(view.getUint32(40, true), 8)
  assert.deepEqual([0, 1, 2, 3].map(i => view.getInt16(44 + i * 2, true)), [-9830, 0, 4915, 9830])

  const muted = new DataView(await noiseToWav(new Float32Array([1, -1]), 44100, 0).arrayBuffer())
  assert.equal(muted.getInt16(44, true), 0)
  assert.equal(muted.getInt16(46, true), 0)
})
