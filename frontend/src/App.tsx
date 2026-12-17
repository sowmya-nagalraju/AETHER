
import { useEffect, useState } from 'react'
import EnvironmentsPage from './features/environments/EnvironmentsPage'
import { useAuth } from './context/useAuth'
import AuthPage from './features/auth/AuthPage'
import WorkspacesPage from './features/workspaces/WorkspacesPage'
import NotificationCenter from './features/notifications/NotificationCenter'
import type {
  Environment,
  EnvironmentVersion,
} from './types/environment'
import SettingsPage from './features/settings/SettingsPage'
import {
  readSettingsPreferences,
  saveSettingsPreferences,
} from './features/settings/settingsPreferences'
import type { SettingsPreferences } from './features/settings/settingsPreferences'
import type { AuditEvent } from './types/audit'
import type { Workspace } from './types/workspace'
import type { Environment as EnvironmentRecord } from './types/environment'
import type { ExperimentResponse } from './features/experiments/simulationTypes'
import { getWorkspaces } from './api/workspaces'
import { getEnvironments } from './api/environments'
import { getExperiments, getExperiment } from './api/experiments'
import { getWorkspaceActivity } from './api/audit'
import './App.css'
import WorldModelPage from './features/world-model/WorldModelPage'
import ExperimentsPage from './features/experiments/ExperimentsPage'
import AgentsPage from './features/agents/AgentsPage'
import HistoryPage from './features/history/HistoryPage'

type Section =
  | 'Overview'
  | 'Workspaces'
  | 'Environments'
  | 'World Model'
  | 'Experiments'
  | 'Agents'
  | 'History'
  | 'Settings'
  | 'Account'

const navigation: { label: Section; icon: string }[] = [
  { label: 'Overview', icon: 'grid' },
  { label: 'Workspaces', icon: 'folder' },
  { label: 'Environments', icon: 'globe' },
  { label: 'World Model', icon: 'nodes' },
  { label: 'Experiments', icon: 'flask' },
  { label: 'Agents', icon: 'nodes' },
  { label: 'History', icon: 'history' },
]

interface DashboardData {
  workspaces: Workspace[]
  environments: EnvironmentRecord[]
  experiments: ExperimentResponse[]
  completedRuns: number
  activities: AuditEvent[]
}

const emptyDashboardData: DashboardData = {
  workspaces: [],
  environments: [],
  experiments: [],
  completedRuns: 0,
  activities: [],
}

function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const common = {
    width: size,
    height: size,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.7,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    'aria-hidden': true as const,
  }

  switch (name) {
    case 'grid':
      return <svg {...common}><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></svg>
    case 'folder':
      return <svg {...common}><path d="M3 7.5A1.5 1.5 0 0 1 4.5 6H10l2 2h7.5A1.5 1.5 0 0 1 21 9.5v8a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.5z" /><path d="M3 10h18" /></svg>
    case 'globe':
      return <svg {...common}><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18" /></svg>
    case 'flask':
      return <svg {...common}><path d="M9 3h6M10 3v6l-5.5 9.2A2 2 0 0 0 6.2 21h11.6a2 2 0 0 0 1.7-2.8L14 9V3" /><path d="M8 15h8" /></svg>
    case 'nodes':
      return <svg {...common}><circle cx="12" cy="5" r="2.5" /><circle cx="5" cy="18" r="2.5" /><circle cx="19" cy="18" r="2.5" /><path d="m10.8 7.2-4.5 8.5m6.9-8.5 4.5 8.5M7.5 18h9" /></svg>
    case 'history':
      return <svg {...common}><path d="M3 12a9 9 0 1 0 2.6-6.4L3 8" /><path d="M3 3v5h5m4-1v5l3 2" /></svg>
    case 'settings':
      return <svg {...common}><circle cx="12" cy="12" r="3" /><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.6-1.4-2.4 1.4-1.1a7 7 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.6 1.4 2.4-1.4 1.1a7 7 0 0 1 0 2Z" /></svg>
    case 'user':
      return <svg {...common}><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></svg>
    case 'plus':
      return <svg {...common}><path d="M12 5v14M5 12h14" /></svg>
    case 'chevron':
      return <svg {...common}><path d="m9 18 6-6-6-6" /></svg>
    case 'menu':
      return <svg {...common}><path d="M4 6h16M4 12h16M4 18h16" /></svg>
    case 'close':
      return <svg {...common}><path d="m18 6-12 12M6 6l12 12" /></svg>
    case 'search':
      return <svg {...common}><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.5 4.5" /></svg>
    case 'bell':
      return <svg {...common}><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4" /></svg>
    case 'spark':
      return <svg {...common}><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2zM19 14l1.1 2.9L23 18l-2.9 1.1L19 22l-1.1-2.9L15 18l2.9-1.1z" /></svg>
    case 'activity':
      return <svg {...common}><path d="M3 12h4l3-8 4 16 3-8h4" /></svg>
    case 'clock':
      return <svg {...common}><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg>
    case 'shield':
      return <svg {...common}><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></svg>
    default:
      return null
  }
}

