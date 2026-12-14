import { lazy, Suspense, useEffect, useMemo, useState, type CSSProperties, type FormEvent } from 'react'
import {
  ArrowRight, ArrowUpRight, BriefcaseBusiness, CalendarDays, Check,
  ClipboardList, Clock3, LoaderCircle, Mail, MessageSquareText, Plus, Send, Sparkles, Star, Upload, Users, X,
} from 'lucide-react'
import { currentTimestamp, formatDashboardDate, formatDate, formatInterviewSchedule, friendlyError, greetingForTimestamp, initials, isAtOrAfterTimestamp } from '../services/api'
import { applicationService, emailService, interviewService, questionService, screeningService } from '../services/recruitment'
import { APPLICATION_STAGES, applicationStageLabel } from '../types'
import type { Application, Candidate, Dashboard, EmailDraft, EmailTemplate, Interview, Job, Question, Screening, Section } from '../types'
import { EmptyState, SkillPills, TableFoot } from './common/RecruitmentCommon'
import { useTablePagination } from '../hooks/useTablePagination'
import { ActivityFeed, JobOverview, PipelineBoard } from './RecruitmentWorkflowViews'

const DashboardChart = lazy(() => import('./DashboardChart'))

export function SectionContent(props: {
  section: Section; dashboard: Dashboard | null; candidates: Candidate[]; candidatesAll: Candidate[]; jobs: Job[]; applications: Application[]; applicationsAll: Application[];
  jobsAll: Job[]; interviews: Interview[]; questions: Question[]; templates: EmailTemplate[]; screenings: Screening[]; emailDrafts: EmailDraft[];
  onAdd: () => void; onReload: () => void; onNotice: (message: string) => void;
  onSelectCandidate: (candidate: Candidate) => void; onSelectJob: (job: Job) => void;
  onNavigate: (section: Section) => void;
  onAi: (prompt: string) => Promise<void>; aiPrompt: string; setAiPrompt: (value: string) => void;
  aiAnswer: string; aiError: string; aiBusy: boolean;
}) {
  const p = props
  if (p.section === 'Overview') return <Overview
    dashboard={p.dashboard}
    candidates={p.candidatesAll}
    jobs={p.jobsAll}
    applications={p.applicationsAll}
    screenings={p.screenings}
    interviews={p.interviews}
    onSelectCandidate={p.onSelectCandidate}
    onSelectJob={p.onSelectJob}
    onNavigate={p.onNavigate}
  />
  const config: Record<Exclude<Section, 'Overview' | 'Ask AI'>, { eyebrow: string; title: string; desc: string; button: string }> = {
    Candidates: { eyebrow: 'TALENT POOL', title: 'Candidates', desc: 'Get to know the people behind every application.', button: 'Add candidate' },
    Jobs: { eyebrow: 'OPEN ROLES', title: 'Jobs', desc: 'Build your team, one great role at a time.', button: 'Create a job' },
    Applications: { eyebrow: 'HIRING PIPELINE', title: 'Applications', desc: 'Track each application from first hello to final decision.', button: 'Add application' },
    Pipeline: { eyebrow: 'RECRUITMENT WORKFLOW', title: 'Pipeline', desc: 'Move applications through persisted hiring stages.', button: '' },
    Activity: { eyebrow: 'WORKSPACE HISTORY', title: 'Recruitment activity', desc: 'Review recorded candidate and application events.', button: '' },
    'AI Screening': { eyebrow: 'SMARTER SHORTLISTS', title: 'AI screening', desc: 'See how candidate experience aligns with your open roles.', button: 'Screen an application' },
    'Question bank': { eyebrow: 'INTERVIEW TOOLKIT', title: 'Question bank', desc: 'Thoughtful questions make for thoughtful conversations.', button: 'Add a question' },
    Interviews: { eyebrow: 'MEET THE CANDIDATES', title: 'Interviews', desc: 'Keep every conversation and next step in one place.', button: 'Schedule interview' },
    'Email templates': { eyebrow: 'CANDIDATE COMMUNICATION', title: 'Email templates', desc: 'The right words, ready when you need them.', button: 'Create template' },
  }
  if (p.section === 'Ask AI') return <AskAi {...p} />
  const header = config[p.section]
  return <div className="section-page"><div className="page-heading"><div><p className="eyebrow">{header.eyebrow}</p><h1>{header.title}</h1><p className="page-description">{header.desc}</p></div>{!['AI Screening', 'Pipeline', 'Activity'].includes(p.section) && <button className="primary-btn" onClick={p.onAdd}><Plus size={17} />{header.button}</button>}</div>
    {p.section === 'Candidates' && <CandidatesTable rows={p.candidates} onSelect={p.onSelectCandidate} />}
    {p.section === 'Jobs' && <JobsGrid rows={p.jobs} onSelect={p.onSelectJob} />}
    {p.section === 'Applications' && <ApplicationsTable rows={p.applications} onNotice={p.onNotice} onReload={p.onReload} />}
    {p.section === 'Pipeline' && <PipelineBoard applications={p.applications} candidates={p.candidatesAll} onSelectCandidate={p.onSelectCandidate} onNotice={p.onNotice} onReload={p.onReload} />}
    {p.section === 'Activity' && <><div className="panel activity-panel"><ActivityFeed candidates={p.candidatesAll} applications={p.applicationsAll} screenings={p.screenings} interviews={p.interviews} onSelectCandidate={p.onSelectCandidate} /></div><p className="workflow-disclaimer">Only persisted events are shown. Resume replacement and profile field edits are not recorded as activity in the current data model.</p></>}
    {p.section === 'AI Screening' && <ScreeningsList rows={p.screenings} jobs={p.jobsAll} onReload={p.onReload} onNotice={p.onNotice} />}
    {p.section === 'Question bank' && <QuestionsList rows={p.questions} onReload={p.onReload} onNotice={p.onNotice} />}
    {p.section === 'Interviews' && <InterviewsList rows={p.interviews} onReload={p.onReload} onNotice={p.onNotice} />}
    {p.section === 'Email templates' && <TemplatesGrid rows={p.templates} drafts={p.emailDrafts} jobs={p.jobsAll} onNotice={p.onNotice} onReload={p.onReload} />}
  </div>
}


