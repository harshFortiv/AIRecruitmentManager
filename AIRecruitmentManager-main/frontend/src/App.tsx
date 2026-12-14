import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import axios from 'axios'
import {
  Activity, ArrowRight, BriefcaseBusiness, CalendarDays, Check, ChevronDown, ChevronRight, CircleHelp,
  ClipboardList, LayoutDashboard, LogOut, Mail, Menu, MessageSquareText, PanelsTopLeft,
  Search, Sparkles, Users, X, LoaderCircle,
} from 'lucide-react'
import './App.css'
import { friendlyError, initials } from './services/api'
import { authService, workspaceService } from './services/recruitment'
import { supabase } from './services/supabase'
import { Login } from './pages/Login'
import type { Application, Candidate, Dashboard, EmailDraft, EmailTemplate, Interview, Job, Question, Recruiter, Screening, Section } from './types'
import fortivLogo from './assets/fortiv-logo.png'

const SectionContent = lazy(() => import('./components/WorkspacePages').then((module) => ({ default: module.SectionContent })))
const CreateDialog = lazy(() => import('./components/dialogs/RecruitmentDialogs').then((module) => ({ default: module.CreateDialog })))
const CandidateDialog = lazy(() => import('./components/dialogs/RecruitmentDialogs').then((module) => ({ default: module.CandidateDialog })))
const JobDialog = lazy(() => import('./components/dialogs/RecruitmentDialogs').then((module) => ({ default: module.JobDialog })))

const navItems: { label: Section; icon: typeof LayoutDashboard; group: string }[] = [
  { label: 'Overview', icon: LayoutDashboard, group: 'WORKSPACE' },
  { label: 'Candidates', icon: Users, group: 'WORKSPACE' },
  { label: 'Jobs', icon: BriefcaseBusiness, group: 'WORKSPACE' },
  { label: 'Applications', icon: ClipboardList, group: 'WORKSPACE' },
  { label: 'Pipeline', icon: PanelsTopLeft, group: 'WORKSPACE' },
  { label: 'Activity', icon: Activity, group: 'WORKSPACE' },
  { label: 'AI Screening', icon: Sparkles, group: 'TALENT TOOLS' },
  { label: 'Question bank', icon: MessageSquareText, group: 'TALENT TOOLS' },
  { label: 'Interviews', icon: CalendarDays, group: 'TALENT TOOLS' },
  { label: 'Email templates', icon: Mail, group: 'TALENT TOOLS' },
  { label: 'Ask AI', icon: CircleHelp, group: 'TALENT TOOLS' },
]

