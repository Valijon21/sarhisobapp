import { describe, it, expect, vi, beforeEach } from 'vitest'
import { shallowMount, flushPromises } from '@vue/test-utils'
import axios from 'axios'
import AIAssistantView from '../views/AIAssistantView.vue'

const speakAll = vi.fn(() => Promise.resolve({ ok: true }))
vi.mock('../composables/useSpeech', () => ({ speakAll: (...a) => speakAll(...a), stopSpeaking: vi.fn() }))
vi.mock('../composables/useToast', () => ({ useToast: () => ({ success: vi.fn(), error: vi.fn(), info: vi.fn() }) }))
vi.mock('axios', () => ({ default: { get: vi.fn(() => Promise.resolve({ data: [] })), post: vi.fn(), delete: vi.fn() } }))

const reply = { data: { conversation_id: 'c1', reply: 'Bugungi reja...', auto_speak: true, requires_confirmation: false } }

describe('AI assistant speech', () => {
  let wrapper
  beforeEach(async () => {
    vi.clearAllMocks()
    globalThis.navigator.mediaDevices = { enumerateDevices: vi.fn(() => Promise.resolve([])) }
    axios.post.mockImplementation((url) => Promise.resolve(url === '/api/v1/ai/chat/' ? reply : { data: [] }))
    wrapper = shallowMount(AIAssistantView, { global: { stubs: ['router-link', 'Teleport'] } })
    await flushPromises()
  })

  it('does not read a typed question aloud, even for list answers', async () => {
    wrapper.vm.inputMessage = 'Bugungi rejam?'
    await wrapper.vm.sendMessage()
    expect(speakAll).not.toHaveBeenCalled()
  })

  it('reads the answer when the question was spoken', async () => {
    wrapper.vm.inputMessage = 'Bugungi rejam?'
    wrapper.vm.wasVoiceInput = true
    await wrapper.vm.sendMessage()
    expect(speakAll).toHaveBeenCalledWith('Bugungi reja...', expect.any(Function))
  })

  it('does not switch the microphone on just by opening the page', () => {
    expect(globalThis.navigator.mediaDevices.getUserMedia).toBeUndefined()
    expect(globalThis.navigator.mediaDevices.enumerateDevices).toHaveBeenCalled()
  })
})
