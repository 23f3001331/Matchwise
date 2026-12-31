<template>
  <section class="card" aria-labelledby="coach-title">
    <div class="card-head">
      <h2 id="coach-title">AI career coach</h2>
      <span class="sub">Uses your resume, the job and similar real postings</span>
    </div>

    <div class="chips" style="margin-bottom: 12px">
      <button v-for="q in suggestions" :key="q" class="chip-btn" type="button" @click="question = q">{{ q }}</button>
    </div>

    <div class="row">
      <input v-model.trim="question" class="input" style="flex: 1; min-width: 220px" maxlength="500"
             placeholder="Ask anything, e.g. What should I add to my resume?" aria-label="Your question"
             @keyup.enter="submit" />
      <button class="btn btn-primary" type="button" :disabled="busy || question.length < 3" @click="submit">
        <span v-if="busy" class="spinner" aria-hidden="true"></span>
        {{ busy ? 'Thinking…' : 'Ask' }}
      </button>
    </div>

    <div aria-live="polite">
      <div v-if="error" class="alert error" style="margin-top: 12px">
        {{ error }}
        <button v-if="showKeyButton" class="btn btn-ghost btn-sm" type="button" style="margin-left: 8px"
                @click="$emit('need-key')">Use my own key</button>
      </div>

      <div v-if="answer" class="answer">
        <MarkdownView :source="answer" />
        <p class="sub" style="margin-top: 10px">
          {{ via === 'own' ? 'Answered with your own AI key.' : 'Answered with the shared MatchWise AI.' }}
        </p>
        <div v-if="sources.length" class="sources">
          <h3>Based on similar postings</h3>
          <ul>
            <li v-for="s in sources" :key="s.id">
              {{ s.title || 'Untitled posting' }}
              <span class="chip">{{ s.category }}</span>
              <span class="sim">{{ Math.round(s.similarity * 100) }}% similar</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { ApiError, ask } from './api.js'
import MarkdownView from './MarkdownView.vue'

const props = defineProps({
  resumeText: { type: String, default: '' },
  jdText: { type: String, default: '' },
  canUseOwnKey: { type: Boolean, default: false },
})
const emit = defineEmits(['asked', 'need-key'])

const suggestions = ['What should I add to my resume?', 'Why is my match score low?', 'Which other roles fit me?']
const question = ref('')
const answer = ref('')
const sources = ref([])
const via = ref('server')
const error = ref('')
const showKeyButton = ref(false)
const busy = ref(false)

// the API only accepts resume/JD text of 50+ characters; send whatever is long enough
const long = (t) => (t && t.trim().length >= 50 ? t : undefined)

async function submit() {
  busy.value = true
  error.value = ''
  showKeyButton.value = false
  try {
    const res = await ask({ question: question.value, resumeText: long(props.resumeText), jdText: long(props.jdText) })
    answer.value = res.answer
    sources.value = res.sources
    via.value = res.llm_source
  } catch (err) {
    answer.value = ''
    sources.value = []
    error.value = err.message
    // when the shared quota or key is the problem, offer the user's own key (only if the server allows it)
    showKeyButton.value = props.canUseOwnKey && err instanceof ApiError && [429, 503].includes(err.status)
  } finally {
    busy.value = false
    emit('asked') // lets the header refresh "questions left today"
  }
}
</script>

<style scoped>
.answer { margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); }
.sources { margin-top: 14px; }
.sources h3 { color: var(--muted); margin-bottom: 6px; }
.sources ul { margin: 0; padding-left: 18px; font-size: 0.9rem; display: grid; gap: 4px; }
.sim { color: var(--muted); font-size: 0.8rem; margin-left: 6px; }
</style>
