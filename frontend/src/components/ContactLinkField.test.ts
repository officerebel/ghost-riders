import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { nextTick, ref } from 'vue'

import ContactLinkField from './ContactLinkField.vue'
import { buildContactLink, parseContactLink, whatsappDigits } from './contactLink'

describe('contact link helpers', () => {
  it.each([
    ['06 1234 5678', '31612345678'],
    ['+31 6 1234-5678', '31612345678'],
    ['0031612345678', '31612345678'],
    ['+32 470 12 34 56', '32470123456'],
    ['12', null],
    ['call me', null],
  ])('reads %s as WhatsApp digits %s', (input, expected) => {
    expect(whatsappDigits(input)).toBe(expected)
  })

  it('builds wa.me and ig.me links', () => {
    expect(buildContactLink({ app: 'whatsapp', value: '06 1234 5678' })).toBe(
      'https://wa.me/31612345678',
    )
    expect(buildContactLink({ app: 'instagram', value: '@luxe.rebels_' })).toBe(
      'https://ig.me/m/luxe.rebels_',
    )
    expect(buildContactLink({ app: 'none', value: 'x' })).toBe('')
  })

  it('keeps invalid input as typed so the server rejects it', () => {
    expect(buildContactLink({ app: 'whatsapp', value: '06' })).toBe('06')
    expect(buildContactLink({ app: 'instagram', value: 'not a name!' })).toBe('not a name!')
  })

  it('reads stored links back', () => {
    expect(parseContactLink('https://wa.me/31612345678')).toEqual({
      app: 'whatsapp',
      value: '+31612345678',
    })
    expect(parseContactLink('https://instagram.com/luxerebels/')).toEqual({
      app: 'instagram',
      value: 'luxerebels',
    })
    expect(parseContactLink('https://ig.me/m/luxerebels')).toEqual({
      app: 'instagram',
      value: 'luxerebels',
    })
    expect(parseContactLink('https://t.me/sam')).toEqual({ app: 'other', value: 'https://t.me/sam' })
    expect(parseContactLink('')).toEqual({ app: 'none', value: '' })
  })
})

describe('ContactLinkField', () => {
  function mountField(initial: string) {
    const link = ref(initial)
    const wrapper = mount(ContactLinkField, {
      props: {
        modelValue: link.value,
        'onUpdate:modelValue': (v: string) => {
          link.value = v
          void wrapper.setProps({ modelValue: v })
        },
      },
    })
    return { wrapper, link }
  }

  const chip = (wrapper: ReturnType<typeof mount>, label: string) =>
    wrapper.findAll('button').find((b) => b.text() === label)!

  it('turns a Dutch mobile number into a WhatsApp link', async () => {
    const { wrapper, link } = mountField('')
    await chip(wrapper, 'WhatsApp').trigger('click')
    await wrapper.find('[data-test="contact-value"]').setValue('06 1234 5678')
    await nextTick()
    expect(link.value).toBe('https://wa.me/31612345678')
    expect(wrapper.find('[data-test="contact-preview"]').text()).toBe('https://wa.me/31612345678')
  })

  it('turns an Instagram username into a DM link and shows a hint for a bad one', async () => {
    const { wrapper, link } = mountField('')
    await chip(wrapper, 'Instagram').trigger('click')
    await wrapper.find('[data-test="contact-value"]').setValue('@luxerebels')
    expect(link.value).toBe('https://ig.me/m/luxerebels')

    await wrapper.find('[data-test="contact-value"]').setValue('not valid!')
    expect(wrapper.find('.field-error').text()).toContain('Instagram username')
  })

  it('opens on the saved app and clears the link with None', async () => {
    const { wrapper, link } = mountField('https://wa.me/31612345678')
    expect(chip(wrapper, 'WhatsApp').attributes('aria-checked')).toBe('true')
    expect((wrapper.find('[data-test="contact-value"]').element as HTMLInputElement).value).toBe(
      '+31612345678',
    )
    await chip(wrapper, 'None').trigger('click')
    expect(link.value).toBe('')
    expect(wrapper.find('[data-test="contact-value"]').exists()).toBe(false)
  })
})
