import { useState, type FormEvent } from 'react'
import { ArrowRight, LoaderCircle, Users } from 'lucide-react'
import { friendlyError } from '../services/api'
import fortivLogo from '../assets/fortiv-logo.png'

type LoginProps = { onLogin: (email: string, password: string) => Promise<void>; notice?: string }

export function Login({ onLogin, notice = '' }: LoginProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [accountNotice, setAccountNotice] = useState(false)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try { await onLogin(email, password) }
    catch (e) { setError(friendlyError(e)) }
    finally { setBusy(false) }
  }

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
          <div className="login-welcome"><div className="login-icon"><Users size={20} /></div><span>WELCOME BACK</span></div>
          <h2>Sign in to your workspace</h2>
          <p>Use your Fortiv recruitment account to access the talent workspace.</p>
          {notice && <div className="session-notice" role="status">{notice}</div>}
          {error && <div className="form-error">{error}</div>}
          <label>Email address<input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label>Password<input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
          <button className="primary-btn login-submit" disabled={busy}>{busy ? <LoaderCircle size={17} className="spin" /> : null} Sign in <ArrowRight size={17} /></button>
          <button className="auth-switch" type="button" onClick={() => setAccountNotice(true)}>Need an account? <b>Create account</b></button>
          {accountNotice && <div className="session-notice" role="status">Self-service sign-up is disabled. Contact an administrator to request an account.</div>}
          <div className="demo-hint">Your account is managed securely by Supabase Auth. Contact an administrator if you need access.</div>
        </form>
        <div className="login-copyright">© 2026 Fortiv Solutions <span>•</span> Internal use only</div>
      </div>
    </div>
  )
}
