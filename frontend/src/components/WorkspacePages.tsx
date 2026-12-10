import { useState, type CSSProperties, type FormEvent } from 'react'
import {
  ArrowRight, ArrowUpRight, BriefcaseBusiness, CalendarDays, Check, ChevronDown,
  ClipboardList, Clock3, LoaderCircle, Mail, MessageSquareText, Plus, Send, Sparkles, Star, Users, X,
} from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatDate, friendlyError, initials } from '../services/api'
import { applicationService, emailService, interviewService, questionService, screeningService } from '../services/recruitment'
import type { Application, Candidate, Dashboard, EmailDraft, EmailTemplate, Interview, Job, Question, Screening, Section } from '../types'
import { EmptyState, SkillPills, TableFoot } from './common/RecruitmentCommon'

export function SectionContent(props: {
  section: Section; dashboard: Dashboard | null; candidates: Candidate[]; jobs: Job[]; applications: Application[];
  jobsAll: Job[]; interviews: Interview[]; questions: Question[]; templates: EmailTemplate[]; screenings: Screening[]; emailDrafts: EmailDraft[];
  onAdd: () => void; onReload: () => void; onNotice: (message: string) => void;
  onSelectCandidate: (candidate: Candidate) => void; onSelectJob: (job: Job) => void;
  onAi: (prompt: string) => Promise<void>; aiPrompt: string; setAiPrompt: (value: string) => void;
  aiAnswer: string; aiError: string; aiBusy: boolean;
}) {
  const p = props
  if (p.section === 'Overview') return <Overview dashboard={p.dashboard} applications={p.dashboard?.recent_applications ?? []} interviews={p.dashboard?.upcoming ?? []} />
  const config: Record<Exclude<Section, 'Overview' | 'Ask AI'>, { eyebrow: string; title: string; desc: string; button: string }> = {
    Candidates: { eyebrow: 'TALENT POOL', title: 'Candidates', desc: 'Get to know the people behind every application.', button: 'Add candidate' },
    Jobs: { eyebrow: 'OPEN ROLES', title: 'Jobs', desc: 'Build your team, one great role at a time.', button: 'Create a job' },
    Applications: { eyebrow: 'HIRING PIPELINE', title: 'Applications', desc: 'Track each application from first hello to final decision.', button: 'Add application' },
    'AI Screening': { eyebrow: 'SMARTER SHORTLISTS', title: 'AI screening', desc: 'See how candidate experience aligns with your open roles.', button: 'Screen an application' },
    'Question bank': { eyebrow: 'INTERVIEW TOOLKIT', title: 'Question bank', desc: 'Thoughtful questions make for thoughtful conversations.', button: 'Add a question' },
    Interviews: { eyebrow: 'MEET THE CANDIDATES', title: 'Interviews', desc: 'Keep every conversation and next step in one place.', button: 'Schedule interview' },
    'Email templates': { eyebrow: 'CANDIDATE COMMUNICATION', title: 'Email templates', desc: 'The right words, ready when you need them.', button: 'Create template' },
  }
  if (p.section === 'Ask AI') return <AskAi {...p} />
  const header = config[p.section]
  return <div className="section-page"><div className="page-heading"><div><p className="eyebrow">{header.eyebrow}</p><h1>{header.title}</h1><p className="page-description">{header.desc}</p></div>{p.section !== 'AI Screening' && <button className="primary-btn" onClick={p.onAdd}><Plus size={17} />{header.button}</button>}</div>
    {p.section === 'Candidates' && <CandidatesTable rows={p.candidates} onSelect={p.onSelectCandidate} />}
    {p.section === 'Jobs' && <JobsGrid rows={p.jobs} onSelect={p.onSelectJob} />}
    {p.section === 'Applications' && <ApplicationsTable rows={p.applications} onNotice={p.onNotice} onReload={p.onReload} />}
    {p.section === 'AI Screening' && <ScreeningsList rows={p.screenings} jobs={p.jobsAll} onReload={p.onReload} onNotice={p.onNotice} />}
    {p.section === 'Question bank' && <QuestionsList rows={p.questions} onReload={p.onReload} onNotice={p.onNotice} />}
    {p.section === 'Interviews' && <InterviewsList rows={p.interviews} onReload={p.onReload} onNotice={p.onNotice} />}
    {p.section === 'Email templates' && <TemplatesGrid rows={p.templates} drafts={p.emailDrafts} jobs={p.jobsAll} onNotice={p.onNotice} onReload={p.onReload} />}
  </div>
}


