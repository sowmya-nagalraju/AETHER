
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import WorkspaceActivity from './WorkspaceActivity'

import {
  archiveWorkspace,
  createWorkspace,
  getArchivedWorkspaces,
  getWorkspace,
  getWorkspaces,
  restoreWorkspace,
  updateWorkspace,
} from '../../api/workspaces'

import type { Workspace } from '../../types/workspace'

import {
  TeamInvitationAcceptance,
  TeamInvitationManagement,
} from './TeamInvitations'

import TeamMembers from './TeamMembers'

import './WorkspacesPage.css'

export default function WorkspacesPage() {
  const detailRequestId = useRef(0)

  const [workspaces, setWorkspaces] = useState<Workspace[]>([])
  const [archivedWorkspaces, setArchivedWorkspaces] =
    useState<Workspace[]>([])

  const [selectedWorkspace, setSelectedWorkspace] =
    useState<Workspace | null>(null)

  const [isLoading, setIsLoading] = useState(true)
  const [isArchivedLoading, setIsArchivedLoading] = useState(true)
  const [isDetailLoading, setIsDetailLoading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)

  const [archivingId, setArchivingId] = useState<number | null>(null)
  const [restoringId, setRestoringId] = useState<number | null>(null)

  const [archivedError, setArchivedError] = useState('')

  const [isFormOpen, setIsFormOpen] = useState(false)
  const [editingWorkspace, setEditingWorkspace] =
    useState<Workspace | null>(null)

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')

  const [pageError, setPageError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let isMounted = true

    async function loadWorkspaces() {
      try {
        const data = await getWorkspaces()

        if (isMounted) {
          setWorkspaces(data)
        }
      } catch {
        if (isMounted) {
          setPageError(
            'Unable to load workspaces. Please check your connection and try again.',
          )
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    async function loadArchivedWorkspaces() {
      try {
        const data = await getArchivedWorkspaces()

        if (isMounted) {
          setArchivedWorkspaces(data)
        }
      } catch {
        if (isMounted) {
          setArchivedError(
            'Unable to load archived workspaces.',
          )
        }
      } finally {
        if (isMounted) {
          setIsArchivedLoading(false)
        }
      }
    }

    void loadWorkspaces()
    void loadArchivedWorkspaces()

    return () => {
      isMounted = false
      detailRequestId.current += 1
    }
  }, [])

  function openCreateForm() {
    setEditingWorkspace(null)
    setName('')
    setDescription('')
    setFormError('')
    setIsFormOpen(true)
  }

  function openEditForm(workspace: Workspace) {
    setEditingWorkspace(workspace)
    setName(workspace.name)
    setDescription(workspace.description ?? '')
    setFormError('')
    setIsFormOpen(true)
  }

  function closeForm() {
    if (isSaving) return

    setIsFormOpen(false)
    setEditingWorkspace(null)
    setFormError('')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const trimmedName = name.trim()
    const trimmedDescription = description.trim()

    if (trimmedName.length < 2) {
      setFormError(
        'Workspace name must contain at least 2 characters.',
      )
      return
    }

    setIsSaving(true)
    setFormError('')
    setPageError('')
    setNotice('')

    try {
      if (editingWorkspace) {
        const updatedWorkspace = await updateWorkspace(
          editingWorkspace.id,
          {
            name: trimmedName,
            description: trimmedDescription || null,
          },
        )

        setWorkspaces((current) =>
          current.map((workspace) =>
            workspace.id === updatedWorkspace.id
              ? updatedWorkspace
              : workspace,
          ),
        )

        setSelectedWorkspace((current) =>
          current?.id === updatedWorkspace.id
            ? updatedWorkspace
            : current,
        )

        setNotice('Workspace updated successfully.')
      } else {
        const newWorkspace = await createWorkspace({
          name: trimmedName,
          description: trimmedDescription || null,
        })

        detailRequestId.current += 1
        setIsDetailLoading(false)

        setWorkspaces((current) => [newWorkspace, ...current])
        setSelectedWorkspace(newWorkspace)
        setNotice('Workspace created successfully.')
      }

      setIsFormOpen(false)
      setEditingWorkspace(null)
    } catch {
      setFormError(
        'Unable to save the workspace. Please try again.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function handleViewWorkspace(workspace: Workspace) {
    const requestId = ++detailRequestId.current

    setSelectedWorkspace(workspace)
    setIsDetailLoading(true)
    setPageError('')
    setNotice('')

    try {
      const details = await getWorkspace(workspace.id)

      if (requestId === detailRequestId.current) {
        setSelectedWorkspace(details)
      }
    } catch {
      if (requestId === detailRequestId.current) {
        setPageError(
          'Unable to load workspace details. Please try again.',
        )
      }
    } finally {
      if (requestId === detailRequestId.current) {
        setIsDetailLoading(false)
      }
    }
  }

  async function handleArchiveWorkspace(workspace: Workspace) {
    const confirmed = window.confirm(
      `Archive "${workspace.name}"? It will no longer appear in your active workspaces.`,
    )

    if (!confirmed) return

    setArchivingId(workspace.id)
    setPageError('')
    setNotice('')

    try {
      const archivedWorkspace = await archiveWorkspace(workspace.id)

      if (selectedWorkspace?.id === workspace.id) {
        detailRequestId.current += 1
        setIsDetailLoading(false)
      }

      setWorkspaces((current) =>
        current.filter((item) => item.id !== workspace.id),
      )

      setArchivedWorkspaces((current) => [
        archivedWorkspace,
        ...current.filter((item) => item.id !== workspace.id),
      ])

      setSelectedWorkspace((current) =>
        current?.id === workspace.id ? null : current,
      )

      setNotice(
        `"${workspace.name}" was archived successfully.`,
      )
    } catch {
      setPageError(
        'Unable to archive this workspace. Please try again.',
      )
    } finally {
      setArchivingId(null)
    }
  }

  async function handleRestoreWorkspace(workspace: Workspace) {
    setRestoringId(workspace.id)
    setArchivedError('')
    setPageError('')
    setNotice('')

    try {
      const restoredWorkspace = await restoreWorkspace(workspace.id)

      detailRequestId.current += 1
      setIsDetailLoading(false)

      setArchivedWorkspaces((current) =>
        current.filter((item) => item.id !== workspace.id),
      )

      setWorkspaces((current) => [
        restoredWorkspace,
        ...current.filter((item) => item.id !== workspace.id),
      ])

      setSelectedWorkspace(restoredWorkspace)

      setNotice(
        `"${restoredWorkspace.name}" was restored successfully.`,
      )
    } catch {
      setArchivedError(
        'Unable to restore this workspace. Please try again.',
      )
    } finally {
      setRestoringId(null)
    }
  }

  async function handleInvitationAccepted() {
    setPageError('')
    setNotice('')

    try {
      const updatedWorkspaces = await getWorkspaces()

      detailRequestId.current += 1
      setIsDetailLoading(false)

      setWorkspaces(updatedWorkspaces)

      setSelectedWorkspace((current) => {
        if (!current) return null

        return (
          updatedWorkspaces.find(
            (workspace) => workspace.id === current.id,
          ) ?? null
        )
      })

      setNotice(
        'Your team invitation was accepted successfully.',
      )
    } catch {
      setPageError(
        'Invitation accepted, but the workspace list could not be refreshed.',
      )
    }
  }

  function formatDate(value: string) {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
    }).format(new Date(value))
  }

  return (
    <section className="workspaces-page">
      <div className="workspaces-toolbar">
        <div>
          <span className="workspace-section-label">
            YOUR PROJECTS
          </span>

          <h2>All workspaces</h2>

          <p>
            Create and organize the environments and experiments
            that belong to your projects.
          </p>
        </div>

        <button
          type="button"
          className="primary-button"
          onClick={openCreateForm}
        >
          <span aria-hidden="true">+</span>
          Create workspace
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

      <TeamInvitationAcceptance
        onAccepted={handleInvitationAccepted}
      />

      {isLoading ? (
        <section className="panel workspace-loading">
          <div className="workspace-loader" />
          <p>Loading your workspaces...</p>
        </section>
      ) : workspaces.length === 0 ? (
        <section className="panel workspace-empty">
          <div className="workspace-empty-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <path
                d="M3.5 7.5A2.5 2.5 0 0 1 6 5h4l2 2h6a2.5 2.5 0 0 1 2.5 2.5v8A2.5 2.5 0 0 1 18 20H6a2.5 2.5 0 0 1-2.5-2.5v-10Z"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinejoin="round"
              />

              <path
                d="M12 11v5m-2.5-2.5h5"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
              />
            </svg>
          </div>

          <span className="workspace-section-label">
            GET STARTED
          </span>

          <h3>Your workspace starts here</h3>

          <p>
            Create your first workspace to organize a virtual
            environment, define scenarios, and run experiments.
          </p>

          <button
            type="button"
            className="primary-button"
            onClick={openCreateForm}
          >
            <span aria-hidden="true">+</span>
            Create your first workspace
          </button>
        </section>
      ) : (
        <div className="workspace-content-grid">
          <section className="workspace-list-section">
            <div className="workspace-list-heading">
              <h3>Workspaces</h3>
              <span>{workspaces.length} active</span>
            </div>

            <div className="workspace-card-list">
              {workspaces.map((workspace) => (
                <article
                  className={`panel workspace-card ${
                    selectedWorkspace?.id === workspace.id
                      ? 'workspace-card-selected'
                      : ''
                  }`}
                  key={workspace.id}
                >
                  <div className="workspace-card-top">
                    <div
                      className="workspace-card-icon"
                      aria-hidden="true"
                    >
                      <svg viewBox="0 0 24 24" fill="none">
                        <path
                          d="M3.5 7.5A2.5 2.5 0 0 1 6 5h4l2 2h6a2.5 2.5 0 0 1 2.5 2.5v8A2.5 2.5 0 0 1 18 20H6a2.5 2.5 0 0 1-2.5-2.5v-10Z"
                          stroke="currentColor"
                          strokeWidth="1.6"
                          strokeLinejoin="round"
                        />
                      </svg>
                    </div>

                    <span className="workspace-active-label">
                      Active
                    </span>
                  </div>

                  <h3>{workspace.name}</h3>

                  <p className="workspace-card-description">
                    {workspace.description ||
                      'No description has been added.'}
                  </p>

                  <div className="workspace-card-meta">
                    <span>
                      Created {formatDate(workspace.created_at)}
                    </span>
                  </div>

                  <div className="workspace-card-actions">
                    <button
                      type="button"
                      className="workspace-view-button"
                      onClick={() =>
                        void handleViewWorkspace(workspace)
                      }
                    >
                      View details
                    </button>

                    <button
                      type="button"
                      className="workspace-icon-button"
                      onClick={() => openEditForm(workspace)}
                      aria-label={`Edit ${workspace.name}`}
                      title="Edit workspace"
                    >
                      Edit
                    </button>

                    <button
                      type="button"
                      className="workspace-icon-button workspace-archive-button"
                      onClick={() =>
                        void handleArchiveWorkspace(workspace)
                      }
                      disabled={archivingId === workspace.id}
                      aria-label={`Archive ${workspace.name}`}
                      title="Archive workspace"
                    >
                      {archivingId === workspace.id
                        ? 'Archiving...'
                        : 'Archive'}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </section>

          <aside className="panel workspace-details-panel">
            {selectedWorkspace ? (
              <>
                <div className="workspace-details-heading">
                  <span className="workspace-section-label">
                    WORKSPACE DETAILS
                  </span>

                  <span className="workspace-active-label">
                    Active
                  </span>
                </div>

                {isDetailLoading ? (
                  <p className="workspace-detail-loading">
                    Refreshing workspace details...
                  </p>
                ) : (
                  <>
                    <h3>{selectedWorkspace.name}</h3>

                    <p className="workspace-detail-description">
                      {selectedWorkspace.description ||
                        'No description has been added.'}
                    </p>

                    <div className="workspace-detail-divider" />

                    <div className="workspace-detail-row">
                      <span>Workspace ID</span>
                      <strong>{selectedWorkspace.id}</strong>
                    </div>

                    <div className="workspace-detail-row">
                      <span>Owner ID</span>
                      <strong>{selectedWorkspace.owner_id}</strong>
                    </div>

                    <div className="workspace-detail-row">
                      <span>Created</span>
                      <strong>
                        {formatDate(selectedWorkspace.created_at)}
                      </strong>
                    </div>

                    <div className="workspace-detail-row">
                      <span>Last updated</span>
                      <strong>
                        {formatDate(selectedWorkspace.updated_at)}
                      </strong>
                    </div>

                    <WorkspaceActivity
                      workspaceId={selectedWorkspace.id}
                    />

                    {selectedWorkspace.team_id !== null && (
                      <div className="workspace-detail-row">
                        <span>Team ID</span>
                        <strong>
                          {selectedWorkspace.team_id}
                        </strong>
                      </div>
                    )}

                    <button
                      type="button"
                      className="secondary-button workspace-detail-edit"
                      onClick={() =>
                        openEditForm(selectedWorkspace)
                      }
                    >
                      Edit workspace
                    </button>

                    {selectedWorkspace.team_id !== null && (
                      <>
                        <TeamMembers
                          teamId={selectedWorkspace.team_id}
                        />

                        <TeamInvitationManagement
                          teamId={selectedWorkspace.team_id}
                        />
                      </>
                    )}
                  </>
                )}
              </>
            ) : (
              <div className="workspace-details-empty">
                <span className="workspace-section-label">
                  DETAILS
                </span>

                <h3>Select a workspace</h3>

                <p>
                  Choose a workspace from the list to inspect its
                  information.
                </p>
              </div>
            )}
          </aside>
        </div>
      )}

      <section className="workspace-archive-section">
        <div className="workspace-list-heading">
          <div>
            <h3>Archived Workspaces</h3>
            <p className="workspace-archive-description">
              Workspaces you've archived. Restore one whenever you
              need it again.
            </p>
          </div>

          <span>{archivedWorkspaces.length} archived</span>
        </div>

        {archivedError && (
          <div
            className="workspace-message workspace-message-error"
            role="alert"
          >
            {archivedError}
          </div>
        )}

        {isArchivedLoading ? (
          <div className="panel workspace-archive-empty">
            Loading archived workspaces...
          </div>
        ) : archivedWorkspaces.length === 0 ? (
          <div className="panel workspace-archive-empty">
            <p>No archived workspaces.</p>
          </div>
        ) : (
          <div className="workspace-card-list">
            {archivedWorkspaces.map((workspace) => (
              <article
                className="panel workspace-card"
                key={workspace.id}
              >
                <div className="workspace-card-top">
                  <div
                    className="workspace-card-icon"
                    aria-hidden="true"
                  >
                    <svg viewBox="0 0 24 24" fill="none">
                      <path
                        d="M3.5 7.5A2.5 2.5 0 0 1 6 5h4l2 2h6a2.5 2.5 0 0 1 2.5 2.5v8A2.5 2.5 0 0 1 18 20H6a2.5 2.5 0 0 1-2.5-2.5v-10Z"
                        stroke="currentColor"
                        strokeWidth="1.6"
                        strokeLinejoin="round"
                      />
                    </svg>
                  </div>

                  <span className="workspace-archived-label">
                    Archived
                  </span>
                </div>

                <h3>{workspace.name}</h3>

                <p className="workspace-card-description">
                  {workspace.description ||
                    'No description has been added.'}
                </p>

                <div className="workspace-card-meta">
                  <span>
                    Last updated {formatDate(workspace.updated_at)}
                  </span>
                </div>

                <div className="workspace-card-actions">
                  <button
                    type="button"
                    className="workspace-view-button"
                    onClick={() =>
                      void handleRestoreWorkspace(workspace)
                    }
                    disabled={restoringId !== null}
                  >
                    {restoringId === workspace.id
                      ? 'Restoring...'
                      : 'Restore workspace'}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {isFormOpen && (
        <div className="workspace-modal-overlay">
          <section
            className="workspace-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="workspace-form-title"
          >
            <div className="workspace-modal-heading">
              <div>
                <span className="workspace-section-label">
                  WORKSPACE SETUP
                </span>

                <h2 id="workspace-form-title">
                  {editingWorkspace
                    ? 'Edit workspace'
                    : 'Create workspace'}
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
              <label htmlFor="workspace-name">
                Workspace name
              </label>

              <input
                id="workspace-name"
                type="text"
                value={name}
                onChange={(event) =>
                  setName(event.target.value)
                }
                placeholder="e.g. Water Allocation Study"
                minLength={2}
                maxLength={100}
                required
                autoFocus
              />

              <label htmlFor="workspace-description">
                Description <span>(optional)</span>
              </label>

              <textarea
                id="workspace-description"
                value={description}
                onChange={(event) =>
                  setDescription(event.target.value)
                }
                placeholder="Describe the purpose of this workspace..."
                rows={4}
              />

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
                    : editingWorkspace
                      ? 'Save changes'
                      : 'Create workspace'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  )
}
