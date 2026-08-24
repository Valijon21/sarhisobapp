import { defineStore } from 'pinia'
import axios from 'axios'
import router from '../router'

// Initialize Authorization header on page refresh if token exists
const token = localStorage.getItem('access_token') || localStorage.getItem('access')
if (token) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token}`
}

export const useAuthStore = defineStore('auth', {
    state: () => ({
        accessToken: localStorage.getItem('access_token') || localStorage.getItem('access') || null,
        refreshToken: localStorage.getItem('refresh_token') || localStorage.getItem('refresh') || null,
        user: null,
        loading: false
    }),
    getters: {
        isAuthenticated: (state) => !!state.accessToken
    },
    actions: {
        setTokens(access, refresh) {
            this.accessToken = access
            this.refreshToken = refresh
            localStorage.setItem('access_token', access)
            localStorage.setItem('refresh_token', refresh)
            axios.defaults.headers.common['Authorization'] = `Bearer ${access}`
        },
        clearTokens() {
            this.accessToken = null
            this.refreshToken = null
            this.user = null
            localStorage.removeItem('access_token')
            localStorage.removeItem('refresh_token')
            localStorage.removeItem('access')
            localStorage.removeItem('refresh')
            delete axios.defaults.headers.common['Authorization']
            if (router.currentRoute.value.name !== 'login' && router.currentRoute.value.name !== 'register') {
                router.push({ name: 'login' })
            }
        },
        async requestOTP(telegram_handle) {
            this.loading = true
            try {
                const response = await axios.post('/api/auth/login/', { telegram_handle })
                return response.data
            } finally {
                this.loading = false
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
        async verifyOTP(telegram_handle, otp_code) {
            this.loading = true
            try {
                const response = await axios.post('/api/auth/verify/', { telegram_handle, otp_code })
                const { access, refresh, user } = response.data
                this.setTokens(access, refresh)
                this.user = user
                return user
            } catch (error) {
                this.clearTokens()
                throw error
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
        logout() {
            this.clearTokens()
        }
    }
})

// Helper function to decode JWT client-side and verify expiration
function isTokenExpired(token) {
    if (!token) return true
    try {
        const base64Url = token.split('.')[1]
        const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
        const jsonPayload = decodeURIComponent(
            atob(base64)
                .split('')
                .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
                .join('')
        )
        const payload = JSON.parse(jsonPayload)
        if (payload.exp) {
            // Buffer to refresh token 10 seconds before it actually expires
            return payload.exp < Math.floor(Date.now() / 1000) + 10
        }
        return false
    } catch (e) {
        return true
    }
}

let refreshPromise = null

// Setup Axios request interceptor for proactive token refresh and concurrency handling
axios.interceptors.request.use(
    async (config) => {
        // Skip for auth endpoints to prevent loops
        if (
            config.url &&
            (config.url.includes('/api/auth/login/') ||
                config.url.includes('/api/auth/token/refresh/') ||
                config.url.includes('/api/auth/verify/'))
        ) {
            return config
        }

        const authStore = useAuthStore()

        // Extract token from configuration header if explicitly passed by view, or get it from store/localStorage
        let token = null
        if (config.headers && config.headers['Authorization'] && config.headers['Authorization'].startsWith('Bearer ')) {
            token = config.headers['Authorization'].substring(7)
        } else {
            token = authStore.accessToken || localStorage.getItem('access_token')
        }

        if (token && isTokenExpired(token)) {
            const refreshToken = authStore.refreshToken || localStorage.getItem('refresh_token')
            if (refreshToken) {
                try {
                    if (!refreshPromise) {
                        refreshPromise = axios.post('/api/auth/token/refresh/', {
                            refresh: refreshToken
                        }).then((response) => {
                            const newAccess = response.data.access
                            authStore.setTokens(newAccess, response.data.refresh || refreshToken)
                            refreshPromise = null
                            return newAccess
                        }).catch((err) => {
                            refreshPromise = null;
                            authStore.clearTokens()
                            throw err
                        })
                    }
                    const newToken = await refreshPromise
                    if (!config.headers) {
                        config.headers = {}
                    }
                    config.headers['Authorization'] = `Bearer ${newToken}`
                } catch (refreshErr) {
                    return Promise.reject(refreshErr)
                }
            }
        } else if (token) {
            if (!config.headers) {
                config.headers = {}
            }
            config.headers['Authorization'] = `Bearer ${token}`
        }
        return config
    },
    (error) => Promise.reject(error)
)

// Setup Axios response interceptor for fallback session clearing on 401
axios.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config

        // If error is 401, not a login/refresh request
        if (
            error.response &&
            error.response.status === 401 &&
            originalRequest.url &&
            !originalRequest.url.includes('/api/auth/login/') &&
            !originalRequest.url.includes('/api/auth/token/refresh/')
        ) {
            const authStore = useAuthStore()
            authStore.clearTokens()
        }
        return Promise.reject(error)
    }
)
