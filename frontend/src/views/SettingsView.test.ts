import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import SettingsView from './SettingsView.vue'


type FetchCall = [string, { method?: string; body?: string }]

function callOf(mock: ReturnType<typeof vi.fn>, n: number): FetchCall {
  const call = mock.mock.calls[n]
  if (!call) throw new Error(`fetch was not called ${n + 1} times`)
  return call as FetchCall
}

const push = vi.fn()
vi.mock('vue-router', () => ({ useRouter: () => ({ push }) }))

function respond(body: unknown, status = 200): Response {
  if (status === 204) return new Response(null, { status })
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function mountView() {
  return mount(SettingsView, { global: { stubs: { RouterLink: RouterLinkStub } } })
}

describe('SettingsView', () => {
  let fetchMock: ReturnType<typeof vi.fn>

  beforeEach(() => {
    setActivePinia(createPinia())
    document.cookie = 'csrftoken=test-token'
    fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    push.mockReset()
  })

  afterEach(() => vi.unstubAllGlobals())

  it('lists blocked riders and unblocks one', async () => {
    fetchMock
      .mockResolvedValueOnce(
        respond([
          { id: 7, rider: 42, display_name: 'Sanne', created_at: '2026-11-14T09:00:00Z' },
        ]),
      )
      .mockResolvedValueOnce(respond(null, 204))
    const wrapper = mountView()
    await flushPromises()
    expect(wrapper.findAll('[data-test="block"]')).toHaveLength(1)

    await wrapper.find('[data-test="block"] button').trigger('click')
    await flushPromises()
    expect(callOf(fetchMock, 1)[0]).toBe('/api/blocks/7/')
    expect(callOf(fetchMock, 1)[1].method).toBe('DELETE')
    expect(wrapper.find('[data-test="no-blocks"]').exists()).toBe(true)
  })

  it('asks for the password before deleting and shows a wrong password', async () => {
    fetchMock
      .mockResolvedValueOnce(respond([]))
      .mockResolvedValueOnce(
        respond({ detail: 'Password is incorrect.', fields: { password: ['Wrong password.'] } }, 400),
      )
    const wrapper = mountView()
    await flushPromises()

    expect(wrapper.find('[data-test="delete-form"]').exists()).toBe(false)
    await wrapper.find('[data-test="start-delete"]').trigger('click')
    await wrapper.find('input[type="password"]').setValue('not-it')
    await wrapper.find('[data-test="delete-form"]').trigger('submit')
    await flushPromises()

    const [url, init] = callOf(fetchMock, 1)
    expect(url).toBe('/api/me/')
    expect(init.method).toBe('DELETE')
    expect(JSON.parse(init.body ?? '')).toEqual({ password: 'not-it' })
    expect(wrapper.text()).toContain('Wrong password.')
    expect(push).not.toHaveBeenCalled()
  })

  it('goes to the landing page after deleting', async () => {
    fetchMock.mockResolvedValueOnce(respond([])).mockResolvedValueOnce(respond(null, 204))
    const wrapper = mountView()
    await flushPromises()
    await wrapper.find('[data-test="start-delete"]').trigger('click')
    await wrapper.find('input[type="password"]').setValue('the-right-one')
    await wrapper.find('[data-test="delete-form"]').trigger('submit')
    await flushPromises()
    expect(push).toHaveBeenCalledWith({ name: 'landing' })
  })

  it('downloads the export as a JSON file', async () => {
    fetchMock.mockResolvedValueOnce(respond([])).mockResolvedValueOnce(respond({ account: {} }))
    const createObjectURL = vi.fn(() => 'blob:test')
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL, revokeObjectURL: vi.fn() }))
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    const wrapper = mountView()
    await flushPromises()

    await wrapper.find('[data-test="export"]').trigger('click')
    await flushPromises()
    expect(callOf(fetchMock, 1)[0]).toBe('/api/me/export/')
    expect(createObjectURL).toHaveBeenCalledOnce()
    expect(click).toHaveBeenCalledOnce()
    click.mockRestore()
  })
})
