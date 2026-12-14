import { useEffect, useRef, useState, type FormEvent } from 'react'
import { BriefcaseBusiness, Download, LoaderCircle, Mail, Plus, Sparkles, Upload, X } from 'lucide-react'
import { formatDate, friendlyError, initials } from '../../services/api'
import { candidateService, jobService, questionService, recordService } from '../../services/recruitment'
import { APPLICATION_STAGES, applicationStageLabel } from '../../types'
import type { Application, Candidate, CandidateDocument, Job, Section } from '../../types'
import { SkillPills } from '../common/RecruitmentCommon'

export function CreateDialog({ section, candidates, jobs, applications, onClose, onSuccess }: { section: Section; candidates: Candidate[]; jobs: Job[]; applications: Application[]; onClose: () => void; onSuccess: (message: string) => void }) {
  const [busy, setBusy] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')
  const [uploadProgress, setUploadProgress] = useState(0)
  const [resumeFile, setResumeFile] = useState<File | null>(null)
  const [parsedResume, setParsedResume] = useState(false)
  const [generationJob, setGenerationJob] = useState('')
  const [generatedQuestions, setGeneratedQuestions] = useState<{ text: string; expected_answer: string; evaluation_criteria: string }[]>([])
  const formRef = useRef<HTMLFormElement>(null)
  const formConfigs: Partial<Record<Section, { title: string; endpoint: string; fields: { name: string; label: string; type?: string; options?: string[]; placeholder?: string; min?: string; step?: string; defaultValue?: string }[] }>> = {
    Candidates: { title: 'Add a candidate', endpoint: '/candidates', fields: [{ name: 'name', label: 'Full name', placeholder: 'e.g. Alex Morgan' }, { name: 'email', label: 'Email address', type: 'email' }, { name: 'phone', label: 'Phone number' }, { name: 'title', label: 'Current role' }, { name: 'location', label: 'Location' }, { name: 'experience', label: 'Years of experience', type: 'number' }, { name: 'skills', label: 'Skills (comma separated)', placeholder: 'React, TypeScript, CSS' }, { name: 'education', label: 'Education', type: 'textarea' }, { name: 'experience_summary', label: 'Experience summary', type: 'textarea' }] },
    Jobs: { title: 'Create a job opening', endpoint: '/jobs', fields: [{ name: 'title', label: 'Job title' }, { name: 'department', label: 'Department' }, { name: 'location', label: 'Location' }, { name: 'type', label: 'Employment type', options: ['Full-time', 'Part-time', 'Contract', 'Internship'] }, { name: 'experience_min', label: 'Minimum years of experience', type: 'number' }, { name: 'vacancies', label: 'Number of vacancies', type: 'number', min: '1', step: '1', defaultValue: '1' }, { name: 'status', label: 'Status', options: ['Open', 'On hold', 'Closed'], defaultValue: 'Open' }, { name: 'skills', label: 'Required skills (comma separated)' }, { name: 'qualifications', label: 'Required qualifications', type: 'textarea' }, { name: 'description', label: 'Job description', type: 'textarea' }] },
    'Question bank': { title: 'Add an interview question', endpoint: '/questions', fields: [{ name: 'text', label: 'Question', type: 'textarea' }, { name: 'category', label: 'Category', options: ['Technical', 'Behavioral', 'HR'] }, { name: 'role', label: 'Role', placeholder: 'e.g. Frontend Engineer' }, { name: 'difficulty', label: 'Difficulty', options: ['Easy', 'Medium', 'Hard'] }, { name: 'expected_answer', label: 'Expected answer', type: 'textarea' }, { name: 'evaluation_criteria', label: 'Evaluation criteria', type: 'textarea' }] },
    'Email templates': { title: 'Create an email template', endpoint: '/email-templates', fields: [{ name: 'name', label: 'Template name' }, { name: 'category', label: 'Category', options: ['Acknowledgement', 'Interview', 'Follow-up', 'Offer', 'Rejection', 'General'] }, { name: 'subject', label: 'Subject line' }, { name: 'body', label: 'Email body', type: 'textarea' }] },
    Applications: { title: 'Add an application', endpoint: '/applications', fields: [{ name: 'candidate_id', label: 'Candidate', options: candidates.map((c) => `${c.id}|${c.name}`) }, { name: 'job_id', label: 'Job opening', options: jobs.map((j) => `${j.id}|${j.title}`) }, { name: 'status', label: 'Stage', options: APPLICATION_STAGES.map((stage) => `${stage.value}|${stage.label}`) }, { name: 'notes', label: 'Recruiter notes', type: 'textarea' }] },
    Interviews: { title: 'Schedule an interview', endpoint: '/interviews', fields: [{ name: 'application_id', label: 'Candidate and job application', options: applications.map((a) => `${a.id}|${a.candidate.name} — ${a.job.title}`) }, { name: 'interviewer', label: 'Interviewer' }, { name: 'scheduled_at', label: 'Date and time', type: 'datetime-local' }, { name: 'meeting_url', label: 'Meeting link (optional)' }, { name: 'notes', label: 'Interview notes', type: 'textarea' }] },
    'AI Screening': { title: 'Run a CV screening', endpoint: '', fields: [] },
  }
  const config = formConfigs[section]
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!config) return
    const form = new FormData(event.currentTarget)
    const body: Record<string, unknown> = {}
    config.fields.forEach((field) => {
      const value = String(form.get(field.name) || '').trim()
      if (field.name === 'skills') body.skills = value.split(',').map((skill) => skill.trim()).filter(Boolean)
      else if (['experience', 'experience_min', 'vacancies', 'candidate_id', 'job_id', 'application_id'].includes(field.name)) body[field.name] = Number(value || 0)
      else body[field.name] = value
    })
    setBusy(true); setError('')
    try {
      if (section === 'Candidates' && resumeFile) {
        const upload = new FormData()
        upload.append('candidate', JSON.stringify(body))
        upload.append('file', resumeFile)
        await candidateService.createFromResume(upload, (event) => { if (event.total) setUploadProgress(Math.round((event.loaded * 100) / event.total)) })
      } else {
        await recordService.create(config.endpoint, body)
      }
      onSuccess(`${config.title.replace(/^(Add|Create|Schedule) (a |an )?/, '')} saved successfully.`)
    }
    catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  const parseResume = async () => {
    if (!resumeFile || !formRef.current) return
    const upload = new FormData(); upload.append('file', resumeFile)
    setBusy(true); setError('')
    try {
      const { data } = await candidateService.parseResume(upload, (event) => { if (event.total) setUploadProgress(Math.round((event.loaded * 100) / event.total)) })
      for (const key of ['name', 'email', 'phone', 'experience', 'education', 'experience_summary']) {
        const control = formRef.current.elements.namedItem(key)
        if (control instanceof HTMLInputElement || control instanceof HTMLTextAreaElement) {
          if (data[key]) control.value = String(data[key])
        }
      }
      const skillsControl = formRef.current.elements.namedItem('skills')
      if (skillsControl instanceof HTMLInputElement && data.skills?.length) skillsControl.value = data.skills.join(', ')
      setParsedResume(true)
    } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  const generateQuestions = async () => {
    if (!formRef.current) return
    const form = new FormData(formRef.current)
    if (!generationJob) { setError('Select a job opening to generate job-specific questions.'); return }
    const category = String(form.get('category') || 'Technical')
    const difficulty = String(form.get('difficulty') || 'Medium')
    setGenerating(true); setError('')
    try {
      const result = await jobService.generateQuestions(Number(generationJob), { category, difficulty, count: 3 })
      setGeneratedQuestions(result.data.questions)
    } catch (e) { setError(friendlyError(e)) } finally { setGenerating(false) }
  }
  const saveGeneratedQuestions = async () => {
    if (!formRef.current || !generatedQuestions.length) return
    const values = new FormData(formRef.current)
    const role = jobs.find((job) => String(job.id) === generationJob)?.title || ''
    const category = String(values.get('category') || 'Technical')
    const difficulty = String(values.get('difficulty') || 'Medium')
    setBusy(true); setError('')
    try {
      await questionService.createBatch({ questions: generatedQuestions.map((question) => ({ ...question, role, category, difficulty })) })
      onSuccess(`${generatedQuestions.length} approved questions saved.`)
    } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  if (!config) return null
  const optionalFields = ['email', 'phone', 'title', 'location', 'experience', 'skills', 'education', 'experience_summary', 'department', 'description', 'qualifications', 'meeting_url', 'notes', 'expected_answer', 'evaluation_criteria', 'role']
  return <div className="modal-backdrop" onClick={onClose}><form ref={formRef} className="modal-card create-modal" onClick={(e) => e.stopPropagation()} onSubmit={(e) => void submit(e)}><div className="modal-head"><div><span className="eyebrow">FORTIV WORKSPACE</span><h2>{config.title}</h2></div><button type="button" className="icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button></div>{error && <div className="form-error">{error}</div>}
    {section === 'Candidates' && <div className="resume-form-upload form-wide"><label>Resume (PDF/DOCX)<input type="file" accept=".pdf,.docx" onChange={(e) => { setResumeFile(e.target.files?.[0] || null); setParsedResume(false) }} /></label><button type="button" className="outline-btn" onClick={() => void parseResume()} disabled={!resumeFile || busy}>{busy ? <LoaderCircle size={14} className="spin" /> : <Sparkles size={14} />} Extract details from CV</button>{parsedResume && <span className="muted">Resume details extracted. Review and edit before saving.</span>}{busy && resumeFile && <progress max="100" value={uploadProgress} aria-label="Resume upload progress" />}</div>}
    {section === 'Question bank' && <div className="generated-question-tools form-wide"><label>Generate from job<select value={generationJob} onChange={(e) => setGenerationJob(e.target.value)}><option value="">Select a job…</option>{jobs.map((job) => <option value={job.id} key={job.id}>{job.title}</option>)}</select></label><button type="button" className="outline-btn" onClick={() => void generateQuestions()} disabled={generating || busy || !jobs.length}>{generating ? <LoaderCircle size={14} className="spin" /> : <Sparkles size={14} />} Generate from job description</button></div>}
    <div className="form-grid">{config.fields.map((field) => <label key={field.name} className={field.type === 'textarea' || field.name === 'skills' ? 'form-wide' : ''}>{field.label}{field.type === 'textarea' ? <textarea name={field.name} placeholder={field.placeholder} rows={3} required={!optionalFields.includes(field.name)} /> : field.options ? <select name={field.name} required={!optionalFields.includes(field.name)} defaultValue={field.defaultValue || ''}><option value="" disabled>Select {field.label.toLowerCase()}…</option>{field.options.map((o) => { const [value, ...label] = o.split('|'); return <option key={o} value={value}>{label.length ? label.join('|') : o}</option> })}</select> : <input name={field.name} type={field.type || 'text'} placeholder={field.placeholder} min={field.min || (field.type === 'number' ? '0' : undefined)} step={field.step || (field.type === 'number' ? '0.5' : undefined)} defaultValue={field.defaultValue} required={!optionalFields.includes(field.name)} />}</label>)}</div>
    {generatedQuestions.length > 0 && <div className="generated-question-review form-wide"><h3>Review generated questions</h3>{generatedQuestions.map((question, index) => <article key={`${index}-${question.text}`}><b>{index + 1}. {question.text}</b><p><strong>Expected answer:</strong> {question.expected_answer || 'Not provided'}</p><p><strong>Evaluation criteria:</strong> {question.evaluation_criteria || 'Not provided'}</p></article>)}<button type="button" className="primary-btn" onClick={() => void saveGeneratedQuestions()} disabled={busy}>Approve and save questions</button></div>}
    <div className="modal-actions"><button type="button" className="outline-btn" onClick={onClose}>Cancel</button><button className="primary-btn" disabled={busy}>{busy && <LoaderCircle size={16} className="spin" />}<Plus size={16} /> Save</button></div></form></div>
}


export function CandidateDialog({ candidate, applications, onClose, onNotice, onUpdate }: { candidate: Candidate; applications: Application[]; onClose: () => void; onNotice: (message: string) => void; onUpdate: () => Promise<void> }) {
  const [profile, setProfile] = useState(candidate)
  const [uploading, setUploading] = useState(false)
  const [downloadingResume, setDownloadingResume] = useState(false)
  const [documentProgress, setDocumentProgress] = useState(0)
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  useEffect(() => { candidateService.get(candidate.id).then((r) => setProfile(r.data)).catch(() => onNotice('Could not load the full candidate profile.')) }, [candidate.id, onNotice])
  const upload = async (file?: File) => {
    if (!file) return
    if (!/\.(pdf|docx)$/i.test(file.name)) { onNotice('Upload a PDF or DOCX resume.'); return }
    const data = new FormData(); data.append('file', file); setUploading(true)
    try { await candidateService.uploadResume(candidate.id, data, (event) => { if (event.total) setDocumentProgress(Math.round(event.loaded * 100 / event.total)) }); const result = await candidateService.get(candidate.id); setProfile(result.data); onNotice('Resume uploaded and parsed successfully.'); await onUpdate() }
    catch (e) { onNotice(friendlyError(e)) } finally { setUploading(false) }
  }
  const downloadResume = async () => {
    if (!profile.resume_path) return
    const preview = window.open('about:blank', '_blank')
    if (!preview) { onNotice('Allow pop-ups to view the secured resume.'); return }
    preview.opener = null
    setDownloadingResume(true)
    try {
      const response = await candidateService.downloadResume(profile.id)
      const blob = response.data as Blob
      const contentType = String(response.headers['content-type'] || blob.type)
      if (contentType.includes('application/json')) {
        const payload = JSON.parse(await blob.text()) as { url?: string }
        if (!payload.url) throw new Error('Secure resume link was not returned.')
        preview.location.replace(payload.url)
      } else {
        const objectUrl = URL.createObjectURL(blob)
        preview.location.replace(objectUrl)
        window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000)
      }
    } catch (e) {
      preview.close()
      onNotice(friendlyError(e))
    } finally { setDownloadingResume(false) }
  }
  const uploadDocuments = async (files: FileList | null) => {
    if (!files?.length) return
    const data = new FormData()
    Array.from(files).forEach((file) => data.append('files', file))
    setUploading(true); setDocumentProgress(0)
    try {
      const { data: updated } = await candidateService.uploadDocuments(profile.id, data, (event) => { if (event.total) setDocumentProgress(Math.round(event.loaded * 100 / event.total)) })
      setProfile(updated); onNotice('Supporting documents uploaded.'); await onUpdate()
    } catch (e) { onNotice(friendlyError(e)) } finally { setUploading(false) }
  }
  const downloadDocument = async (document: CandidateDocument) => {
    try {
      const response = await candidateService.downloadDocument(document.id)
      const url = URL.createObjectURL(response.data)
      const anchor = window.document.createElement('a')
      anchor.href = url; anchor.download = document.filename; anchor.click()
      URL.revokeObjectURL(url)
    } catch (e) { onNotice(friendlyError(e)) }
  }
  const deleteDocument = async (document: CandidateDocument) => {
    if (!window.confirm(`Delete ${document.filename}?`)) return
    try {
      const { data } = await candidateService.deleteDocument(document.id)
      setProfile((current) => ({ ...current, documents: data.documents || current.documents?.filter((item) => item.id !== document.id) }))
      onNotice('Supporting document deleted.')
      await onUpdate()
    } catch (e) { onNotice(friendlyError(e)) }
  }
  const deleteCandidate = async () => {
    if (!window.confirm(`Delete ${profile.name} and all associated applications? This cannot be undone.`)) return
    try { await candidateService.delete(profile.id); onNotice('Candidate deleted.'); onClose(); await onUpdate() }
    catch (e) { onNotice(friendlyError(e)) }
  }
  const saveProfile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const updated = {
      name: String(form.get('name') || '').trim(), email: String(form.get('email') || '').trim(),
      phone: String(form.get('phone') || '').trim(), title: String(form.get('title') || '').trim(),
      location: String(form.get('location') || '').trim(), experience: Number(form.get('experience') || 0),
      skills: String(form.get('skills') || '').split(',').map((skill) => skill.trim()).filter(Boolean),
      education: String(form.get('education') || '').trim(),
      experience_summary: String(form.get('experience_summary') || '').trim(),
    }
    setSaving(true)
    try { const result = await candidateService.update(profile.id, updated); setProfile({ ...profile, ...result.data }); setEditing(false); onNotice('Candidate profile updated.'); await onUpdate() }
    catch (e) { onNotice(friendlyError(e)) } finally { setSaving(false) }
  }
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card candidate-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head"><span className="eyebrow">CANDIDATE PROFILE</span><button className="icon-btn" onClick={onClose}><X size={18} /></button></div>
        <div className="profile-header"><div className="avatar avatar-large avatar-lavender">{initials(profile.name)}</div><div><h2>{profile.name}</h2><p>{profile.title || 'Candidate'} · {profile.location || 'Location not set'}</p></div><button className="outline-btn profile-edit-btn" onClick={() => setEditing(!editing)}>{editing ? 'Cancel' : 'Edit profile'}</button></div>
        {editing && <form className="form-grid profile-edit-form" onSubmit={(e) => void saveProfile(e)}>
          <label>Full name<input name="name" defaultValue={profile.name} required /></label><label>Email<input name="email" type="email" defaultValue={profile.email} /></label>
          <label>Phone<input name="phone" defaultValue={profile.phone} /></label><label>Current role<input name="title" defaultValue={profile.title} /></label>
          <label>Location<input name="location" defaultValue={profile.location} /></label><label>Experience (years)<input name="experience" type="number" min="0" step="0.5" defaultValue={profile.experience || ''} /></label>
          <label className="form-wide">Skills (comma separated)<input name="skills" defaultValue={profile.skills.join(', ')} /></label>
          <label className="form-wide">Education<textarea name="education" rows={2} defaultValue={profile.education || ''} /></label>
          <label className="form-wide">Experience summary<textarea name="experience_summary" rows={3} defaultValue={profile.experience_summary || ''} /></label>
          <div className="form-wide modal-actions"><button type="submit" className="primary-btn" disabled={saving}>{saving && <LoaderCircle size={15} className="spin" />}Save changes</button></div>
        </form>}
        <div className="profile-contact"><span><Mail size={15} />{profile.email || 'No email provided'}</span><span><BriefcaseBusiness size={15} />{profile.experience > 0 ? `${profile.experience} years experience` : 'Experience not recorded'}</span></div>
        <div className="profile-section"><h3>Skills</h3><SkillPills skills={profile.skills} /></div>
        {(profile.education || profile.experience_summary) && <div className="profile-section"><h3>Education & experience</h3>{profile.education && <p>{profile.education}</p>}{profile.experience_summary && <p>{profile.experience_summary}</p>}</div>}
        <div className="profile-section"><div className="profile-section-head"><h3>Resume</h3><div className="profile-action-group">{profile.resume_path && <button className="outline-btn" onClick={() => void downloadResume()} disabled={downloadingResume}><Download size={15} />{downloadingResume ? 'Opening…' : 'View / download'}</button>}<label className="outline-btn upload-label"><Upload size={15} />{uploading ? 'Uploading…' : profile.resume_path ? 'Replace resume' : 'Upload CV'}<input type="file" accept=".pdf,.docx" disabled={uploading} onChange={(e) => void upload(e.target.files?.[0])} hidden /></label></div></div><p className="muted">{profile.resume_path ? 'Resume stored securely. The temporary view link expires after five minutes.' : 'PDF or DOCX · 10 MB max'}</p>
          {uploading && <progress max="100" value={documentProgress} aria-label="Upload progress" />}
          {profile.resume_text && <><h3 className="resume-insights-title">Extracted resume text</h3><pre className="resume-extract">{profile.resume_text.slice(0, 900)}{profile.resume_text.length > 900 ? '…' : ''}</pre></>}
        </div>
        <div className="profile-section"><div className="profile-section-head"><h3>Supporting documents</h3><label className="outline-btn upload-label"><Upload size={15} />Add documents<input type="file" multiple accept=".pdf,.docx,.pptx,.png,.jpg,.jpeg,.txt" disabled={uploading} onChange={(e) => void uploadDocuments(e.target.files)} hidden /></label></div>{uploading && <progress max="100" value={documentProgress} aria-label="Document upload progress" />}{profile.documents?.map((document) => <div className="profile-application" key={document.id}><span>{document.filename}</span><button className="text-link" onClick={() => void downloadDocument(document)}>Download</button><button className="text-link" onClick={() => void deleteDocument(document)}>Delete</button></div>)}{!profile.documents?.length && <p className="muted">No supporting documents uploaded.</p>}</div>
        <div className="profile-section"><h3>Application history</h3>{applications.length ? applications.map((a) => <div className="candidate-application-history" key={a.id}><div className="profile-application"><span><b>{a.job.title}</b><small>Applied {formatDate(a.applied_at)}</small></span><span className={`stage-badge stage-${a.status.toLowerCase()}`}>{applicationStageLabel(a.status)}</span></div>{a.latest_screening && <p className="candidate-application-note">Latest match: {a.latest_screening.score}% · {a.latest_screening.recommendation}</p>}{a.notes && <p className="candidate-application-note">Recruiter note: {a.notes}</p>}{a.status_history?.length ? <div className="candidate-history-events">{a.status_history.map((event) => <span key={`${event.id ?? event.status}-${event.changed_at}`}>{applicationStageLabel(event.status)} · {formatDate(event.changed_at)}</span>)}</div> : null}</div>) : <p className="muted">No applications on record yet.</p>}</div>
        <div className="modal-actions"><button className="outline-btn danger-btn" onClick={() => void deleteCandidate()}>Delete candidate</button></div>
      </div>
    </div>
  )
}


