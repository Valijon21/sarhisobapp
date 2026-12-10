import axios from 'axios'

// The backend accepts at most 500 characters per request; stay below it.
const MAX_CHUNK = 450

let current = null

// Reads `text` aloud through the backend TTS and resolves when playback ends or is stopped.
// Resolves to { ok, message } instead of throwing: a failed voice must not break a reminder.
export async function speak(text) {
    let url
    let audio
    try {
        const res = await axios.post('/api/v1/voice/synthesize/', { text }, { responseType: 'blob' })
        url = URL.createObjectURL(res.data)
        current?.pause()
        audio = new Audio(url)
        current = audio
        const finished = new Promise((resolve) => {
            ['ended', 'pause', 'error'].forEach((event) => audio.addEventListener(event, resolve, { once: true }))
        })
        await audio.play()
        await finished
        return { ok: true }
    } catch (err) {
        console.warn('Speech failed:', err)
        return { ok: false, message: await serverMessage(err) }
    } finally {
        if (url) URL.revokeObjectURL(url)
        if (current === audio) current = null
    }
}

export function stopSpeaking() {
    current?.pause()
}

// Splits long text into pieces the TTS endpoint accepts, preferring sentence boundaries.
export function splitForSpeech(text) {
    const sentences = text.trim().split(/(?<=[.!?…])\s+|\n+/).filter(Boolean)
    const chunks = []
    let chunk = ''
    for (let sentence of sentences) {
        while (sentence.length > MAX_CHUNK) {
            if (chunk) chunks.push(chunk)
            chunk = ''
            const cut = sentence.lastIndexOf(' ', MAX_CHUNK) > 0 ? sentence.lastIndexOf(' ', MAX_CHUNK) : MAX_CHUNK
            chunks.push(sentence.slice(0, cut).trim())
            sentence = sentence.slice(cut).trim()
        }
        if (chunk && chunk.length + sentence.length + 1 > MAX_CHUNK) {
            chunks.push(chunk)
            chunk = sentence
        } else {
            chunk = chunk ? `${chunk} ${sentence}` : sentence
        }
    }
    if (chunk) chunks.push(chunk)
    return chunks
}

// With responseType 'blob' an error body arrives as a Blob holding JSON.
async function serverMessage(err) {
    try {
        const data = err.response?.data
        const body = data instanceof Blob ? JSON.parse(await data.text()) : data
        return typeof body?.error === 'string' ? body.error : ''
    } catch {
        return ''
    }
}

// Markdown marks and emoji are read out literally by TTS and waste the request budget.
export function toSpeechText(text) {
    return (text || '')
        .replace(/\p{Extended_Pictographic}️?/gu, '')
        .replace(/[*_`#>]+/g, '')
        .replace(/^\s*[-•]\s+/gm, '')
        .replace(/[ \t]+/g, ' ')
        .trim()
}

// Reads text of any length, piece by piece. `isActive` lets the caller cancel between pieces.
export async function speakAll(text, isActive = () => true) {
    for (const chunk of splitForSpeech(toSpeechText(text))) {
        if (!isActive()) return { ok: true }
        const result = await speak(chunk)
        if (!result.ok) return result
    }
    return { ok: true }
}
