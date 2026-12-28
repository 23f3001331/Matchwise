<template>
  <section class="card">
    <h2>Ask the AI coach</h2>
    <p class="sub">Answers use your resume, the job description, and similar real postings (RAG).</p>

    <div class="chips">
      <button v-for="q in suggestions" :key="q" class="chip" @click="question = q">{{ q }}</button>
    </div>

    <div class="ask-row">
      <input v-model.trim="question" placeholder="e.g. What should I add to my resume?" @keyup.enter="submit" />
      <button class="ask-btn" :disabled="busy || question.length < 3" @click="submit">
        {{ busy ? 'Thinking...' : 'Ask' }}
      </button>
    </div>

    <p v-if="error" class="error">{{ error }}</p>

    <div v-if="answer" class="answer">
      <p class="answer-text">{{ answer }}</p>
      <div v-if="sources.length" class="sources">
        <h3>Based on similar postings</h3>
        <ul>
          <li v-for="s in sources" :key="s.id">
            {{ s.title }} <span class="cat">{{ s.category }}</span>
            <span class="sim">{{ (s.similarity * 100).toFixed(0) }}% similar</span>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { ApiError, ask } from './api.js'

const props = defineProps({ resumeText: String, jdText: String })

const suggestions = ['What should I add to my resume?', 'Why is my match score low?', 'Which other roles fit me?']
const question = ref('')
const answer = ref('')
const sources = ref([])
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  try {
    // /ask only accepts text of 50+ chars; send what is long enough
    const long = (t) => (t && t.trim().length >= 50 ? t : undefined)
    const res = await ask({ question: question.value, resumeText: long(props.resumeText), jdText: long(props.jdText) })
    answer.value = res.answer
    sources.value = res.sources
  } catch (err) {
    answer.value = ''
    sources.value = []
    error.value = err instanceof ApiError && err.status === 503
      ? 'The AI coach is not configured on the server (missing HF_TOKEN).'
      : err.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.sub { margin: -6px 0 12px; color: #64748b; font-size: 0.85rem; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.chip { border: none; background: #eef2ff; color: #2563eb; padding: 5px 12px; border-radius: 999px; font-size: 0.8rem; cursor: pointer; }
.ask-row { display: flex; gap: 8px; }
.ask-row input { flex: 1; padding: 10px 12px; border: 1px solid #d1d5db; border-radius: 8px; font: inherit; }
.ask-row input:focus { outline: none; border-color: #2563eb; }
.ask-btn { padding: 0 20px; background: #2563eb; color: white; border: none; border-radius: 8px; font-weight: 600; cursor: pointer; }
.ask-btn:disabled { background: #94a3b8; cursor: not-allowed; }
.error { color: #991b1b; background: #fee2e2; padding: 8px 12px; border-radius: 8px; font-size: 0.85rem; margin-top: 12px; }
.answer { margin-top: 16px; }
.answer-text { white-space: pre-wrap; line-height: 1.5; color: #1e293b; }
.sources h3 { font-size: 0.85rem; color: #475569; margin-bottom: 6px; }
.sources ul { margin: 0; padding-left: 18px; font-size: 0.85rem; color: #475569; }
.cat { background: #f1f5f9; border-radius: 6px; padding: 1px 6px; margin-left: 4px; font-size: 0.75rem; }
.sim { color: #94a3b8; margin-left: 6px; font-size: 0.75rem; }
</style>
