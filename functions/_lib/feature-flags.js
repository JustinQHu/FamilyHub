import { deploymentMode } from './deployment-mode.js'

export function isPlannerPersistenceEnabled(env) {
  const mode = deploymentMode(env)
  return mode === 'simple' || mode === 'full'
}

export function isAuthenticationRequired(env) {
  const mode = deploymentMode(env)
  return mode === 'simple' || mode === 'full'
}
