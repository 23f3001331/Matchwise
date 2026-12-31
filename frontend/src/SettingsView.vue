<template>
  <section class="stack" aria-labelledby="settings-title">
    <div>
      <h2 id="settings-title">Use your own AI key (optional)</h2>
      <p class="sub" style="margin-top: 4px; max-width: 62ch">
        You do not need this: the coach works out of the box on shared AI, with a daily limit. Add your own key to
        remove the limit. Your key is stored encrypted and is never shown again.
      </p>
    </div>

    <div v-if="loading" class="skeleton"></div>
    <template v-else>
      <div v-if="current && current.configured" class="alert ok">
        Using your {{ providerLabel(current.provider) }} key ({{ current.key_hint }}) with model <code>{{ current.model }}</code>.
      </div>
      <div v-else class="alert info">Currently using the shared MatchWise AI.</div>

      <form class="card stack" @submit.prevent="save">
        <label class="field">
          Provider
          <select v-model="form.provider" class="select" @change="onProviderChange">
            <option v-for="p in providers" :key="p.id" :value="p.id">{{ p.label }}</option>
            <option v-if="allowCustom" value="custom">Custom (advanced)</option>
          </select>
          <a v-if="selected && selected.key_url" class="help" :href="selected.key_url" target="_blank" rel="noopener noreferrer">
            Get a key from {{ selected.label.split(' (')[0] }} →
          </a>
        </label>

        <label class="field">
          Model
          <input v-model.trim="form.model" class="input" required maxlength="120" placeholder="e.g. openai/gpt-oss-20b" />
        </label>

        <label v-if="form.provider === 'custom'" class="field">
          Base URL
          <input v-model.trim="form.base_url" class="input" required placeholder="http://localhost:11434/v1" />
        </label>

        <label class="field">
          API key
          <input v-model="form.api_key" class="input" type="password" autocomplete="off" spellcheck="false"
                 :required="!(current && current.configured)" minlength="8"
                 :placeholder="current && current.configured ? `Saved (${current.key_hint}). Leave empty to keep it.` : 'Paste your key'" />
        </label>

        <label class="field">
          Thinking effort <span class="help">(only for reasoning models; leave on Auto if unsure)</span>
          <select v-model="form.reasoning_effort" class="select">
            <option value="">Auto</option>
            <option value="low">Low (fastest)</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>

        <div v-if="message" class="alert" :class="messageKind" role="status">{{ message }}</div>

        <div class="row">
          <button class="btn btn-primary" :disabled="busy">{{ busy === 'save' ? 'Saving…' : 'Save' }}</button>
          <button v-if="current && current.configured" class="btn btn-ghost" type="button" :disabled="!!busy" @click="test">
            {{ busy === 'test' ? 'Testing…' : 'Test connection' }}
          </button>
          <button v-if="current && current.configured" class="btn btn-danger" type="button" :disabled="!!busy" @click="remove">
            Remove key
          </button>
        </div>
      </form>
    </template>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { deleteLlmSettings, getLlmSettings, getProviders, saveLlmSettings, testLlmSettings } from './api.js'

const emit = defineEmits(['changed'])
const loading = ref(true)
const busy = ref('')
const message = ref('')
const messageKind = ref('info')
const providers = ref([])
const allowCustom = ref(false)
const current = ref(null)
const form = reactive({ provider: 'groq', model: '', base_url: '', api_key: '', reasoning_effort: '' })

const selected = computed(() => providers.value.find((p) => p.id === form.provider))
const providerLabel = (id) => providers.value.find((p) => p.id === id)?.label.split(' (')[0] || id

function say(text, kind = 'info') {
  message.value = text
  messageKind.value = kind
}

function onProviderChange() {
  const p = selected.value
  form.model = p?.default_model || ''
  form.reasoning_effort = p?.default_effort || ''
}

function fillFrom(s) {
  if (s?.configured) {
    Object.assign(form, { provider: s.provider, model: s.model, base_url: s.base_url || '', reasoning_effort: s.reasoning_effort || '', api_key: '' })
  } else {
    onProviderChange()
  }
}

async function run(kind, fn) {
  busy.value = kind
  message.value = ''
  try {
    await fn()
  } catch (err) {
    say(err.message, 'error')
  } finally {
    busy.value = ''
  }
}

const save = () =>
  run('save', async () => {
    const body = { provider: form.provider, model: form.model, reasoning_effort: form.reasoning_effort || null }
    if (form.api_key) body.api_key = form.api_key
    if (form.provider === 'custom') body.base_url = form.base_url
    current.value = await saveLlmSettings(body)
    form.api_key = ''
    say('Saved. Use "Test connection" to check that the key works.', 'ok')
    emit('changed')
  })

const test = () =>
  run('test', async () => {
    await testLlmSettings()
    say('Connection works. The coach will now use your key.', 'ok')
  })

const remove = () =>
  run('remove', async () => {
    await deleteLlmSettings()
    current.value = await getLlmSettings()
    fillFrom(current.value)
    say('Your key was removed. The coach is back on the shared AI.', 'info')
    emit('changed')
  })

onMounted(async () => {
  try {
    const [p, s] = await Promise.all([getProviders(), getLlmSettings()])
    providers.value = p.providers
    allowCustom.value = p.allow_custom
    current.value = s
    fillFrom(s)
  } catch (err) {
    say(err.message, 'error')
  } finally {
    loading.value = false
  }
})
</script>
