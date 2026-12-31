import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api.js', () => ({
  getProviders: vi.fn(),
  getLlmSettings: vi.fn(),
  saveLlmSettings: vi.fn(),
  testLlmSettings: vi.fn(),
  deleteLlmSettings: vi.fn(),
}))

import { deleteLlmSettings, getLlmSettings, getProviders, saveLlmSettings, testLlmSettings } from '../api.js'
import SettingsView from '../SettingsView.vue'

const PROVIDERS = {
  allow_custom: false,
  providers: [
    { id: 'groq', label: 'Groq (free plan available)', default_model: 'openai/gpt-oss-20b', default_effort: 'low', key_url: 'https://console.groq.com/keys' },
    { id: 'huggingface', label: 'Hugging Face (paid credits)', default_model: 'meta-llama/Llama-3.1-8B-Instruct', default_effort: null, key_url: 'https://huggingface.co/settings/tokens' },
  ],
}
const none = { configured: false, byok_enabled: true }
const saved = { configured: true, byok_enabled: true, provider: 'groq', model: 'openai/gpt-oss-20b', reasoning_effort: 'low', key_hint: '…1234' }

const mountView = async (current = none) => {
  getProviders.mockResolvedValue(PROVIDERS)
  getLlmSettings.mockResolvedValue(current)
  const w = mount(SettingsView)
  await flushPromises()
  return w
}
const button = (w, text) => w.findAll('button').find((b) => b.text() === text)

beforeEach(() => vi.clearAllMocks())

describe('SettingsView (your AI key)', () => {
  it('explains that the coach needs the user\'s own key and prefills the provider defaults', async () => {
    const w = await mountView()
    expect(w.text()).toContain('runs on your own key')
    expect(w.text()).toContain('the coach is off')
    expect(w.find('input[placeholder="e.g. openai/gpt-oss-20b"]').element.value).toBe('openai/gpt-oss-20b')
    expect(w.find('a[href="https://console.groq.com/keys"]').attributes('rel')).toContain('noopener')
    expect(button(w, 'Test connection')).toBeUndefined() // nothing to test yet
  })

  it('saves provider, model and key, then clears the key field and tells the parent', async () => {
    saveLlmSettings.mockResolvedValue(saved)
    const w = await mountView()
    await w.find('input[type=password]').setValue('gsk_abcdefghijklmnop1234')
    await w.find('form').trigger('submit')
    await flushPromises()
    expect(saveLlmSettings).toHaveBeenCalledWith({ provider: 'groq', model: 'openai/gpt-oss-20b', reasoning_effort: 'low', api_key: 'gsk_abcdefghijklmnop1234' })
    expect(w.find('input[type=password]').element.value).toBe('') // the key is not kept in the page
    expect(w.text()).toContain('Saved')
    expect(w.emitted('changed')).toBeTruthy()
  })

  it('switching provider swaps in that provider\'s default model', async () => {
    const w = await mountView()
    await w.find('select').setValue('huggingface')
    expect(w.find('input[placeholder="e.g. openai/gpt-oss-20b"]').element.value).toBe('meta-llama/Llama-3.1-8B-Instruct')
  })

  it('with a saved key it shows which key (hint only), never resends it, and can test and remove it', async () => {
    saveLlmSettings.mockResolvedValue(saved)
    testLlmSettings.mockResolvedValue({ ok: true, reply: 'ready' })
    deleteLlmSettings.mockResolvedValue(null)
    const w = await mountView(saved)
    expect(w.text()).toContain('…1234')
    await w.find('form').trigger('submit') // change nothing: key stays as saved
    await flushPromises()
    expect(saveLlmSettings.mock.calls[0][0]).not.toHaveProperty('api_key')

    await button(w, 'Test connection').trigger('click')
    await flushPromises()
    expect(w.text()).toContain('Connection works')

    getLlmSettings.mockResolvedValue(none)
    await button(w, 'Remove key').trigger('click')
    await flushPromises()
    expect(deleteLlmSettings).toHaveBeenCalledOnce()
    expect(w.text()).toContain('the coach is off')
  })

  it('shows the server\'s explanation when saving or testing fails', async () => {
    saveLlmSettings.mockRejectedValue(new Error('Saving personal API keys is not enabled on this server'))
    const w = await mountView()
    await w.find('input[type=password]').setValue('gsk_abcdefghijklmnop1234')
    await w.find('form').trigger('submit')
    await flushPromises()
    expect(w.find('.alert.error').text()).toContain('not enabled on this server')
  })
})
