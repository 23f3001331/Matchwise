import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api.js', () => {
  class ApiError extends Error {}
  return {
    ApiError,
    getToken: vi.fn(),
    setToken: vi.fn(),
    setUnauthorizedHandler: vi.fn(),
    me: vi.fn(),
    getLlmSettings: vi.fn(),
    getProviders: vi.fn(),
    listAnalyses: vi.fn(),
    createResume: vi.fn(),
    createAnalysis: vi.fn(),
    ask: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
  }
})

import { getLlmSettings, getToken, listAnalyses, me, setToken } from '../api.js'
import App from '../App.vue'

const settings = (over = {}) => ({ configured: false, byok_enabled: true, provider: null, ...over })
const mountApp = async () => {
  const w = mount(App)
  await flushPromises()
  return w
}

beforeEach(() => {
  vi.clearAllMocks()
  localStorage.clear()
  getToken.mockReturnValue('tok')
  me.mockResolvedValue({ email: 'ruchi@example.com' })
  listAnalyses.mockResolvedValue([])
})

describe('App shell', () => {
  it('shows the login screen when logged out', async () => {
    getToken.mockReturnValue(null)
    const w = await mountApp()
    expect(w.text()).toContain('Know where your resume stands')
    expect(w.find('nav').exists()).toBe(false)
  })

  it('without a saved AI key: header asks for one, coach shows the add-key prompt, key tab exists', async () => {
    getLlmSettings.mockResolvedValue(settings())
    const w = await mountApp()
    expect(w.text()).toContain('ruchi@example.com')
    expect(w.find('.pill').text()).toBe('Add your AI key to use the coach')
    expect(w.find('.pill').classes()).toContain('warn')
    expect(w.text()).toContain('The coach runs on your own AI key')
    expect(w.findAll('.tab').map((b) => b.text())).toEqual(['Analyze', 'History', 'AI key'])
  })

  it('with a saved key: header shows the provider and the coach input is available', async () => {
    getLlmSettings.mockResolvedValue(settings({ configured: true, provider: 'groq' }))
    const w = await mountApp()
    expect(w.find('.pill').text()).toBe('AI coach: your groq key')
    expect(w.find('.pill').classes()).not.toContain('warn')
    expect(w.find('input[aria-label="Your question"]').exists()).toBe(true)
  })

  it('when the server cannot store keys: no pill, no key tab, coach explains it is unavailable', async () => {
    getLlmSettings.mockResolvedValue(settings({ byok_enabled: false }))
    const w = await mountApp()
    expect(w.find('.pill').exists()).toBe(false)
    expect(w.findAll('.tab').map((b) => b.text())).toEqual(['Analyze', 'History'])
    expect(w.text()).toContain('not available on this server')
  })

  it('the pill and the prompt both lead to the key settings page', async () => {
    getLlmSettings.mockResolvedValue(settings())
    const w = await mountApp()
    await w.find('.pill').trigger('click')
    expect(w.text()).toContain('Your AI key')
    expect(w.findAll('.tab').find((b) => b.text() === 'AI key').classes()).toContain('active')
  })

  it('switching tabs keeps what was typed in the analyzer', async () => {
    getLlmSettings.mockResolvedValue(settings())
    const w = await mountApp()
    await w.find('textarea').setValue('My resume text that I do not want to lose when I look at history')
    await w.findAll('.tab').find((b) => b.text() === 'History').trigger('click')
    await w.findAll('.tab').find((b) => b.text() === 'Analyze').trigger('click')
    expect(w.find('textarea').element.value).toContain('do not want to lose')
  })

  it('logging out clears the token and returns to the login screen', async () => {
    getLlmSettings.mockResolvedValue(settings())
    const w = await mountApp()
    await w.findAll('button').find((b) => b.text() === 'Log out').trigger('click')
    expect(setToken).toHaveBeenCalledWith(null)
    expect(w.text()).toContain('Know where your resume stands')
  })
})
