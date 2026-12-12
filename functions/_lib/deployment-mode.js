export function deploymentMode(env) {
  const mode = env.DEPLOYMENT_MODE ?? 'simple'
  if (mode !== 'simple' && mode !== 'full') {
    throw new Error('DEPLOYMENT_MODE must be "simple" or "full".')
  }
  return mode
}
