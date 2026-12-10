import { describe, it, expect, vi, beforeEach } from 'vitest'
import { shallowMount } from '@vue/test-utils'
import axios from 'axios'
import NotesView from '../views/NotesView.vue'

const toast = { success: vi.fn(), error: vi.fn(), info: vi.fn() }
vi.mock('../composables/useToast', () => ({ useToast: () => toast }))
vi.mock('axios', () => ({ default: { get: vi.fn(() => Promise.resolve({ data: [] })), post: vi.fn(), patch: vi.fn() } }))

const mountWithNote = (content) => {
  const wrapper = shallowMount(NotesView, { global: { stubs: ['router-link', 'Teleport'] } })
  wrapper.vm.selectedNote = { id: 'n1', title: 'T', content }
  return wrapper
}

describe('voice to text in notes', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    axios.patch.mockResolvedValue({ data: { id: 'n1' } })
  })

  it('appends the transcript to the note and saves it', async () => {
    axios.post.mockResolvedValue({ data: { text: 'dori ichish' } })
    const append = vi.spyOn(FormData.prototype, 'append')
    const wrapper = mountWithNote('Ertaga')
    await wrapper.vm.transcribeRecording(new Blob(['a']), 'audio/webm;codecs=opus')
    expect(axios.post.mock.calls[0][0]).toBe('/api/v1/voice/transcribe/')
    expect(append).toHaveBeenCalledWith('file', expect.any(Blob), 'voice.webm')
    expect(wrapper.vm.selectedNote.content).toBe('Ertaga dori ichish')
    expect(axios.patch).toHaveBeenCalledWith('/api/v1/notes/n1/', { title: 'T', content: 'Ertaga dori ichish' }, expect.anything())
    expect(wrapper.vm.transcribing).toBe(false)
  })

  it('shows the server reason for a silent recording and keeps the text', async () => {
    axios.post.mockRejectedValue({ response: { data: { error: 'Ovoz eshitilmadi. Mikrofonni tekshiring.' } } })
    const wrapper = mountWithNote('Matn')
    await wrapper.vm.transcribeRecording(new Blob(['a']), 'audio/webm')
    expect(toast.error).toHaveBeenCalledWith('Ovoz eshitilmadi. Mikrofonni tekshiring.')
    expect(wrapper.vm.selectedNote.content).toBe('Matn')
    expect(axios.patch).not.toHaveBeenCalled()
  })

  it('skips empty recordings without calling the server', async () => {
    const wrapper = mountWithNote('')
    await wrapper.vm.transcribeRecording(new Blob([]), 'audio/webm')
    expect(axios.post).not.toHaveBeenCalled()
  })
})
