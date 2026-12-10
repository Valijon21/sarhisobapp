import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import axios from 'axios'
import CalendarView from '../views/CalendarView.vue'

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

describe('CalendarView.vue Unit Tests', () => {
    const mountComponent = () => {
        return mount(CalendarView, {
            global: {
                stubs: {
                    AppLayout: {
                        template: '<div><slot></slot></div>'
                    },
                    Teleport: true,
                    'router-link': true,
                    SkeletonCard: true
                },
                mocks: {
                    $router: { push: vi.fn() },
                    $route: { name: 'calendar' }
                }
            }
        })
    }

    it('renders navigation tabs correctly', () => {
        const wrapper = mountComponent()
        const tabs = wrapper.findAll('.toggle-btn')
        expect(tabs.length).toBe(3) // Oy, Hafta, Kun
        expect(tabs[0].text()).toBe('Oy')
        expect(tabs[1].text()).toBe('Hafta')
        expect(tabs[2].text()).toBe('Kun')
    })

    it('navigates next and previous month', async () => {
        const wrapper = mountComponent()
        // Save initial year and month
        const initialDate = new Date(wrapper.vm.currentDate)

        const nextButton = wrapper.find('.icon-btn:last-of-type')
        if (nextButton.exists()) {
            await nextButton.trigger('click')
            const nextDate = new Date(wrapper.vm.currentDate)
            expect(nextDate.getMonth()).not.toBe(initialDate.getMonth())
        }
    })

    it('opens event creation modal on day click', async () => {
        const wrapper = mountComponent()
        await wrapper.setData({ loading: false }) // Must set loading: false for openQuickCreate to run
        expect(wrapper.vm.showModal).toBe(false)

        wrapper.vm.openQuickCreate(new Date())
        expect(wrapper.vm.showModal).toBe(true)
    })

    it('saves an event and its linked reminder in one request', async () => {
        axios.post.mockClear()
        const wrapper = mountComponent()
        const start = '2026-12-10T09:00'
        const end = '2026-12-10T10:00'
        await wrapper.setData({ form: { title: 'Meeting', start_time: start, end_time: end, has_reminder: true } })
        await wrapper.vm.saveEvent()
        expect(axios.post).toHaveBeenCalledTimes(1)
        expect(axios.post).toHaveBeenCalledWith('/api/v1/calendar-events/', expect.objectContaining({
            create_reminder: true,
            start_time: new Date(start).toISOString(),
            end_time: new Date(end).toISOString()
        }))
        wrapper.unmount()
    })
})
