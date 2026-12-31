<template>
  <div class="landing">
    <section class="hero">
      <h1>Know where your resume stands, before you apply.</h1>
      <p>Get a match score for any job, see which skills are missing, and ask an AI coach what to improve.</p>

      <div class="card auth-card">
      <template v-if="!clientId">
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
      </template>
        <template v-else>
          <h2>Start for free</h2>
          <div ref="googleButton" class="google"></div>
          <div v-if="error" class="alert error" role="alert">{{ error }}</div>
        </template>
        <p class="sub">
          No API keys or setup needed. <a href="/privacy.html">Privacy</a>
        </p>
      </div>
    </section>

    <DemoWindow />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { googleLogin, login, register } from './api.js'
import DemoWindow from './DemoWindow.vue'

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
    const box = googleButton.value
    window.google.accounts.id.renderButton(box, {
      theme: 'outline', size: 'large', shape: 'pill', text: 'continue_with',
      width: Math.min(box.offsetWidth, 400),
    })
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
.landing { display: grid; gap: 32px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 380px), 1fr)); align-items: center; margin-top: 24px; }
.auth-card { padding: 22px; margin-top: 24px; max-width: 440px; }
.google { display: flex; justify-content: center; min-height: 44px; margin: 14px 0; color-scheme: light; }
.sub { margin-top: 14px; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
</style>
