import test from 'node:test'
import assert from 'node:assert/strict'
import { validateTransport } from '../../scripts/deploy/transport.mjs'

const privateConfig = {
  DEPLOY_TRANSPORT: 'tailscale',
  HEADSCALE_URL: 'https://headscale.example.com:8443',
  TAILSCALE_VERSION: '1.106.6',
  HEADSCALE_AUTH_KEY: 'test-key',
  VPS_HOST: '100.64.0.1'
}

test('public transport remains the default and invalid transports fail', () => {
  assert.doesNotThrow(() => validateTransport({}))
  assert.doesNotThrow(() => validateTransport({ DEPLOY_TRANSPORT: 'public' }))
  assert.throws(() => validateTransport({ DEPLOY_TRANSPORT: 'private' }), /DEPLOY_TRANSPORT/)
})

test('tailscale transport requires an HTTPS Headscale origin, stable version and auth key', () => {
  assert.doesNotThrow(() => validateTransport(privateConfig))
  for (const HEADSCALE_URL of ['', 'http://example.com', 'https://example.com/path', 'https://example.com:99999']) {
    assert.throws(() => validateTransport({ ...privateConfig, HEADSCALE_URL }), /HEADSCALE_URL/)
  }
  for (const TAILSCALE_VERSION of ['', 'latest', '1.79.9', '1.80.0-beta']) {
    assert.throws(() => validateTransport({ ...privateConfig, TAILSCALE_VERSION }), /TAILSCALE_VERSION/)
  }
  assert.doesNotThrow(() => validateTransport({ ...privateConfig, TAILSCALE_VERSION: '1.80.0' }))
  assert.throws(() => validateTransport({ ...privateConfig, HEADSCALE_AUTH_KEY: '' }), /HEADSCALE_AUTH_KEY/)
})

test('tailscale transport accepts only IPv4 addresses in the Tailscale range', () => {
  for (const VPS_HOST of ['100.64.0.0', '100.127.255.255']) {
    assert.doesNotThrow(() => validateTransport({ ...privateConfig, VPS_HOST }))
  }
  for (const VPS_HOST of ['', '100.63.255.255', '100.128.0.0', '100.64.0.256', 'example.com', '::1']) {
    assert.throws(() => validateTransport({ ...privateConfig, VPS_HOST }), /VPS_HOST/)
  }
})
