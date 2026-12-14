import { useMemo, useState } from 'react'
import {
  Activity, BriefcaseBusiness, CalendarDays, Clock3, FileText, LoaderCircle,
  MessageSquareText, Sparkles, Users,
} from 'lucide-react'
import type { Application, Candidate, Interview, Job, Screening } from '../types'
import { APPLICATION_STAGES, applicationStageLabel } from '../types'
import { applicationService } from '../services/recruitment'
import { formatDate, friendlyError, initials } from '../services/api'
import { EmptyState } from './common/RecruitmentCommon'

type CandidateActionProps = {
  candidates: Candidate[]
  onSelectCandidate: (candidate: Candidate) => void
}

type ActivitySources = {
  applications: Application[]
  screenings: Screening[]
  interviews: Interview[]
}

export function PipelineBoard({ applications, candidates, onSelectCandidate, onNotice, onReload }: CandidateActionProps & Pick<ActivitySources, 'applications'> & { onNotice: (message: string) => void; onReload: () => void }) {
  const [savingId, setSavingId] = useState<number | null>(null)
  const candidateById = useMemo(() => new Map(candidates.map((candidate) => [candidate.id, candidate])), [candidates])

  const changeStage = async (application: Application, nextStatus: string) => {
    if (nextStatus === application.status) return
    const action = nextStatus === 'Rejected' ? 'reject' : nextStatus === 'Hired' ? 'mark as hired' : ''
    if (action && !window.confirm(`${action[0].toUpperCase()}${action.slice(1)} ${application.candidate.name} for ${application.job.title}?`)) return
    setSavingId(application.id)
    try {
      await applicationService.update(application.id, { status: nextStatus })
      onNotice(`Application moved to ${applicationStageLabel(nextStatus).toLowerCase()}.`)
      await onReload()
    } catch (error) {
      onNotice(friendlyError(error))
    } finally {
      setSavingId(null)
    }
  }

  return <div className="pipeline-page">
    <div className="pipeline-board" aria-label="Recruitment pipeline by application stage">
      {APPLICATION_STAGES.map((stage) => {
        const stageApplications = applications.filter((application) => application.status === stage.value)
        return <section className="pipeline-column" key={stage.value} aria-label={`${stage.label}: ${stageApplications.length} applications`}>
          <div className="pipeline-column-head">
            <div><h2>{stage.label}</h2><span>{stageApplications.length} {stageApplications.length === 1 ? 'application' : 'applications'}</span></div>
            <span className={`pipeline-count stage-${stage.value.toLowerCase()}`}>{stageApplications.length}</span>
          </div>
          <div className="pipeline-column-body">
            {stageApplications.map((application) => {
              const candidate = candidateById.get(application.candidate_id)
              return <article className="pipeline-card" key={application.id}>
                <div className="pipeline-card-top">
                  <div className={`avatar avatar-${application.candidate_id % 4}`}>{initials(application.candidate.name)}</div>
                  {application.latest_screening && <span className="match-pill">{application.latest_screening.score}% match</span>}
                </div>
                <button className="pipeline-candidate-link" onClick={() => candidate && onSelectCandidate(candidate)} disabled={!candidate}>
                  {application.candidate.name}
                </button>
                <p className="pipeline-job">{application.job.title}</p>
                <div className="pipeline-card-meta"><span><CalendarDays size={13} />{formatDate(application.applied_at)}</span></div>
                {application.notes && <p className="pipeline-note">{application.notes}</p>}
                <label className="pipeline-stage-control">Move to
                  <select value={application.status} disabled={savingId === application.id} onChange={(event) => void changeStage(application, event.target.value)}>
                    {APPLICATION_STAGES.map((option) => <option value={option.value} key={option.value}>{option.label}</option>)}
                  </select>
                </label>
                {savingId === application.id && <span className="pipeline-saving"><LoaderCircle size={13} className="spin" /> Saving stage…</span>}
              </article>
            })}
            {!stageApplications.length && <div className="pipeline-column-empty">No applications</div>}
          </div>
        </section>
      })}
    </div>
    <p className="workflow-disclaimer">Stage changes are saved to the application record and status history. Screening scores never move candidates automatically.</p>
  </div>
}

type ActivityItem = {
  id: string
  at: string
  kind: 'candidate' | 'application' | 'stage' | 'screening' | 'document' | 'feedback'
  title: string
  detail: string
  candidateId?: number
}

const activityIcons = {
  candidate: Users,
  application: BriefcaseBusiness,
  stage: Activity,
  screening: Sparkles,
  document: FileText,
  feedback: MessageSquareText,
}

