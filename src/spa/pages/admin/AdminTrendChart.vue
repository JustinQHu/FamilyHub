<script setup>
import { computed } from 'vue'
import { t } from '@/services/i18n.js'
import AdminRangeSelect from './AdminRangeSelect.vue'

const props = defineProps({
  title: { type: String, required: true },
  points: { type: Array, required: true },
  series: { type: Array, required: true },
  days: { type: Number, required: true }
})
defineEmits(['update:days'])

const visiblePoints = computed(() => props.points.slice(-props.days))
const maxValue = computed(() => Math.max(1, ...visiblePoints.value.flatMap(point =>
  props.series.map(series => point[series.key])
)))
const lines = computed(() => props.series.map(series => ({
  ...series,
  coordinates: visiblePoints.value.map((point, index) => {
    const x = visiblePoints.value.length === 1 ? 313 : 42 + (index * 542 / (visiblePoints.value.length - 1))
    const y = 150 - (point[series.key] * 138 / maxValue.value)
    return `${x},${y}`
  }).join(' ')
})))
const dateLabels = computed(() => {
  const points = visiblePoints.value
  if (points.length <= 2) return points.map(point => point.date)
  return [
    points[0].date,
    points[Math.floor((points.length - 1) / 2)].date,
    points[points.length - 1].date
  ]
})
</script>

<template>
  <section class="trend-panel">
    <header>
      <h2>{{ title }}</h2>
      <AdminRangeSelect :model-value="days" :metric="title" @update:model-value="$emit('update:days', $event)" />
    </header>
    <ul class="legend">
      <li v-for="(item, index) in series" :key="item.key">
        <span class="legend-line" :class="{ secondary: index === 1 }" aria-hidden="true"></span>
        {{ item.label }}
      </li>
    </ul>
    <svg viewBox="0 0 600 165" class="chart" aria-hidden="true">
      <line x1="42" y1="12" x2="584" y2="12" class="grid-line" />
      <line x1="42" y1="150" x2="584" y2="150" class="grid-line" />
      <text x="36" y="16" text-anchor="end">{{ maxValue }}</text>
      <text x="36" y="154" text-anchor="end">0</text>
      <polyline v-for="(line, index) in lines" :key="line.key"
        :points="line.coordinates" class="series-line" :class="{ secondary: index === 1 }" />
    </svg>
    <div class="dates" aria-hidden="true">
      <span v-for="date in dateLabels" :key="date">{{ date }}</span>
    </div>
    <details>
      <summary>{{ t('admin.viewTrendData') }}</summary>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">{{ t('admin.dateUtc') }}</th>
              <th v-for="item in series" :key="item.key" scope="col">{{ item.label }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="point in visiblePoints" :key="point.date">
              <th scope="row">{{ point.date }}</th>
              <td v-for="item in series" :key="item.key">{{ point[item.key] }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </section>
</template>

<style scoped>
.trend-panel { border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); box-shadow: var(--shadow-panel); padding: 1.5rem; min-width: 0; }
header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .5rem; margin-bottom: 1rem; }
h2 { margin: 0; color: var(--color-heading); font-weight: 800; }
.legend { display: flex; flex-wrap: wrap; gap: .5rem 1.25rem; padding: 0; margin: 0 0 1rem; list-style: none; }
.legend li { display: flex; align-items: center; gap: .4rem; }
.legend-line { width: 1.5rem; border-top: 3px solid var(--color-primary-ink); }
.legend-line.secondary { border-top: 3px dashed var(--color-secondary); }
.chart { display: block; width: 100%; }
.chart text { fill: var(--color-text-muted); font-size: 13px; }
.grid-line { stroke: var(--color-border-strong); stroke-width: 1; }
.series-line { fill: none; stroke: var(--color-primary-ink); stroke-width: 3; stroke-linejoin: round; }
.series-line.secondary { stroke: var(--color-secondary); stroke-dasharray: 6 4; }
.dates { display: flex; justify-content: space-between; gap: .5rem; padding-left: 7%; color: var(--color-text-muted); font-size: .75rem; }
details { margin-top: 1rem; }
summary { cursor: pointer; color: var(--color-primary-ink); }
.table-wrap { overflow-x: auto; margin-top: .75rem; max-height: 20rem; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: .5rem; text-align: left; border-bottom: 1px solid var(--color-border); }
</style>
