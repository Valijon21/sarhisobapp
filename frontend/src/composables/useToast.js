import { ref } from 'vue'

const toasts = ref([])

export function useToast() {
    const addToast = (message, type = 'info', duration = 4000) => {
        const id = Date.now().toString(36) + Math.random().toString(36).substring(2, 9)

        // Limit concurrent toasts to prevent UI flooding
        while (toasts.value.length >= 5) {
            toasts.value.shift()
        }

        toasts.value.push({ id, message, type })

        setTimeout(() => {
            removeToast(id)
        }, duration)
    }

    const removeToast = (id) => {
        toasts.value = toasts.value.filter((t) => t.id !== id)
    }

    const success = (msg, dur) => addToast(msg, 'success', dur)
    const error = (msg, dur) => addToast(msg, 'error', dur)
    const info = (msg, dur) => addToast(msg, 'info', dur)
    const warning = (msg, dur) => addToast(msg, 'warning', dur)

    return {
        toasts,
        addToast,
        removeToast,
        success,
        error,
        info,
        warning
    }
}
