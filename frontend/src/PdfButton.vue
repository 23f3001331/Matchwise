<template>
  <label class="btn btn-ghost">
    {{ busy ? 'Reading PDF…' : 'Upload PDF' }}
    <input type="file" accept="application/pdf" hidden :disabled="busy" @change="pick" />
  </label>
  <p v-if="error" class="alert error" role="alert">{{ error }}</p>
</template>

<script setup>
import { ref } from 'vue'
import { extractPdf } from './api.js'

const emit = defineEmits(['text'])
const busy = ref(false)
const error = ref('')

async function pick(event) {
  const file = event.target.files[0]
  event.target.value = '' // lets the same file be chosen again
  if (!file) return
  busy.value = true
  error.value = ''
  try {
    emit('text', (await extractPdf(file)).text)
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
</script>