function App() {
  const [token, setToken] = useState<string | null>(null)
  const [authReady, setAuthReady] = useState(false)
  const [currentUser, setCurrentUser] = useState<Recruiter | null>(null)
  const [section, setSection] = useState<Section>('Overview')
  const [dashboard, setDashboard] = useState<Dashboard | null>(null)
  const [candidates, setCandidates] = useState<Candidate[]>([])
  const [jobs, setJobs] = useState<Job[]>([])
  const [applications, setApplications] = useState<Application[]>([])
  const [interviews, setInterviews] = useState<Interview[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [templates, setTemplates] = useState<EmailTemplate[]>([])
  const [emailDrafts, setEmailDrafts] = useState<EmailDraft[]>([])
  const [screenings, setScreenings] = useState<Screening[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [authNotice, setAuthNotice] = useState('')
  const [search, setSearch] = useState('')
  const searchRef = useRef<HTMLInputElement>(null)
  const [showForm, setShowForm] = useState(false)
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null)
  const [selectedJob, setSelectedJob] = useState<Job | null>(null)
  const [aiPrompt, setAiPrompt] = useState('')
  const [aiAnswer, setAiAnswer] = useState('')
  const [aiError, setAiError] = useState('')
  const [aiBusy, setAiBusy] = useState(false)
  const [mobileNav, setMobileNav] = useState(false)

  const loadData = async (showLoading = true) => {
    if (showLoading) {
      setLoading(true)
      setError('')
    }
    try {
      const [d, c, j, a, i, q, e, s, drafts, me] = await Promise.all([
        workspaceService.dashboard(), workspaceService.candidates(), workspaceService.jobs(), workspaceService.applications(),
        workspaceService.interviews(), workspaceService.questions(), workspaceService.templates(), workspaceService.screenings(), workspaceService.drafts(), workspaceService.currentUser(),
      ])
      setDashboard(d.data); setCandidates(c.data); setJobs(j.data); setApplications(a.data)
      setInterviews(i.data); setQuestions(q.data); setTemplates(e.data); setScreenings(s.data)
      setEmailDrafts(drafts.data)
      setCurrentUser(me.data)
    } catch (e) {
      if (axios.isAxiosError(e) && e.response?.status === 401) {
        void supabase.auth.signOut(); setToken(null); setCurrentUser(null)
      } else setError(friendlyError(e))
    } finally { setLoading(false) }
  }

  useEffect(() => {
    let mounted = true
    void supabase.auth.getSession().then(({ data, error: sessionError }) => {
      if (!mounted) return
      if (sessionError) setAuthNotice('Your session could not be restored. Please sign in again.')
      setToken(data.session?.access_token ?? null)
      setAuthReady(true)
    })
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setToken(session?.access_token ?? null)
      if (!session) setCurrentUser(null)
      setAuthReady(true)
    })
    return () => { mounted = false; subscription.unsubscribe() }
  }, [])

  useEffect(() => {
    if (!token) return
    const timer = window.setTimeout(() => { void loadData(false) }, 0)
    return () => window.clearTimeout(timer)
  }, [token])
  useEffect(() => { if (!notice) return; const timer = window.setTimeout(() => setNotice(''), 3500); return () => window.clearTimeout(timer) }, [notice])
  useEffect(() => {
    const handleUnauthorized = () => {
      setCurrentUser(null)
      setToken(null)
      setAuthNotice('Your session expired. Sign in again to continue.')
    }
    window.addEventListener('fortiv:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('fortiv:unauthorized', handleUnauthorized)
  }, [])
  useEffect(() => {
    const focusSearch = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        searchRef.current?.focus()
      }
    }
    window.addEventListener('keydown', focusSearch)
    return () => window.removeEventListener('keydown', focusSearch)
  }, [])

  const filteredCandidates = useMemo(() => candidates.filter((c) => `${c.name} ${c.email} ${c.title} ${c.location} ${c.skills.join(' ')}`.toLowerCase().includes(search.toLowerCase())), [candidates, search])
  const filteredJobs = useMemo(() => jobs.filter((j) => `${j.title} ${j.department} ${j.location} ${j.skills.join(' ')} ${j.description}`.toLowerCase().includes(search.toLowerCase())), [jobs, search])
  const filteredApplications = useMemo(() => applications.filter((a) => `${a.candidate.name} ${a.candidate.email} ${a.job.title} ${a.status}`.toLowerCase().includes(search.toLowerCase())), [applications, search])

  const signOut = () => { void authService.signOut(); setToken(null); setCurrentUser(null); setAuthNotice('') }
  const handleLogin = async (email: string, password: string) => {
    const session = await authService.authenticate(email, password)
    setAuthNotice('')
    setError('')
    setLoading(true)
    setToken(session.access_token)
  }
  const success = (message: string) => { setNotice(message); setShowForm(false); void loadData() }

  if (!authReady) return <div className="loading-state"><LoaderCircle className="spin" size={18} /> Restoring secure session…</div>
  if (!token) return <Login onLogin={handleLogin} notice={authNotice} />

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <img className="brand-logo" src={fortivLogo} alt="Fortiv Solutions" />
          <button className="icon-btn mobile-close" onClick={() => setMobileNav(false)} aria-label="Close menu"><X size={18} /></button>
        </div>
        <div className="workspace-switch"><div className="workspace-icon">FS</div><div><b>Fortiv Solutions</b><span>Talent workspace</span></div><ChevronDown size={15} /></div>
        <nav className="sidebar-nav">
          {['WORKSPACE', 'TALENT TOOLS'].map((group) => (
            <div className="nav-group" key={group}>
              <p>{group}</p>
              {navItems.filter((item) => item.group === group).map(({ label, icon: Icon }) => (
                <button key={label} onClick={() => { setSection(label); setSearch(''); setMobileNav(false) }} className={`nav-link ${section === label ? 'active' : ''}`}>
                  <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
                  {label === 'Interviews' && dashboard?.upcoming_interviews ? <small>{dashboard.upcoming_interviews}</small> : null}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="upgrade-card"><span className="upgrade-spark"><PanelsTopLeft size={16} /></span><b>Recruitment pipeline</b><p>Review applications and move each candidate through the hiring stages.</p><button onClick={() => setSection('Pipeline')}>Open pipeline <ArrowRight size={14} /></button></div>
          <div className="user-card"><div className="avatar avatar-lavender">{initials(currentUser?.name || 'Recruiter')}</div><div><b>{currentUser?.name || 'Recruiter'}</b><span>{currentUser?.email || 'Talent account'}</span></div><button className="icon-btn" onClick={signOut} title="Sign out" aria-label="Sign out"><LogOut size={17} /></button></div>
        </div>
      </aside>
      {mobileNav && <button className="nav-backdrop" onClick={() => setMobileNav(false)} aria-label="Close navigation" />}

      <main className="main-panel">
        <header className="topbar">
          <button className="icon-btn menu-toggle" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={20} /></button>
          <div className="breadcrumbs"><span>Workspace</span><ChevronRight size={14} /><b>{section}</b></div>
          <div className="top-actions">
            <div className="top-search"><Search size={16} /><input ref={searchRef} aria-label="Search candidates, jobs, and applications" placeholder="Search candidates, jobs, applications..." value={search} onChange={(e) => setSearch(e.target.value)} /><kbd>⌘ K</kbd></div>
            <div className="avatar avatar-lavender top-avatar" title={`${currentUser?.name || 'Recruiter'} · ${currentUser?.email || ''}`} aria-label={`Signed in as ${currentUser?.name || 'Recruiter'}`}>{initials(currentUser?.name || 'Recruiter')}</div>
          </div>
        </header>
        <div className="content-area">
          {error && <div className="error-banner"><span>{error}</span><button onClick={() => void loadData()}>Retry</button><button className="icon-btn" onClick={() => setError('')} aria-label="Dismiss"><X size={15} /></button></div>}
          {loading && !dashboard ? <div className="loading-state"><LoaderCircle className="spin" /> Connecting to your workspace…</div> : null}
          {!loading || dashboard ? <Suspense fallback={<div className="loading-state">Loading workspace…</div>}><SectionContent
            section={section} dashboard={dashboard} candidates={filteredCandidates} candidatesAll={candidates} jobs={filteredJobs}
            applications={filteredApplications} applicationsAll={applications} interviews={interviews} questions={questions} templates={templates} jobsAll={jobs} emailDrafts={emailDrafts}
            screenings={screenings} onAdd={() => setShowForm(true)} onReload={() => void loadData()}
            onNotice={setNotice} onSelectCandidate={setSelectedCandidate} onSelectJob={setSelectedJob} onNavigate={setSection}
            onAi={async (prompt) => { setAiBusy(true); setAiAnswer(''); setAiError(''); try { const r = await workspaceService.ask(prompt); setAiAnswer(r.data.answer) } catch (e) { setAiError(friendlyError(e)) } finally { setAiBusy(false) } }}
            aiPrompt={aiPrompt} setAiPrompt={setAiPrompt} aiAnswer={aiAnswer} aiError={aiError} aiBusy={aiBusy}
          /></Suspense> : null}
        </div>
      </main>
      {(showForm || selectedCandidate || selectedJob) && <Suspense fallback={<div className="loading-state">Loading form…</div>}>
        {showForm && <CreateDialog section={section} candidates={candidates} jobs={jobs} applications={applications} onClose={() => setShowForm(false)} onSuccess={success} />}
        {selectedCandidate && <CandidateDialog key={selectedCandidate.id} candidate={selectedCandidate} applications={applications.filter((a) => a.candidate_id === selectedCandidate.id)} onClose={() => setSelectedCandidate(null)} onNotice={setNotice} onUpdate={loadData} />}
        {selectedJob && <JobDialog job={selectedJob} onClose={() => setSelectedJob(null)} onReload={loadData} onNotice={setNotice} />}
      </Suspense>}
      {notice && <div className="toast"><Check size={17} />{notice}</div>}
    </div>
  )
}

export default App
