import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api.js', () => {
  class ApiError extends Error {
    constructor(status, message) {
      super(message)
      this.status = status
    }
  }
  return {
    ApiError,
    createResume: vi.fn(),
    createAnalysis: vi.fn(),
    ask: vi.fn(),
  }
})

import { ApiError, ask, createAnalysis, createResume } from '../api.js'
import AnalyzeView from '../AnalyzeView.vue'
import AskPanel from '../AskPanel.vue'

beforeEach(() => vi.clearAllMocks())

describe('AnalyzeView', () => {
  it('keeps the button disabled until both texts are long enough', async () => {
    const w = mount(AnalyzeView)
    const btn = w.findAll('button').find((b) => b.text().includes('Check match'))
    expect(btn.attributes('disabled')).toBeDefined()
    await w.findAll('textarea')[0].setValue('too short')
    expect(btn.attributes('disabled')).toBeDefined()
    expect(w.text()).toContain('needs at least 50')
  })

  it('example -> check match -> shows scores, category and skills', async () => {
    createResume.mockResolvedValue({ id: 7, predicted_category: 'INFORMATION-TECHNOLOGY' })
    createAnalysis.mockResolvedValue({
      id: 1, embedding_score: 0.73, tfidf_score: 0.31,
      matched_skills: ['python', 'sql'], missing_skills: ['aws', 'docker'],
    })
    const w = mount(AnalyzeView)
    await w.findAll('button').find((b) => b.text() === 'Try an example').trigger('click')
    await w.findAll('button').find((b) => b.text().includes('Check match')).trigger('click')
    await flushPromises()

    expect(createResume).toHaveBeenCalledOnce()
    expect(createAnalysis).toHaveBeenCalledWith(7, expect.stringContaining('Data Analyst'), 'Data Analyst (example)')
    const text = w.text()
    expect(text).toContain('73%') // meaning match
    expect(text).toContain('31%') // keyword match
    expect(text).toContain('50%') // coverage: 2 of 4 skills
    expect(text).toContain('Information technology')
    for (const s of ['python', 'sql', 'aws', 'docker']) expect(text).toContain(s)
  })

  it('reuses the saved resume when only the job changes', async () => {
    createResume.mockResolvedValue({ id: 7, predicted_category: null })
    createAnalysis.mockResolvedValue({ id: 1, embedding_score: 0.5, tfidf_score: 0.2, matched_skills: [], missing_skills: [] })
    const w = mount(AnalyzeView)
    await w.findAll('button').find((b) => b.text() === 'Try an example').trigger('click')
    const run = () => w.findAll('button').find((b) => b.text().includes('Check match')).trigger('click').then(flushPromises)
    await run()
    await w.findAll('textarea')[1].setValue('A different job description that is comfortably longer than fifty characters.')
    await run()
    expect(createResume).toHaveBeenCalledOnce()
    expect(createAnalysis).toHaveBeenCalledTimes(2)
  })

  it('shows the server error instead of failing silently', async () => {
    createResume.mockRejectedValue(new ApiError(0, 'Cannot reach the server. Is the backend running?'))
    const w = mount(AnalyzeView)
    await w.findAll('button').find((b) => b.text() === 'Try an example').trigger('click')
    await w.findAll('button').find((b) => b.text().includes('Check match')).trigger('click')
    await flushPromises()
    expect(w.find('[role=alert]').text()).toContain('Cannot reach the server')
  })
})

describe('AskPanel', () => {
  const type = async (w, q) => {
    await w.find('input').setValue(q)
    await w.findAll('button').find((b) => b.text() === 'Ask').trigger('click')
    await flushPromises()
  }

  it('renders the AI answer as formatted text, with sources and who answered', async () => {
    ask.mockResolvedValue({ answer: '**Add AWS**\n\n- Docker', llm_source: 'server', sources: [{ id: '1', title: 'Data Analyst', category: 'BANKING', similarity: 0.77 }] })
    const w = mount(AskPanel)
    await type(w, 'What should I add?')
    expect(w.html()).toContain('<strong>Add AWS</strong>')
    expect(w.text()).toContain('Data Analyst')
    expect(w.text()).toContain('77% similar')
    expect(w.text()).toContain('shared MatchWise AI')
    expect(w.emitted('asked')).toBeTruthy()
  })

  it('on the daily limit, offers the own-key option only when the server allows it', async () => {
    ask.mockRejectedValue(new ApiError(429, 'You have used your 20 free coach questions for today.'))
    const allowed = mount(AskPanel, { props: { canUseOwnKey: true } })
    await type(allowed, 'Another question')
    expect(allowed.text()).toContain('20 free coach questions')
    const useKey = allowed.findAll('button').find((b) => b.text() === 'Use my own key')
    expect(useKey).toBeTruthy()
    await useKey.trigger('click')
    expect(allowed.emitted('need-key')).toBeTruthy()

    const notAllowed = mount(AskPanel, { props: { canUseOwnKey: false } })
    await type(notAllowed, 'Another question')
    expect(notAllowed.findAll('button').find((b) => b.text() === 'Use my own key')).toBeUndefined()
  })

  it('does not send resume/job text that is too short for the API', async () => {
    ask.mockResolvedValue({ answer: 'ok', llm_source: 'server', sources: [] })
    const w = mount(AskPanel, { props: { resumeText: 'short', jdText: '' } })
    await type(w, 'What now?')
    expect(ask).toHaveBeenCalledWith({ question: 'What now?', resumeText: undefined, jdText: undefined })
  })
})