export function JobDialog({ job: initialJob, onClose, onReload, onNotice }: { job: Job; onClose: () => void; onReload: () => Promise<void>; onNotice: (message: string) => void }) {
  const [job, setJob] = useState(initialJob)
  const [applicants, setApplicants] = useState<Application[]>([])
  const [loadingApplicants, setLoadingApplicants] = useState(true)
  const [editing, setEditing] = useState(false)
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    let active = true
    jobService.get(job.id)
      .then(({ data }) => { if (active) setApplicants(data.applicants ?? []) })
      .catch((error) => { if (active) onNotice(friendlyError(error)) })
      .finally(() => { if (active) setLoadingApplicants(false) })
    return () => { active = false }
  }, [job.id, onNotice])
  const saveJob = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const payload = {
      title: String(form.get('title') || '').trim(), department: String(form.get('department') || '').trim(),
      location: String(form.get('location') || '').trim(), type: String(form.get('type') || '').trim(),
      description: String(form.get('description') || '').trim(), status: String(form.get('status') || ''),
      experience_min: Number(form.get('experience_min') || 0),
      vacancies: Number(form.get('vacancies') || 1),
      skills: String(form.get('skills') || '').split(',').map((skill) => skill.trim()).filter(Boolean),
      qualifications: String(form.get('qualifications') || '').trim(),
    }
    setSaving(true)
    try { const result = await jobService.update(job.id, payload); setJob({ ...job, ...result.data }); setEditing(false); await onReload() }
    catch (e) { onNotice(friendlyError(e)) } finally { setSaving(false) }
  }
  const deleteJob = async () => {
    if (!window.confirm(`Delete "${job.title}" and its applications? This cannot be undone.`)) return
    try { await jobService.delete(job.id); onNotice('Job and associated applications deleted.'); onClose(); await onReload() }
    catch (e) { onNotice(friendlyError(e)) }
  }
  const deactivateJob = async () => {
    if (job.status === 'Closed' || !window.confirm(`Deactivate "${job.title}"? You can reopen it later by changing its status.`)) return
    setSaving(true)
    try {
      const result = await jobService.update(job.id, { status: 'Closed' })
      setJob({ ...job, ...result.data })
      onNotice('Job opening deactivated.')
      await onReload()
    } catch (e) { onNotice(friendlyError(e)) } finally { setSaving(false) }
  }
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card candidate-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-head"><span className="eyebrow">ROLE DETAILS</span><button className="icon-btn" onClick={onClose}><X size={18} /></button></div>
        <div className="job-detail-title"><div className="job-icon job-0"><BriefcaseBusiness size={20} /></div><div><h2>{job.title}</h2><p>{job.department} · {job.location} · {job.type}</p></div><button className="outline-btn profile-edit-btn" onClick={() => setEditing(!editing)}>{editing ? 'Cancel' : 'Edit role'}</button></div>
        {editing && <form className="form-grid profile-edit-form" onSubmit={(e) => void saveJob(e)}>
          <label>Job title<input name="title" defaultValue={job.title} required /></label><label>Department<input name="department" defaultValue={job.department} /></label>
          <label>Location<input name="location" defaultValue={job.location} /></label><label>Employment type<select name="type" defaultValue={job.type}><option>Full-time</option><option>Part-time</option><option>Contract</option><option>Internship</option></select></label>
          <label>Minimum experience<input name="experience_min" type="number" min="0" step="0.5" defaultValue={job.experience_min} /></label><label>Number of vacancies<input name="vacancies" type="number" min="1" step="1" defaultValue={job.vacancies} required /></label><label>Status<select name="status" defaultValue={job.status}><option>Open</option><option>On hold</option><option>Closed</option></select></label>
          <label className="form-wide">Required skills<input name="skills" defaultValue={job.skills.join(', ')} /></label><label className="form-wide">Qualifications<textarea name="qualifications" rows={2} defaultValue={job.qualifications || ''} /></label><label className="form-wide">Description<textarea name="description" rows={3} defaultValue={job.description} /></label>
          <div className="form-wide modal-actions"><button className="primary-btn" disabled={saving}>{saving && <LoaderCircle size={15} className="spin" />}Save changes</button></div>
        </form>}
        <div className="job-detail-description">{job.description || 'No job description added.'}</div>
        <div className="profile-section"><h3>Required skills</h3><SkillPills skills={job.skills} /></div>
        <div className="profile-section"><h3>Qualifications</h3><p>{job.qualifications || 'No qualifications specified.'}</p><p>{job.experience_min}+ years experience · {job.vacancies} {job.vacancies === 1 ? 'vacancy' : 'vacancies'} · {job.status}</p><p>Created {formatDate(job.created_at)}</p></div>
        <div className="profile-section"><h3>Applicants ({applicants.length})</h3>{loadingApplicants ? <p className="muted">Loading applicants…</p> : applicants.map((a) => <div className="profile-application job-applicant-row" key={a.id}><span><b>{a.candidate.name}</b><small>{a.candidate.email || 'No email recorded'} · Applied {formatDate(a.applied_at)}</small></span><span className={`stage-badge stage-${a.status.toLowerCase()}`}>{applicationStageLabel(a.status)}</span>{a.latest_screening && <span className="match-pill">{a.latest_screening.score}% match</span>}</div>)}{!loadingApplicants && !applicants.length && <p className="muted">No applicants yet.</p>}</div>
        <div className="modal-actions">{job.status !== 'Closed' && <button className="outline-btn" disabled={saving} onClick={() => void deactivateJob()}>Deactivate opening</button>}<button className="outline-btn danger-btn" onClick={() => void deleteJob()}>Delete job</button></div>
      </div>
    </div>
  )
}
