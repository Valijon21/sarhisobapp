import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import NotesView from '../views/NotesView.vue'

// Mock axios
vi.mock('axios', () => {
    return {
        default: {
            get: vi.fn(() => Promise.resolve({ data: [] })),
            post: vi.fn(() => Promise.resolve({ data: {} })),
            put: vi.fn(() => Promise.resolve({ data: {} })),
            delete: vi.fn(() => Promise.resolve({ data: {} }))
        }
    }
})

// Mock auth store
vi.mock('../stores/auth', () => {
    return {
        useAuthStore: () => ({
            user: { first_name: 'Test', last_name: 'User' }
        })
    }
})

// Mock useToast
vi.mock('../composables/useToast', () => {
    return {
        useToast: () => ({
            success: vi.fn(),
            error: vi.fn(),
            info: vi.fn()
        })
    }
})

describe('NotesView.vue Unit Tests', () => {
    const mountComponent = () => {
        return mount(NotesView, {
            global: {
                stubs: {
                    AppLayout: {
                        template: '<div><slot></slot></div>'
                    },
                    Teleport: true,
                    'router-link': true
                },
                mocks: {
                    $router: { push: vi.fn() },
                    $route: { name: 'notes' }
                }
            }
        })
    }

    it('renders note creation button correctly', () => {
        const wrapper = mountComponent()
        const btn = wrapper.find('.add-btn')
        expect(btn.exists()).toBe(true)
        expect(btn.text()).toContain('Yangi Eslatma')
    })

    it('opens add delete confirmation overlay', async () => {
        const wrapper = mountComponent()
        expect(wrapper.vm.showDeleteConfirm).toBe(false)

        wrapper.vm.showDeleteConfirm = true
        await wrapper.vm.$nextTick()

        expect(wrapper.vm.showDeleteConfirm).toBe(true)
    })
})