export function Overview({ dashboard, applications, interviews }: { dashboard: Dashboard | null; applications: Application[]; interviews: Interview[] }) {
  const d = dashboard
  const stats = [
    { label: 'Total candidates', value: d?.total_candidates ?? 0, icon: Users, color: 'purple' },
    { label: 'Active job openings', value: d?.active_jobs ?? 0, icon: BriefcaseBusiness, color: 'mint' },
    { label: 'Applications received', value: d?.applications ?? 0, icon: ClipboardList, color: 'peach' },
    { label: 'Candidates shortlisted', value: d?.shortlisted ?? 0, icon: Check, color: 'pink' },
    { label: 'Upcoming interviews', value: d?.upcoming_interviews ?? 0, icon: CalendarDays, color: 'mint' },
  ]
  const chartData = d?.pipeline ?? []
  const greeting = new Date().getHours() < 12 ? 'Good morning' : new Date().getHours() < 18 ? 'Good afternoon' : 'Good evening'
  return <div className="overview-page"><div className="welcome-row"><div><div className="welcome-kicker"><span className="sparkle">✳</span> {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }).toUpperCase()}</div><h1>{greeting}, Fortiv <span>✦</span></h1><p>Here’s what’s happening across your hiring pipeline today.</p></div><div className="date-filter"><CalendarDays size={16} /> Live database <ChevronDown size={15} /></div></div>
    <div className="stats-grid">{stats.map(({ label, value, icon: Icon, color }) => <div className="stat-card" key={label}><div className={`stat-icon ${color}`}><Icon size={19} /></div><div className="stat-label">{label}</div><div className="stat-bottom"><strong>{value}</strong></div><div className="stat-note">Current database count</div><div className={`stat-decoration ${color}`} /></div>)}</div>
    <div className="dashboard-main-grid"><section className="panel pipeline-panel"><div className="panel-heading"><div><h2>Hiring pipeline</h2><p>Applications by current recruitment stage</p></div></div><div className="chart-legend"><span><i className="legend-dot purple-dot" />Applications</span></div><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}><defs><linearGradient id="appFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#816af3" stopOpacity={0.19} /><stop offset="95%" stopColor="#816af3" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#f0eef5" vertical={false} /><XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#9290a0', fontSize: 11 }} dy={10} /><YAxis axisLine={false} tickLine={false} tick={{ fill: '#a3a1af', fontSize: 11 }} /><Tooltip contentStyle={{ border: '1px solid #eeecf3', borderRadius: 10, boxShadow: '0 8px 22px #32254c12' }} /><Area type="monotone" dataKey="value" stroke="#8874ef" strokeWidth={2.5} fill="url(#appFill)" /></AreaChart></ResponsiveContainer></div><div className="pipeline-footer"><div><span className="pipeline-total">{d?.applications ?? 0}</span><span>Total applications</span></div><div className="pipeline-footer-right"><span>Current database records</span></div></div></section>
      <section className="panel interviews-panel"><div className="panel-heading"><div><h2>Upcoming interviews</h2><p>Make every conversation count</p></div><button className="text-link">View calendar <ArrowRight size={14} /></button></div>{interviews.slice(0, 4).map((interview) => <div className="upcoming-item" key={interview.id}><div className="event-date"><span>{new Date(interview.scheduled_at).toLocaleDateString('en-US', { month: 'short' }).toUpperCase()}</span><b>{new Date(interview.scheduled_at).getDate()}</b></div><div className="event-detail"><b>{interview.candidate}</b><span>{interview.job}</span><small><Clock3 size={12} />{new Date(interview.scheduled_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })} · {interview.interviewer}</small></div><button className="dots-btn">···</button></div>)}{(!interviews.length) && <EmptyState label="No interviews scheduled yet." />}</section></div>
    <div className="panel recent-panel"><div className="panel-heading"><div><h2>Recent applications</h2><p>Your latest candidate activity</p></div><button className="text-link">View all <ArrowRight size={14} /></button></div><ApplicationsTable rows={applications.slice(0, 5)} compact /></div>
  </div>
}