export function Overview({ dashboard, candidates, jobs, applications, screenings, interviews, onSelectCandidate, onSelectJob, onNavigate }: {
  dashboard: Dashboard | null
  candidates: Candidate[]
  jobs: Job[]
  applications: Application[]
  screenings: Screening[]
  interviews: Interview[]
  onSelectCandidate: (candidate: Candidate) => void
  onSelectJob: (job: Job) => void
  onNavigate: (section: Section) => void
}) {
  const d = dashboard
  const now = currentTimestamp()
  const upcomingInterviews = interviews.filter((interview) =>
    interview.status === 'Scheduled' && isAtOrAfterTimestamp(interview.scheduled_at, now),
  ).slice(0, 4)
  const candidateCountFor = (statuses: string[]) => new Set(
    applications.filter((application) => statuses.includes(application.status)).map((application) => application.candidate_id),
  ).size
  const pipelineData = APPLICATION_STAGES.map((stage) => ({
    name: stage.label,
    value: applications.filter((application) => application.status === stage.value).length,
  }))
  const stats = [
    { label: 'Total candidates', value: d?.total_candidates ?? candidates.length, note: 'Candidate records', icon: Users, color: 'purple' },
    { label: 'Active job openings', value: d?.active_jobs ?? jobs.filter((job) => job.status === 'Open').length, note: 'Open job records', icon: BriefcaseBusiness, color: 'mint' },
    { label: 'Applications received', value: applications.length, note: 'Application records', icon: ClipboardList, color: 'peach' },
    { label: 'Awaiting review', value: candidateCountFor(['New', 'Review', 'Screening']), note: 'Distinct candidates', icon: Clock3, color: 'purple' },
    { label: 'Shortlisted', value: candidateCountFor(['Shortlisted']), note: 'Distinct candidates', icon: Check, color: 'mint' },
    { label: 'Rejected', value: candidateCountFor(['Rejected']), note: 'Distinct candidates', icon: X, color: 'pink' },
    { label: 'In interview', value: candidateCountFor(['Interview']), note: 'Distinct candidates', icon: CalendarDays, color: 'peach' },
    { label: 'Hired', value: candidateCountFor(['Hired']), note: 'Distinct candidates', icon: Check, color: 'mint' },
    { label: 'Upcoming interviews', value: d?.upcoming_interviews ?? upcomingInterviews.length, note: 'Scheduled interview records', icon: CalendarDays, color: 'purple' },
  ]
  const greeting = greetingForTimestamp(now)
  return <div className="overview-page">
    <div className="welcome-row"><div><div className="welcome-kicker"><span className="sparkle">✳</span> {formatDashboardDate(now)}</div><h1>{greeting}, Fortiv <span>✦</span></h1><p>Current recruitment performance from your workspace records.</p></div><div className="date-filter"><CalendarDays size={16} /> Live database</div></div>
    <div className="stats-grid">{stats.map(({ label, value, note, icon: Icon, color }) => <div className="stat-card" key={label}><div className={`stat-icon ${color}`}><Icon size={19} /></div><div className="stat-label">{label}</div><div className="stat-bottom"><strong>{value}</strong></div><div className="stat-note">{note}</div></div>)}</div>
    <div className="dashboard-main-grid">
      <section className="panel pipeline-panel"><div className="panel-heading"><div><h2>Application status distribution</h2><p>Saved application records by current stage</p></div><button className="text-link" onClick={() => onNavigate('Pipeline')}>Open pipeline <ArrowRight size={14} /></button></div>
        <div className="chart-legend"><span><i className="legend-dot purple-dot" />Applications</span></div>
        <Suspense fallback={<div className="chart-wrap" aria-label="Loading chart" />}><DashboardChart data={pipelineData} /></Suspense>
        <div className="pipeline-footer"><div><span className="pipeline-total">{applications.length}</span><span>Total applications</span></div><div className="pipeline-footer-right"><span>Stages include offer/selection and hiring</span></div></div>
      </section>
      <section className="panel interviews-panel"><div className="panel-heading"><div><h2>Upcoming interviews</h2><p>Scheduled candidate conversations</p></div><button className="text-link" onClick={() => onNavigate('Interviews')}>View interviews <ArrowRight size={14} /></button></div>
        {upcomingInterviews.map((interview) => {
          const schedule = formatInterviewSchedule(interview.scheduled_at)
          return <div className="upcoming-item" key={interview.id}><div className="event-date"><span>{schedule.month}</span><b>{schedule.day}</b></div><div className="event-detail"><b>{interview.candidate}</b><span>{interview.job}</span><small><Clock3 size={12} />{schedule.time} · {interview.interviewer}</small></div></div>
        })}
        {!upcomingInterviews.length && <EmptyState label="No upcoming interviews are scheduled." />}
      </section>
    </div>
    <div className="dashboard-secondary-grid">
      <section className="panel dashboard-detail-panel"><div className="panel-heading"><div><h2>Job-wise recruitment overview</h2><p>Applicant counts and progress by opening</p></div><button className="text-link" onClick={() => onNavigate('Jobs')}>All jobs <ArrowRight size={14} /></button></div><JobOverview jobs={jobs} applications={applications} onSelectJob={onSelectJob} /></section>
      <section className="panel dashboard-detail-panel"><div className="panel-heading"><div><h2>Recent recruitment activity</h2><p>Events recorded in the workspace</p></div><button className="text-link" onClick={() => onNavigate('Activity')}>View activity <ArrowRight size={14} /></button></div><ActivityFeed candidates={candidates} applications={applications} screenings={screenings} interviews={interviews} onSelectCandidate={onSelectCandidate} limit={6} /></section>
    </div>
  </div>
}


