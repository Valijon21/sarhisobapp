import { describe, it, expect, vi, beforeEach } from 'vitest'
import axios from 'axios'
import { speak, speakAll, splitForSpeech, toSpeechText } from '../composables/useSpeech'

describe('speak', () => {
  let play
  beforeEach(() => {
    play = vi.fn().mockResolvedValue()
    // Fire 'ended' right away so speak() resolves.
    globalThis.Audio = vi.fn(() => ({ play, pause: vi.fn(), addEventListener: (event, cb) => event === 'ended' && cb() }))
    globalThis.URL.createObjectURL = vi.fn(() => 'blob:x')
    globalThis.URL.revokeObjectURL = vi.fn()
  })

  it('requests speech for the text, plays it and reports success', async () => {
    const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: new Blob(['wav']) })
    await expect(speak('Eslatma: dori')).resolves.toEqual({ ok: true })
    expect(post).toHaveBeenCalledWith('/api/v1/voice/synthesize/', { text: 'Eslatma: dori' }, { responseType: 'blob' })
    expect(play).toHaveBeenCalled()
  })

  it('returns false instead of throwing when the server fails', async () => {
    vi.spyOn(axios, 'post').mockRejectedValue(new Error('502'))
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    await expect(speak('x')).resolves.toEqual({ ok: false, message: '' })
    expect(play).not.toHaveBeenCalled()
  })
})

describe('splitForSpeech', () => {
  it('keeps short text whole and ignores blank text', () => {
    expect(splitForSpeech('Salom. Qalaysiz?')).toEqual(['Salom. Qalaysiz?'])
    expect(splitForSpeech('   ')).toEqual([])
  })

  it('splits long text at sentence boundaries under the API limit', () => {
    const sentence = 'Bu juda uzun gap bo\'lib, unda ko\'p so\'zlar bor. '
    const chunks = splitForSpeech(sentence.repeat(40))
    expect(chunks.length).toBeGreaterThan(1)
    chunks.forEach((c) => {
      expect(c.length).toBeLessThanOrEqual(450)
      expect(c.endsWith('.')).toBe(true)
    })
    expect(chunks.join(' ').replace(/\s+/g, ' ')).toBe(sentence.repeat(40).trim().replace(/\s+/g, ' '))
  })

  it('cuts a single sentence longer than the limit at a space', () => {
    const chunks = splitForSpeech('so\'z '.repeat(300))
    chunks.forEach((c) => expect(c.length).toBeLessThanOrEqual(450))
    expect(chunks.join(' ').split(' ').length).toBe(300)
  })
})

describe('server errors and long replies', () => {
  beforeEach(() => {
    globalThis.Audio = vi.fn(() => ({ play: vi.fn().mockResolvedValue(), pause: vi.fn(), addEventListener: (e, cb) => e === 'ended' && cb() }))
    globalThis.URL.createObjectURL = vi.fn(() => 'blob:x')
    globalThis.URL.revokeObjectURL = vi.fn()
    vi.spyOn(console, 'warn').mockImplementation(() => {})
  })

  it('passes the server reason through, e.g. the quota message', async () => {
    const body = new Blob([JSON.stringify({ error: 'Ovozli xizmat limiti vaqtincha tugadi.' })])
    vi.spyOn(axios, 'post').mockRejectedValue({ response: { status: 429, data: body } })
    await expect(speak('x')).resolves.toEqual({ ok: false, message: 'Ovozli xizmat limiti vaqtincha tugadi.' })
  })

  it('strips markdown and emoji before speaking', () => {
    expect(toSpeechText("📋 **Bugungi Reja:**\n- Sut olish\n- `Kitob` o'qish")).toBe("Bugungi Reja:\nSut olish\nKitob o'qish")
  })

  it('reads every piece in order and stops when cancelled', async () => {
    const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: new Blob(['wav']) })
    const text = 'Birinchi gap. '.repeat(60)
    await speakAll(text)
    const pieces = post.mock.calls.length
    expect(pieces).toBeGreaterThan(1)

    post.mockClear()
    let active = true
    post.mockImplementation(async () => { active = false; return { data: new Blob(['wav']) } })
    await speakAll(text, () => active)
    expect(post).toHaveBeenCalledTimes(1)
  })
})
