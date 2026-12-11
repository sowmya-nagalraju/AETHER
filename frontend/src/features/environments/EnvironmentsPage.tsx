import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import {
  archiveEnvironment,
  createEnvironment,
  getArchivedEnvironments,
  getEnvironment,
  getEnvironments,
  getEnvironmentVersions,
  restoreEnvironment,
  updateEnvironment,
} from '../../api/environments'

import { getWorkspaces } from '../../api/workspaces'

import type { Environment, EnvironmentVersion } from '../../types/environment'
import type { Workspace } from '../../types/workspace'

import './EnvironmentsPage.css'

interface EnvironmentsPageProps {
  onNavigateToWorkspaces: () => void
  onOpenWorldModel: (
    environment: Environment,
    version: EnvironmentVersion,
  ) => void
}
export default function EnvironmentsPage({
  onNavigateToWorkspaces,
  onOpenWorldModel,
}: EnvironmentsPageProps) {
  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [selectedWorkspaceId, setSelectedWorkspaceId] =
    useState<number | null>(null)

  const [environments, setEnvironments] = useState<Environment[]>([])
  const [archivedEnvironments, setArchivedEnvironments] =
  useState<Environment[]>([])
const [restoringId, setRestoringId] = useState<number | null>(null)
  const [selectedEnvironment, setSelectedEnvironment] =
    useState<Environment | null>(null)
  const [versions, setVersions] = useState<EnvironmentVersion[]>([])

  const [isLoadingWorkspaces, setIsLoadingWorkspaces] = useState(true)
  const [isLoadingEnvironments, setIsLoadingEnvironments] = useState(false)
  const [isLoadingDetails, setIsLoadingDetails] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [archivingId, setArchivingId] = useState<number | null>(null)

  const [isFormOpen, setIsFormOpen] = useState(false)
  const [editingEnvironment, setEditingEnvironment] =
    useState<Environment | null>(null)

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [configurationText, setConfigurationText] = useState('{}')

  const [pageError, setPageError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let isMounted = true

    async function loadWorkspaces() {
      try {
        const data = await getWorkspaces()

        if (!isMounted) return

        setWorkspaces(data)

        if (data.length > 0) {
          setSelectedWorkspaceId(data[0].id)
        }
      } catch {
        if (isMounted) {
          setPageError(
            'Unable to load workspaces. Please check your connection and try again.',
          )
        }
      } finally {
        if (isMounted) {
          setIsLoadingWorkspaces(false)
        }
      }
    }

    void loadWorkspaces()

    return () => {
      isMounted = false
    }
  }, [])

  useEffect(() => {
    if (selectedWorkspaceId === null) {
      return
    }

    let isMounted = true
     const workspaceId = selectedWorkspaceId

    async function loadEnvironments() {
      setIsLoadingEnvironments(true)
      setPageError('')
      setSelectedEnvironment(null)
      setVersions([])

      try {
const [data, archivedData] = await Promise.all([
  getEnvironments(workspaceId),
  getArchivedEnvironments(workspaceId),
])

if (isMounted) {
  setEnvironments(data)
  setArchivedEnvironments(archivedData)
}
      } catch {
        if (isMounted) {
          setPageError(
            'Unable to load environments for this workspace. Please try again.',
          )
        }
      } finally {
        if (isMounted) {
          setIsLoadingEnvironments(false)
        }
      }
    }

    void loadEnvironments()

    return () => {
      isMounted = false
    }
  }, [selectedWorkspaceId])

  async function handleSelectEnvironment(environment: Environment) {
    setSelectedEnvironment(environment)
    setVersions([])
    setIsLoadingDetails(true)
    setPageError('')
    setNotice('')

    try {
      const [details, history] = await Promise.all([
        getEnvironment(environment.id),
        getEnvironmentVersions(environment.id),
      ])

      setSelectedEnvironment(details)
      setVersions(history)
    } catch {
      setPageError(
        'Unable to load environment details. Please try again.',
      )
    } finally {
      setIsLoadingDetails(false)
    }
  }

  function openCreateForm() {
    setEditingEnvironment(null)
    setName('')
    setDescription('')
    setConfigurationText('{}')
    setFormError('')
    setIsFormOpen(true)
  }

  function openEditForm(environment: Environment) {
    setEditingEnvironment(environment)
    setName(environment.name)
    setDescription(environment.description ?? '')

    const latestVersion = versions[versions.length - 1]

    setConfigurationText(
      JSON.stringify(latestVersion?.configuration ?? {}, null, 2),
    )

    setFormError('')
    setIsFormOpen(true)
  }

  function closeForm() {
    if (isSaving) return

    setIsFormOpen(false)
    setEditingEnvironment(null)
    setFormError('')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (selectedWorkspaceId === null) {
      setFormError('Select a workspace before creating an environment.')
      return
    }

    const trimmedName = name.trim()
    const trimmedDescription = description.trim()

    if (trimmedName.length < 3) {
      setFormError(
        'Environment name must contain at least 3 characters.',
      )
      return
    }

    let configuration: Record<string, unknown>

    try {
      const parsed: unknown = JSON.parse(configurationText)

      if (
        typeof parsed !== 'object' ||
        parsed === null ||
        Array.isArray(parsed)
      ) {
        setFormError('Configuration must be a valid JSON object.')
        return
      }

      configuration = parsed as Record<string, unknown>
    } catch {
      setFormError('Configuration contains invalid JSON. Check its syntax.')
      return
    }

    setIsSaving(true)
    setFormError('')
    setPageError('')
    setNotice('')

    try {
      if (editingEnvironment) {
        const updated = await updateEnvironment(
          editingEnvironment.id,
          {
            name: trimmedName,
            description: trimmedDescription || null,
            configuration,
          },
        )

        setEnvironments((current) =>
          current.map((item) =>
            item.id === updated.id ? updated : item,
          ),
        )

        setSelectedEnvironment(updated)

        const history = await getEnvironmentVersions(updated.id)
        setVersions(history)

        setNotice('Environment updated. A new version was created.')
      } else {
        const created = await createEnvironment({
          workspace_id: selectedWorkspaceId,
          name: trimmedName,
          description: trimmedDescription || null,
          configuration,
        })

        setEnvironments((current) => [created, ...current])
        setSelectedEnvironment(created)

        const history = await getEnvironmentVersions(created.id)
        setVersions(history)

        setNotice('Environment created successfully.')
      }

      setIsFormOpen(false)
      setEditingEnvironment(null)
    } catch {
      setFormError(
        'Unable to save the environment. Please check your connection and try again.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function handleArchiveEnvironment(environment: Environment) {
    const confirmed = window.confirm(
      `Archive "${environment.name}"? It will no longer appear in this active environment list.`,
    )

    if (!confirmed) return

    setArchivingId(environment.id)
    setPageError('')
    setNotice('')

    try {
      await archiveEnvironment(environment.id)

      setEnvironments((current) =>
        current.filter((item) => item.id !== environment.id),
      )

      if (selectedEnvironment?.id === environment.id) {
        setSelectedEnvironment(null)
        setVersions([])
      }

      setNotice(`"${environment.name}" was archived successfully.`)
    } catch {
      setPageError(
        'Unable to archive this environment. Please try again.',
      )
    } finally {
      setArchivingId(null)
    }
  }

    async function handleRestoreEnvironment(environment: Environment) {
    setRestoringId(environment.id)
    setPageError('')
    setNotice('')

    try {
      const restored = await restoreEnvironment(environment.id)

      setArchivedEnvironments((current) =>
        current.filter((item) => item.id !== restored.id),
      )

      setEnvironments((current) => [restored, ...current])

      setNotice(`"${restored.name}" was restored successfully.`)
    } catch {
      setPageError(
        'Unable to restore this environment. Please try again.',
      )
    } finally {
      setRestoringId(null)
    }
  }

  function formatDate(value: string) {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(new Date(value))
  }

  const selectedWorkspace = workspaces.find(
    (workspace) => workspace.id === selectedWorkspaceId,
  )

  return (
    <section className="environments-page">
      <div className="environments-toolbar">
        <div>
          <span className="workspace-section-label">
            VIRTUAL WORLD MANAGEMENT
          </span>
          <h2>Environment library</h2>
          <p>
            Create and manage versioned virtual environments inside your
            workspaces.
          </p>
        </div>

        <button
          type="button"
          className="primary-button"
          onClick={openCreateForm}
          disabled={selectedWorkspaceId === null}
        >
          <span aria-hidden="true">+</span>
          Create environment
        </button>
      </div>

      {pageError && (
        <div
          className="workspace-message workspace-message-error"
          role="alert"
        >
          {pageError}
        </div>
      )}

      {notice && (
        <div
          className="workspace-message workspace-message-success"
          role="status"
        >
          {notice}
        </div>
      )}

      {isLoadingWorkspaces ? (
        <section className="panel workspace-loading">
          <div className="workspace-loader" />
          <p>Loading your workspaces...</p>
        </section>
      ) : workspaces.length === 0 ? (
        <section className="panel workspace-empty">
          <div className="environment-empty-symbol" aria-hidden="true">
            ◈
          </div>
          <span className="workspace-section-label">FIRST STEP</span>
          <h3>Create a workspace first</h3>
          <p>
            Environments belong to workspaces. Create a workspace before
            configuring your first virtual environment.
          </p>
          <button
            type="button"
            className="primary-button"
            onClick={onNavigateToWorkspaces}
          >
            Go to workspaces
          </button>
        </section>
      ) : (
        <>
          <section className="panel environment-context">
            <div className="environment-context-copy">
              <span className="workspace-section-label">
                CURRENT WORKSPACE
              </span>
              <strong>
                {selectedWorkspace?.name ?? 'Select a workspace'}
              </strong>
              <span>
                Choose which project you want to manage environments for.
              </span>
            </div>

            <div className="environment-workspace-select">
              <label htmlFor="environment-workspace">
                Workspace
              </label>
              <select
                id="environment-workspace"
                value={selectedWorkspaceId ?? ''}
                onChange={(event) => {
                  setSelectedWorkspaceId(
                    event.target.value
                      ? Number(event.target.value)
                      : null,
                  )
                  setEnvironments([])
                  setArchivedEnvironments([])
                  setSelectedEnvironment(null)
                  setVersions([])
                  setNotice('')
                }}
              >
                {workspaces.map((workspace) => (
                  <option key={workspace.id} value={workspace.id}>
                    {workspace.name}
                  </option>
                ))}
              </select>
            </div>
          </section>

          {isLoadingEnvironments ? (
            <section className="panel workspace-loading">
              <div className="workspace-loader" />
              <p>Loading environments...</p>
            </section>
          ) : environments.length === 0 && archivedEnvironments.length === 0 ? (
            <section className="panel workspace-empty environment-no-results">
              <div className="environment-empty-symbol" aria-hidden="true">
                ◈
              </div>
              <span className="workspace-section-label">
                ENVIRONMENT SETUP
              </span>
              <h3>No environments in this workspace</h3>
              <p>
                Create a virtual environment to begin defining the world
                that your future experiments will use.
              </p>
              <button
                type="button"
                className="primary-button"
                onClick={openCreateForm}
              >
                <span aria-hidden="true">+</span>
                Create first environment
              </button>
            </section>
          ) : (
            <div className="environment-content-grid">
              <section className="environment-list-section">
                <div className="environment-list-heading">
                  <div>
                    <h3>Environments</h3>
                    <p>Saved virtual environment configurations</p>
                  </div>
                  <span>{environments.length} active</span>
                </div>

                <div className="environment-card-list">
                  {environments.map((environment) => (
                    <article
                      className={`panel environment-card ${
                        selectedEnvironment?.id === environment.id
                          ? 'environment-card-selected'
                          : ''
                      }`}
                      key={environment.id}
                    >
                      <div className="environment-card-top">
                        <div className="environment-card-icon">
                          ◈
                        </div>
                        <span className="workspace-active-label">
                          Active
                        </span>
                      </div>

                      <h3>{environment.name}</h3>
                      <p>
                        {environment.description ||
                          'No description has been added.'}
                      </p>

                      <div className="environment-card-meta">
                        Created {formatDate(environment.created_at)}
                      </div>

                      <div className="environment-card-actions">
                        <button
                          type="button"
                          className="workspace-view-button"
                          onClick={() =>
                            void handleSelectEnvironment(environment)
                          }
                        >
                          View details
                        </button>

                        <button
                          type="button"
                          className="workspace-icon-button"
                          onClick={() => {
                            if (
                              selectedEnvironment?.id === environment.id
                            ) {
                              openEditForm(environment)
                            } else {
                              void handleSelectEnvironment(environment)
                            }
                          }}
                        >
                          {selectedEnvironment?.id === environment.id
                            ? 'Edit'
                            : 'Inspect'}
                        </button>

                        <button
                          type="button"
                          className="workspace-icon-button workspace-archive-button"
                          disabled={archivingId === environment.id}
                          onClick={() =>
                            void handleArchiveEnvironment(environment)
                          }
                        >
                          {archivingId === environment.id
                            ? 'Archiving...'
                            : 'Archive'}
                        </button>
                      </div>
                    </article>
                  ))}
                </div>

                <section className="environment-archive-section">
                  <div className="environment-list-heading environment-archive-heading">
                    <div>
                      <h3>Archived environments</h3>
                      <p>
                        Restore an environment to make it active again.
                      </p>
                    </div>
                    <span>{archivedEnvironments.length} archived</span>
                  </div>

                  {archivedEnvironments.length === 0 ? (
                    <p className="environment-archive-empty">
                      No archived environments in this workspace.
                    </p>
                  ) : (
                    <div className="environment-archived-list">
                      {archivedEnvironments.map((environment) => (
                        <article
                          className="panel environment-archived-card"
                          key={environment.id}
                        >
                          <div>
                            <h4>{environment.name}</h4>
                            <p>
                              {environment.description ||
                                'No description has been added.'}
                            </p>
                            <span>
                              Archived environment · Updated{' '}
                              {formatDate(environment.updated_at)}
                            </span>
                          </div>

                          <button
                            type="button"
                            className="workspace-view-button environment-restore-button"
                            disabled={restoringId === environment.id}
                            onClick={() =>
                              void handleRestoreEnvironment(environment)
                            }
                          >
                            {restoringId === environment.id
                              ? 'Restoring...'
                              : 'Restore'}
                          </button>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              </section>

              <aside className="panel environment-details-panel">
                {selectedEnvironment ? (
                  <>
                    <div className="environment-details-heading">
                      <span className="workspace-section-label">
                        ENVIRONMENT DETAILS
                      </span>
                      <span className="workspace-active-label">
                        Active
                      </span>
                    </div>

                    {isLoadingDetails ? (
                      <p className="workspace-detail-loading">
                        Loading environment details...
                      </p>
                    ) : (
                      <>
                        <h3>{selectedEnvironment.name}</h3>
                        <p className="environment-detail-description">
                          {selectedEnvironment.description ||
                            'No description has been added.'}
                        </p>

                        <div className="workspace-detail-divider" />

                        <div className="workspace-detail-row">
                          <span>Environment ID</span>
                          <strong>{selectedEnvironment.id}</strong>
                        </div>

                        <div className="workspace-detail-row">
                          <span>Workspace ID</span>
                          <strong>{selectedEnvironment.workspace_id}</strong>
                        </div>

                        <div className="workspace-detail-row">
                          <span>Created</span>
                          <strong>
                            {formatDate(selectedEnvironment.created_at)}
                          </strong>
                        </div>

                        <div className="workspace-detail-row">
                          <span>Last updated</span>
                          <strong>
                            {formatDate(selectedEnvironment.updated_at)}
                          </strong>
                        </div>

                        <div className="workspace-detail-divider" />

                        <div className="environment-history-heading">
                          <div>
                            <h4>Version history</h4>
                            <p>Immutable configuration snapshots</p>
                          </div>
                          <span>{versions.length} versions</span>
                        </div>

                        {versions.length === 0 ? (
                          <p className="environment-history-empty">
                            No version history is available.
                          </p>
                        ) : (
                          <ol className="environment-version-list">
                            {[...versions].reverse().map((version) => (
                              <li key={version.id}>
                                <div className="environment-version-marker">
                                  {version.version_number}
                                </div>
                                <div className="environment-version-copy">
                                  <strong>
                                    Version {version.version_number}
                                  </strong>
                                  <span>{version.name}</span>
                                  <time>
                                    {formatDate(version.created_at)}
                                  </time>
                                </div>
                              </li>
                            ))}
                          </ol>
                        )}

                        {versions.length > 0 && (
  <button
    type="button"
    className="primary-button environment-world-model-button"
    onClick={() =>
      onOpenWorldModel(
        selectedEnvironment,
        versions[versions.length - 1],
      )
    }
  >
    Open World Model
  </button>
)}

<button
  type="button"
  className="secondary-button environment-edit-button"
  onClick={() =>
    openEditForm(selectedEnvironment)
  }
>
  Edit environment
</button>
                      </>
                    )}
                  </>
                ) : (
                  <div className="environment-details-empty">
                    <span className="workspace-section-label">
                      DETAILS
                    </span>
                    <h3>Select an environment</h3>
                    <p>
                      Choose an environment from the list to inspect its
                      details and saved versions.
                    </p>
                  </div>
                )}
              </aside>
            </div>
          )}
        </>
      )}

      {isFormOpen && (
        <div className="workspace-modal-overlay">
          <section
            className="workspace-modal environment-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="environment-form-title"
          >
            <div className="workspace-modal-heading">
              <div>
                <span className="workspace-section-label">
                  ENVIRONMENT CONFIGURATION
                </span>
                <h2 id="environment-form-title">
                  {editingEnvironment
                    ? 'Edit environment'
                    : 'Create environment'}
                </h2>
              </div>

              <button
                type="button"
                className="workspace-modal-close"
                onClick={closeForm}
                disabled={isSaving}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <label htmlFor="environment-name">
                Environment name
              </label>
              <input
                id="environment-name"
                type="text"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="e.g. Coimbatore Water Network"
                minLength={3}
                maxLength={100}
                required
                autoFocus
              />

              <label htmlFor="environment-description">
                Description <span>(optional)</span>
              </label>
              <textarea
                id="environment-description"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                placeholder="Describe the purpose of this environment..."
                maxLength={1000}
                rows={3}
              />

              <div className="environment-json-heading">
                <label htmlFor="environment-configuration">
                  Configuration JSON
                </label>
                <span>Valid JSON object required</span>
              </div>

              <textarea
                id="environment-configuration"
                className="environment-json-editor"
                value={configurationText}
                onChange={(event) =>
                  setConfigurationText(event.target.value)
                }
                spellCheck={false}
                rows={10}
                aria-describedby="environment-json-help"
              />

              <p
                id="environment-json-help"
                className="environment-json-help"
              >
                This configuration is stored with each environment version.
                Simulation-specific entities and rules will be configured
                in a later builder workflow.
              </p>

              {formError && (
                <p className="workspace-form-error" role="alert">
                  {formError}
                </p>
              )}

              <div className="workspace-modal-actions">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={closeForm}
                  disabled={isSaving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="primary-button"
                  disabled={isSaving}
                >
                  {isSaving
                    ? 'Saving...'
                    : editingEnvironment
                      ? 'Save new version'
                      : 'Create environment'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  )
}
