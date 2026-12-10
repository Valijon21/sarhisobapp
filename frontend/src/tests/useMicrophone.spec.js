import { describe, it, expect } from 'vitest'
import { pickMic } from '../composables/useMicrophone'

const devices = [
  { deviceId: 'default', label: 'Default - Voicemod' },
  { deviceId: 'vm', label: 'Микрофон (Voicemod Virtual Audio Device (WDM))' },
  { deviceId: 'intel', label: 'Набор микрофонов (Intel Smart Sound)' },
]

describe('pickMic', () => {
  it('keeps a saved microphone that still exists', () => {
    expect(pickMic(devices, 'vm')).toBe('vm')
  })

  it('otherwise prefers a real microphone over virtual ones and the default alias', () => {
    expect(pickMic(devices, 'gone')).toBe('intel')
    expect(pickMic(devices, '')).toBe('intel')
  })

  it('falls back to the system default when labels are unknown', () => {
    expect(pickMic([{ deviceId: 'x', label: '' }], '')).toBe('')
  })
})
