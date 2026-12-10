import { ChevronLeft, ChevronRight, FileText } from 'lucide-react'

export function SkillPills({ skills }: { skills: string[] }) {
  if (!skills?.length) return <span className="neutral-text">No skills added</span>
  return <div className="skill-pills">{skills.slice(0, 3).map((skill) => <span key={skill}>{skill}</span>)}{skills.length > 3 && <span className="skill-more">+{skills.length - 3}</span>}</div>
}
export function EmptyState({ label }: { label: string }) { return <div className="empty-state"><div><FileText size={20} /></div><p>{label}</p></div> }
export function TableFoot({ label, total }: { label: string; total: number }) { return <div className="table-foot"><span>Showing <b>{total ? 1 : 0}?{total}</b> of <b>{total}</b> {label}</span><div><button className="pager-btn" disabled><ChevronLeft size={15} /></button><button className="pager-btn" disabled><ChevronRight size={15} /></button></div></div> }
