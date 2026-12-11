
import { useEffect, useState } from 'react'

import {
  getTeamMembers,
  getTeamMembership,
  removeTeamMember,
  updateTeamMemberRole,
} from '../../api/teams'

import type {
  TeamMember,
  TeamMemberManagement,
  TeamMemberRole,
} from '../../types/team'

import './TeamMembers.css'

interface TeamMembersProps {
  teamId: number
}

export default function TeamMembers({
  teamId,
}: TeamMembersProps) {
  const [members, setMembers] = useState<TeamMemberManagement[]>([])
  const [currentMembership, setCurrentMembership] =
    useState<TeamMember | null>(null)

  const [isLoading, setIsLoading] = useState(true)
  const [loadingError, setLoadingError] = useState('')
  const [actionError, setActionError] = useState('')
  const [notice, setNotice] = useState('')

  const [updatingMemberId, setUpdatingMemberId] =
    useState<number | null>(null)
  const [removingMemberId, setRemovingMemberId] =
    useState<number | null>(null)

  const isLeader = currentMembership?.role === 'leader'

  useEffect(() => {
    let isMounted = true

    async function loadMembers() {
      setIsLoading(true)
      setLoadingError('')
      setActionError('')
      setNotice('')
      setMembers([])
      setCurrentMembership(null)

      try {
        const membership = await getTeamMembership(teamId)

        if (!isMounted) return

        setCurrentMembership(membership)

        const data = await getTeamMembers(teamId)

        if (isMounted) {
          setMembers(data)
        }
      } catch (error) {
        if (isMounted) {
          setLoadingError(
            error instanceof Error
              ? error.message
              : 'Unable to load team members. Please try again.',
          )
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    void loadMembers()

    return () => {
      isMounted = false
    }
  }, [teamId])

  async function handleRoleChange(
    member: TeamMemberManagement,
    newRole: TeamMemberRole,
  ) {
    if (member.role === newRole) return

    setUpdatingMemberId(member.id)
    setActionError('')
    setNotice('')

    try {
      const updated = await updateTeamMemberRole(
        teamId,
        member.id,
        newRole,
      )

      setMembers((current) =>
        current.map((item) =>
          item.id === updated.id ? updated : item,
        ),
      )

      setNotice(
        `${updated.full_name}'s role was changed to ${updated.role}.`,
      )
    } catch (error) {
      setActionError(
        error instanceof Error
          ? error.message
          : 'Unable to update this member role. Please try again.',
      )
    } finally {
      setUpdatingMemberId(null)
    }
  }

  async function handleRemoveMember(
    member: TeamMemberManagement,
  ) {
    const confirmed = window.confirm(
      `Remove ${member.full_name} (${member.email}) from this team? They will lose access to team workspaces.`,
    )

    if (!confirmed) return

    setRemovingMemberId(member.id)
    setActionError('')
    setNotice('')

    try {
      await removeTeamMember(teamId, member.id)

      setMembers((current) =>
        current.filter((item) => item.id !== member.id),
      )

      setNotice(
        `${member.full_name} was removed from the team.`,
      )
    } catch (error) {
      setActionError(
        error instanceof Error
          ? error.message
          : 'Unable to remove this member. Please try again.',
      )
    } finally {
      setRemovingMemberId(null)
    }
  }

  if (isLoading) {
    return (
      <section className="team-members-panel">
        <p className="team-members-muted">
          Loading team members...
        </p>
      </section>
    )
  }

  if (loadingError || !currentMembership) {
    return (
      <section className="team-members-panel">
        <div className="team-members-heading">
          <div>
            <span className="workspace-section-label">
              TEAM COLLABORATION
            </span>
            <h3>Team members</h3>
          </div>
        </div>

        <p className="team-members-error" role="alert">
          {loadingError || 'Unable to verify team membership.'}
        </p>
      </section>
    )
  }

  return (
    <section className="team-members-panel">
      <div className="team-members-heading">
        <div>
          <span className="workspace-section-label">
            TEAM COLLABORATION
          </span>
          <h3>Team members</h3>
          <p>
            Your role: <strong>{currentMembership.role}</strong>
          </p>
        </div>

        <span className="team-members-count">
          {members.length} active
        </span>
      </div>

      {members.length === 0 ? (
        <p className="team-members-muted">
          No active team members were found.
        </p>
      ) : (
        <div className="team-member-list">
          {members.map((member) => {
            const isCurrentUser =
              member.user_id === currentMembership.user_id

            const isUpdating =
              updatingMemberId === member.id

            const isRemoving =
              removingMemberId === member.id

            const isBusy = isUpdating || isRemoving

            return (
              <article
                className="team-member-item"
                key={member.id}
              >
                <div className="team-member-identity">
                  <div
                    className="team-member-avatar"
                    aria-hidden="true"
                  >
                    {member.full_name
                      .trim()
                      .charAt(0)
                      .toUpperCase()}
                  </div>

                  <div className="team-member-information">
                    <strong>
                      {member.full_name}
                      {isCurrentUser && (
                        <span className="team-member-you">
                          You
                        </span>
                      )}
                    </strong>

                    <span>{member.email}</span>
                  </div>
                </div>

                <div className="team-member-actions">
                  {isLeader && !isCurrentUser ? (
                    <>
                      <label
                        className="team-member-role-label"
                        htmlFor={`team-member-role-${member.id}`}
                      >
                        Role
                      </label>

                      <select
                        id={`team-member-role-${member.id}`}
                        value={member.role}
                        disabled={isBusy}
                        onChange={(event) =>
                          void handleRoleChange(
                            member,
                            event.target.value as TeamMemberRole,
                          )
                        }
                      >
                        <option value="member">Member</option>
                        <option value="leader">Leader</option>
                      </select>

                      <button
                        type="button"
                        className="team-member-remove-button"
                        onClick={() =>
                          void handleRemoveMember(member)
                        }
                        disabled={isBusy}
                      >
                        {isRemoving ? 'Removing...' : 'Remove'}
                      </button>

                      {isUpdating && (
                        <span className="team-member-action-status">
                          Updating...
                        </span>
                      )}
                    </>
                  ) : (
                    <span
                      className={`team-member-role team-member-role-${member.role}`}
                    >
                      {member.role}
                    </span>
                  )}
                </div>
              </article>
            )
          })}
        </div>
      )}

      {actionError && (
        <p className="team-members-error" role="alert">
          {actionError}
        </p>
      )}

      {notice && (
        <p className="team-members-success" role="status">
          {notice}
        </p>
      )}

      {!isLeader && (
        <p className="team-members-muted">
          Only team leaders can change roles or remove members.
        </p>
      )}
    </section>
  )
}
