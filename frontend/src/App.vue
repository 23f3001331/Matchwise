<template>
  <div class="page">
    <header class="header">
      <div v-if="user" class="user-bar">
        <span>{{ user.email }}</span>
        <button class="link-btn" @click="logout">Log out</button>
      </div>
      <h1>MatchWise</h1>
      <p class="tagline">AI-powered resume &amp; job description matching</p>
    </header>

    <main class="container">
      <AuthPanel v-if="!token" @authed="onAuthed" />

      <template v-else>
        <section class="card">
          <h2>1. Your Resume</h2>
          <textarea v-model="resumeText" rows="7" placeholder="Paste resume text here..."></textarea>
          <p v-if="resumeText && !resumeOk" class="hint">Needs at least 50 characters.</p>
        </section>

        <section class="card">
          <h2>2. Job Description</h2>
          <input v-model.trim="jdTitle" class="title-input" maxlength="200" placeholder="Job title (optional), e.g. Data Analyst @ Acme" />
          <textarea v-model="jdText" rows="7" placeholder="Paste job description here..."></textarea>
          <p v-if="jdText && !jdOk" class="hint">Needs at least 50 characters.</p>
        </section>

        <button class="primary-btn" @click="runMatch" :disabled="loading || !resumeOk || !jdOk">
          {{ loading ? 'Analyzing...' : 'Check Match' }}
        </button>

        <p v-if="error" class="banner-error">{{ error }}</p>

        <section v-if="result" class="card results-card">
          <h2>Results</h2>
          <span v-if="category" class="category">Resume looks like: {{ category }}</span>

          <div class="score-row">
            <div class="score-box">
              <span class="score-label">Embedding Score</span>
              <span class="score-value">{{ (result.embedding_score * 100).toFixed(1) }}%</span>
            </div>
            <div class="score-box">
              <span class="score-label">TF-IDF Score</span>
              <span class="score-value">{{ (result.tfidf_score * 100).toFixed(1) }}%</span>
            </div>
          </div>

          <div class="skills-row">
            <div class="skills-box matched">
              <h3>Matched Skills</h3>
              <div class="tags">
                <span v-for="s in result.matched_skills" :key="s" class="tag tag-matched">{{ s }}</span>
                <span v-if="!result.matched_skills.length" class="empty">None</span>
              </div>
            </div>
            <div class="skills-box missing">
              <h3>Missing Skills</h3>
              <div class="tags">
                <span v-for="s in result.missing_skills" :key="s" class="tag tag-missing">{{ s }}</span>
                <span v-if="!result.missing_skills.length" class="empty">None</span>
              </div>
            </div>
          </div>
        </section>

        <AskPanel :resume-text="resumeText" :jd-text="jdText" />
        <HistoryPanel ref="historyPanelRef" />
      </template>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import AskPanel from './AskPanel.vue'
import AuthPanel from './AuthPanel.vue'
import HistoryPanel from './historypanel.vue'
import { createAnalysis, createResume, getToken, me, setToken, setUnauthorizedHandler } from './api.js'

const token = ref(getToken())
const user = ref(null)

const resumeText = ref('')
const jdText = ref('')
const jdTitle = ref('')
const result = ref(null)
const category = ref('')
const loading = ref(false)
const error = ref('')
const historyPanelRef = ref(null)
let savedResume = null // { id, text }: reuse the stored resume while its text is unchanged

const resumeOk = computed(() => resumeText.value.trim().length >= 50)
const jdOk = computed(() => jdText.value.trim().length >= 50)

function clearSession() {
  token.value = null
  user.value = null
  result.value = null
  savedResume = null
}
setUnauthorizedHandler(clearSession) // token expired -> back to the login screen

async function loadUser() {
  try {
    user.value = await me()
  } catch { /* a 401 already cleared the session */ }
}
onMounted(() => { if (token.value) loadUser() })

function onAuthed() {
  token.value = getToken()
  loadUser()
}

function logout() {
  setToken(null)
  clearSession()
}

async function runMatch() {
  loading.value = true
  error.value = ''
  try {
    if (!savedResume || savedResume.text !== resumeText.value) {
      const r = await createResume(resumeText.value, `Resume ${new Date().toLocaleDateString()}`)
      savedResume = { id: r.id, text: resumeText.value }
      category.value = r.predicted_category || ''
    }
    result.value = await createAnalysis(savedResume.id, jdText.value, jdTitle.value)
    historyPanelRef.value?.fetchHistory()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
</script>

<style>
* { box-sizing: border-box; }
body { margin: 0; background: #f4f5f7; }

.page {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  min-height: 100vh;
}

.header {
  background: #2563eb;
  color: white;
  padding: 32px 20px;
  text-align: center;
}
.header h1 { margin: 0; font-size: 2rem; }
.tagline { margin: 6px 0 0; opacity: 0.9; }

.container {
  max-width: 720px;
  margin: 0 auto;
  padding: 30px 20px 60px;
}

.card {
  background: white;
  border-radius: 10px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.08);
}
.card h2 { margin-top: 0; font-size: 1.1rem; color: #1e293b; }

textarea {
  width: 100%;
  padding: 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font-family: inherit;
  font-size: 0.95rem;
  resize: vertical;
}
textarea:focus { outline: none; border-color: #2563eb; }

.primary-btn {
  width: 100%;
  padding: 14px;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  margin-bottom: 20px;
}
.primary-btn:disabled { background: #94a3b8; cursor: not-allowed; }
.primary-btn:hover:not(:disabled) { background: #1d4ed8; }

.score-row { display: flex; gap: 16px; margin-bottom: 20px; }
.score-box {
  flex: 1;
  background: #f0f5ff;
  border-radius: 8px;
  padding: 16px;
  text-align: center;
}
.score-label { display: block; font-size: 0.85rem; color: #64748b; }
.score-value { display: block; font-size: 1.6rem; font-weight: 700; color: #2563eb; margin-top: 4px; }

.skills-row { display: flex; gap: 16px; }
.skills-box { flex: 1; }
.skills-box h3 { font-size: 0.9rem; color: #475569; margin-bottom: 8px; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; }
.tag { padding: 4px 10px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; }
.tag-matched { background: #dcfce7; color: #166534; }
.tag-missing { background: #fee2e2; color: #991b1b; }
.empty { color: #94a3b8; font-size: 0.85rem; }
.header { position: relative; }
.user-bar { position: absolute; right: 16px; top: 14px; font-size: 0.85rem; display: flex; gap: 10px; align-items: center; }
.link-btn { background: rgba(255,255,255,0.18); color: white; border: none; border-radius: 6px; padding: 5px 12px; cursor: pointer; font-weight: 600; }
.title-input { width: 100%; padding: 10px 12px; margin-bottom: 10px; border: 1px solid #d1d5db; border-radius: 8px; font: inherit; }
.title-input:focus { outline: none; border-color: #2563eb; }
.hint { color: #94a3b8; font-size: 0.8rem; margin: 6px 0 0; }
.banner-error { color: #991b1b; background: #fee2e2; padding: 10px 14px; border-radius: 8px; margin-bottom: 20px; font-size: 0.9rem; }
.category { display: inline-block; margin: 0 0 16px; padding: 4px 12px; border-radius: 999px; background: #eef2ff; color: #3730a3; font-size: 0.8rem; font-weight: 600; }
</style>