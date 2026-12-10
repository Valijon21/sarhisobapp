import { defineStore } from 'pinia'
import axios from 'axios'
import router from '../router'

// Enable sending cookies in cross-origin / same-origin requests automatically
axios.defaults.withCredentials = true

export const useAuthStore = defineStore('auth', {
    state: () => ({
        isLoggedIn: localStorage.getItem('is_authenticated') === 'true',
        user: null,
        loading: false
    }),
    getters: {
        isAuthenticated: (state) => state.isLoggedIn
    },
    actions: {
        markLoggedIn() {
            this.isLoggedIn = true
            localStorage.setItem('is_authenticated', 'true')
        },
        clearTokens() {
            this.isLoggedIn = false
            this.user = null
            localStorage.removeItem('is_authenticated')
            delete axios.defaults.headers.common['Authorization']
            if (router.currentRoute.value.name !== 'login' && router.currentRoute.value.name !== 'register') {
                router.push({ name: 'login' })
            }
        },
        async register(first_name, last_name, telegram_handle) {
            this.loading = true
            try {
                const response = await axios.post('/api/auth/register/', {
                    first_name,
                    last_name,
                    telegram_handle
                })
                return response.data
            } finally {
                this.loading = false
            }
        },
        async verifyOTP(login_ticket, otp_code) {
            this.loading = true
            try {
                const response = await axios.post('/api/auth/verify/', { login_ticket, otp_code })
                const { user } = response.data
                this.markLoggedIn()
                this.user = user
                return user
            } catch (error) {
                this.clearTokens()
                throw error
            } finally {
                this.loading = false
            }
        },
        async telegramLinkLogin(token) {
            this.loading = true
            try {
                const response = await axios.post('/api/auth/telegram-login/', { token })
                this.markLoggedIn()
                this.user = response.data.user
                return this.user
            } finally {
                this.loading = false
            }
        },
        async fetchUserProfile() {
            try {
                const response = await axios.get('/api/auth/profile/')
                this.user = response.data
            } catch (error) {
                this.clearTokens()
                throw error
            }
        },
        async logout() {
            try {
                await axios.post('/api/auth/logout/')
            } catch (e) {
                console.error('Logout request failed:', e)
            } finally {
                this.clearTokens()
            }
        }
    }
})

let refreshPromise = null
let csrfTokenPromise = null

// Helper to determine if we should skip intercepting token refresh on specific auth endpoints
const isAuthEndpoint = (url) => {
    return url && (
        url.includes('/api/auth/login/') ||
        url.includes('/api/auth/token/refresh/') ||
        url.includes('/api/auth/verify/') ||
        url.includes('/api/auth/telegram-login/')
    )
}

axios.interceptors.request.use(async (config) => {
    if (!config.url?.startsWith('/api/') || ['get', 'head', 'options'].includes(config.method)) {
        return config
    }
    if (!csrfTokenPromise) {
        csrfTokenPromise = axios.get('/api/auth/csrf/').then(({ data }) => data.csrfToken).catch((error) => {
            csrfTokenPromise = null
            throw error
        })
    }
    const csrfToken = await csrfTokenPromise
    config.headers.set('X-CSRFToken', csrfToken)
    return config
})

// Setup Axios response interceptor for automatic refresh on 401 and fallback session clearing
axios.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config

        // If error is 401, not on an auth endpoint, and hasn't been retried yet
        if (
            error.response &&
            error.response.status === 401 &&
            originalRequest.url &&
            !isAuthEndpoint(originalRequest.url) &&
            !originalRequest._retry
        ) {
            originalRequest._retry = true
            const authStore = useAuthStore()

            try {
                if (!refreshPromise) {
                    refreshPromise = axios.post('/api/auth/token/refresh/').then((response) => {
                        refreshPromise = null
                        return response.data
                    }).catch((err) => {
                        refreshPromise = null
                        throw err
                    })
                }
                await refreshPromise
                return axios(originalRequest)
            } catch (refreshErr) {
                authStore.clearTokens()
                return Promise.reject(refreshErr)
            }
        } else if (
            error.response &&
            error.response.status === 401 &&
            originalRequest.url &&
            isAuthEndpoint(originalRequest.url)
        ) {
            const authStore = useAuthStore()
            authStore.clearTokens()
        }
        return Promise.reject(error)
    }
)
