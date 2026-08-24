import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import HabitsView from '../views/HabitsView.vue'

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

describe('HabitsView.vue Unit Tests', () => {
    const mountComponent = () => {
        return mount(HabitsView, {
            global: {
                stubs: {
                    AppLayout: {
                        template: '<div><slot></slot></div>'
                    },
                    AppEmptyState: {
                        template: '<div>Odatlar yaratilmagan</div>'
                    },
                    'router-link': true,
                    SkeletonList: true
                },
                mocks: {
                    $router: { push: vi.fn() },
                    $route: { name: 'habits' }
                }
            }
        })
    }

    it('renders empty state when no habits exist', async () => {
        const wrapper = mountComponent()
        await wrapper.setData({ habits: [], loading: false })
        expect(wrapper.text()).toContain('Odatlar yaratilmagan')
    })

    it('calculates streaks correctly', async () => {
        const wrapper = mountComponent()
        const habit = { id: 1, title: 'Drink water', streak_count: 5 }
        await wrapper.setData({ habits: [], loading: false })

        // Directly test helper state or simulate pending
        await wrapper.setData({
            habits: [habit]
        })
        const text = wrapper.text()
        expect(text).toContain('5')
    })
})
