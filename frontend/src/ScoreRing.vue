<template>
  <div class="ring-card">
    <svg class="ring" viewBox="0 0 100 100" role="img" :aria-label="`${label}: ${percent} percent`">
      <circle class="track" cx="50" cy="50" :r="R" />
      <circle class="bar" :class="tone" cx="50" cy="50" :r="R" :stroke-dasharray="C" :stroke-dashoffset="offset" />
      <text x="50" y="50" class="value" text-anchor="middle" dominant-baseline="central">{{ percent }}%</text>
    </svg>
    <div class="ring-label">{{ label }}</div>
    <div v-if="hint" class="ring-hint">{{ hint }}</div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: Number, default: 0 }, // 0..1
  label: { type: String, required: true },
  hint: { type: String, default: '' },
  tone: { type: String, default: 'accent' }, // accent | good
})

const R = 42
const C = 2 * Math.PI * R
const clamped = computed(() => Math.min(1, Math.max(0, Number.isFinite(props.value) ? props.value : 0)))
const percent = computed(() => Math.round(clamped.value * 100))
const offset = computed(() => C * (1 - clamped.value))
</script>

<style scoped>
.ring-card { background: var(--surface-2); border-radius: 12px; padding: 14px; text-align: center; }
.ring { width: 112px; height: 112px; display: block; margin: 0 auto 6px; }
.track { fill: none; stroke: var(--border); stroke-width: 9; }
.bar { fill: none; stroke: var(--accent); stroke-width: 9; stroke-linecap: round; transform: rotate(-90deg); transform-origin: 50% 50%; transition: stroke-dashoffset 0.8s ease; }
.bar.good { stroke: var(--good); }
.value { fill: var(--text); font-size: 20px; font-weight: 800; }
.ring-label { font-weight: 700; font-size: 0.92rem; }
.ring-hint { color: var(--muted); font-size: 0.78rem; margin-top: 2px; }
@media (prefers-reduced-motion: reduce) { .bar { transition: none; } }
</style>
