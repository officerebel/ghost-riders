import { mount, RouterLinkStub } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import AppFooter from './AppFooter.vue'
import PrivacyView from '../views/PrivacyView.vue'

const stubs = { stubs: { RouterLink: RouterLinkStub } }

describe('contact details (Requirement 8.7)', () => {
  it('shows the Luxerebels contact email in the footer', () => {
    const footer = mount(AppFooter, { global: stubs })
    const mail = footer.get('a[href^="mailto:"]')
    expect(mail.attributes('href')).toBe('mailto:info@luxerebels.com')
    expect(mail.text()).toBe('info@luxerebels.com')
    expect(footer.get('a[href="https://luxerebels.com"]').text()).toBe('Luxerebels')
    expect(footer.text()).toContain('Not affiliated with or endorsed by SnowWorld')
  })

  it('names Luxerebels and the contact email in the privacy notice', () => {
    const page = mount(PrivacyView, { global: stubs })
    expect(page.text()).toContain('run by Luxerebels, a company registered in the Netherlands')
    const links = page.findAll('a[href="mailto:info@luxerebels.com"]')
    expect(links.length).toBeGreaterThanOrEqual(2)
  })
})
