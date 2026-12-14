import { ChevronLeft, ChevronRight, FileText } from 'lucide-react'

export function SkillPills({ skills }: { skills: string[] }) {
  if (!skills?.length) return <span className="neutral-text">No skills added</span>
  return <div className="skill-pills">{skills.slice(0, 3).map((skill) => <span key={skill}>{skill}</span>)}{skills.length > 3 && <span className="skill-more">+{skills.length - 3}</span>}</div>
}
export function EmptyState({ label }: { label: string }) { return <div className="empty-state"><div><FileText size={20} /></div><p>{label}</p></div> }
export function TableFoot({ label, total, page, pageSize, pageCount, onPageChange }: {
  label: string
  total: number
  page: number
  pageSize: number
  pageCount: number
  onPageChange: (page: number) => void
}) {
  const start = total ? (page - 1) * pageSize + 1 : 0
  const end = Math.min(page * pageSize, total)
  return <div className="table-foot"><span>Showing <b>{start}–{end}</b> of <b>{total}</b> {label}</span><div><button className="pager-btn" onClick={() => onPageChange(page - 1)} disabled={page <= 1} aria-label="Previous page"><ChevronLeft size={15} /></button><span className="pager-status">Page {page} of {pageCount}</span><button className="pager-btn" onClick={() => onPageChange(page + 1)} disabled={page >= pageCount} aria-label="Next page"><ChevronRight size={15} /></button></div></div>
}
