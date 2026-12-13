<script setup>
import { computed } from 'vue'
import { t } from '../services/i18n.js'

const props = defineProps({
  group: { type: String, required: true },
  mode: { type: String, required: true },
  memberIds: { type: Array, required: true },
  members: { type: Array, required: true }
})
const emit = defineEmits(['update:mode', 'update:memberIds'])
const selected = computed({
  get: () => props.memberIds,
  set: value => emit('update:memberIds', value)
})
</script>

<template>
  <fieldset>
    <legend>{{ t('access.title') }}</legend>
    <label class="choice">
      <input type="radio" :name="group" value="all" :checked="mode === 'all'" @change="emit('update:mode', 'all')">
      {{ t('access.all') }}
    </label>
    <label class="choice">
      <input type="radio" :name="group" value="selected" :checked="mode === 'selected'" @change="emit('update:mode', 'selected')">
      {{ t('access.selected') }}
    </label>
    <div v-if="mode === 'selected'" class="members">
      <p v-if="!members.length">{{ t('access.noMembers') }}</p>
      <label v-for="member in members" :key="member.id" class="choice">
        <input v-model="selected" type="checkbox" :value="member.id">
        <span>{{ member.name || member.email }}<small v-if="member.name"> ({{ member.email }})</small></span>
      </label>
    </div>
    <p>{{ t('access.ownerAlways') }}</p>
  </fieldset>
</template>

<style scoped>
fieldset { display: grid; gap: .5rem; min-width: 0; margin: .5rem 0; padding: .8rem; border: 1px solid var(--color-border); border-radius: 10px; }
legend { font-weight: 700; }
.choice { display: flex; align-items: center; gap: .5rem; font-weight: 400; overflow-wrap: anywhere; }
input { width: auto; min-height: 0; margin: 0; }
.members { display: grid; gap: .5rem; padding-left: 1rem; }
p { margin: 0; color: var(--color-text-muted); font-size: .85rem; }
</style>