export function CandidatesTable({ rows, onSelect }: { rows: Candidate[]; onSelect: (candidate: Candidate) => void }) {
  const [resumeFilter, setResumeFilter] = useState('all')
  const [sortOrder, setSortOrder] = useState('recent')
  const filtered = rows.filter((candidate) => resumeFilter === 'all' || (resumeFilter === 'has' ? Boolean(candidate.resume_path) : !candidate.resume_path))
  const sorted = [...filtered].sort((a, b) => sortOrder === 'name'
    ? a.name.localeCompare(b.name)
    : sortOrder === 'experience'
      ? b.experience - a.experience
      : new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime())
  const page = useTablePagination(sorted, `${resumeFilter}:${sortOrder}:${sorted.map((candidate) => candidate.id).join(',')}`)
  return <div className="panel table-panel"><div className="table-toolbar"><div className="table-count"><b>{filtered.length}</b> candidates <span>•</span> Search names, roles, locations, and skills</div><div className="table-controls"><select className="stage-select" value={resumeFilter} onChange={(e) => setResumeFilter(e.target.value)} aria-label="Filter candidates by resume"><option value="all">All resumes</option><option value="has">Has resume</option><option value="none">No resume</option></select><select className="stage-select" value={sortOrder} onChange={(e) => setSortOrder(e.target.value)} aria-label="Sort candidates"><option value="recent">Newest first</option><option value="name">Name A–Z</option><option value="experience">Most experience</option></select></div></div><div className="table-scroll"><table><thead><tr><th>NAME</th><th>ROLE</th><th>LOCATION</th><th>EXPERIENCE</th><th>SKILLS</th><th>APPLICATIONS</th><th /></tr></thead><tbody>{page.pageRows.map((c) => <tr key={c.id} onClick={() => onSelect(c)} className="clickable-row"><td><div className="person-cell"><div className={`avatar avatar-${c.id % 4}`}>{initials(c.name)}</div><div><b>{c.name}</b><span>{c.email || 'No email recorded'}</span></div></div></td><td>{c.title || '—'}</td><td>{c.location || '—'}</td><td>{c.experience > 0 ? `${c.experience} yrs` : 'Not recorded'}</td><td><SkillPills skills={c.skills} /></td><td><span className="count-pill">{c.application_count}</span></td><td><button className="dots-btn" onClick={(e) => { e.stopPropagation(); onSelect(c) }} aria-label={`Open ${c.name} profile`}>···</button></td></tr>)}</tbody></table>{filtered.length === 0 && <EmptyState label={rows.length ? 'No candidates match this filter.' : 'No candidates found. Add your first candidate to get started.'} />}</div><TableFoot label="candidates" total={filtered.length} page={page.page} pageSize={page.pageSize} pageCount={page.pageCount} onPageChange={page.setPage} /></div>
}


