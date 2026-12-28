<template>
  <section class="card">
    <div class="history-header">
      <h2>Match History</h2>
      <button class="refresh-btn" @click="fetchHistory">Refresh</button>
    </div>

    <p v-if="!history.length" class="empty">No matches yet — run a check above.</p>

    <div v-for="match in history" :key="match.id" class="history-item">
      <p class="history-title">{{ match.jd_title || 'Untitled job' }}</p>
      <div class="history-scores">
        <span>Embedding: <strong>{{ (match.embedding_score * 100).toFixed(1) }}%</strong></span>
        <span>TF-IDF: <strong>{{ (match.tfidf_score * 100).toFixed(1) }}%</strong></span>
      </div>
      <p class="history-skills">
        <strong>Matched:</strong> {{ match.matched_skills.join(', ') || 'None' }}
      </p>
      <p class="history-skills">
        <strong>Missing:</strong> {{ match.missing_skills.join(', ') || 'None' }}
      </p>
      <p class="timestamp">{{ new Date(match.created_at).toLocaleString() }}</p>
    </div>
  </section>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { listAnalyses } from './api.js'

const history = ref([])

async function fetchHistory() {
  try {
    history.value = await listAnalyses(20, 0) // only the logged-in user's analyses
  } catch (err) {
    console.error('Failed to load history:', err)
  }
}

onMounted(fetchHistory)
defineExpose({ fetchHistory })
</script>

<style scoped>
.card {
  background: white;
  border-radius: 10px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.08);
}
.history-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.history-header h2 { margin: 0; font-size: 1.1rem; color: #1e293b; }
.refresh-btn {
  padding: 6px 14px;
  background: #eef2ff;
  color: #2563eb;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.85rem;
  font-weight: 600;
}
.history-item { border-top: 1px solid #e5e7eb; padding: 12px 0; }
.history-title { margin: 0 0 4px; font-weight: 600; color: #1e293b; font-size: 0.95rem; }
.history-scores { display: flex; gap: 20px; font-size: 0.9rem; margin-bottom: 6px; }
.history-skills { font-size: 0.85rem; color: #475569; margin: 2px 0; }
.timestamp { color: #94a3b8; font-size: 0.75rem; margin-top: 4px; }
.empty { color: #94a3b8; font-size: 0.9rem; }
</style>