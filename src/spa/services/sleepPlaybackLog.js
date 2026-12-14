const maxEvents = 100

export function loadPlaybackEvents(storage, key) {
  const saved = storage.getItem(key)
  if (saved === null) return []
  const events = JSON.parse(saved)
  if (!Array.isArray(events) || !events.every(entry =>
    entry && typeof entry.event === 'string' &&
    typeof entry.observedAt === 'string' && Number.isFinite(Date.parse(entry.observedAt)))) {
    throw new Error('Invalid playback diagnostics.')
  }
  return events.slice(-maxEvents)
}

export function appendPlaybackEvent(events, event, details, now = new Date()) {
  return [...events.slice(-(maxEvents - 1)), {
    ...details,
    event,
    observedAt: now.toISOString(),
    localTime: now.toString(),
    timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    utcOffsetMinutes: -now.getTimezoneOffset()
  }]
}