export function JobsGrid({ rows, onSelect }: { rows: Job[]; onSelect: (job: Job) => void }) {
  const [statusFilter, setStatusFilter] = useState('all')
  const [sortOrder, setSortOrder] = useState('recent')
  const filtered = rows.filter((job) => statusFilter === 'all' || job.status === statusFilter)
  const sorted = [...filtered].sort((a, b) => sortOrder === 'title'
    ? a.title.localeCompare(b.title)
    : sortOrder === 'applicants'
      ? b.applicant_count - a.applicant_count
      : new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
  const page = useTablePagination(sorted, `${statusFilter}:${sortOrder}:${sorted.map((job) => job.id).join(',')}`, 9)
  return <><div className="table-toolbar"><span className="table-count"><b>{filtered.length}</b> jobs</span><div className="table-controls"><select className="stage-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter jobs by status"><option value="all">All statuses</option><option>Open</option><option>On hold</option><option>Closed</option></select><select className="stage-select" value={sortOrder} onChange={(e) => setSortOrder(e.target.value)} aria-label="Sort jobs"><option value="recent">Newest first</option><option value="applicants">Most applicants</option><option value="title">Title A–Z</option></select></div></div><div className="jobs-grid">{page.pageRows.map((job) => <article className="job-card" key={job.id} onClick={() => onSelect(job)}><div className="job-card-top"><div className={`job-icon job-${job.id % 4}`}><BriefcaseBusiness size={19} /></div><span className={`status-badge ${job.status === 'Open' ? 'status-open' : 'status-closed'}`}><i />{job.status}</span><button className="dots-btn" onClick={(e) => { e.stopPropagation(); onSelect(job) }} aria-label={`Open ${job.title} details`}>···</button></div><h3>{job.title}</h3><div className="job-meta">{job.department} <span>·</span> {job.location} <span>·</span> {job.vacancies} {job.vacancies === 1 ? 'vacancy' : 'vacancies'}</div><p className="job-desc">{job.description || 'No description provided.'}</p><SkillPills skills={job.skills} /><div className="job-card-footer"><span><Users size={15} />{job.applicant_count} applicants</span><span><Clock3 size={14} />{job.experience_min}+ yrs exp.</span><ArrowUpRight size={16} /></div></article>)}{filtered.length === 0 && <div className="panel empty-grid"><EmptyState label={rows.length ? 'No jobs match this status.' : 'No job openings yet. Create your first role to get started.'} /></div>}</div><TableFoot label="jobs" total={filtered.length} page={page.page} pageSize={page.pageSize} pageCount={page.pageCount} onPageChange={page.setPage} /></>
}


export function ApplicationsTable({ rows, compact = false, onNotice, onReload }: { rows: Application[]; compact?: boolean; onNotice?: (message: string) => void; onReload?: () => void }) {
  const [detail, setDetail] = useState<Application | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [notes, setNotes] = useState('')
  const [savingNotes, setSavingNotes] = useState(false)
  const [stageFilter, setStageFilter] = useState('all')
  const [sortOrder, setSortOrder] = useState('recent')
  const [savingStatusId, setSavingStatusId] = useState<number | null>(null)
  const changeStatus = async (application: Application, status: string) => {
    if (application.status === status) return
    if ((status === 'Rejected' || status === 'Hired') && !window.confirm(`${status === 'Rejected' ? 'Reject' : 'Mark as hired'} ${application.candidate.name} for ${application.job.title}?`)) return
    setSavingStatusId(application.id)
    try { await applicationService.update(application.id, { status }); onNotice?.(`Application moved to ${applicationStageLabel(status).toLowerCase()}.`); onReload?.() }
    catch (e) { onNotice?.(friendlyError(e)) } finally { setSavingStatusId(null) }
  }
  const openDetails = async (id: number) => {
    setDetailLoading(true)
    try { const { data } = await applicationService.get(id); setDetail(data); setNotes(data.notes || '') }
    catch (e) { onNotice?.(friendlyError(e)) } finally { setDetailLoading(false) }
  }
  const saveNotes = async () => {
    if (!detail) return
    setSavingNotes(true)
    try { const { data } = await applicationService.update(detail.id, { notes }); setDetail((current) => current ? { ...current, ...data } : data); onNotice?.('Recruiter notes saved.'); onReload?.() }
    catch (e) { onNotice?.(friendlyError(e)) } finally { setSavingNotes(false) }
  }
  const deleteApplication = async () => {
    if (!detail || !window.confirm(`Delete the application for ${detail.candidate.name} to ${detail.job.title}?`)) return
    try { await applicationService.delete(detail.id); setDetail(null); onNotice?.('Application deleted.'); onReload?.() }
    catch (e) { onNotice?.(friendlyError(e)) }
  }
  const filteredRows = rows.filter((item) => stageFilter === 'all' || item.status === stageFilter)
  const sortedRows = [...filteredRows].sort((a, b) => sortOrder === 'score'
    ? (b.latest_screening?.score ?? -1) - (a.latest_screening?.score ?? -1)
    : new Date(b.applied_at).getTime() - new Date(a.applied_at).getTime())
  const page = useTablePagination(sortedRows, `${stageFilter}:${sortOrder}:${sortedRows.map((item) => item.id).join(',')}`)
  const displayedRows = compact ? sortedRows.slice(0, 5) : page.pageRows
  return <>
    <div className={compact ? 'table-scroll compact-table' : 'panel table-panel'}>
      {!compact && <div className="table-toolbar"><div className="table-count"><b>{filteredRows.length}</b> applications <span>•</span> Persisted stage history</div><div className="table-controls"><select className="stage-select" value={stageFilter} onChange={(e) => setStageFilter(e.target.value)} aria-label="Filter applications by stage"><option value="all">All stages</option>{APPLICATION_STAGES.map((stage) => <option value={stage.value} key={stage.value}>{stage.label}</option>)}</select><select className="stage-select" value={sortOrder} onChange={(e) => setSortOrder(e.target.value)} aria-label="Sort applications"><option value="recent">Newest applied</option><option value="score">Highest screening score</option></select></div></div>}
      <div className="table-scroll"><table><thead><tr><th>CANDIDATE</th><th>ROLE</th><th>DATE APPLIED</th><th>STAGE</th><th>AI MATCH</th>{!compact && <th />}</tr></thead><tbody>{displayedRows.map((application) => <tr key={application.id}><td><div className="person-cell"><div className={`avatar avatar-${application.candidate_id % 4}`}>{initials(application.candidate.name)}</div><div><b>{application.candidate.name}</b><span>{application.candidate.email || 'No email recorded'}</span></div></div></td><td><b className="role-cell">{application.job.title}</b><span className="sub-cell">{application.job.department}</span></td><td>{formatDate(application.applied_at)}</td><td>{compact ? <span className={`stage-badge stage-${application.status.toLowerCase()}`}>{applicationStageLabel(application.status)}</span> : <select className="stage-select" value={application.status} disabled={savingStatusId === application.id} onChange={(event) => void changeStatus(application, event.target.value)}>{APPLICATION_STAGES.map((stage) => <option value={stage.value} key={stage.value}>{stage.label}</option>)}</select>}</td><td>{application.latest_screening ? <span className="match-pill">{application.latest_screening.score}% match</span> : <span className="neutral-text">Not screened</span>}</td>{!compact && <td><button className="outline-btn" onClick={() => void openDetails(application.id)}>Notes & history</button></td>}</tr>)}</tbody></table>{filteredRows.length === 0 && <EmptyState label={rows.length ? 'No applications match this stage.' : 'Applications will appear here when candidates apply.'} />}</div>
      {!compact && <TableFoot label="applications" total={filteredRows.length} page={page.page} pageSize={page.pageSize} pageCount={page.pageCount} onPageChange={page.setPage} />}
    </div>
    {detail && <div className="modal-backdrop" onClick={() => setDetail(null)}><div className="modal-card candidate-modal" onClick={(event) => event.stopPropagation()}><div className="modal-head"><div><span className="eyebrow">APPLICATION HISTORY</span><h2>{detail.candidate.name} · {detail.job.title}</h2></div><button className="icon-btn" onClick={() => setDetail(null)} aria-label="Close application details"><X size={18} /></button></div>{detailLoading ? <div className="loading-state"><LoaderCircle className="spin" /> Loading application…</div> : <><label>Recruiter notes<textarea rows={4} value={notes} onChange={(event) => setNotes(event.target.value)} /></label><button className="primary-btn" onClick={() => void saveNotes()} disabled={savingNotes}>{savingNotes && <LoaderCircle size={15} className="spin" />}Save notes</button><div className="profile-section"><h3>Status history</h3>{detail.status_history?.length ? detail.status_history.map((event) => <div className="profile-application" key={`${event.id ?? event.status}-${event.changed_at}`}><span>{applicationStageLabel(event.status)} · {event.note || 'Stage updated'}</span><time>{formatDate(event.changed_at)}</time></div>) : <p className="muted">No status changes recorded.</p>}</div><div className="profile-section"><h3>Screening results</h3>{detail.screenings?.length ? detail.screenings.map((item) => <div className="profile-application" key={item.id}><span>{item.score}% · {item.recommendation}</span><span>{item.experience_summary}</span></div>) : <p className="muted">No completed screening.</p>}</div><div className="profile-section"><h3>Interviews</h3>{detail.interviews?.length ? detail.interviews.map((item) => <div className="profile-application" key={item.id}><span>{formatDate(item.scheduled_at)} · {item.interviewer}</span><span>{item.status}</span></div>) : <p className="muted">No interviews linked.</p>}</div><div className="modal-actions"><button className="outline-btn danger-btn" onClick={() => void deleteApplication()}>Delete application</button></div></>}</div></div>}
  </>
}


export function ScreeningsList({ rows, jobs, onReload, onNotice }: { rows: Screening[]; jobs: Job[]; onReload: () => void; onNotice: (message: string) => void }) {
  const [jobId, setJobId] = useState('')
  const [matchResult, setMatchResult] = useState<{ jobId: string; rows: Screening[]; error: string | null } | null>(null)
  const [files, setFiles] = useState<File[]>([])
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [matching, setMatching] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState('')
  const [sortOrder, setSortOrder] = useState<'high' | 'low'>('high')
  const [compared, setCompared] = useState<number[]>([])
  const [showComparison, setShowComparison] = useState(false)

  const matches = useMemo(
    () => matchResult?.jobId === jobId ? matchResult.rows : [],
    [jobId, matchResult],
  )
  const matchError = matchResult?.jobId === jobId ? matchResult.error || '' : ''
  const loadingMatches = Boolean(jobId) && matchResult?.jobId !== jobId

  useEffect(() => {
    if (!jobId) return
    let active = true
    screeningService.matches(Number(jobId))
      .then(({ data }) => { if (active) setMatchResult({ jobId, rows: data, error: null }) })
      .catch((e) => { if (active) setMatchResult({ jobId, rows: [], error: friendlyError(e) }) })
    return () => { active = false }
  }, [jobId])

  const displayedResults = useMemo(() => {
    const source = jobId ? matches : rows
    return [...source].sort((a, b) => sortOrder === 'high' ? b.score - a.score : a.score - b.score)
  }, [jobId, matches, rows, sortOrder])
  const comparedResults = displayedResults.filter((item) => compared.includes(item.id))

  const matchApplicants = async () => {
    if (!jobId) return
    setMatching(true)
    setMatchResult((current) => ({ jobId, rows: current?.jobId === jobId ? current.rows : [], error: null }))
    try {
      const { data } = await screeningService.matchCandidates(Number(jobId))
      setMatchResult({ jobId, rows: data, error: null })
      setCompared([])
      setShowComparison(false)
      onNotice(`Saved ${data.length} job-specific match result${data.length === 1 ? '' : 's'}.`)
      onReload()
    } catch (e) {
      setMatchResult((current) => ({
        jobId,
        rows: current?.jobId === jobId ? current.rows : [],
        error: friendlyError(e),
      }))
    } finally { setMatching(false) }
  }

  const run = async () => {
    if (!jobId || !files.length || !consent) return
    const form = new FormData()
    files.forEach((file) => form.append('files', file))
    form.append('consent_to_gemini', 'true')
    setBusy(true); setError(''); setProgress(0)
    try {
      await screeningService.upload(Number(jobId), form, (event) => { if (event.total) setProgress(Math.round((event.loaded * 100) / event.total)) })
      const { data } = await screeningService.matches(Number(jobId))
      setMatchResult({ jobId, rows: data, error: null })
      setFiles([]); setConsent(false); setProgress(100)
      onNotice('AI screening completed and results were saved.')
      onReload()
    } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  const updateApplicationStatus = async (result: Screening, status: 'Shortlisted' | 'Rejected') => {
    if (!result.application_id) return
    if (status === 'Rejected' && !window.confirm(`Mark ${result.candidate} as rejected for ${result.job}? The score itself never makes this decision.`)) return
    try {
      await applicationService.update(result.application_id, { status })
      setMatchResult((current) => current && current.jobId === jobId
        ? {
            ...current,
            rows: current.rows.map((item) => item.application_id === result.application_id ? { ...item, application_status: status } : item),
          }
        : current)
      onNotice(`${result.candidate} marked ${status.toLowerCase()}.`)
      onReload()
    } catch (e) { onNotice(friendlyError(e)) }
  }

  const toggleCompared = (id: number) => {
    setCompared((current) => current.includes(id) ? current.filter((value) => value !== id) : [...current, id])
  }

  return <div className="screening-layout">
    <div className="panel screening-intro">
      <div className="screening-orb"><Sparkles size={24} /></div>
      <div><h2>AI-powered CV screening</h2><p>Compare applicants for a selected opening using saved resume and profile evidence. Matching runs locally with an explainable weighted score; it does not send stored candidate data to Gemini.</p></div>
      <div className="screening-action">
        <label>Job opening<select value={jobId} onChange={(e) => { setJobId(e.target.value); setCompared([]); setShowComparison(false) }}><option value="">Select a job…</option>{jobs.map((job) => <option value={job.id} key={job.id}>{job.title}</option>)}</select></label>
        <button className="primary-btn" onClick={() => void matchApplicants()} disabled={!jobId || matching || loadingMatches}>{matching ? <LoaderCircle size={16} className="spin" /> : <Sparkles size={16} />}{matching ? 'Matching applicants…' : 'Match existing applicants'}</button>
        {matchError && <div className="form-error">{matchError}</div>}
        <p className="muted">Scores are evidence aids, not hiring decisions. Unavailable information is excluded from scoring; missing skills mean “not evidenced,” not confirmed absence.</p>
        <details><summary>Scoring weights</summary><p>Default weights: skills 50%, experience 25%, education 10%, and job-description relevance 15%. Weights are configured with the `SCREENING_WEIGHT_*` environment variables.</p></details>
      </div>
      <div className="screening-action">
        <label>Upload new resumes<input type="file" accept=".pdf,.docx" multiple onChange={(e) => setFiles(Array.from(e.target.files || []))} /></label>
        {files.length > 0 && <span>{files.length} file(s) selected</span>}
        <label className="consent-row"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} /> I consent to send these new resume contents to Gemini.</label>
        {busy && <progress max="100" value={progress} aria-label="Upload progress" />}
        <button className="outline-btn" onClick={() => void run()} disabled={busy || !jobId || !files.length || !consent}>{busy ? <LoaderCircle size={16} className="spin" /> : <Upload size={16} />}{busy ? (progress < 100 ? `Uploading… ${progress}%` : 'Analyzing with Gemini…') : 'Screen uploaded resumes'}</button>
        {error && <div className="form-error">{error}</div>}
        <p className="muted">External Gemini screening requires explicit consent and `GEMINI_API_KEY` configuration.</p>
      </div>
    </div>

    <div className="screening-section-head">
      <div><h2>Candidate matches</h2><p>{jobId ? 'Applicants for the selected opening, ranked by match score.' : 'Select a job to view its saved matches.'}</p></div>
      <span className="result-count">{displayedResults.length} results</span>
    </div>
    <div className="table-toolbar">
      <span className="table-count">Sort by match score</span>
      <select className="stage-select" value={sortOrder} onChange={(e) => setSortOrder(e.target.value as 'high' | 'low')} aria-label="Sort screening results">
        <option value="high">Highest first</option><option value="low">Lowest first</option>
      </select>
      <button className="outline-btn" disabled={comparedResults.length < 2} onClick={() => setShowComparison((value) => !value)}>
        {showComparison ? 'Hide comparison' : `Compare selected (${comparedResults.length})`}
      </button>
    </div>

    {showComparison && comparedResults.length >= 2 && <div className="panel table-scroll">
      <table><thead><tr><th>COMPARISON</th>{comparedResults.map((item) => <th key={item.id}>{item.candidate}</th>)}</tr></thead>
        <tbody>
          <tr><th>Match score</th>{comparedResults.map((item) => <td key={item.id}>{item.score}%</td>)}</tr>
          <tr><th>Matching skills</th>{comparedResults.map((item) => <td key={item.id}>{item.matched_skills.join(', ') || 'None evidenced'}</td>)}</tr>
          <tr><th>Skills not evidenced</th>{comparedResults.map((item) => <td key={item.id}>{item.missing_skills.join(', ') || 'None'}</td>)}</tr>
          <tr><th>Relevant experience</th>{comparedResults.map((item) => <td key={item.id}>{item.experience_summary || 'Not recorded'}</td>)}</tr>
          <tr><th>Education</th>{comparedResults.map((item) => <td key={item.id}>{item.education_summary || 'Not recorded'}</td>)}</tr>
          <tr><th>Application stage</th>{comparedResults.map((item) => <td key={item.id}>{item.application_status || 'Unknown'}</td>)}</tr>
        </tbody>
      </table>
    </div>}

    {loadingMatches && jobId && <div className="loading-state"><LoaderCircle className="spin" /> Loading saved job matches…</div>}
    {!loadingMatches && displayedResults.length === 0 && <div className="panel"><EmptyState label={jobId ? 'No saved match results. Match existing applicants or upload resumes for this job.' : 'Select a job opening to load its screening results.'} /></div>}
    {displayedResults.map((row) => <article className="panel screening-result" key={row.id}>
      <div className="score-ring" style={{ '--score': `${row.score * 3.6}deg` } as CSSProperties}><span>{row.score}<small>%</small></span></div>
      <div className="screening-result-main">
        <div className="screening-candidate">{row.candidate}<span>{row.candidate_title || 'Candidate'}</span><b>{row.job}</b></div>
        <p>{row.explanation}</p>
        <div className="screening-skills">{row.matched_skills.map((skill) => <span className="skill-tag match" key={skill}><Check size={12} />{skill}</span>)}{row.missing_skills.map((skill) => <span className="skill-tag missing" key={skill}><X size={12} />{skill} not evidenced</span>)}</div>
        <details><summary>Screening details</summary>
          <p><b>Resume/profile summary:</b> {row.resume_summary || 'No resume/profile summary is available.'}</p>
          <p><b>Relevant experience:</b> {row.experience_summary || 'Not recorded.'}</p>
          <p><b>Education:</b> {row.education_summary || 'Not recorded.'}</p>
          {row.score_breakdown?.method ? <p>{row.score_breakdown.method}</p> : <p>This Gemini-generated result does not include the local weighted component breakdown.</p>}
          {row.score_breakdown?.component_scores && Object.entries(row.score_breakdown.component_scores).map(([name, value]) => <p key={name}><b>{name}:</b> {value === null ? 'Not scored (information unavailable or not applicable)' : `${value.toFixed(1)}%`}</p>)}
          <p><b>Explanation:</b> {row.explanation}</p>
        </details>
      </div>
      <div className="screening-rec">
        <span className="eyebrow">EVIDENCE SUMMARY</span><b className={row.score >= 75 ? 'recommend-good' : 'recommend-review'}>{row.recommendation}</b>
        <label className="consent-row"><input type="checkbox" checked={compared.includes(row.id)} onChange={() => toggleCompared(row.id)} aria-label={`Compare ${row.candidate}`} /> Compare</label>
        {row.application_id && <div className="screening-decision-actions">
          <button className="outline-btn" disabled={row.application_status === 'Shortlisted'} onClick={() => void updateApplicationStatus(row, 'Shortlisted')}>Shortlist</button>
          <button className="outline-btn danger-btn" disabled={row.application_status === 'Rejected'} onClick={() => void updateApplicationStatus(row, 'Rejected')}>Reject</button>
          <span className="muted">Stage: {row.application_status}</span>
        </div>}
      </div>
    </article>)}
  </div>
}


export function QuestionsList({ rows, onReload, onNotice }: { rows: Question[]; onReload: () => void; onNotice: (message: string) => void }) {
  const [editing, setEditing] = useState<Question | null>(null)
  const remove = async (id: number) => {
    if (!window.confirm('Delete this interview question?')) return
    try { await questionService.delete(id); onNotice('Question removed.'); onReload() } catch (e) { onNotice(friendlyError(e)) }
  }
  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!editing) return
    const form = new FormData(event.currentTarget)
    const payload = Object.fromEntries(['text', 'category', 'role', 'difficulty', 'expected_answer', 'evaluation_criteria'].map((key) => [key, String(form.get(key) || '')]))
    try { await questionService.update(editing.id, payload); setEditing(null); onNotice('Question updated.'); onReload() } catch (e) { onNotice(friendlyError(e)) }
  }
  return <><div className="panel table-panel"><div className="question-list">{rows.map((q) => <article className="question-row" key={q.id}><div className="question-badge"><MessageSquareText size={17} /></div><div className="question-copy"><h3>{q.text}</h3><p>{q.evaluation_criteria || q.expected_answer || 'No evaluation criteria recorded.'}</p><div className="question-tags"><span>{q.category}</span><span>{q.role}</span><span className={`difficulty-${q.difficulty.toLowerCase()}`}>{q.difficulty}</span></div></div><button className="outline-btn" onClick={() => setEditing(q)}>Edit</button><button className="dots-btn" onClick={() => void remove(q.id)} title="Delete question"><X size={16} /></button></article>)}{rows.length === 0 && <EmptyState label="Your question bank is ready. Add a question to get started." />}</div></div>{editing && <div className="modal-backdrop" onClick={() => setEditing(null)}><form className="modal-card" onClick={(event) => event.stopPropagation()} onSubmit={(event) => void save(event)}><div className="modal-head"><h2>Edit question</h2><button type="button" className="icon-btn" onClick={() => setEditing(null)}><X size={18} /></button></div><label>Question<textarea name="text" defaultValue={editing.text} required /></label><label>Category<select name="category" defaultValue={editing.category}><option>Technical</option><option>Behavioral</option><option>HR</option></select></label><label>Role<input name="role" defaultValue={editing.role} /></label><label>Difficulty<select name="difficulty" defaultValue={editing.difficulty}><option>Easy</option><option>Medium</option><option>Hard</option></select></label><label>Expected answer<textarea name="expected_answer" defaultValue={editing.expected_answer} /></label><label>Evaluation criteria<textarea name="evaluation_criteria" defaultValue={editing.evaluation_criteria} /></label><div className="modal-actions"><button type="button" className="outline-btn" onClick={() => setEditing(null)}>Cancel</button><button className="primary-btn">Save changes</button></div></form></div>}</>
}


