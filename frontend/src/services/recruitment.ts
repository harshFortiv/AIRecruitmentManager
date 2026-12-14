import type { AxiosProgressEvent } from 'axios'
import { api } from './api'
import { supabase } from './supabase'

type UploadProgressHandler = (event: AxiosProgressEvent) => void

export const authService = {
  authenticate: async (email: string, password: string) => {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) throw error
    if (!data.session) throw new Error('Supabase did not return an active session.')
    return data.session
  },
  signOut: () => supabase.auth.signOut(),
}


export const workspaceService = {
  dashboard: () => api.get('/dashboard'),
  candidates: () => api.get('/candidates'),
  jobs: () => api.get('/jobs'),
  applications: () => api.get('/applications'),
  interviews: () => api.get('/interviews'),
  questions: () => api.get('/questions'),
  templates: () => api.get('/email-templates'),
  screenings: () => api.get('/screenings'),
  drafts: () => api.get('/email-drafts'),
  currentUser: () => api.get('/auth/me'),
  ask: (prompt: string) => api.post('/ai/ask', { prompt, task: 'recruitment' }),
}

export const candidateService = {
  create: (payload: unknown) => api.post('/candidates', payload),
  createFromResume: (payload: FormData, onUploadProgress?: UploadProgressHandler) =>
    api.post('/candidates/from-resume', payload, { headers: { 'Content-Type': 'multipart/form-data' }, onUploadProgress }),
  parseResume: (payload: FormData, onUploadProgress?: UploadProgressHandler) =>
    api.post('/candidates/parse-resume', payload, { headers: { 'Content-Type': 'multipart/form-data' }, onUploadProgress }),
  get: (id: number) => api.get(`/candidates/${id}`),
  downloadResume: (id: number) => api.get(`/candidates/${id}/resume`, { responseType: 'blob' }),
  update: (id: number, payload: unknown) => api.patch(`/candidates/${id}`, payload),
  delete: (id: number) => api.delete(`/candidates/${id}`),
  uploadResume: (id: number, payload: FormData, onUploadProgress?: UploadProgressHandler) =>
    api.post(`/candidates/${id}/resume`, payload, { headers: { 'Content-Type': 'multipart/form-data' }, onUploadProgress }),
  uploadDocuments: (id: number, payload: FormData, onUploadProgress?: UploadProgressHandler) =>
    api.post(`/candidates/${id}/documents`, payload, { headers: { 'Content-Type': 'multipart/form-data' }, onUploadProgress }),
  downloadDocument: (id: number) => api.get(`/candidate-documents/${id}`, { responseType: 'blob' }),
  deleteDocument: (id: number) => api.delete(`/candidate-documents/${id}`),
}

export const jobService = {
  create: (payload: unknown) => api.post('/jobs', payload),
  get: (id: number) => api.get(`/jobs/${id}`),
  update: (id: number, payload: unknown) => api.patch(`/jobs/${id}`, payload),
  delete: (id: number) => api.delete(`/jobs/${id}`),
  generateQuestions: (id: number, payload: unknown) => api.post(`/jobs/${id}/generate-questions`, payload),
}

export const applicationService = {
  get: (id: number) => api.get(`/applications/${id}`),
  update: (id: number, payload: unknown) => api.patch(`/applications/${id}`, payload),
  delete: (id: number) => api.delete(`/applications/${id}`),
  create: (payload: unknown) => api.post('/applications', payload),
}

export const screeningService = {
  matches: (jobId: number) => api.get(`/jobs/${jobId}/matches`),
  matchCandidates: (jobId: number) => api.post(`/jobs/${jobId}/match-candidates`),
  matchCandidate: (jobId: number, candidateId: number) => api.post(`/jobs/${jobId}/candidates/${candidateId}/match`),
  upload: (jobId: number, payload: FormData, onUploadProgress?: UploadProgressHandler) =>
    api.post(`/jobs/${jobId}/screen-resumes`, payload, { headers: { 'Content-Type': 'multipart/form-data' }, onUploadProgress }),
}

export const questionService = {
  create: (payload: unknown) => api.post('/questions', payload),
  createBatch: (payload: unknown) => api.post('/questions/batch', payload),
  update: (id: number, payload: unknown) => api.patch(`/questions/${id}`, payload),
  delete: (id: number) => api.delete(`/questions/${id}`),
}

export const interviewService = {
  update: (id: number, payload: unknown) => api.patch(`/interviews/${id}`, payload),
  create: (payload: unknown) => api.post('/interviews', payload),
  feedback: (id: number, payload: unknown) => api.post(`/interviews/${id}/feedback`, payload),
}

export const emailService = {
  createTemplate: (payload: unknown) => api.post('/email-templates', payload),
  updateTemplate: (id: number, payload: unknown) => api.patch(`/email-templates/${id}`, payload),
  deleteTemplate: (id: number) => api.delete(`/email-templates/${id}`),
  generateDraft: (payload: unknown) => api.post('/email-drafts/generate', payload),
  createDraft: (payload: unknown) => api.post('/email-drafts', payload),
  updateDraft: (id: number, payload: unknown) => api.patch(`/email-drafts/${id}`, payload),
  deleteDraft: (id: number) => api.delete(`/email-drafts/${id}`),
}

export const recordService = {
  create: (endpoint: string, payload: unknown) => api.post(endpoint, payload),
}
