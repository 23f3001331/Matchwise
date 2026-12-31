<template>
  <div class="stack-lg">
    <section class="hero">
      <h1>How well does your resume fit this job?</h1>
      <p>Upload a PDF or paste both, get a match score, see the skills you are missing, then ask the AI coach what to improve.</p>
    </section>

    <div class="grid-2">
      <section class="card">
        <div class="card-head"><h2>1. Your resume</h2></div>
        <PdfButton @text="resumeText = $event" />
        <label class="field">
          <span class="sr-only">Resume text</span>
          <textarea v-model="resumeText" class="textarea" placeholder="Paste your resume text here…"></textarea>
        </label>
        <p class="counter" :class="{ warn: resumeText && !resumeOk }">{{ countLabel(resumeText) }}</p>
      </section>

      <section class="card">
        <div class="card-head"><h2>2. The job</h2></div>
        <PdfButton @text="jdText = $event" />
        <div class="stack">
          <input v-model.trim="jdTitle" class="input" maxlength="200" aria-label="Job title (optional)"
                 placeholder="Job title (optional), e.g. Data Analyst at Acme" />
          <textarea v-model="jdText" class="textarea" aria-label="Job description"
                    placeholder="Paste the job description here…"></textarea>
        </div>
        <p class="counter" :class="{ warn: jdText && !jdOk }">{{ countLabel(jdText) }}</p>
      </section>
    </div>

    <div class="row">
      <button class="btn btn-primary btn-lg" type="button" :disabled="loading || !resumeOk || !jdOk" @click="runMatch">
        <span v-if="loading" class="spinner" aria-hidden="true"></span>
        {{ loading ? 'Analyzing…' : 'Check match' }}
      </button>
      <button class="btn btn-ghost" type="button" :disabled="loading" @click="loadExample">Try an example</button>
      <button v-if="resumeText || jdText" class="btn btn-ghost" type="button" :disabled="loading" @click="clearAll">Clear</button>
    </div>

    <div v-if="error" class="alert error" role="alert">{{ error }}</div>

    <section v-if="result" class="card" aria-labelledby="results-title">
      <div class="card-head">
        <h2 id="results-title">Results</h2>
        <span v-if="category" class="chip accent">Your resume looks like: {{ prettyCategory }}</span>
      </div>

      <div class="rings">
        <ScoreRing :value="result.embedding_score" label="Meaning match" hint="Same ideas, even in different words" />
        <ScoreRing :value="result.tfidf_score" label="Keyword match" hint="Exact words they use and you use" />
        <ScoreRing v-if="coverage !== null" :value="coverage" tone="good" label="Skill coverage"
                   :hint="`${result.matched_skills.length} of ${totalSkills} listed skills found`" />
      </div>

      <details class="how">
        <summary>How to read these scores</summary>
        <p>
          <strong>Meaning match</strong> compares what the texts are about, and usually reads higher than keyword
          match. Use it to compare jobs with each other, not as a pass mark.
          <strong>Keyword match</strong> counts shared wording, like an applicant-tracking filter would.
          <strong>Skill coverage</strong> is the share of the job's skills (from our skills list) found in your resume.
        </p>
      </details>

      <div class="skills" style="margin-top: 16px">
        <div class="skills-box">
          <h3>Skills you have</h3>
          <div class="chips">
            <span v-for="s in result.matched_skills" :key="s" class="chip good">{{ s }}</span>
            <span v-if="!result.matched_skills.length" class="empty">None found in our skills list</span>
          </div>
        </div>
        <div class="skills-box">
          <h3>Skills to add</h3>
          <div class="chips">
            <span v-for="s in result.missing_skills" :key="s" class="chip bad">{{ s }}</span>
            <span v-if="!result.missing_skills.length" class="empty">Nothing missing. Nice.</span>
          </div>
        </div>
      </div>
    </section>

    <AskPanel :resume-text="resumeText" :jd-text="jdText" :can-use-own-key="canUseOwnKey"
              @asked="$emit('asked')" @need-key="$emit('need-key')" />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { createAnalysis, createResume } from './api.js'
import AskPanel from './AskPanel.vue'
import { EXAMPLE_JOB, EXAMPLE_RESUME } from './examples.js'
import PdfButton from './PdfButton.vue'
import ScoreRing from './ScoreRing.vue'

defineProps({ canUseOwnKey: { type: Boolean, default: false } })
const emit = defineEmits(['asked', 'need-key', 'saved'])

const resumeText = ref('')
const jdText = ref('')
const jdTitle = ref('')
const result = ref(null)
const category = ref('')
const loading = ref(false)
const error = ref('')
let savedResume = null // { id, text }: reuse the stored resume while its text is unchanged

const MIN = 50
const resumeOk = computed(() => resumeText.value.trim().length >= MIN)
const jdOk = computed(() => jdText.value.trim().length >= MIN)
const totalSkills = computed(() => (result.value ? result.value.matched_skills.length + result.value.missing_skills.length : 0))
const coverage = computed(() => (totalSkills.value ? result.value.matched_skills.length / totalSkills.value : null))
const prettyCategory = computed(() => category.value.replaceAll('-', ' ').toLowerCase().replace(/^\w/, (c) => c.toUpperCase()))

function countLabel(text) {
  const n = text.trim().length
  return n < MIN ? `${n} characters (needs at least ${MIN})` : `${n.toLocaleString()} characters`
}

function loadExample() {
  resumeText.value = EXAMPLE_RESUME
  jdText.value = EXAMPLE_JOB
  jdTitle.value = 'Data Analyst (example)'
}

function clearAll() {
  resumeText.value = jdText.value = jdTitle.value = ''
  result.value = null
  error.value = ''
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
    emit('saved')
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

defineExpose({ clearAll })
</script>

<style scoped>
.stack-lg { display: grid; gap: 20px; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.how { margin-top: 14px; font-size: 0.88rem; color: var(--muted); }
.how summary { cursor: pointer; font-weight: 600; color: var(--text); }
.how p { margin-top: 8px; max-width: 70ch; }
</style>
