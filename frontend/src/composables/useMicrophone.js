// Shared microphone choice for every page that records (notes, AI assistant).
const MIC_KEY = 'sarhisob.micDeviceId'
// Virtual devices (Voicemod, VB-Audio...) send silence unless their app is running.
const VIRTUAL_MIC = /(voicemod|virtual|vb-audio|cable)/i

export function loadMicId() {
    try {
        return localStorage.getItem(MIC_KEY) || ''
    } catch {
        return ''
    }
}

export function saveMicId(id) {
    try {
        localStorage.setItem(MIC_KEY, id || '')
    } catch {
        // storage can be blocked; the choice just is not remembered
    }
}

// Lists microphones without opening one. Labels appear once the site has mic permission.
export async function listMicrophones() {
    if (!navigator.mediaDevices?.enumerateDevices) return []
    const devices = await navigator.mediaDevices.enumerateDevices()
    return devices.filter((d) => d.kind === 'audioinput')
}

// The saved choice if it still exists, else the first real (non-virtual) microphone, else the default.
export function pickMic(devices, savedId) {
    if (savedId && devices.some((d) => d.deviceId === savedId)) return savedId
    return devices.find((d) => d.label && !VIRTUAL_MIC.test(d.label) && d.deviceId !== 'default')?.deviceId || ''
}
