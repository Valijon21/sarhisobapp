import { defineStore } from 'pinia'
import axios from 'axios'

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
            delete axios.defaults.headers.common['Authorization']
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

// Setup Axios response interceptor for automatic token refresh
axios.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config

        // If error is 401, not a login/refresh request, and not retried yet
        if (
            error.response &&
            error.response.status === 401 &&
            !originalRequest._retry &&
            originalRequest.url &&
            !originalRequest.url.includes('/api/auth/login/') &&
            !originalRequest.url.includes('/api/auth/token/refresh/')
        ) {
            originalRequest._retry = true

            const refreshToken = localStorage.getItem('refresh_token') || localStorage.getItem('refresh')
            if (refreshToken) {
                try {
                    // Request new access token using refresh token
                    const response = await axios.post('/api/auth/token/refresh/', {
                        refresh: refreshToken
                    })

                    const newAccessToken = response.data.access

                    // Update authentication store status
                    const authStore = useAuthStore()
                    authStore.setTokens(newAccessToken, refreshToken)

                    // Retry failed request with new access token
                    originalRequest.headers['Authorization'] = `Bearer ${newAccessToken}`
                    return axios(originalRequest)
                } catch (refreshError) {
                    const authStore = useAuthStore()
                    authStore.clearTokens()
                }
            }
        }
        return Promise.reject(error)
    }
)
