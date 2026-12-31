// Single place that talks to the FastAPI backend: base URL, auth token, error messages.
const BASE = (import.meta.env?.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
const TOKEN_KEY = 'matchwise_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY))

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

let onUnauthorized = () => {}
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn }

// FastAPI returns {detail: "text"} or, for validation errors (422), {detail: [{loc, msg}, ...]}
async function errorMessage(res) {
  try {
    const { detail } = await res.json()
    if (Array.isArray(detail)) return detail.map((d) => `${d.loc.slice(1).join('.')}: ${d.msg}`).join('; ')
    if (typeof detail === 'string') return detail
  } catch { /* body was not JSON */ }
  return `Server error (${res.status})`
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (auth && token) headers.Authorization = `Bearer ${token}`

  let res
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Is the backend running?')
  }
  if (res.status === 401 && auth) {
    setToken(null)
    onUnauthorized() // expired/invalid token -> App shows the login screen
  }
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res))
  return res.status === 204 ? null : res.json()
}

export const register = (email, password) => request('/auth/register', { method: 'POST', body: { email, password }, auth: false })

export async function login(email, password) {
  const { access_token } = await request('/auth/login', { method: 'POST', body: { email, password }, auth: false })
  setToken(access_token)
}

export async function googleLogin(credential) {
  const { access_token } = await request('/auth/google', { method: 'POST', body: { credential }, auth: false })
  setToken(access_token)
}

export const me = () => request('/auth/me')
export const createResume = (text, label) => request('/resumes', { method: 'POST', body: { text, label } })
export const createAnalysis = (resume_id, jd_text, jd_title = '') =>
  request('/analyses', { method: 'POST', body: { resume_id, jd_text, jd_title } })
export const listAnalyses = (limit = 20, offset = 0) => request(`/analyses?limit=${limit}&offset=${offset}`)

export function ask({ question, resumeText, jdText, topK = 5 }) {
  const body = { question, top_k: topK }
  if (resumeText) body.resume_text = resumeText
  if (jdText) body.jd_text = jdText
  return request('/ask', { method: 'POST', body })
}

// ---- usage + optional "use my own AI key" ----
export const getUsage = () => request('/me/usage')
export const getProviders = () => request('/llm/providers')
export const getLlmSettings = () => request('/me/llm')
export const saveLlmSettings = (body) => request('/me/llm', { method: 'PUT', body })
export const deleteLlmSettings = () => request('/me/llm', { method: 'DELETE' })
export const testLlmSettings = () => request('/me/llm/test', { method: 'POST' })

export async function extractPdf(file) {
  const body = new FormData()
  body.append('file', file)
  let res
  try {
    res = await fetch(`${BASE}/extract-text`, { method: 'POST', headers: { Authorization: `Bearer ${getToken()}` }, body })
  } catch {
    throw new ApiError(0, 'Cannot reach the server.')
  }
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res))
  return res.json()
}
