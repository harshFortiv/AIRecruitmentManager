import { useEffect, useState, type FormEvent } from 'react'
import { ArrowRight, LoaderCircle, Sparkles, Users } from 'lucide-react'
import { friendlyError } from '../services/api'
import { authService } from '../services/recruitment'
import fortivLogo from '../assets/fortiv-logo.png'

type AuthMode = 'login' | 'setup' | 'register'

export function Login({ onLogin, notice = '' }: { onLogin: (email: string, password: string, name: string, mode: AuthMode) => Promise<void>; notice?: string }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [mode, setMode] = useState<AuthMode | null>(null)
  const [registrationEnabled, setRegistrationEnabled] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    authService.setupStatus()
      .then((r) => {
        setRegistrationEnabled(Boolean(r.data.registration_enabled))
        setMode(r.data.setup_required ? 'setup' : 'login')
      })
      .catch((e) => setError(friendlyError(e)))
  }, [])
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError('')
    if (!mode) return
    try { await onLogin(email, password, name, mode) } catch (e) { setError(friendlyError(e)) } finally { setBusy(false) }
  }
  const isAccountForm = mode === 'setup' || mode === 'register'
  return (
    <div className="login-page">
      <div className="login-art">
        <div className="brand login-brand"><img className="brand-logo" src={fortivLogo} alt="Fortiv Solutions" /></div>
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
          <div className="login-welcome"><div className="login-icon"><Users size={20} /></div><span>{mode === 'login' ? 'WELCOME BACK' : 'JOIN THE WORKSPACE'}</span></div>
          <h2>{mode === 'setup' ? 'Set up your workspace' : mode === 'register' ? 'Create your account' : 'Sign in to your workspace'}</h2>
          <p>{mode === 'setup' ? 'Create the first recruiter account for this workspace.' : mode === 'register' ? 'Create a recruiter account to access your talent hub.' : 'Enter your details to access your talent hub.'}</p>
          {notice && <div className="session-notice" role="status">{notice}</div>}
          {error && <div className="form-error">{error}</div>}
          {isAccountForm && <label>Your name<input autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} minLength={2} required /></label>}
          <label>Email address<input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label>Password<input type="password" autoComplete={isAccountForm ? 'new-password' : 'current-password'} value={password} onChange={(e) => setPassword(e.target.value)} minLength={isAccountForm ? 12 : undefined} required /></label>
          <button className="primary-btn login-submit" disabled={busy || mode === null}>{busy ? <LoaderCircle size={17} className="spin" /> : null} {mode === 'setup' ? 'Create workspace' : mode === 'register' ? 'Create account' : 'Sign in'} <ArrowRight size={17} /></button>
          {mode === 'login' && registrationEnabled && <button type="button" className="auth-switch" onClick={() => { setMode('register'); setError('') }}>New to Fortiv? <b>Create an account</b></button>}
          {mode === 'register' && <button type="button" className="auth-switch" onClick={() => { setMode('login'); setError('') }}>Already have an account? <b>Sign in</b></button>}
          {isAccountForm && <div className="demo-hint"><Sparkles size={15} /> Your account will be stored in this workspace database.</div>}
        </form>
        <div className="login-copyright">© 2026 Fortiv Solutions <span>•</span> Internal use only</div>
      </div>
    </div>
  )
}