export function InterviewsList({ rows, onReload, onNotice }: { rows: Interview[]; onReload: () => void; onNotice: (message: string) => void }) {
  const [feedback, setFeedback] = useState<number | null>(null)
  const [comments, setComments] = useState('')
  const [rating, setRating] = useState('4')
  const [notes, setNotes] = useState<Record<number, string>>({})
  const [savingNotes, setSavingNotes] = useState<number | null>(null)
  const saveFeedback = async (id: number) => { try { await interviewService.feedback(id, { rating: Number(rating), comments, recommendation: Number(rating) >= 4 ? 'Strong yes' : 'Review' }); onNotice('Interview feedback saved.'); setFeedback(null); setComments(''); onReload() } catch (e) { onNotice(friendlyError(e)) } }
  const changeStatus = async (id: number, status: string) => { try { await interviewService.update(id, { status }); onNotice(`Interview marked ${status.toLowerCase()}.`); onReload() } catch (e) { onNotice(friendlyError(e)) } }
  const saveNotes = async (item: Interview) => {
    setSavingNotes(item.id)
    try { await interviewService.update(item.id, { notes: notes[item.id] ?? item.notes ?? '' }); onNotice('Interview notes saved.'); onReload() }
    catch (e) { onNotice(friendlyError(e)) } finally { setSavingNotes(null) }
  }
  return <div className="panel interview-list">{rows.map((i) => <article className="interview-row" key={i.id}><div className="interview-date"><span>{new Date(i.scheduled_at).toLocaleDateString('en-US', { month: 'short' }).toUpperCase()}</span><b>{new Date(i.scheduled_at).getDate()}</b><small>{new Date(i.scheduled_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}</small></div><div className="interview-info"><div className="interview-title"><h3>{i.candidate}</h3><select className="stage-select interview-status-select" value={i.status} onChange={(e) => void changeStatus(i.id, e.target.value)}><option>Scheduled</option><option>Completed</option><option>Cancelled</option></select></div><p>{i.job} <span>·</span> with {i.interviewer}</p>{i.meeting_url && <a href={i.meeting_url} target="_blank" rel="noreferrer">Meeting link <ArrowUpRight size={13} /></a>}<label className="interview-notes-label">Interview notes<textarea rows={2} value={notes[i.id] ?? i.notes ?? ''} onChange={(e) => setNotes((current) => ({ ...current, [i.id]: e.target.value }))} /></label><button className="outline-btn" onClick={() => void saveNotes(i)} disabled={savingNotes === i.id}>{savingNotes === i.id && <LoaderCircle size={14} className="spin" />}Save notes</button>{i.feedback.map((f, index) => <div className="feedback-chip" key={index}><Star size={13} fill="#f3a650" /> {f.rating}/5 · {f.comments}</div>)}{feedback === i.id && <div className="feedback-form"><select value={rating} onChange={(e) => setRating(e.target.value)} aria-label="Interview rating"><option value="5">5 — Excellent</option><option value="4">4 — Strong</option><option value="3">3 — Mixed</option><option value="2">2 — Weak</option><option value="1">1 — Poor</option></select><textarea value={comments} onChange={(e) => setComments(e.target.value)} placeholder="Share your interview feedback…" /><button className="primary-btn small-btn" onClick={() => void saveFeedback(i.id)}>Save feedback</button></div>}</div><button className="outline-btn feedback-btn" onClick={() => setFeedback(feedback === i.id ? null : i.id)}><MessageSquareText size={14} />Add feedback</button></article>)}{rows.length === 0 && <EmptyState label="No interviews scheduled yet. Schedule your first interview." />}</div>
}


export function TemplatesGrid({ rows, drafts, jobs, onNotice, onReload }: { rows: EmailTemplate[]; drafts: EmailDraft[]; jobs: Job[]; onNotice: (message: string) => void; onReload: () => void }) {
  const [composerOpen, setComposerOpen] = useState(false)
  const [selectedTemplate, setSelectedTemplate] = useState<EmailTemplate | null>(null)
  const [selectedDraft, setSelectedDraft] = useState<EmailDraft | null>(null)
  const [editingTemplate, setEditingTemplate] = useState<EmailTemplate | null>(null)
  const removeDraft = async (id: number) => {
    if (!window.confirm('Delete this saved email draft?')) return
    try { await emailService.deleteDraft(id); onNotice('Email draft deleted.'); onReload() } catch (e) { onNotice(friendlyError(e)) }
  }
  const compose = (template: EmailTemplate | null = null, draft: EmailDraft | null = null) => {
    setSelectedTemplate(template); setSelectedDraft(draft); setComposerOpen(true)
  }
  const updateTemplate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!editingTemplate) return
    const form = new FormData(event.currentTarget)
    const payload = Object.fromEntries(['name', 'category', 'subject', 'body'].map((key) => [key, String(form.get(key) || '')]))
    try { await emailService.updateTemplate(editingTemplate.id, payload); setEditingTemplate(null); onNotice('Email template updated.'); onReload() }
    catch (e) { onNotice(friendlyError(e)) }
  }
  const deleteTemplate = async (item: EmailTemplate) => {
    if (!window.confirm(`Delete the "${item.name}" email template?`)) return
    try { await emailService.deleteTemplate(item.id); onNotice('Email template deleted.'); onReload() } catch (e) { onNotice(friendlyError(e)) }
  }
  return <><div className="template-actions"><p className="muted">Drafts are saved to this workspace. External sending is not configured.</p><button className="primary-btn" onClick={() => compose()}><Mail size={16} />Compose email</button></div><div className="templates-grid">{rows.map((t, i) => <article className="panel template-card" key={t.id}><div className={`template-icon template-${i % 3}`}><Mail size={18} /></div><span className="template-type">{t.category}</span><h3>{t.name}</h3><div className="template-subject">{t.subject}</div><p>{t.body.slice(0, 110)}{t.body.length > 110 ? '…' : ''}</p><button className="outline-btn" onClick={() => compose(t)}>Compose with template <ArrowUpRight size={14} /></button><div className="template-actions"><button className="text-link" onClick={() => setEditingTemplate(t)}>Edit template</button><button className="text-link danger-btn" onClick={() => void deleteTemplate(t)}>Delete</button></div></article>)}</div>{rows.length === 0 && <div className="panel"><EmptyState label="No email templates yet. Create a reusable template or compose a draft." /></div>}<div className="panel table-panel"><div className="table-toolbar"><div className="table-count"><b>{drafts.length}</b> saved email drafts</div></div>{drafts.map((draft) => <div className="profile-application" key={draft.id}><span><b>{draft.subject}</b><small>{draft.recipient} · Updated {formatDate(draft.updated_at)}</small></span><button className="outline-btn" onClick={() => compose(null, draft)}>Edit draft</button><button className="dots-btn" onClick={() => void removeDraft(draft.id)} title="Delete draft"><X size={16} /></button></div>)}{drafts.length === 0 && <p className="muted">No saved drafts yet.</p>}</div>{editingTemplate && <div className="modal-backdrop" onClick={() => setEditingTemplate(null)}><form className="modal-card" onClick={(event) => event.stopPropagation()} onSubmit={(event) => void updateTemplate(event)}><div className="modal-head"><h2>Edit email template</h2><button type="button" className="icon-btn" onClick={() => setEditingTemplate(null)}><X size={18} /></button></div><label>Name<input name="name" defaultValue={editingTemplate.name} required /></label><label>Category<input name="category" defaultValue={editingTemplate.category} required /></label><label>Subject<input name="subject" defaultValue={editingTemplate.subject} required /></label><label>Message<textarea name="body" rows={6} defaultValue={editingTemplate.body} required /></label><div className="modal-actions"><button type="button" className="outline-btn" onClick={() => setEditingTemplate(null)}>Cancel</button><button className="primary-btn">Save template</button></div></form></div>}{composerOpen && <EmailComposer templates={rows} jobs={jobs} template={selectedTemplate} draft={selectedDraft} onClose={() => setComposerOpen(false)} onNotice={onNotice} onReload={onReload} />}</>
}


