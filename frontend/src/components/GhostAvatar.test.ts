import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import GhostAvatar from './GhostAvatar.vue'
import source from './GhostAvatar.vue?raw'

type Props = { riderId: number; name: string; inCrew: boolean; size?: number }

function render(props: Props) {
  return mount(GhostAvatar, { props }).get('svg')
}

function colourOf(props: Props): string | undefined {
  return render(props).attributes('style')?.match(/var\(--color-ghost-(\d+)\)/)?.[1]
}

describe('GhostAvatar', () => {
  it('draws a faded ghost without a snowboard when the rider has no crew', () => {
    const svg = render({ riderId: 1, name: 'Sam de Vries', inCrew: false })
    expect(svg.classes()).toContain('ghost-avatar--ghost')
    expect(svg.attributes('data-state')).toBe('ghost')
    expect(svg.find('.ghost-avatar__board').exists()).toBe(false)
    expect(svg.attributes('aria-label')).toBe('Sam de Vries, looking for a crew')
  })

  it('draws a solid ghost on a snowboard when the rider is in a crew', () => {
    const svg = render({ riderId: 1, name: 'Sam de Vries', inCrew: true })
    expect(svg.classes()).toContain('ghost-avatar--crew')
    expect(svg.classes()).not.toContain('ghost-avatar--ghost')
    expect(svg.attributes('data-state')).toBe('crew')
    expect(svg.find('.ghost-avatar__board').exists()).toBe(true)
    expect(svg.attributes('aria-label')).toBe('Sam de Vries, in a crew')
  })

  it('is an image with an accessible name', () => {
    const svg = render({ riderId: 3, name: 'Noor', inCrew: false })
    expect(svg.attributes('role')).toBe('img')
    expect(svg.attributes('aria-label')).toContain('Noor')
  })

  it.each([
    ['Sam de Vries', 'SV'],
    ['noor', 'N'],
    ['  jip   jansen ', 'JJ'],
    ['anne-marie', 'AM'],
    ['élodie', 'É'],
    ['', '?'],
  ])('shows initials for %j as %j', (name, expected) => {
    expect(render({ riderId: 1, name, inCrew: false }).get('text').text()).toBe(expected)
  })

  it('picks the same colour for the same rider ID, whatever the name or state', () => {
    for (let id = 0; id < 50; id++) {
      const a = colourOf({ riderId: id, name: 'Sam', inCrew: false })
      const b = colourOf({ riderId: id, name: 'Someone else', inCrew: true })
      expect(a).toBeDefined()
      expect(a).toBe(b)
      expect(Number(a)).toBeGreaterThanOrEqual(0)
      expect(Number(a)).toBeLessThan(8)
    }
  })

  it('gives neighbouring rider IDs different colours', () => {
    const colours = new Set([1, 2, 3, 4].map((id) => colourOf({ riderId: id, name: 'Sam', inCrew: false })))
    expect(colours.size).toBe(4)
  })

  it('uses the size prop for width and height', () => {
    const svg = render({ riderId: 1, name: 'Sam', inCrew: false, size: 32 })
    expect(svg.attributes('width')).toBe('32')
    expect(svg.attributes('height')).toBe('32')
  })

  it('only animates inside a prefers-reduced-motion: no-preference block', () => {
    const style = source.slice(source.indexOf('<style'))
    const start = style.indexOf('@media (prefers-reduced-motion: no-preference)')
    expect(start).toBeGreaterThan(-1)

    // Cut out the media block by matching braces, then check nothing else animates.
    let depth = 0
    let end = style.indexOf('{', start)
    for (; end < style.length; end++) {
      if (style[end] === '{') depth++
      if (style[end] === '}' && --depth === 0) break
    }
    const inside = style.slice(start, end + 1)
    const outside = style.slice(0, start) + style.slice(end + 1)

    expect(inside).toMatch(/animation:/)
    expect(outside).not.toMatch(/animation(-name)?:|transition:/)
  })
})
