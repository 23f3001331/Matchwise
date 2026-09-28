<template>
  <div class="history">
    <h2>Match History</h2>
    <button @click="fetchHistory">Refresh</button>
    <div v-for="match in history" :key="match.id" class="history-item">
      <p><strong>Embedding:</strong> {{ (match.embedding_score * 100).toFixed(1) }}% |
         <strong>TF-IDF:</strong> {{ (match.tfidf_score * 100).toFixed(1) }}%</p>
      <p><strong>Matched:</strong> {{ match.matched_skills.join(', ') || 'None' }}</p>
      <p><strong>Missing:</strong> {{ match.missing_skills.join(', ') || 'None' }}</p>
      <p class="timestamp">{{ new Date(match.created_at).toLocaleString() }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const history = ref([])
const userId = 1 // placeholder until auth is wired into the UI

async function fetchHistory() {
  const response = await fetch(`http://127.0.0.1:5000/history/${userId}`)
  history.value = await response.json()
}

onMounted(fetchHistory)
</script>

<style scoped>
.history-item { border-bottom: 1px solid #ddd; padding: 10px 0; }
.timestamp { color: #888; font-size: 0.85em; }
</style>