function Dashboard() {
  const { user, logout } = useAuth()

  const [activeSection, setActiveSection] = useState<Section>('Overview')
  const [preferences, setPreferences] = useState<SettingsPreferences>(
  readSettingsPreferences,
)
  const [requestedExperimentId, setRequestedExperimentId] =
    useState<number | null>(null)
  const [requestedRunId, setRequestedRunId] =
    useState<number | null>(null)
  const [worldModelContext, setWorldModelContext] = useState<{
    environment: Environment
    version: EnvironmentVersion
  } | null>(null)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [accountMenuOpen, setAccountMenuOpen] = useState(false)
  const [isLoggingOut, setIsLoggingOut] = useState(false)
  const [logoutError, setLogoutError] = useState('')

  const [dashboardData, setDashboardData] =
    useState<DashboardData>(emptyDashboardData)
  const [dashboardLoading, setDashboardLoading] = useState(true)
  const [dashboardError, setDashboardError] = useState('')
useEffect(() => {
  saveSettingsPreferences(preferences)
}, [preferences])

useEffect(() => {
  const root = document.documentElement
  const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')

  function applyTheme() {
    const theme =
      preferences.theme === 'system'
        ? mediaQuery.matches
          ? 'dark'
          : 'light'
        : preferences.theme

    root.dataset.theme = theme
  }

  applyTheme()

  if (preferences.theme === 'system') {
    mediaQuery.addEventListener('change', applyTheme)

    return () => {
      mediaQuery.removeEventListener('change', applyTheme)
    }
  }

  return undefined
}, [preferences.theme])
  useEffect(() => {
    let cancelled = false

    async function loadDashboard() {
      setDashboardLoading(true)
      setDashboardError('')

      try {
        const [workspaces, experiments] = await Promise.all([
          getWorkspaces(),
          getExperiments(),
        ])

        const environmentResults = await Promise.allSettled(
          workspaces.map((workspace) => getEnvironments(workspace.id)),
        )

        const environments = environmentResults.flatMap((result) =>
          result.status === 'fulfilled' ? result.value : [],
        )

        const experimentResults = await Promise.allSettled(
          experiments.map((experiment) => getExperiment(experiment.id)),
        )

        const completedRuns = experimentResults.reduce((total, result) => {
          if (result.status !== 'fulfilled') return total
          return total + result.value.runs.filter(
            (run) => run.status === 'completed' && run.output !== null,
          ).length
        }, 0)

        const activityResults = await Promise.allSettled(
          workspaces.map((workspace) =>
            getWorkspaceActivity(workspace.id, { offset: 0, limit: 10 }),
          ),
        )

        const activities = activityResults
          .flatMap((result) =>
            result.status === 'fulfilled' ? result.value : [],
          )
          .sort(
            (a, b) =>
              new Date(b.created_at).getTime() -
              new Date(a.created_at).getTime(),
          )
          .slice(0, 5)

        if (!cancelled) {
          setDashboardData({
            workspaces,
            environments,
            experiments,
            completedRuns,
            activities,
          })

          if (
            environmentResults.some((result) => result.status === 'rejected') ||
            experimentResults.some((result) => result.status === 'rejected') ||
            activityResults.some((result) => result.status === 'rejected')
          ) {
            setDashboardError(
              'Some dashboard information could not be loaded. Check the affected modules for complete data.',
            )
          }
        }
      } catch {
        if (!cancelled) {
          setDashboardError(
            'Unable to load dashboard information. Please refresh the page.',
          )
        }
      } finally {
        if (!cancelled) {
          setDashboardLoading(false)
        }
      }
    }

    void loadDashboard()

    return () => {
      cancelled = true
    }
  }, [])

  const selectSection = (section: Section) => {
    setActiveSection(section)
    setMobileMenuOpen(false)
    setAccountMenuOpen(false)
  }

  async function handleLogout() {
    setLogoutError('')
    setAccountMenuOpen(false)
    setIsLoggingOut(true)

    try {
      await logout()
    } catch {
      setLogoutError('Unable to sign out. Please try again.')
    } finally {
      setIsLoggingOut(false)
    }
  }

  const descriptions: Record<Section, string> = {
    Overview: 'Your experimentation workspace at a glance.',
    Workspaces: 'Organize your projects and experimentation work.',
    Environments: 'Create and manage your virtual environments.',
    'World Model': 'Define and inspect the entities, resources and relationships in your virtual environment.',
    Experiments: 'Run controlled experiments and compare outcomes.',
    Agents: 'Explore the specialized agents powering AETHER.',
    History: 'Review past activity and experiment records.',
    Settings: 'Manage your application preferences.',
    Account: 'View your profile and manage your account.',
  }

  const completedSteps = [
    dashboardData.workspaces.length > 0,
    dashboardData.environments.length > 0,
    dashboardData.completedRuns > 0,
  ].filter(Boolean).length

  function formatActivityDate(value: string) {
    const date = new Date(value)
    if (Number.isNaN(date.getTime())) return 'Date unavailable'

    return date.toLocaleString(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    })
  }

  return (
    <div className="app-shell">
      {mobileMenuOpen && (
        <button
          className="mobile-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      <aside className={`sidebar ${mobileMenuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>

          <div className="brand-copy">
            <span className="brand-name">AETHER</span>
            <span className="brand-caption">INTELLIGENT SIMULATION</span>
          </div>

          <button
            className="mobile-close"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close menu"
          >
            <Icon name="close" />
          </button>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">A</div>
          <div className="workspace-copy">
            <span className="workspace-label">CURRENT WORKSPACE</span>
            <strong>Personal workspace</strong>
          </div>
          <Icon name="chevron" size={16} />
        </div>

        <nav className="sidebar-navigation" aria-label="Main navigation">
          <span className="navigation-heading">PLATFORM</span>

          {navigation.map((item) => (
            <button
              key={item.label}
              className={`nav-item ${activeSection === item.label ? 'nav-item-active' : ''}`}
              onClick={() => selectSection(item.label)}
              aria-current={activeSection === item.label ? 'page' : undefined}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>

              {item.label === 'Experiments' && (
                <span className="nav-count">
                  {dashboardLoading ? '…' : dashboardData.experiments.length}
                </span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-indicator" />
            <span>Platform foundation</span>
            <span className="status-label">SETUP</span>
          </div>

          <button
            className={`nav-item ${activeSection === 'Account' ? 'nav-item-active' : ''}`}
            onClick={() => selectSection('Account')}
            aria-current={activeSection === 'Account' ? 'page' : undefined}
          >
            <Icon name="user" />
            <span>Account</span>
          </button>

          <button
            className={`nav-item ${activeSection === 'Settings' ? 'nav-item-active' : ''}`}
            onClick={() => selectSection('Settings')}
            aria-current={activeSection === 'Settings' ? 'page' : undefined}
          >
            <Icon name="settings" />
            <span>Settings</span>
          </button>

          <div className="sidebar-divider" />

          <div className="profile-row">
            <div className="profile-avatar">
              {user?.full_name.trim().charAt(0).toUpperCase() || 'U'}
            </div>

            <div className="profile-copy">
              <strong>{user?.full_name}</strong>
              <span>{user?.email}</span>
            </div>

            <button
              type="button"
              className="profile-menu"
              onClick={handleLogout}
              disabled={isLoggingOut}
              aria-label="Sign out"
              title="Sign out"
            >
              {isLoggingOut ? '…' : '↗'}
            </button>
          </div>

          {logoutError && (
            <span className="profile-error" role="alert">
              {logoutError}
            </span>
          )}
        </div>
      </aside>

      <div className="main-panel">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation"
            >
              <Icon name="menu" />
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <Icon name="chevron" size={14} />
              <strong>{activeSection}</strong>
            </div>
          </div>

          <div className="topbar-actions">
            <div className="system-status">
              <span className="status-indicator" />
              <span>System ready</span>
            </div>

            <div className="topbar-divider" />

            <button
              className="icon-button"
              aria-label="Search is not available yet"
              title="Search coming soon"
              disabled
            >
              <Icon name="search" />
            </button>

            <button
              className="icon-button"
              aria-label="Search is not available yet"
              title="Search coming soon"
              disabled
            >
              <Icon name="search" />
            </button>

            {preferences.showNotifications && <NotificationCenter />}

            <button
              type="button"
              className="topbar-avatar"
              title="Open account menu"
              aria-label="Open account menu"
              aria-expanded={accountMenuOpen}
              onClick={() => setAccountMenuOpen((open) => !open)}
            >
              {user?.full_name.trim().charAt(0).toUpperCase() || 'U'}
            </button>

            {accountMenuOpen && (
              <div className="account-dropdown">
                <div className="account-dropdown-header">
                  <strong>{user?.full_name}</strong>
                  <span>{user?.email}</span>
                </div>

                <button
                  type="button"
                  onClick={() => selectSection('Account')}
                >
                  <Icon name="user" size={16} />
                  Account
                </button>

                <button
                  type="button"
                  className="account-dropdown-logout"
                  onClick={handleLogout}
                  disabled={isLoggingOut}
                >
                  {isLoggingOut ? 'Signing out...' : 'Sign out'}
                </button>
              </div>
            )}
          </div>
        </header>

        <main className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">
                <span className="eyebrow-line" />
                AETHER PLATFORM
              </div>

              <h1>{activeSection}</h1>
              <p>{descriptions[activeSection]}</p>
            </div>

            {activeSection === 'Overview' && (
              <button
                className="primary-button"
                onClick={() => selectSection('Workspaces')}
              >
                <Icon name="plus" size={17} />
                Explore workspaces
              </button>
            )}
          </div>

          {activeSection === 'Account' ? (
            <section className="panel account-panel">
              <div className="account-profile-heading">
                <div className="account-large-avatar">
                  {user?.full_name.trim().charAt(0).toUpperCase() || 'U'}
                </div>

                <div>
                  <h2>{user?.full_name}</h2>
                  <p>{user?.email}</p>
                </div>
              </div>

              <div className="account-divider" />

              <h3>Account information</h3>

              <div className="account-information">
                <div>
                  <span>Full name</span>
                  <strong>{user?.full_name}</strong>
                </div>

                <div>
                  <span>Email address</span>
                  <strong>{user?.email}</strong>
                </div>

                <div>
                  <span>Account status</span>
                  <strong>Active</strong>
                </div>

                <div>
                  <span>Member since</span>
                  <strong>
                    {user?.created_at
                      ? new Date(user.created_at).toLocaleDateString()
                      : 'Unavailable'}
                  </strong>
                </div>
              </div>

              <div className="account-divider" />

              <div className="account-signout">
                <div>
                  <strong>Sign out of AETHER</strong>
                  <p>End your current authenticated session.</p>
                </div>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={handleLogout}
                  disabled={isLoggingOut}
                >
                  {isLoggingOut ? 'Signing out...' : 'Sign out'}
                </button>
              </div>

              {logoutError && (
                <span className="profile-error" role="alert">
                  {logoutError}
                </span>
              )}
            </section>
          ) : activeSection === 'Workspaces' ? (
            <WorkspacesPage />
          ) : activeSection === 'Environments' ? (
            <EnvironmentsPage
              onNavigateToWorkspaces={() => selectSection('Workspaces')}
              onOpenWorldModel={(environment, version) => {
                setWorldModelContext({ environment, version })
                selectSection('World Model')
              }}
            />
          ) : activeSection === 'World Model' ? (
            worldModelContext ? (
              <WorldModelPage
                environment={worldModelContext.environment}
                initialVersion={worldModelContext.version}
                onBack={() => selectSection('Environments')}
              />
            ) : (
              <section className="module-placeholder panel">
                <div className="module-placeholder-icon">
                  <Icon name="nodes" size={27} />
                </div>

                <span className="module-kicker">WORLD MODEL</span>

                <h2>Select an environment</h2>

                <p>
                  Open the World Model from an environment to define and inspect
                  its entities, resources and relationships.
                </p>

                <button
                  type="button"
                  className="primary-button"
                  onClick={() => selectSection('Environments')}
                >
                  Go to environments
                </button>
              </section>
            )
          ) : activeSection === 'Experiments' ? (
            <ExperimentsPage
              initialExperimentId={requestedExperimentId}
              initialRunId={requestedRunId}
            />
          ) : activeSection === 'Agents' ? (
            <AgentsPage />
          ) : activeSection === 'History' ? (
            <HistoryPage
              onOpenExperiment={(experimentId, runId) => {
                setRequestedExperimentId(experimentId)
                setRequestedRunId(runId)
                selectSection('Experiments')
              }}
            />
            ) : activeSection === 'Settings' ? (
  <SettingsPage
    preferences={preferences}
    onChange={setPreferences}
  />
          ) : activeSection === 'Overview' ? (
            <>
              <section className="welcome-banner">
                <div className="welcome-content">
                  <div className="welcome-tag">
                    <Icon name="spark" size={14} />
                    EXPERIMENTATION, REIMAGINED
                  </div>

                  <h2>
                    Turn complex questions into<br />
                    controlled experiments.
                  </h2>

                  <p>
                    Build virtual environments, evaluate strategies and
                    understand outcomes through reproducible simulations.
                  </p>

                  <button
                    className="banner-button"
                    onClick={() => selectSection('Environments')}
                  >
                    Explore environments
                    <Icon name="chevron" size={16} />
                  </button>
                </div>

                <div className="banner-art" aria-hidden="true">
                  <div className="orbit orbit-one" />
                  <div className="orbit orbit-two" />
                  <div className="orbit orbit-three" />

                  <div className="orbit-core">
                    <div className="core-inner">
                      <Icon name="activity" size={30} />
                    </div>
                  </div>

                  <span className="orbit-dot dot-one" />
                  <span className="orbit-dot dot-two" />
                  <span className="orbit-dot dot-three" />
                </div>

                <div className="banner-decoration" />
              </section>

              {dashboardError && (
                <div className="panel" role="alert">
                  {dashboardError}
                </div>
              )}

              <section className="metrics-grid" aria-label="Platform metrics">
                <article className="metric-card">
                  <div className="metric-top">
                    <span className="metric-icon metric-teal">
                      <Icon name="folder" />
                    </span>
                    <span className="metric-label">WORKSPACES</span>
                  </div>
                  <strong className="metric-value">
                    {dashboardLoading ? '…' : dashboardData.workspaces.length}
                  </strong>
                  <span className="metric-footnote">
                    Accessible active workspaces
                  </span>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span className="metric-icon metric-blue">
                      <Icon name="globe" />
                    </span>
                    <span className="metric-label">ENVIRONMENTS</span>
                  </div>
                  <strong className="metric-value">
                    {dashboardLoading ? '…' : dashboardData.environments.length}
                  </strong>
                  <span className="metric-footnote">
                    Active workspace environments
                  </span>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span className="metric-icon metric-violet">
                      <Icon name="flask" />
                    </span>
                    <span className="metric-label">EXPERIMENTS</span>
                  </div>
                  <strong className="metric-value">
                    {dashboardLoading ? '…' : dashboardData.experiments.length}
                  </strong>
                  <span className="metric-footnote">
                    {dashboardLoading
                      ? 'Loading experiment records'
                      : `${dashboardData.completedRuns} completed simulation runs`}
                  </span>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span className="metric-icon metric-amber">
                      <Icon name="nodes" />
                    </span>
                    <span className="metric-label">ACTIVE AGENTS</span>
                  </div>
                  <strong className="metric-value">—</strong>
                  <span className="metric-footnote">
                    Active-agent status not exposed by the API
                  </span>
                </article>
              </section>

              <section className="dashboard-grid">
                <article className="panel activity-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Recent activity</h3>
                      <p>Your latest workspace events.</p>
                    </div>

                    <button
                      className="text-button"
                      onClick={() => selectSection('History')}
                    >
                      View history <Icon name="chevron" size={15} />
                    </button>
                  </div>

                  {dashboardLoading ? (
                    <div className="empty-state">
                      <strong>Loading activity…</strong>
                    </div>
                  ) : dashboardData.activities.length === 0 ? (
                    <div className="empty-state">
                      <div className="empty-icon">
                        <Icon name="activity" size={23} />
                      </div>

                      <strong>No activity recorded</strong>

                      <span>
                        Workspace events will appear here when available.
                      </span>
                    </div>
                  ) : (
                    <div className="getting-started-list">
                      {dashboardData.activities.map((activity) => (
                        <div
                          className="getting-started-item"
                          key={`${activity.workspace_id}-${activity.id}`}
                        >
                          <span className="step-number">
                            <Icon name="activity" size={16} />
                          </span>

                          <span className="step-copy">
                            <strong>{activity.description}</strong>
                            <span>
                              {formatActivityDate(activity.created_at)}
                            </span>
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </article>

                <article className="panel getting-started-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Getting started</h3>
                      <p>Your path to the first experiment.</p>
                    </div>

                    <span className="step-count">
                      {dashboardLoading ? '…' : `${completedSteps} / 3`}
                    </span>
                  </div>

                  <div className="getting-started-list">
                    <button
                      className="getting-started-item"
                      onClick={() => selectSection('Workspaces')}
                    >
                      <span className="step-number">
                        {dashboardData.workspaces.length > 0 ? '✓' : '01'}
                      </span>

                      <span className="step-copy">
                        <strong>Create a workspace</strong>
                        <span>
                          {dashboardData.workspaces.length > 0
                            ? `${dashboardData.workspaces.length} active workspace(s) found.`
                            : 'Organize your experimentation project.'}
                        </span>
                      </span>

                      <Icon name="chevron" size={16} />
                    </button>

                    <button
                      className="getting-started-item"
                      onClick={() => selectSection('Environments')}
                    >
                      <span className="step-number">
                        {dashboardData.environments.length > 0 ? '✓' : '02'}
                      </span>

                      <span className="step-copy">
                        <strong>Configure an environment</strong>
                        <span>
                          {dashboardData.environments.length > 0
                            ? `${dashboardData.environments.length} active environment(s) found.`
                            : 'Define the virtual world and its resources.'}
                        </span>
                      </span>

                      <Icon name="chevron" size={16} />
                    </button>

                    <button
                      className="getting-started-item"
                      onClick={() => selectSection('Experiments')}
                    >
                      <span className="step-number">
                        {dashboardData.completedRuns > 0 ? '✓' : '03'}
                      </span>

                      <span className="step-copy">
                        <strong>Run an experiment</strong>
                        <span>
                          {dashboardData.completedRuns > 0
                            ? `${dashboardData.completedRuns} completed simulation run(s).`
                            : 'Evaluate strategies against the same baseline.'}
                        </span>
                      </span>

                      <Icon name="chevron" size={16} />
                    </button>
                  </div>
                </article>
              </section>

              <div className="foundation-note">
                <Icon name="shield" size={17} />

                <span>
                  <strong>Built for reproducibility.</strong> AETHER will
                  distinguish verified simulation outputs from proposed
                  strategies and unconfigured features.
                </span>
              </div>
            </>
          ) : (
            <section className="module-placeholder panel">
              <div className="module-placeholder-icon">
                <Icon
                  name={
                    navigation.find(
                      (item) => item.label === activeSection,
                    )?.icon ?? 'settings'
                  }
                  size={27}
                />
              </div>

              <span className="module-kicker">AETHER MODULE</span>

              <h2>{activeSection}</h2>
              <p>{descriptions[activeSection]}</p>

              <div className="module-divider" />

              <div className="module-status">
                <span className="status-indicator status-indicator-muted" />
                This module is planned and not connected yet.
              </div>

              <span className="module-footnote">
                The module will become available as its workflows are
                implemented and tested.
              </span>

              <button
                className="secondary-button"
                onClick={() => selectSection('Overview')}
              >
                Return to overview
              </button>
            </section>
          )}

          <footer className="page-footer">
            <span>
              AETHER <span className="footer-separator">·</span> Virtual
              experimentation platform
            </span>

            <span>
              Foundation build <span className="footer-separator">·</span> v0.1
            </span>
          </footer>
        </main>
      </div>
    </div>
  )
}

function App() {
  const { user, isLoading } = useAuth()

  if (isLoading) {
    return (
      <main className="auth-loading-screen">
        <div className="auth-loading-mark" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>

        <p>Restoring your AETHER session...</p>
      </main>
    )
  }

  if (!user) {
    return <AuthPage />
  }

  return <Dashboard />
}

export default App
