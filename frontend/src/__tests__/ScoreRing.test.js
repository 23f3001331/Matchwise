import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import ScoreRing from '../ScoreRing.vue'

const ring = (value) => mount(ScoreRing, { props: { value, label: 'Meaning match' } })
const C = 2 * Math.PI * 42

describe('ScoreRing', () => {
  it('shows the rounded percentage and an accessible label', () => {
    const w = ring(0.734)
    expect(w.text()).toContain('73%')
    expect(w.find('svg').attributes('aria-label')).toBe('Meaning match: 73 percent')
  })

  it('fills the ring in proportion to the value', () => {
    const offset = Number(ring(0.25).find('.bar').attributes('stroke-dashoffset'))
    expect(offset).toBeCloseTo(C * 0.75, 3)
  })

  it('clamps out-of-range and invalid values instead of breaking', () => {
    expect(ring(1.7).text()).toContain('100%')
    expect(ring(-0.3).text()).toContain('0%')
    expect(ring(Number.NaN).text()).toContain('0%')
  })
})
