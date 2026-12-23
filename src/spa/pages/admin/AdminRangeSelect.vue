<script setup>
import { t } from '@/services/i18n.js'

defineProps({
  modelValue: { type: Number, required: true },
  metric: { type: String, required: true },
  disabled: { type: Boolean, default: false }
})
const emit = defineEmits(['update:modelValue'])
</script>

<template>
  <label>
    <span>{{ t('admin.window') }}</span>
    <select :value="modelValue" :disabled="disabled"
      :aria-label="t('admin.windowFor', { metric })"
      @change="emit('update:modelValue', Number($event.target.value))">
      <option v-for="days in [7, 30, 90, 365]" :key="days" :value="days">{{ days }}</option>
    </select>
  </label>
</template>

<style scoped>
label { display: inline-flex; flex-wrap: wrap; align-items: center; gap: .4rem; color: var(--color-text-muted); font-size: .85rem; }
select { min-height: 44px; padding: .5rem; border: 1px solid var(--color-border-strong); border-radius: 10px; background: var(--color-surface-soft); color: var(--color-text); font: inherit; cursor: pointer; }
select:disabled { opacity: .6; cursor: wait; }
</style>
