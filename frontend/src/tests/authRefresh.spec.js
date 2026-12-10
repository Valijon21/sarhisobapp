import { describe, it, expect, vi, beforeEach } from 'vitest'
import axios, { AxiosError } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '../stores/auth'

const { push } = vi.hoisted(() => ({ push: vi.fn() }))
vi.mock('../router', () => ({ default: { currentRoute: { value: { name: 'notes' } }, push } }))

const reply = (config, status, data = {}) => {
  const response = { data, status, statusText: '', headers: {}, config }
  return status < 400 ? Promise.resolve(response) : Promise.reject(new AxiosError('fail', 'ERR_BAD_RESPONSE', config, null, response))
}

let refreshReply
axios.defaults.adapter = (config) => {
  if (config.url === '/api/auth/token/refresh/') return refreshReply(config)
  if (config.url === '/api/auth/csrf/') return reply(config, 200, { csrfToken: 'csrf' })
  return reply(config, 401) // the access token has expired
}

describe('access token refresh', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    useAuthStore().markLoggedIn()
    push.mockClear()
  })

  it('keeps the user logged in when the refresh request fails on the network', async () => {
    refreshReply = (config) => Promise.reject(new AxiosError('Network Error', 'ERR_NETWORK', config))
    await expect(axios.get('/api/v1/notes/')).rejects.toThrow('Network Error')
    expect(useAuthStore().isLoggedIn).toBe(true)
    expect(push).not.toHaveBeenCalled()
  })

  it('keeps the user logged in when the refresh is rate limited', async () => {
    refreshReply = (config) => reply(config, 429)
    await expect(axios.get('/api/v1/notes/')).rejects.toThrow()
    expect(useAuthStore().isLoggedIn).toBe(true)
  })

  it('logs the user out when the server rejects the refresh token', async () => {
    refreshReply = (config) => reply(config, 401)
    await expect(axios.get('/api/v1/notes/')).rejects.toThrow()
    expect(useAuthStore().isLoggedIn).toBe(false)
    expect(push).toHaveBeenCalledWith({ name: 'login' })
  })
})
