import { useState, type FormEvent } from 'react'

import { ApiError } from '../../api/client'
import { useAuth } from '../../context/useAuth'

import './AuthPage.css'

type AuthMode = 'login' | 'register'

export default function AuthPage() {
  const { login, register } = useAuth()

  const [mode, setMode] = useState<AuthMode>('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  const isRegistering = mode === 'register'

  function switchMode(nextMode: AuthMode) {
    setMode(nextMode)
    setErrorMessage('')
    setPassword('')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage('')

    const normalizedEmail = email.trim().toLowerCase()

    if (isRegistering && fullName.trim().length < 2) {
      setErrorMessage('Please enter your full name.')
      return
    }

    if (password.length < 12) {
      setErrorMessage('Your password must contain at least 12 characters.')
      return
    }

    setIsSubmitting(true)

    try {
      if (isRegistering) {
        await register({
          full_name: fullName.trim(),
          email: normalizedEmail,
          password,
        })
      } else {
        await login({
          email: normalizedEmail,
          password,
        })
      }
    } catch (error) {
      if (error instanceof ApiError) {
        setErrorMessage(error.message)
      } else {
        setErrorMessage(
          'Unable to connect to AETHER. Please try again.',
        )
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-brand-panel">
        <div className="auth-brand">
          <div className="auth-brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>

          <div>
            <span className="auth-brand-name">AETHER</span>
            <span className="auth-brand-caption">
              INTELLIGENT SIMULATION
            </span>
          </div>
        </div>

        <div className="auth-brand-content">
          <span className="auth-eyebrow">
            THE VIRTUAL EXPERIMENTATION PLATFORM
          </span>

          <h1>
            Turn complex questions into
            <span> controlled experiments.</span>
          </h1>

          <p>
            Build virtual environments, explore strategies and
            understand outcomes through reproducible simulations.
          </p>

          <div className="auth-feature-list">
            <div>
              <span className="auth-feature-icon">01</span>
              <span>Design editable virtual environments</span>
            </div>

            <div>
              <span className="auth-feature-icon">02</span>
              <span>Evaluate strategies under controlled conditions</span>
            </div>

            <div>
              <span className="auth-feature-icon">03</span>
              <span>Compare reproducible simulation outcomes</span>
            </div>
          </div>
        </div>

        <div className="auth-brand-footer">
          <span>AETHER</span>
          <span>Virtual experimentation platform</span>
        </div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-form-container">
          <div className="auth-mobile-brand">
            <div className="auth-brand-mark" aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
            <span className="auth-brand-name">AETHER</span>
          </div>

          <div className="auth-form-heading">
            <span className="auth-form-eyebrow">
              {isRegistering ? 'GET STARTED' : 'WELCOME BACK'}
            </span>

            <h2>
              {isRegistering ? 'Create your account' : 'Sign in to AETHER'}
            </h2>

            <p>
              {isRegistering
                ? 'Create an account to begin your experimentation journey.'
                : 'Enter your credentials to access your workspace.'}
            </p>
          </div>

          <div className="auth-mode-switch" role="tablist" aria-label="Authentication mode">
            <button
              type="button"
              role="tab"
              aria-selected={!isRegistering}
              className={!isRegistering ? 'auth-mode-active' : ''}
              onClick={() => switchMode('login')}
            >
              Sign in
            </button>

            <button
              type="button"
              role="tab"
              aria-selected={isRegistering}
              className={isRegistering ? 'auth-mode-active' : ''}
              onClick={() => switchMode('register')}
            >
              Create account
            </button>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {isRegistering && (
              <div className="auth-field">
                <label htmlFor="auth-full-name">Full name</label>
                <input
                  id="auth-full-name"
                  type="text"
                  autoComplete="name"
                  placeholder="Enter your full name"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  maxLength={100}
                  required
                />
              </div>
            )}

            <div className="auth-field">
              <label htmlFor="auth-email">Email address</label>
              <input
                id="auth-email"
                type="email"
                autoComplete="email"
                placeholder="name@example.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                maxLength={255}
                required
              />
            </div>

            <div className="auth-field">
              <label htmlFor="auth-password">Password</label>

              <div className="auth-password-wrapper">
                <input
                  id="auth-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete={
                    isRegistering ? 'new-password' : 'current-password'
                  }
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  minLength={12}
                  maxLength={128}
                  required
                />

                <button
                  type="button"
                  className="auth-password-toggle"
                  onClick={() => setShowPassword((current) => !current)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>

              {isRegistering && (
                <span className="auth-field-hint">
                  Use at least 12 characters.
                </span>
              )}
            </div>

            {errorMessage && (
              <div className="auth-error" role="alert">
                <span aria-hidden="true">!</span>
                {errorMessage}
              </div>
            )}

            <button
              type="submit"
              className="auth-submit-button"
              disabled={isSubmitting}
            >
              {isSubmitting
                ? 'Please wait...'
                : isRegistering
                  ? 'Create account'
                  : 'Sign in'}

              {!isSubmitting && <span aria-hidden="true">→</span>}
            </button>
          </form>

          <div className="auth-security-note">
            <span aria-hidden="true">◇</span>
            Your session is protected with secure authentication.
          </div>
        </div>

        <footer className="auth-form-footer">
          <span>© 2026 AETHER</span>
          <span>Built for reproducibility and clarity.</span>
        </footer>
      </section>
    </main>
  )
}