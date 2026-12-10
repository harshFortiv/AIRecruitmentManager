import axios from 'axios'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api' })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('fortiv-token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const initials = (name = '') => name.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase()
export const formatDate = (value: string) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
export const friendlyError = (error: unknown) => axios.isAxiosError(error) ? (error.response?.data?.detail || error.message) : 'Something went wrong. Please try again.'
