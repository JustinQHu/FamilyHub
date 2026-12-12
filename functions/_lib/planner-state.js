export const EMPTY_PLANNER_STATE = Object.freeze({
  version: 1,
  pendingItems: [],
  completedItems: [],
  selectedItem: null,
  updatedAt: null
})

const normalizeItems = (items, label) => {
  if (!Array.isArray(items) || items.length > 500) {
    throw new Error(`${label} must be a list of no more than 500 activities.`)
  }

  const names = new Set()
  return items.map((item) => {
    if (
      !item
      || typeof item.name !== 'string'
      || item.name.trim().length === 0
      || item.name.length > 200
      || !Number.isSafeInteger(item.count)
      || item.count < 0
    ) {
      throw new Error(`${label} contains an invalid activity.`)
    }

    const name = item.name.trim()
    if (names.has(name)) throw new Error(`${label} contains a duplicate activity: ${name}`)
    names.add(name)
    return { name, count: item.count }
  })
}

export function validatePlannerState(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value) || value.version !== 1) {
    throw new Error('The Discussion data format is unsupported. Configure a new Discussion title or migrate the data.')
  }

  const updatedAt = value.updatedAt ?? null
  if (updatedAt !== null && (typeof updatedAt !== 'string' || Number.isNaN(Date.parse(updatedAt)))) {
    throw new Error('Planner data has an invalid update time.')
  }

  const pendingItems = normalizeItems(value.pendingItems, 'Pending activities')
  const selectedItem = value.selectedItem ?? null
  if (
    selectedItem !== null
    && (
      typeof selectedItem !== 'string'
      || !selectedItem.trim()
      || !pendingItems.some(({ name }) => name === selectedItem.trim())
    )
  ) {
    throw new Error('The selected spinner activity must match a pending activity.')
  }

  return {
    version: 1,
    pendingItems,
    completedItems: normalizeItems(value.completedItems, 'Completed activities'),
    selectedItem: selectedItem?.trim() ?? null,
    updatedAt
  }
}

export function parseDiscussionState(body) {
  const match = body.match(/```json\s*([\s\S]*?)\s*```/i)
  if (!match) {
    if (!body.trim()) return { ...EMPTY_PLANNER_STATE }
    throw new Error(
      'The configured GitHub Discussion has content but no FamilyHub JSON block. It may be an unrelated or legacy Discussion. Set DISCUSSION_TITLE to a new title or add valid FamilyHub data; existing content is not overwritten.'
    )
  }

  let parsed
  try {
    parsed = JSON.parse(match[1])
  } catch {
    throw new Error('The configured GitHub Discussion contains malformed planner data.')
  }
  return validatePlannerState(parsed)
}

export function discussionBody(state) {
  return `FamilyHub shared data\n\n\`\`\`json\n${JSON.stringify(state, null, 2)}\n\`\`\``
}
