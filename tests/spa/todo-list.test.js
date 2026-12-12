import assert from 'node:assert/strict'
import test from 'node:test'
import { createPinia, setActivePinia } from 'pinia'
import { useTodoListStore } from '../src/stores/TodoList.js'
import { useCompletedListStore } from '../src/stores/CompletedList.js'
import { useSpinListStore } from '../src/stores/SpinList.js'

test('renaming a pending activity preserves its count, history and selection', () => {
  setActivePinia(createPinia())
  const pending = useTodoListStore()
  const completed = useCompletedListStore()
  const spinner = useSpinListStore()
  pending.addItem('Old name', 2)
  completed.items.push({ name: 'Old name', count: 2 })
  spinner.selectItem({ name: 'Old name', count: 2 })

  pending.renameItem(0, '  New name  ')

  assert.deepEqual(pending.items, [{ name: 'New name', count: 2 }])
  assert.deepEqual(completed.items, [{ name: 'New name', count: 2 }])
  assert.equal(spinner.selectedItem, pending.items[0])
  completed.completeItem(spinner.selectedItem.name)
  assert.equal(completed.getCount('New name'), 3)
})

test('invalid or conflicting names leave all activities unchanged', () => {
  setActivePinia(createPinia())
  const pending = useTodoListStore()
  const completed = useCompletedListStore()
  pending.addItem('Original', 1)
  pending.addItem('Other')
  completed.items.push({ name: 'Original', count: 1 }, { name: 'Finished', count: 1 })

  assert.throws(() => pending.renameItem(0, '  '), /Enter an activity name/)
  assert.throws(() => pending.renameItem(0, 'x'.repeat(201)), /200 characters/)
  assert.throws(() => pending.renameItem(0, ' Other '), /pending list/)
  assert.throws(() => pending.renameItem(0, 'Finished'), /completed list/)
  assert.throws(() => pending.renameItem(99, 'New'), /no longer exists/)
  pending.renameItem(0, ' Original ')
  assert.deepEqual(pending.items, [{ name: 'Original', count: 1 }, { name: 'Other', count: 0 }])
  assert.deepEqual(completed.items, [{ name: 'Original', count: 1 }, { name: 'Finished', count: 1 }])
})
