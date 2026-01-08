import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle token refresh on 401
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    // Suppress console errors for expected status codes (403, 404) when no token
    // These are handled gracefully by components
    if (error.response?.status === 403 || error.response?.status === 404) {
      // Don't log to console - these are expected in some contexts
      // The error is still rejected so components can handle it
    }
    // Only redirect on 401 (unauthorized), not on 403 (forbidden) or other errors
    if (error.response?.status === 401) {
      // Don't redirect if we're already on login/register page
      const currentPath = typeof window !== 'undefined' ? window.location.pathname : ''
      if (currentPath !== '/login' && currentPath !== '/register') {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        // Use setTimeout to avoid redirect loop
        setTimeout(() => {
          window.location.href = '/login'
        }, 100)
      }
    }
    // For 403 (forbidden) or other errors, just reject - don't redirect
    return Promise.reject(error)
  }
)

export default api