export function CandidatesTable({ rows, onSelect }: { rows: Candidate[]; onSelect: (candidate: Candidate) => void }) {
  const [resumeFilter, setResumeFilter] = useState('all')
  const filtered = rows.filter((candidate) => resumeFilter === 'all' || (resumeFilter === 'has' ? Boolean(candidate.resume_path) : !candidate.resume_path))
  return <div className="panel table-panel"><div className="table-toolbar"><div className="table-count"><b>{filtered.length}</b> candidates <span>•</span> Search names, roles, locations, and skills</div><select className="stage-select" value={resumeFilter} onChange={(e) => setResumeFilter(e.target.value)} aria-label="Filter candidates by resume"><option value="all">All candidates</option><option value="has">Has resume</option><option value="none">No resume</option></select></div><div className="table-scroll"><table><thead><tr><th>NAME</th><th>ROLE</th><th>LOCATION</th><th>EXPERIENCE</th><th>SKILLS</th><th>APPLICATIONS</th><th /></tr></thead><tbody>{filtered.map((c, i) => <tr key={c.id} onClick={() => onSelect(c)} className="clickable-row"><td><div className="person-cell"><div className={`avatar avatar-${i % 4}`}>{initials(c.name)}</div><div><b>{c.name}</b><span>{c.email}</span></div></div></td><td>{c.title || '—'}</td><td>{c.location || '—'}</td><td>{c.experience > 0 ? `${c.experience} yrs` : 'Not recorded'}</td><td><SkillPills skills={c.skills} /></td><td><span className="count-pill">{c.application_count}</span></td><td><button className="dots-btn" onClick={(e) => { e.stopPropagation(); onSelect(c) }}>···</button></td></tr>)}</tbody></table>{filtered.length === 0 && <EmptyState label={rows.length ? 'No candidates match this filter.' : 'No candidates found. Add your first candidate to get started.'} />}</div><TableFoot label="candidates" total={filtered.length} /></div>
}


export function JobsGrid({ rows, onSelect }: { rows: Job[]; onSelect: (job: Job) => void }) {
  const [statusFilter, setStatusFilter] = useState('all')
  const filtered = rows.filter((job) => statusFilter === 'all' || job.status === statusFilter)
  return <><div className="table-toolbar"><span className="table-count"><b>{filtered.length}</b> jobs</span><select className="stage-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} aria-label="Filter jobs by status"><option value="all">All statuses</option><option>Open</option><option>On hold</option><option>Closed</option></select></div><div className="jobs-grid">{filtered.map((job, i) => <article className="job-card" key={job.id} onClick={() => onSelect(job)}><div className="job-card-top"><div className={`job-icon job-${i % 4}`}><BriefcaseBusiness size={19} /></div><span className={`status-badge ${job.status === 'Open' ? 'status-open' : 'status-closed'}`}><i />{job.status}</span><button className="dots-btn" onClick={(e) => { e.stopPropagation(); onSelect(job) }}>···</button></div><h3>{job.title}</h3><div className="job-meta">{job.department} <span>·</span> {job.location}</div><p className="job-desc">{job.description || 'No description provided.'}</p><SkillPills skills={job.skills} /><div className="job-card-footer"><span><Users size={15} />{job.applicant_count} applicants</span><span><Clock3 size={14} />{job.experience_min}+ yrs exp.</span><ArrowUpRight size={16} /></div></article>)}{filtered.length === 0 && <div className="panel empty-grid"><EmptyState label={rows.length ? 'No jobs match this status.' : 'No job openings yet. Create your first role to get started.'} /></div>}</div></>
}


