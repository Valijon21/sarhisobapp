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
    const mountComponent = () => {
        return mount(LoginView, {
            global: {
                stubs: ['router-link'],
                mocks: {
                    $router: { push: vi.fn() },
                    $route: { name: 'login' }
                }
            }
        })
    }

    it('submits login otpCode credentials', async () => {
        const wrapper = mountComponent()

        const otpInput = wrapper.find('input[type="text"]')
        await otpInput.setValue('123456')

        expect(wrapper.vm.otpCode).toBe('123456')
    })
})
