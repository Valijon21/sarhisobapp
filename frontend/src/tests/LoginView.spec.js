import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import LoginView from '../views/LoginView.vue'

// Mock axios
vi.mock('axios', () => {
    return {
        default: {
            post: vi.fn(() => Promise.resolve({ data: { token: 'mock-token' } })) // agkit: allow-secret
        }
    }
})

// Mock auth store
vi.mock('../stores/auth', () => {
    return {
        useAuthStore: () => ({
            verifyOTP: vi.fn(() => Promise.resolve(true))
        })
    }
})

// Mock useToast
vi.mock('../composables/useToast', () => {
    return {
        useToast: () => ({
            success: vi.fn(),
            error: vi.fn()
        })
    }
})

describe('LoginView.vue Unit Tests', () => {
    const mountComponent = (query = { login: 'signed-ticket' }) => {
        return mount(LoginView, {
            global: {
                stubs: ['router-link'],
                mocks: {
                    $router: { push: vi.fn() },
                    $route: { name: 'login', query }
                }
            }
        })
    }

    it('submits login otpCode credentials', async () => {
        const wrapper = mountComponent()

        await wrapper.get('#otp-field').setValue('123456')
        await wrapper.get('form').trigger('submit')
        expect(wrapper.vm.authStore.verifyOTP).toHaveBeenCalledWith('signed-ticket', '123456')
    })

    it('requires the Telegram login link and omits the username field', () => {
        const wrapper = mountComponent({})
        expect(wrapper.find('#telegram-handle').exists()).toBe(false)
        expect(wrapper.find('#otp-field').exists()).toBe(false)
        expect(wrapper.text()).toContain('Saytga kirish')
        wrapper.unmount()
    })
})
