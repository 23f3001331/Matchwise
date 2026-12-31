<template>
  <div class="auth-wrap">
    <section class="hero">
      <h1>Know where your resume stands, before you apply.</h1>
      <p>Get a match score for any job, see exactly which skills are missing, and ask an AI coach what to improve, grounded in real job postings.</p>
    </section>

    <section class="card auth-card" aria-labelledby="auth-title">
      <div class="tabs" role="tablist" style="margin-bottom: 14px">
        <button class="tab" :class="{ active: mode === 'login' }" role="tab" :aria-selected="mode === 'login'" type="button" @click="setMode('login')">Log in</button>
        <button class="tab" :class="{ active: mode === 'register' }" role="tab" :aria-selected="mode === 'register'" type="button" @click="setMode('register')">Sign up</button>
      </div>
      <h2 id="auth-title" class="sr-only">{{ mode === 'login' ? 'Log in' : 'Create your account' }}</h2>

      <form class="stack" @submit.prevent="submit">
        <label class="field">Email
          <input v-model.trim="email" class="input" type="email" autocomplete="email" required />
        </label>
        <label class="field">Password
          <input v-model="password" class="input" type="password" minlength="8" required
                 :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" />
          <span v-if="mode === 'register'" class="help">At least 8 characters.</span>
        </label>
        <div v-if="error" class="alert error" role="alert">{{ error }}</div>
        <button class="btn btn-primary btn-lg" :disabled="busy">
          <span v-if="busy" class="spinner" aria-hidden="true"></span>
          {{ busy ? 'Please wait…' : mode === 'login' ? 'Log in' : 'Create account' }}
        </button>
      </form>
      <div v-if="clientId" ref="googleButton" style="margin-top: 14px; display: flex; justify-content: center"></div>
      <p class="sub" style="margin-top: 14px">No API keys or setup needed. Just sign in and start.</p>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { googleLogin, login, register } from './api.js'

const emit = defineEmits(['authed'])
const mode = ref('login')
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID
const googleButton = ref(null)

async function onGoogle({ credential }) {
  error.value = ''
  try {
    await googleLogin(credential)
    emit('authed')
  } catch (err) {
    error.value = err.message
  }
}

onMounted(() => {
  if (!clientId) return
  const script = document.createElement('script')
  script.src = 'https://accounts.google.com/gsi/client'
  script.onload = () => {
    window.google.accounts.id.initialize({ client_id: clientId, callback: onGoogle })
    window.google.accounts.id.renderButton(googleButton.value, { theme: 'outline', size: 'large', shape: 'pill', text: 'continue_with', width: Math.min(googleButton.value.offsetWidth, 400) })
  }
  document.head.appendChild(script)
})

function setMode(m) {
  mode.value = m
  error.value = ''
}

async function submit() {
  busy.value = true
  error.value = ''
  try {
    if (mode.value === 'register') await register(email.value, password.value)
    await login(email.value, password.value)
    emit('authed')
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.auth-wrap { display: grid; gap: 24px; max-width: 520px; margin: 24px auto 0; }
.auth-card { padding: 22px; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
</style>
