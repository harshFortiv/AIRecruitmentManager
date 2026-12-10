import { useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, LoaderCircle, Sparkles, Users } from 'lucide-react'
import { friendlyError } from '../services/api'
import { authService } from '../services/recruitment'

export function Login({ onLogin }: { onLogin: (email: string, password: string, name: string, setup: boolean) => Promise<void> }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [setup, setSetup] = useState<boolean | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { authService.setupStatus().then((r) => setSetup(Boolean(r.data.setup_required))).catch((e) => setError(friendlyError(e))) }, [])
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError('')
    try { await onLogin(email, password, name, Boolean(setup)) } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  return (
    <div className="login-page">
      <div className="login-art">
        <div className="brand login-brand"><div className="brand-mark"><span>F</span></div><div><strong>fortiv</strong><small>PEOPLE & TALENT</small></div></div>
        <div className="login-quote">
          <div className="quote-stars">✳</div>
          <h1>Great teams<br />start with <em>great people.</em></h1>
          <p>One thoughtful hire at a time.</p>
          <div className="art-people"><div className="art-orbit orbit-a" /><div className="art-orbit orbit-b" /><div className="art-person">F</div><div className="art-dot dot-a" /><div className="art-dot dot-b" /><div className="art-dot dot-c" /></div>
          <div className="login-foot">A little more human, by design. <span>FORTIV SOLUTIONS</span></div>
        </div>
      </div>
      <div className="login-form-wrap">
        <form className="login-form" onSubmit={(e) => void submit(e)}>
          <div className="login-welcome"><div className="login-icon"><Users size={20} /></div><span>WELCOME BACK</span></div>
          <h2>{setup ? 'Set up your workspace' : 'Sign in to your workspace'}</h2>
          <p>{setup ? 'Create the first recruiter account for this workspace.' : 'Enter your details to access your talent hub.'}</p>
          {error && <div className="form-error">{error}</div>}
          {setup && <label>Your name<input autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} minLength={2} required /></label>}
          <label>Email address<input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label>Password<input type="password" autoComplete={setup ? 'new-password' : 'current-password'} value={password} onChange={(e) => setPassword(e.target.value)} minLength={setup ? 12 : undefined} required /></label>
          <button className="primary-btn login-submit" disabled={busy || setup === null}>{busy ? <LoaderCircle size={17} className="spin" /> : null} {setup ? 'Create workspace' : 'Sign in'} <ArrowRight size={17} /></button>
          {setup && <div className="demo-hint"><Sparkles size={15} /> Your account will be stored in this workspace database.</div>}
        </form>
        <div className="login-copyright">© 2026 Fortiv Solutions <span>•</span> Internal use only</div>
      </div>
    </div>
  )
}
