import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import MarkdownView from '../MarkdownView.vue'

const html = (source) => mount(MarkdownView, { props: { source } }).html()

describe('MarkdownView', () => {
  it('renders markdown: bold, lists and tables (what the AI coach sends)', () => {
    const out = html('**Add AWS**\n\n- Docker\n- SQL\n\n| Skill | Why |\n|---|---|\n| AWS | in the job |')
    expect(out).toContain('<strong>Add AWS</strong>')
    expect(out).toContain('<li>Docker</li>')
    expect(out).toContain('<table>')
    expect(out).not.toContain('**')
  })

  it('removes scripts and event handlers: AI output is untrusted', () => {
    const out = html('hi <script>alert(1)</script> <img src=x onerror="alert(2)"> <a href="javascript:alert(3)">x</a>')
    expect(out).not.toContain('<script')
    expect(out).not.toContain('onerror')
    expect(out).not.toContain('javascript:')
  })

  it('opens links safely in a new tab', () => {
    const out = html('[docs](https://example.com)')
    expect(out).toContain('target="_blank"')
    expect(out).toContain('rel="noopener noreferrer"')
  })

  it('handles empty input', () => {
    expect(mount(MarkdownView, { props: { source: '' } }).text()).toBe('')
  })
})