export function EmailComposer({ templates, jobs, template, draft, onClose, onNotice, onReload }: { templates: EmailTemplate[]; jobs: Job[]; template: EmailTemplate | null; draft: EmailDraft | null; onClose: () => void; onNotice: (message: string) => void; onReload: () => void }) {
  const [templateId, setTemplateId] = useState(String(draft?.template_id ?? template?.id ?? ''))
  const [recipient, setRecipient] = useState(draft?.recipient || '')
  const [subject, setSubject] = useState(draft?.subject || template?.subject || '')
  const [body, setBody] = useState(draft?.body || template?.body || '')
  const [purpose, setPurpose] = useState('')
  const [jobId, setJobId] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const selectTemplate = (id: string) => {
    setTemplateId(id)
    const selected = templates.find((item) => String(item.id) === id)
    if (selected) { setSubject(selected.subject); setBody(selected.body) }
  }
  const generate = async () => {
    if (!purpose.trim()) { setError('Describe the purpose of this email first.'); return }
    setBusy(true); setError('')
    try {
      const { data } = await emailService.generateDraft({ purpose, job_id: jobId ? Number(jobId) : null })
      setSubject(data.subject); setBody(data.body)
    } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setBusy(true); setError('')
    const payload = { recipient, subject, body, template_id: templateId ? Number(templateId) : null }
    try {
      if (draft) await emailService.updateDraft(draft.id, payload)
      else await emailService.createDraft(payload)
      onNotice('Email draft saved. No email was sent.'); onReload(); onClose()
    } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  return <div className="modal-backdrop" onClick={onClose}><form className="modal-card email-composer" onClick={(e) => e.stopPropagation()} onSubmit={(e) => void save(e)}><div className="modal-head"><div><span className="eyebrow">EMAIL DRAFT</span><h2>{draft ? 'Edit saved draft' : 'Compose email'}</h2></div><button type="button" className="icon-btn" onClick={onClose}><X size={18} /></button></div>{error && <div className="form-error">{error}</div>}<label>Recipients (comma-separated)<input type="text" value={recipient} onChange={(e) => setRecipient(e.target.value)} placeholder="candidate@example.com" required /></label><label>Use template<select value={templateId} onChange={(e) => selectTemplate(e.target.value)}><option value="">No template</option>{templates.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}</select></label><div className="email-ai-tools"><label>AI draft purpose<textarea rows={2} value={purpose} onChange={(e) => setPurpose(e.target.value)} placeholder="e.g. Invite a candidate to a first-round interview" /></label><label>Job context (optional)<select value={jobId} onChange={(e) => setJobId(e.target.value)}><option value="">No job context</option>{jobs.map((job) => <option value={job.id} key={job.id}>{job.title}</option>)}</select></label><button type="button" className="outline-btn" onClick={() => void generate()} disabled={busy}>{busy ? <LoaderCircle size={14} className="spin" /> : <Sparkles size={14} />} Generate draft</button></div><label>Subject<input value={subject} onChange={(e) => setSubject(e.target.value)} required maxLength={255} /></label><label>Message<textarea rows={8} value={body} onChange={(e) => setBody(e.target.value)} required /></label><p className="muted">AI generation is optional and requires Gemini. Review and personalize this draft. Sending is unavailable until an email provider is configured.</p><div className="modal-actions"><button type="button" className="outline-btn" onClick={onClose}>Cancel</button><button type="button" className="outline-btn" disabled title="External email sending is not configured">Send unavailable</button><button className="primary-btn" disabled={busy}>{busy && <LoaderCircle size={15} className="spin" />}Save draft</button></div></form></div>
}


export function AskAi({ onAi, aiPrompt, setAiPrompt, aiAnswer, aiError, aiBusy, candidates, applications }: { onAi: (prompt: string) => Promise<void>; aiPrompt: string; setAiPrompt: (s: string) => void; aiAnswer: string; aiError: string; aiBusy: boolean; candidates: Candidate[]; applications: Application[] }) {
  const examples = [
    ...(applications[0] ? [`Draft an interview invitation for ${applications[0].candidate.name} for ${applications[0].job.title}`] : []),
    'Find candidates with Python and FastAPI experience',
    'Summarize our current hiring pipeline',
    'What should I look for in a frontend candidate?',
  ]
  const submit = () => { if (aiPrompt.trim()) void onAi(aiPrompt.trim()) }
  return <div className="ai-page"><div className="ai-top"><div className="ai-kicker"><span className="ai-kicker-icon"><Sparkles size={15} /></span> YOUR RECRUITMENT COPILOT</div><h1>A little help goes<br />a <em>long way.</em></h1><p>Ask me anything about your candidates, roles, or what comes next.</p></div><div className="ai-chat-wrap"><div className="ai-input-card"><div className="ai-input-top"><span className="ai-prompt-chip"><Sparkles size={14} /> Recruitment assistant</span><span className="ai-powered">Gemini powered when configured</span></div><textarea value={aiPrompt} onChange={(e) => setAiPrompt(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() } }} placeholder="Try: Compare our shortlisted candidates for the designer role…" /><div className="ai-input-footer"><span>Ask about {candidates.length} candidates · {applications.length} applications</span><button className="ai-send" onClick={submit} disabled={!aiPrompt.trim() || aiBusy} aria-label="Send prompt">{aiBusy ? <LoaderCircle size={17} className="spin" /> : <Send size={17} />}</button></div></div>{aiError && <div className="error-banner">{aiError}</div>}{aiAnswer && <div className="ai-answer"><div className="ai-answer-icon"><Sparkles size={17} /></div><div><span className="eyebrow">FORTIV RECRUITMENT COPILOT</span><p>{aiAnswer}</p></div></div>}<div className="prompt-suggestions"><span>NOT SURE WHERE TO START?</span><div>{examples.map((example) => <button key={example} onClick={() => { setAiPrompt(example); void onAi(example) }}>{example}<ArrowUpRight size={13} /></button>)}</div></div></div><div className="ai-disclaimer"><Sparkles size={14} /> AI can make mistakes. Candidate-specific questions retrieve local records; resume text and profiles are not automatically sent to Gemini.</div></div>
}
