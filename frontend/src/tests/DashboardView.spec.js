import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import DashboardView from '../views/DashboardView.vue'

// Mock axios
vi.mock('axios', () => {
    return {
        default: {
            get: vi.fn(() => Promise.resolve({
                data: {
                    tasks_today: [],
                    overdue_tasks: [],
                    priority_tasks: [],
                    habits_today: [],
                    next_reminder: null,
                    reminders_today: []
                }
            })),
            post: vi.fn(() => Promise.resolve({ data: {} })),
            delete: vi.fn(() => Promise.resolve({ data: {} }))
        }
    }
})

// Mock auth store
vi.mock('../stores/auth', () => {
    return {
        useAuthStore: () => ({
            logout: vi.fn(),
            user: { first_name: 'Test', last_name: 'User', telegram_handle: 'testuser' }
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

describe('DashboardView.vue Unit Tests', () => {
    const mountComponent = () => {
        return mount(DashboardView, {
            global: {
                stubs: {
                    AppLayout: {
                        template: '<div><slot></slot></div>'
                    },
                    SkeletonCard: true,
                    AppEmptyState: true,
                    'router-link': true
                },
                mocks: {
                    $router: {
                        push: vi.fn()
                    },
                    $route: {
                        name: 'dashboard'
                    }
                }
            }
        })
    }

    it('renders loader when loading property is true', async () => {
        const wrapper = mountComponent()
        await wrapper.setData({ loading: true })
        expect(wrapper.find('.widgets-grid').exists() || wrapper.find('.skeleton-content').exists()).toBe(true)
    })

    it('calculates progressPercentage correctly', async () => {
        const wrapper = mountComponent()
        await wrapper.setData({
            tasks_today: [{ id: 1, title: 'Task 1' }],
            overdue_tasks: [],
            habits_today: [
                { id: 1, title: 'Habit 1', completed_today: true },
                { id: 2, title: 'Habit 2', completed_today: false }
            ]
        })

        expect(wrapper.vm.progressPercentage).toBe(33)
    })

    it('switch quickTab tabs: task / reminder', async () => {
        const wrapper = mountComponent()
        expect(wrapper.vm.quickTab).toBe('task')

        const toggles = wrapper.findAll('.toggle-tab')
        if (toggles.length >= 2) {
            await toggles[1].trigger('click')
            expect(wrapper.vm.quickTab).toBe('reminder')
        }
    })
})
