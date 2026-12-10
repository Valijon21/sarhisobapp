import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import SearchView from '../views/SearchView.vue'

// Mock axios
vi.mock('axios', () => {
    return {
        default: {
            get: vi.fn(() => Promise.resolve({ data: [] }))
        }
    }
})

// Mock auth store for AppSidebar components
vi.mock('../stores/auth', () => {
    return {
        useAuthStore: () => ({
            logout: vi.fn(),
            user: { first_name: 'Test', last_name: 'User', telegram_handle: 'testuser' }
        })
    }
})

describe('SearchView.vue UI and Filters', () => {
    const mountComponent = () => {
        return mount(SearchView, {
            global: {
                stubs: ['router-link'],
                mocks: {
                    $router: {
                        push: vi.fn()
                    },
                    $route: {
                        query: {}
                    }
                }
            }
        })
    }

    it('renders search view layout correctly', () => {
        const wrapper = mountComponent()

        // Check main panels
        expect(wrapper.find('.search-panel').exists()).toBe(true)
        expect(wrapper.find('.input-search').exists()).toBe(true)
    })

    it('binds initial query state', async () => {
        const wrapper = mountComponent()

        const input = wrapper.find('.input-search')
        await input.setValue('test query')
        expect(wrapper.vm.query).toBe('test query')
    })

    it('updates filters state correctly', async () => {
        const wrapper = mountComponent()

        // Default search filters checking
        expect(wrapper.vm.itemType).toBe('all')
        expect(wrapper.vm.showAdvanced).toBe(false)
    })
})