export function ApplicationsTable({ rows, compact = false, onNotice, onReload }: { rows: Application[]; compact?: boolean; onNotice?: (message: string) => void; onReload?: () => void }) {
  const [detail, setDetail] = useState<Application | null>(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [notes, setNotes] = useState('')
  const [savingNotes, setSavingNotes] = useState(false)
  const [stageFilter, setStageFilter] = useState('all')
  const changeStatus = async (id: number, status: string) => {
    try { await applicationService.update(id, { status }); onNotice?.(`Application moved to ${status.toLowerCase()}.`); onReload?.() } catch (e) { onNotice?.(friendlyError(e)) }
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
  return <><div className={compact ? 'table-scroll compact-table' : 'panel table-panel'}>{!compact && <div className="table-toolbar"><div className="table-count"><b>{filteredRows.length}</b> applications <span>•</span> All activity</div><select className="stage-select" value={stageFilter} onChange={(e) => setStageFilter(e.target.value)} aria-label="Filter applications by stage"><option value="all">All stages</option><option>New</option><option>Review</option><option>Screening</option><option>Shortlisted</option><option>Interview</option><option>Offer</option><option>Rejected</option></select></div>}<div className="table-scroll"><table><thead><tr><th>CANDIDATE</th><th>ROLE</th><th>DATE APPLIED</th><th>STAGE</th><th>AI MATCH</th>{!compact && <th />}</tr></thead><tbody>{filteredRows.map((a, i) => <tr key={a.id}><td><div className="person-cell"><div className={`avatar avatar-${i % 4}`}>{initials(a.candidate.name)}</div><div><b>{a.candidate.name}</b><span>{a.candidate.email}</span></div></div></td><td><b className="role-cell">{a.job.title}</b><span className="sub-cell">{a.job.department}</span></td><td>{formatDate(a.applied_at)}</td><td>{compact ? <span className={`stage-badge stage-${a.status.toLowerCase()}`}>{a.status}</span> : <select className="stage-select" value={a.status} onChange={(e) => void changeStatus(a.id, e.target.value)}><option>New</option><option>Review</option><option>Screening</option><option>Shortlisted</option><option>Interview</option><option>Offer</option><option>Rejected</option></select>}</td><td>{a.latest_screening ? <span className="match-pill">{a.latest_screening.score}% match</span> : <span className="neutral-text">Not screened</span>}</td>{!compact && <td><button className="outline-btn" onClick={() => void openDetails(a.id)}>Notes & history</button></td>}</tr>)}</tbody></table>{filteredRows.length === 0 && <EmptyState label={rows.length ? 'No applications match this stage.' : 'Applications will appear here when candidates apply.'} />}</div>{!compact && <TableFoot label="applications" total={filteredRows.length} />}</div>{detail && <div className="modal-backdrop" onClick={() => setDetail(null)}><div className="modal-card candidate-modal" onClick={(event) => event.stopPropagation()}><div className="modal-head"><div><span className="eyebrow">APPLICATION HISTORY</span><h2>{detail.candidate.name} · {detail.job.title}</h2></div><button className="icon-btn" onClick={() => setDetail(null)}><X size={18} /></button></div>{detailLoading ? <div className="loading-state"><LoaderCircle className="spin" /> Loading application…</div> : <><label>Recruiter notes<textarea rows={4} value={notes} onChange={(event) => setNotes(event.target.value)} /></label><button className="primary-btn" onClick={() => void saveNotes()} disabled={savingNotes}>{savingNotes && <LoaderCircle size={15} className="spin" />}Save notes</button><div className="profile-section"><h3>Status history</h3>{detail.status_history?.length ? detail.status_history.map((event) => <div className="profile-application" key={`${event.status}-${event.changed_at}`}><span>{event.status} · {event.note || 'Stage updated'}</span><time>{formatDate(event.changed_at)}</time></div>) : <p className="muted">No status changes recorded.</p>}</div><div className="profile-section"><h3>Screening results</h3>{detail.screenings?.length ? detail.screenings.map((item) => <div className="profile-application" key={item.id}><span>{item.score}% · {item.recommendation}</span><span>{item.experience_summary}</span></div>) : <p className="muted">No completed AI screening.</p>}</div><div className="profile-section"><h3>Interviews</h3>{detail.interviews?.length ? detail.interviews.map((item) => <div className="profile-application" key={item.id}><span>{formatDate(item.scheduled_at)} · {item.interviewer}</span><span>{item.status}</span></div>) : <p className="muted">No interviews linked.</p>}</div><div className="modal-actions"><button className="outline-btn danger-btn" onClick={() => void deleteApplication()}>Delete application</button></div></>}</div></div>}</>
}


export function ScreeningsList({ rows, jobs, onReload, onNotice }: { rows: Screening[]; jobs: Job[]; onReload: () => void; onNotice: (message: string) => void }) {
  const [jobId, setJobId] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState('')
  const run = async () => {
    if (!jobId || !files.length || !consent) return
    const form = new FormData()
    files.forEach((file) => form.append('files', file))
    form.append('consent_to_gemini', 'true')
    setBusy(true); setError(''); setProgress(0)
    try {
      await screeningService.upload(Number(jobId), form, (event) => { if (event.total) setProgress(Math.round((event.loaded * 100) / event.total)) })
      setFiles([]); setConsent(false); setProgress(100)
      onNotice('AI screening completed and results were saved.')
      onReload()
    } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  return <div className="screening-layout"><div className="panel screening-intro"><div className="screening-orb"><Sparkles size={24} /></div><div><h2>AI-powered CV screening</h2><p>Each PDF/DOCX resume is parsed locally and evaluated against the selected database job using Gemini. Scores and recommendations are saved only after successful analysis.</p></div><div className="screening-action"><label>Job opening<select value={jobId} onChange={(e) => setJobId(e.target.value)}><option value="">Select a job…</option>{jobs.map((job) => <option value={job.id} key={job.id}>{job.title}</option>)}</select></label><label>Resume files<input type="file" accept=".pdf,.docx" multiple onChange={(e) => setFiles(Array.from(e.target.files || []))} /></label>{files.length > 0 && <span>{files.length} file(s) selected</span>}<label className="consent-row"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} /> I consent to send the selected resume contents to Gemini for screening.</label>{busy && <progress max="100" value={progress} aria-label="Upload progress" />}<button className="primary-btn" onClick={() => void run()} disabled={busy || !jobId || !files.length || !consent}>{busy ? <LoaderCircle size={16} className="spin" /> : <Sparkles size={16} />} {busy ? (progress < 100 ? `Uploading… ${progress}%` : 'Analyzing with Gemini…') : 'Screen resumes'}</button>{error && <div className="form-error">{error}</div>}<p className="muted">Requires GEMINI_API_KEY. No screening score is generated if AI processing fails.</p></div></div><div className="screening-section-head"><div><h2>Screening results</h2><p>AI-generated matches from completed screening requests.</p></div><span className="result-count">{rows.length} results</span></div>{rows.map((row) => <article className="panel screening-result" key={row.id}><div className="score-ring" style={{ '--score': `${row.score * 3.6}deg` } as CSSProperties}><span>{row.score}<small>%</small></span></div><div className="screening-result-main"><div className="screening-candidate">{row.candidate}<span>for</span><b>{row.job}</b></div><p>{row.explanation}</p>{row.experience_summary && <p><b>Relevant experience:</b> {row.experience_summary}</p>}<div className="screening-skills">{row.matched_skills.map((skill) => <span className="skill-tag match" key={skill}><Check size={12} />{skill}</span>)}{row.missing_skills.map((skill) => <span className="skill-tag missing" key={skill}><X size={12} />{skill}</span>)}</div></div><div className="screening-rec"><span className="eyebrow">RECOMMENDATION</span><b className={row.score > 70 ? 'recommend-good' : 'recommend-review'}>{row.recommendation}</b></div></article>)}{rows.length === 0 && <div className="panel"><EmptyState label="No screening results yet. Select a job and upload resumes to start." /></div>}</div>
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
