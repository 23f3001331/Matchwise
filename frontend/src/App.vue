<template>
  <div class="container">
    <h1>MatchWise</h1>

    <div class="section">
      <h2>1. Paste your resume</h2>
      <textarea v-model="resumeText" rows="6" placeholder="Paste resume text here..."></textarea>
    </div>

    <div class="section">
      <h2>2. Paste a job description</h2>
      <textarea v-model="jdText" rows="6" placeholder="Paste job description here..."></textarea>
    </div>

    <button @click="runMatch" :disabled="loading">
      {{ loading ? 'Analyzing...' : 'Check Match' }}
    </button>

    <div v-if="result" class="results">
      <h2>Results</h2>
      <p><strong>Embedding Score:</strong> {{ (result.embedding_score * 100).toFixed(1) }}%</p>
      <p><strong>TF-IDF Score:</strong> {{ (result.tfidf_score * 100).toFixed(1) }}%</p>
      <p><strong>Matched Skills:</strong> {{ result.matched_skills.join(', ') || 'None' }}</p>
      <p><strong>Missing Skills:</strong> {{ result.missing_skills.join(', ') || 'None' }}</p>
    </div>
    <historypanel />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import Historypanel from './historypanel.vue'

const resumeText = ref('')
const jdText = ref('')
const result = ref(null)
const loading = ref(false)

async function runMatch() {
  loading.value = true
  try {
    const response = await fetch('http://127.0.0.1:5000/match-direct', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({user_id: 1,resume_text: resumeText.value, jd_text: jdText.value })
    })
    result.value = await response.json()
  } catch (err) {
    alert('Error: ' + err.message)
  } finally {
    loading.value = false
  }
}
</script>

<style>
.container { max-width: 700px; margin: 40px auto; font-family: sans-serif; }
.section { margin-bottom: 20px; }
textarea { width: 100%; padding: 10px; }
button { padding: 10px 20px; cursor: pointer; }
.results { margin-top: 20px; padding: 15px; background: #f5f5f5; border-radius: 8px; }
</style>