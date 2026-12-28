<template>
  <section class="card auth-card">
    <h2>{{ mode === 'login' ? 'Log in' : 'Create your account' }}</h2>
    <form @submit.prevent="submit">
      <label>Email<input v-model.trim="email" type="email" autocomplete="email" required /></label>
      <label>
        Password
        <input v-model="password" type="password" minlength="8" required
               :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" />
      </label>
      <p v-if="mode === 'register'" class="hint">At least 8 characters.</p>
      <p v-if="error" class="error">{{ error }}</p>
      <button class="primary-btn" :disabled="busy">
        {{ busy ? 'Please wait...' : mode === 'login' ? 'Log in' : 'Sign up' }}
      </button>
    </form>
    <p class="switch">
      {{ mode === 'login' ? 'New here?' : 'Already have an account?' }}
      <a href="#" @click.prevent="toggle">{{ mode === 'login' ? 'Create an account' : 'Log in' }}</a>
    </p>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { login, register } from './api.js'

const emit = defineEmits(['authed'])
const mode = ref('login')
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

function toggle() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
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
.auth-card { max-width: 420px; margin: 0 auto 20px; }
label { display: block; font-size: 0.85rem; color: #475569; margin-bottom: 12px; }
input {
  display: block; width: 100%; margin-top: 4px; padding: 10px 12px;
  border: 1px solid #d1d5db; border-radius: 8px; font: inherit;
}
input:focus { outline: none; border-color: #2563eb; }
.hint { color: #94a3b8; font-size: 0.8rem; margin: -4px 0 12px; }
.error { color: #991b1b; background: #fee2e2; padding: 8px 12px; border-radius: 8px; font-size: 0.85rem; }
.switch { text-align: center; font-size: 0.9rem; color: #64748b; margin: 0; }
.switch a { color: #2563eb; font-weight: 600; }
</style>
