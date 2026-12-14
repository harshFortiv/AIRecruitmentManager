import axios from 'axios'
import { supabase } from './supabase'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api' })
api.interceptors.request.use(async (config) => {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      void supabase.auth.signOut()
      window.dispatchEvent(new Event('fortiv:unauthorized'))
    }
    return Promise.reject(error)
  },
)

export const initials = (name = '') => name.split(' ').map((part) => part[0]).slice(0, 2).join('').toUpperCase()
export const formatDate = (value: string) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
export const currentTimestamp = () => Date.now()
export const greetingForTimestamp = (timestamp: number) => {
  const hour = new Date(timestamp).getHours()
  return hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
}
export const formatDashboardDate = (timestamp: number) => new Date(timestamp)
  .toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })
  .toUpperCase()
export const isAtOrAfterTimestamp = (value: string, timestamp: number) => Date.parse(value) >= timestamp
export const formatInterviewSchedule = (value: string) => {
  const date = new Date(value)
  return {
    month: date.toLocaleDateString('en-US', { month: 'short' }).toUpperCase(),
    day: date.getDate(),
    time: date.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }),
  }
}
export const friendlyError = (error: unknown) => axios.isAxiosError(error) ? (error.response?.data?.detail || error.message) : error instanceof Error ? error.message : 'Something went wrong. Please try again.'
