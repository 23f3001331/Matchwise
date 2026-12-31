<template>
  <div class="app">
    <header class="topbar">
      <div class="topbar-inner">
        <div class="brand"><span class="brand-mark" aria-hidden="true">M</span> MatchWise</div>

        <nav v-if="token" class="tabs" aria-label="Main">
          <button v-for="t in tabs" :key="t.id" class="tab" :class="{ active: view === t.id }" type="button"
                  :aria-current="view === t.id ? 'page' : undefined" @click="view = t.id">{{ t.label }}</button>
        </nav>

        <div class="topbar-right">
          <span v-if="token && usageLabel" class="pill" :class="{ warn: usageLow }" :title="usageTitle">{{ usageLabel }}</span>
          <button class="icon-btn" type="button" :aria-label="`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`" @click="toggleTheme">
            {{ theme === 'dark' ? '☀' : '☾' }}
          </button>
          <template v-if="user">
            <span class="user-email">{{ user.email }}</span>
            <button class="btn btn-ghost btn-sm" type="button" @click="logout">Log out</button>
          </template>
        </div>
      </div>
    </header>

    <main class="page">
      <AuthPanel v-if="!token" @authed="onAuthed" />
      <template v-else>
        <!-- kept alive with v-show so typed text survives switching tabs -->
        <AnalyzeView v-show="view === 'analyze'" :can-use-own-key="byokEnabled" @asked="refreshUsage"
                     @saved="refreshUsage" @need-key="view = 'settings'" />
        <HistoryPanel v-if="view === 'history'" @go-analyze="view = 'analyze'" />
        <SettingsView v-if="view === 'settings'" @changed="refreshUsage" />
      </template>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { getLlmSettings, getToken, getUsage, me, setToken, setUnauthorizedHandler } from './api.js'
import AnalyzeView from './AnalyzeView.vue'
import AuthPanel from './AuthPanel.vue'
import HistoryPanel from './historypanel.vue'
import SettingsView from './SettingsView.vue'

const token = ref(getToken())
const user = ref(null)
const usage = ref(null)
const byokEnabled = ref(false)
const view = ref('analyze')

const tabs = computed(() => [
  { id: 'analyze', label: 'Analyze' },
  { id: 'history', label: 'History' },
  ...(byokEnabled.value ? [{ id: 'settings', label: 'Settings' }] : []),
])

// ---- theme: follows the OS until the user picks one ----
const theme = ref(localStorage.getItem('matchwise_theme') || (window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))
watch(theme, (t) => document.documentElement.setAttribute('data-theme', t), { immediate: true })
function toggleTheme() {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
  localStorage.setItem('matchwise_theme', theme.value)
}

// ---- header usage pill ----
const usageLabel = computed(() => {
  const u = usage.value
  if (!u) return ''
  if (u.uses_own_key) return 'Using your own AI key'
  if (u.asks_limit_today == null) return ''
  return `${Math.max(0, u.asks_limit_today - u.asks_used_today)} of ${u.asks_limit_today} coach questions left today`
})
const usageLow = computed(() => !!usage.value && !usage.value.uses_own_key && usage.value.asks_limit_today != null && usage.value.asks_limit_today - usage.value.asks_used_today <= 3)
const usageTitle = computed(() => (usage.value ? `Resets at ${new Date(usage.value.resets_at).toLocaleTimeString()}` : ''))

async function refreshUsage() {
  try {
    usage.value = await getUsage()
  } catch { /* a 401 already returned the user to the login screen */ }
}

function clearSession() {
  token.value = null
  user.value = null
  usage.value = null
  view.value = 'analyze'
}
setUnauthorizedHandler(clearSession) // token expired -> back to the login screen

async function loadSession() {
  try {
    user.value = await me()
    byokEnabled.value = (await getLlmSettings()).byok_enabled
    await refreshUsage()
  } catch { /* handled by the 401 handler or shown where it matters */ }
}
onMounted(() => { if (token.value) loadSession() })

function onAuthed() {
  token.value = getToken()
  loadSession()
}

function logout() {
  setToken(null)
  clearSession()
}
</script>
