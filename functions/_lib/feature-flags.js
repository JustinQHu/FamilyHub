export const FEATURE_FLAGS = Object.freeze({
  passcodeProtectionEnabled: true,
  plannerPersistenceEnabled: true
})

export function isPlannerPersistenceEnabled(flags = FEATURE_FLAGS) {
  return flags.passcodeProtectionEnabled && flags.plannerPersistenceEnabled
}
