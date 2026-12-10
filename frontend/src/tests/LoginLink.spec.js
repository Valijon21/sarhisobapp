import { describe, it, expect, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import LoginView from '../views/LoginView.vue'

const telegramLinkLogin = vi.fn()
vi.mock('../stores/auth', () => ({ useAuthStore: () => ({ telegramLinkLogin, verifyOTP: vi.fn() }) }))

const mountWith = (query) => {
  const router = { push: vi.fn(), replace: vi.fn() }
  const wrapper = mount(LoginView, { global: { stubs: ['router-link'], mocks: { $router: router, $route: { name: 'login', query } } } })
  return { wrapper, router }
}

describe('one-click Telegram login', () => {
  it('uses the token once, strips it from the URL and opens the dashboard', async () => {
    telegramLinkLogin.mockResolvedValueOnce({})
    const { router } = mountWith({ login: 't', token: 'one-time' })
    await flushPromises()
    expect(router.replace).toHaveBeenCalledWith({ query: { login: 't', token: undefined } })
    expect(telegramLinkLogin).toHaveBeenCalledWith('one-time')
    expect(router.push).toHaveBeenCalledWith('/')
  })

  it('shows the server message and keeps the code form when the link failed', async () => {
    telegramLinkLogin.mockRejectedValueOnce({ response: { data: { error: 'Login havolasi eskirgan' } } })
    const { wrapper, router } = mountWith({ login: 't', token: 'old' })
    await flushPromises()
    expect(router.push).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Login havolasi eskirgan')
    expect(wrapper.find('#otp-field').exists()).toBe(true)
  })

  it('does nothing without a token', async () => {
    telegramLinkLogin.mockClear()
    mountWith({ login: 't' })
    await flushPromises()
    expect(telegramLinkLogin).not.toHaveBeenCalled()
  })
})
