import { isIP } from 'node:net'
import { pathToFileURL } from 'node:url'

export function validateTransport({ DEPLOY_TRANSPORT = '', HEADSCALE_URL = '', TAILSCALE_VERSION = '', HEADSCALE_AUTH_KEY = '', VPS_HOST = '' }) {
  if (DEPLOY_TRANSPORT === '' || DEPLOY_TRANSPORT === 'public') return
  if (DEPLOY_TRANSPORT !== 'tailscale') throw new Error('DEPLOY_TRANSPORT must be public or tailscale')

  if (!/^https:\/\/[a-zA-Z0-9][a-zA-Z0-9.-]*(?::[0-9]+)?$/.test(HEADSCALE_URL)) {
    throw new Error('HEADSCALE_URL must be an HTTPS origin with a hostname and optional port')
  }
  try {
    new URL(HEADSCALE_URL)
  } catch {
    throw new Error('HEADSCALE_URL must be a valid HTTPS origin')
  }
  const version = /^(\d+)\.(\d+)\.(\d+)$/.exec(TAILSCALE_VERSION)
  if (!version || BigInt(version[1]) < 1n || (BigInt(version[1]) === 1n && BigInt(version[2]) < 80n)) {
    throw new Error('TAILSCALE_VERSION must be a stable MAJOR.MINOR.PATCH version of at least 1.80.0')
  }
  if (!HEADSCALE_AUTH_KEY) throw new Error('HEADSCALE_AUTH_KEY is required for tailscale deployment')
  if (isIP(VPS_HOST) !== 4 || Number(VPS_HOST.split('.')[0]) !== 100 ||
      Number(VPS_HOST.split('.')[1]) < 64 || Number(VPS_HOST.split('.')[1]) > 127) {
    throw new Error('VPS_HOST must be a Tailscale IPv4 address in 100.64.0.0/10')
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    validateTransport(process.env)
  } catch (error) {
    console.error(`::error::${error.message}`)
    process.exitCode = 1
  }
}
