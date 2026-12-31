<template>
  <section class="stack" aria-labelledby="history-title">
    <div class="card-head" style="margin: 0">
      <h2 id="history-title">Your past analyses</h2>
      <button class="btn btn-ghost btn-sm" type="button" :disabled="loading" @click="load">Refresh</button>
    </div>

    <div v-if="loading && !items.length" class="stack"><div v-for="n in 3" :key="n" class="skeleton"></div></div>
    <div v-else-if="error" class="alert error" role="alert">{{ error }}</div>

    <div v-else-if="!items.length" class="card empty-state">
      <p><strong>Nothing here yet.</strong></p>
      <p class="sub">Every match you run is saved here so you can compare jobs later.</p>
      <button class="btn btn-primary" type="button" style="margin-top: 12px" @click="$emit('go-analyze')">Run your first analysis</button>
    </div>

    <article v-for="a in items" v-else :key="a.id" class="card item">
      <div class="item-top">
        <h3>{{ a.jd_title || 'Untitled job' }}</h3>
        <time class="sub" :datetime="a.created_at">{{ when(a.created_at) }}</time>
      </div>
      <div class="bars">
        <div class="bar-row"><span>Meaning</span><div class="bar"><i :style="{ width: pct(a.embedding_score) }"></i></div><b>{{ pct(a.embedding_score) }}</b></div>
        <div class="bar-row"><span>Keywords</span><div class="bar"><i :style="{ width: pct(a.tfidf_score) }"></i></div><b>{{ pct(a.tfidf_score) }}</b></div>
      </div>
      <details>
        <summary>{{ a.matched_skills.length }} skills matched · {{ a.missing_skills.length }} to add</summary>
        <div class="chips" style="margin-top: 8px">
          <span v-for="s in a.matched_skills" :key="'m' + s" class="chip good">{{ s }}</span>
          <span v-for="s in a.missing_skills" :key="'x' + s" class="chip bad">{{ s }}</span>
        </div>
      </details>
    </article>
  </section>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { listAnalyses } from './api.js'

defineEmits(['go-analyze'])
const items = ref([])
const loading = ref(false)
const error = ref('')

const pct = (v) => `${Math.round((v || 0) * 100)}%`
const when = (iso) => new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = await listAnalyses(30, 0) // only the logged-in user's analyses
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>

<style scoped>
.empty-state { text-align: center; padding: 36px 20px; }
.item { display: grid; gap: 12px; }
.item-top { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; align-items: baseline; }
.bars { display: grid; gap: 6px; }
.bar-row { display: grid; grid-template-columns: 76px 1fr 44px; align-items: center; gap: 10px; font-size: 0.85rem; }
.bar { height: 8px; background: var(--surface-2); border-radius: 999px; overflow: hidden; }
.bar i { display: block; height: 100%; background: var(--accent); border-radius: 999px; }
details summary { cursor: pointer; font-size: 0.88rem; font-weight: 600; color: var(--muted); }
</style>
