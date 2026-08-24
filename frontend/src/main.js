import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import './style.css'

const app = createApp(App)

// Asynchronous background error reporter to Django logging file
const reportErrorToBackend = async (level, err, extraInfo = '') => {
    try {
        const errorPayload = {
            level: level,
            message: err?.message || String(err),
            stack: err?.stack || '',
            url: window.location.href,
            info: extraInfo
        }

        const authToken = localStorage.getItem('access_token')
        const headers = { 'Content-Type': 'application/json' }
        if (authToken) {
            headers['Authorization'] = `Bearer ${authToken}`
        }

        await fetch('/api/auth/logs/', {
            method: 'POST',
            headers,
            body: JSON.stringify(errorPayload)
        })
    } catch (loggingError) {
        console.warn('Diagnostics logging transmission failed:', loggingError)
    }
}

// Global Vue Exception/Error Handler
app.config.errorHandler = (err, instance, info) => {
    console.groupCollapsed(
        '%c[Vue Global Error]%c Details',
        'color: white; background: #e91e63; font-weight: bold; padding: 2px 4px; border-radius: 3px;',
        'color: #e91e63; font-weight: bold;'
    )
    console.error('Error Object:', err)
    console.log('Component Instance:', instance)
    console.log('Error Metadata (info):', info)
    console.groupEnd()

    reportErrorToBackend('error', err, `Component: ${instance?.$options?.name || 'anonymous'} | Info: ${info}`)
}

// Global Unhandled Promise Rejection Handler
window.addEventListener('unhandledrejection', (event) => {
    const reason = event.reason
    console.groupCollapsed(
        '%c[Unhandled Promise Rejection]%c Reason',
        'color: white; background: #ff9800; font-weight: bold; padding: 2px 4px; border-radius: 3px;',
        'color: #ff9800; font-weight: bold;'
    )
    console.error('Rejection Reason:', reason)
    console.log('Promise Context:', event.promise)
    console.groupEnd()

    reportErrorToBackend('error', reason, 'Unhandled Promise Rejection')
})

app.use(createPinia())
app.use(router)
app.mount('#app')
