export type CandidateDocument = { id: number; filename: string; content_type: string; size_bytes: number; uploaded_at: string }
export type Candidate = { id: number; name: string; email: string; phone: string; location: string; title: string; experience: number; skills: string[]; education?: string; experience_summary?: string; application_count: number; resume_path?: string; resume_text?: string; created_at?: string; documents?: CandidateDocument[] }
export type Job = { id: number; title: string; department: string; location: string; type: string; skills: string[]; experience_min: number; vacancies: number; status: string; created_at: string; applicant_count: number; description: string; qualifications?: string }
export const APPLICATION_STAGES = [
  { value: 'New', label: 'Applied' },
  { value: 'Review', label: 'Under review' },
  { value: 'Screening', label: 'Screening' },
  { value: 'Shortlisted', label: 'Shortlisted' },
  { value: 'Interview', label: 'Interview' },
  { value: 'Offer', label: 'Selected / offer' },
  { value: 'Hired', label: 'Hired' },
  { value: 'Rejected', label: 'Rejected' },
] as const
export type ApplicationStatus = (typeof APPLICATION_STAGES)[number]['value']
export const applicationStageLabel = (status: string) => APPLICATION_STAGES.find((stage) => stage.value === status)?.label ?? status
export type Application = { id: number; status: ApplicationStatus | string; applied_at: string; notes?: string; status_history?: { id?: number; status: string; changed_at: string; note: string }[]; screenings?: { id: number; score: number; recommendation: string; experience_summary: string }[]; interviews?: Interview[]; candidate_id: number; job_id: number; candidate: { id: number; name: string; email: string; title: string }; job: { id: number; title: string; department: string }; latest_screening: { score: number; recommendation: string } | null }
export type Interview = { id: number; application_id: number; candidate_id?: number; interviewer: string; scheduled_at: string; status: string; meeting_url: string; notes?: string; candidate: string; job: string; feedback: { id?: number; rating: number; comments: string; recommendation?: string; created_at?: string }[] }
export type Question = { id: number; text: string; category: string; role: string; difficulty: string; expected_answer: string; evaluation_criteria: string }
export type EmailTemplate = { id: number; name: string; subject: string; body: string; category: string }
export type ScreeningScoreBreakdown = { method?: string; configured_weights?: Record<string, number>; component_scores?: Record<string, number | null>; effective_weights?: Record<string, number>; contributions?: Record<string, number>; notes?: Record<string, string> }
export type Screening = { id: number; application_id?: number; candidate_id?: number; job_id?: number; candidate: string; candidate_title?: string; job: string; application_status?: string; score: number; matched_skills: string[]; missing_skills: string[]; recommendation: string; explanation: string; experience_summary?: string; education_summary?: string; resume_summary?: string; score_breakdown?: ScreeningScoreBreakdown; created_at?: string }
export type EmailDraft = { id: number; recipient: string; subject: string; body: string; template_id: number | null; status: string; updated_at: string }
export type Recruiter = { id: number; name: string; email: string; role: string }
export type Section = 'Overview' | 'Candidates' | 'Jobs' | 'Applications' | 'Pipeline' | 'Activity' | 'AI Screening' | 'Question bank' | 'Interviews' | 'Email templates' | 'Ask AI'
export type Dashboard = { total_candidates: number; active_jobs: number; applications: number; shortlisted: number; upcoming_interviews: number; pipeline: { name: string; value: number }[]; recent_applications: Application[]; upcoming: Interview[] }