function activityTimestamp(value: string) {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '' : date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export function ActivityFeed({ candidates, applications, screenings, interviews, onSelectCandidate, limit }: CandidateActionProps & ActivitySources & { limit?: number }) {
  const items = useMemo(() => {
    const activity: ActivityItem[] = []
    for (const candidate of candidates) {
      if (candidate.created_at) activity.push({
        id: `candidate-${candidate.id}`,
        at: candidate.created_at,
        kind: 'candidate',
        title: 'Candidate added',
        detail: `${candidate.name}${candidate.title ? ` · ${candidate.title}` : ''}`,
        candidateId: candidate.id,
      })
      for (const document of candidate.documents ?? []) activity.push({
        id: `document-${document.id}`,
        at: document.uploaded_at,
        kind: 'document',
        title: 'Supporting document uploaded',
        detail: `${document.filename} · ${candidate.name}`,
        candidateId: candidate.id,
      })
    }
    for (const application of applications) {
      activity.push({
        id: `application-${application.id}`,
        at: application.applied_at,
        kind: 'application',
        title: 'Application received',
        detail: `${application.candidate.name} · ${application.job.title}`,
        candidateId: application.candidate_id,
      })
      for (const event of application.status_history ?? []) {
        if (event.note === 'Application created') continue
        activity.push({
          id: `stage-${application.id}-${event.id ?? event.changed_at}`,
          at: event.changed_at,
          kind: 'stage',
          title: `Application moved to ${applicationStageLabel(event.status)}`,
          detail: `${application.candidate.name} · ${application.job.title}${event.note ? ` · ${event.note}` : ''}`,
          candidateId: application.candidate_id,
        })
      }
    }
    for (const screening of screenings) {
      if (!screening.created_at) continue
      activity.push({
        id: `screening-${screening.id}`,
        at: screening.created_at,
        kind: 'screening',
        title: 'Screening result saved',
        detail: `${screening.candidate} · ${screening.job} · ${screening.score}% match`,
        candidateId: screening.candidate_id,
      })
    }
    for (const interview of interviews) {
      for (const feedback of interview.feedback ?? []) {
        if (!feedback.created_at) continue
        activity.push({
          id: `feedback-${interview.id}-${feedback.id ?? feedback.created_at}`,
          at: feedback.created_at,
          kind: 'feedback',
          title: 'Interview feedback recorded',
          detail: `${interview.candidate} · ${interview.job} · ${feedback.rating}/5`,
          candidateId: interview.candidate_id,
        })
      }
    }
    return activity
      .filter((item) => item.at && !Number.isNaN(new Date(item.at).getTime()))
      .sort((left, right) => new Date(right.at).getTime() - new Date(left.at).getTime())
  }, [applications, candidates, interviews, screenings])
  const displayedItems = limit ? items.slice(0, limit) : items

  if (!displayedItems.length) return <EmptyState label="No persisted recruitment activity is available yet." />
  return <div className="activity-feed">
    {displayedItems.map((item) => {
      const Icon = activityIcons[item.kind]
      return <article className="activity-item" key={item.id}>
        <div className={`activity-icon activity-${item.kind}`}><Icon size={16} /></div>
        <div className="activity-copy">
          <b>{item.title}</b><p>{item.detail}</p>
          <time dateTime={item.at}><Clock3 size={12} />{activityTimestamp(item.at)}</time>
        </div>
        {item.candidateId && <button className="text-link" onClick={() => {
          const candidate = candidates.find((person) => person.id === item.candidateId)
          if (candidate) onSelectCandidate(candidate)
        }}>View profile</button>}
      </article>
    })}
  </div>
}

export function JobOverview({ jobs, applications, onSelectJob }: { jobs: Job[]; applications: Application[]; onSelectJob: (job: Job) => void }) {
  const roles = [...jobs]
    .map((job) => ({ job, rows: applications.filter((application) => application.job_id === job.id) }))
    .sort((left, right) => Number(right.job.status === 'Open') - Number(left.job.status === 'Open') || right.rows.length - left.rows.length || left.job.title.localeCompare(right.job.title))
    .slice(0, 6)

  if (!roles.length) return <EmptyState label="Create a job opening to see recruitment progress by role." />
  return <div className="job-overview-list">
    {roles.map(({ job, rows }) => {
      const shortlisted = rows.filter((item) => item.status === 'Shortlisted').length
      const interviewing = rows.filter((item) => item.status === 'Interview').length
      const selected = rows.filter((item) => item.status === 'Offer').length
      const hired = rows.filter((item) => item.status === 'Hired').length
      return <button className="job-overview-row" key={job.id} onClick={() => onSelectJob(job)}>
        <span className="job-overview-icon"><BriefcaseBusiness size={17} /></span>
        <span className="job-overview-main"><b>{job.title}</b><small>{job.department} · {job.location} · {job.vacancies} {job.vacancies === 1 ? 'vacancy' : 'vacancies'}</small></span>
        <span className="job-overview-count"><b>{rows.length}</b><small>applicants</small></span>
        <span className="job-overview-stages"><small>{shortlisted} shortlisted</small><small>{interviewing} interviewing</small><small>{selected} selected/offers</small><small>{hired} hired</small></span>
        <span className={`status-badge ${job.status === 'Open' ? 'status-open' : 'status-closed'}`}><i />{job.status}</span>
      </button>
    })}
  </div>
}
