import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, ask, createAnalysis, getToken, login, listAnalyses, setToken, setUnauthorizedHandler } from '../api.js'

const reply = (status, body) =>
  Promise.resolve(new Response(body === undefined ? null : JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }))

beforeEach(() => {
  localStorage.clear()
  setUnauthorizedHandler(() => {})
})
afterEach(() => vi.restoreAllMocks())

describe('api client', () => {
  it('logs in, stores the token and sends it on later calls', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
    fetchMock.mockImplementationOnce(() => reply(200, { access_token: 'tok123', token_type: 'bearer' }))
    await login('a@b.com', 'password1')
    expect(getToken()).toBe('tok123')

    fetchMock.mockImplementationOnce(() => reply(200, []))
    await listAnalyses()
    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe('Bearer tok123')
  })

  it('turns FastAPI validation errors into readable text', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      reply(422, { detail: [{ loc: ['body', 'jd_text'], msg: 'String should have at least 50 characters' }] }),
    )
    await expect(createAnalysis(1, 'short')).rejects.toThrow('jd_text: String should have at least 50 characters')
  })

  it('uses the server message for normal errors, such as the daily limit', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => reply(429, { detail: 'You have used your 20 free coach questions' }))
    const err = await ask({ question: 'hello there' }).catch((e) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect(err.status).toBe(429)
    expect(err.message).toContain('20 free coach questions')
  })

  it('clears the token and notifies the app when the session expired', async () => {
    setToken('old')
    const onExpired = vi.fn()
    setUnauthorizedHandler(onExpired)
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => reply(401, { detail: 'Invalid or expired token' }))
    await expect(listAnalyses()).rejects.toThrow()
    expect(getToken()).toBeNull()
    expect(onExpired).toHaveBeenCalledOnce()
  })

  it('does not treat a wrong password as an expired session', async () => {
    const onExpired = vi.fn()
    setUnauthorizedHandler(onExpired)
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => reply(401, { detail: 'Invalid credentials' }))
    await expect(login('a@b.com', 'wrongwrong')).rejects.toThrow('Invalid credentials')
    expect(onExpired).not.toHaveBeenCalled()
  })

  it('explains when the server cannot be reached', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    await expect(listAnalyses()).rejects.toThrow('Cannot reach the server')
  })

  it('only sends the resume and job text to /ask when provided', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(() => reply(200, { answer: 'x', sources: [], llm_source: 'server' }))
    await ask({ question: 'What next?', resumeText: undefined, jdText: 'j'.repeat(60) })
    const sent = JSON.parse(fetchMock.mock.calls[0][1].body)
    expect(sent).toEqual({ question: 'What next?', top_k: 5, jd_text: 'j'.repeat(60) })
  })

  it('handles a 204 (no content) response', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => reply(204))
    const { deleteLlmSettings } = await import('../api.js')
    await expect(deleteLlmSettings()).resolves.toBeNull()
  })
})
