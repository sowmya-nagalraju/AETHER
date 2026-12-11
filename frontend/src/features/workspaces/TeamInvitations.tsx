
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import {
  acceptTeamInvitation,
  createTeamInvitation,
  getTeamInvitations,
  getTeamMembership,
  revokeTeamInvitation,
} from '../../api/teams'

import type { TeamInvitation } from '../../types/team'

import './TeamInvitations.css'

interface TeamInvitationAcceptanceProps {
  onAccepted?: () => Promise<void> | void
}

export function TeamInvitationAcceptance({
  onAccepted,
}: TeamInvitationAcceptanceProps) {
  const [token, setToken] = useState('')
  const [isAccepting, setIsAccepting] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  async function handleAccept(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const trimmedToken = token.trim()

    if (!trimmedToken) {
      setError('Enter the invitation token.')
      return
    }

    setIsAccepting(true)
    setError('')
    setNotice('')

    try {
      const membership = await acceptTeamInvitation({
        token: trimmedToken,
      })

      setToken('')
      setNotice(
        `Invitation accepted. You are now an active member of team ${membership.team_id}.`,
      )

      await onAccepted?.()
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to accept this invitation. Check the token and try again.',
      )
    } finally {
      setIsAccepting(false)
    }
  }

  return (
    <section className="team-invitation-panel team-accept-panel">
      <div className="team-invitation-heading">
        <div>
          <span className="workspace-section-label">
            TEAM ACCESS
          </span>
          <h3>Accept a team invitation</h3>
          <p>
            Already have an AETHER account? Enter the invitation
            token you received to join a team.
          </p>
        </div>
      </div>

      <form
        className="team-invitation-form team-accept-form"
        onSubmit={handleAccept}
      >
        <label htmlFor="team-accept-token">
          Invitation token
        </label>

        <input
          id="team-accept-token"
          type="text"
          value={token}
          onChange={(event) => setToken(event.target.value)}
          placeholder="Paste your invitation token"
          maxLength={512}
          required
        />

        <button
          type="submit"
          className="primary-button"
          disabled={isAccepting}
        >
          {isAccepting ? 'Accepting...' : 'Accept invitation'}
        </button>
      </form>

      {error && (
        <p className="team-invitation-error" role="alert">
          {error}
        </p>
      )}

      {notice && (
        <p className="team-invitation-success" role="status">
          {notice}
        </p>
      )}
    </section>
  )
}

interface TeamInvitationManagementProps {
  teamId: number
}

export function TeamInvitationManagement({
  teamId,
}: TeamInvitationManagementProps) {
  const [membershipRole, setMembershipRole] = useState('')
  const [invitations, setInvitations] = useState<TeamInvitation[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isCreating, setIsCreating] = useState(false)
  const [revokingId, setRevokingId] = useState<number | null>(null)

  const [email, setEmail] = useState('')
  const [createdToken, setCreatedToken] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let isMounted = true

    async function loadTeamAccess() {
      try {
        const membership = await getTeamMembership(teamId)

        if (!isMounted) return

        setMembershipRole(membership.role)

        if (membership.role === 'leader') {
          const data = await getTeamInvitations(teamId)

          if (isMounted) {
            setInvitations(data)
          }
        }
      } catch {
        if (isMounted) {
          setError(
            'Unable to load team membership or invitation details.',
          )
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    void loadTeamAccess()

    return () => {
      isMounted = false
    }
  }, [teamId])

  async function handleCreateInvitation(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    const trimmedEmail = email.trim()

    if (!trimmedEmail) {
      setError('Enter the email address of an existing AETHER user.')
      return
    }

    setIsCreating(true)
    setError('')
    setNotice('')
    setCreatedToken('')

    try {
      const created = await createTeamInvitation(
        teamId,
        trimmedEmail,
      )

      setCreatedToken(created.token)
      setEmail('')

      const updatedInvitations = await getTeamInvitations(teamId)
      setInvitations(updatedInvitations)

      setNotice(
        `Invitation created for ${created.email}. Copy the token below and share it with the invited user.`,
      )
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to create the invitation. Please try again.',
      )
    } finally {
      setIsCreating(false)
    }
  }

  async function handleRevokeInvitation(
    invitation: TeamInvitation,
  ) {
    const confirmed = window.confirm(
      `Revoke the pending invitation for ${invitation.email}?`,
    )

    if (!confirmed) return

    setRevokingId(invitation.id)
    setError('')
    setNotice('')
    setCreatedToken('')

    try {
      await revokeTeamInvitation(teamId, invitation.id)

      setInvitations((current) =>
        current.filter((item) => item.id !== invitation.id),
      )

      setNotice(`Invitation for ${invitation.email} was revoked.`)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to revoke this invitation. Please try again.',
      )
    } finally {
      setRevokingId(null)
    }
  }

  if (isLoading) {
    return (
      <section className="team-invitation-panel">
        <p className="team-invitation-muted">
          Loading team access...
        </p>
      </section>
    )
  }

  if (!membershipRole) {
    return (
      <section className="team-invitation-panel">
        <p className="team-invitation-error" role="alert">
          {error || 'Unable to verify your membership in this team.'}
        </p>
      </section>
    )
  }

  return (
    <section className="team-invitation-panel">
      <div className="team-invitation-heading">
        <div>
          <span className="workspace-section-label">
            TEAM COLLABORATION
          </span>
          <h3>Team invitations</h3>
          <p>
            Your team role: <strong>{membershipRole}</strong>
          </p>
        </div>
      </div>

      {membershipRole === 'leader' ? (
        <>
          <form
            className="team-invitation-form"
            onSubmit={handleCreateInvitation}
          >
            <label htmlFor={`team-invite-email-${teamId}`}>
              Invite an existing AETHER user
            </label>

            <div className="team-invitation-input-row">
              <input
                id={`team-invite-email-${teamId}`}
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="user@example.com"
                required
              />

              <button
                type="submit"
                className="primary-button"
                disabled={isCreating}
              >
                {isCreating ? 'Creating...' : 'Create invitation'}
              </button>
            </div>
          </form>

          {createdToken && (
            <div className="team-created-token">
              <strong>Invitation token</strong>
              <p>
                This token is shown only when the invitation is
                created. Share it securely with the invited user.
              </p>
              <code>{createdToken}</code>
            </div>
          )}

          <div className="team-pending-heading">
            <h4>Pending invitations</h4>
            <span>{invitations.length}</span>
          </div>

          {invitations.length === 0 ? (
            <p className="team-invitation-muted">
              There are no pending invitations.
            </p>
          ) : (
            <div className="team-invitation-list">
              {invitations.map((invitation) => (
                <div
                  className="team-invitation-item"
                  key={invitation.id}
                >
                  <div>
                    <strong>{invitation.email}</strong>
                    <span>
                      Expires {new Date(
                        invitation.expires_at,
                      ).toLocaleDateString()}
                    </span>
                  </div>

                  <button
                    type="button"
                    className="team-revoke-button"
                    onClick={() =>
                      void handleRevokeInvitation(invitation)
                    }
                    disabled={revokingId === invitation.id}
                  >
                    {revokingId === invitation.id
                      ? 'Revoking...'
                      : 'Revoke'}
                  </button>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <p className="team-invitation-muted">
          You are an active team member. Invitation management
          is available to team leaders.
        </p>
      )}

      {error && (
        <p className="team-invitation-error" role="alert">
          {error}
        </p>
      )}

      {notice && (
        <p className="team-invitation-success" role="status">
          {notice}
        </p>
      )}
    </section>
  )
}
