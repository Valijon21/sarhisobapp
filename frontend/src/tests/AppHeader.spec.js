import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, shallowMount } from '@vue/test-utils'
import axios from 'axios'
import AppHeader from '../components/AppHeader.vue'
import NotificationPanel from '../components/NotificationPanel.vue'

vi.mock('axios', () => ({ default: { get: vi.fn() } }))

describe('AppHeader notification badge', () => {
    let wrapper

    beforeEach(() => {
        vi.useFakeTimers()
        vi.spyOn(document, 'hidden', 'get').mockReturnValue(false)
        axios.get.mockReset()
    })

    afterEach(() => {
        wrapper?.unmount()
        wrapper = null
        vi.useRealTimers()
        vi.restoreAllMocks()
    })

    it('updates the count while the panel is closed and stops on unmount', async () => {
        axios.get.mockResolvedValueOnce({ data: { unread_count: 1 } })
            .mockResolvedValueOnce({ data: { unread_count: 2 } })
        wrapper = shallowMount(AppHeader)
        await flushPromises()

        expect(wrapper.findComponent(NotificationPanel).exists()).toBe(false)
        expect(wrapper.get('.bell-badge').text()).toBe('1')
        await vi.advanceTimersByTimeAsync(120000)
        expect(wrapper.get('.bell-badge').text()).toBe('2')
        expect(axios.get).toHaveBeenCalledTimes(2)
        expect(axios.get).toHaveBeenLastCalledWith('/api/v1/notifications/unread-count/', expect.any(Object))

        wrapper.unmount()
        wrapper = null
        await vi.advanceTimersByTimeAsync(120000)
        expect(axios.get).toHaveBeenCalledTimes(2)
    })

    it('ignores a closed-panel response when the panel supplies a newer count', async () => {
        let completeRequest
        axios.get.mockReturnValueOnce(new Promise(resolve => { completeRequest = resolve }))
            .mockResolvedValueOnce({ data: { unread_count: 0 } })
        wrapper = shallowMount(AppHeader)
        await wrapper.get('.bell-btn').trigger('click')
        wrapper.getComponent(NotificationPanel).vm.$emit('unread-update', 3)
        completeRequest({ data: { unread_count: 8 } })
        await flushPromises()

        expect(axios.get.mock.calls[0][1].signal.aborted).toBe(true)
        expect(wrapper.get('.bell-badge').text()).toBe('3')
        await vi.advanceTimersByTimeAsync(120000)
        expect(axios.get).toHaveBeenCalledTimes(1)

        await wrapper.get('.bell-btn').trigger('click')
        await flushPromises()
        expect(axios.get).toHaveBeenCalledTimes(2)
        expect(wrapper.find('.bell-badge').exists()).toBe(false)
    })
})
