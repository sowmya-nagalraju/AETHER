
import { apiRequest } from './client'

import type {
  AcceptTeamInvitationData,
  CreatedTeamInvitation,
  TeamInvitation,
  TeamInvitationRevocation,
  TeamMember,
  TeamMemberManagement,
  TeamMemberRole,
} from '../types/team'

export function getTeamMembership(
  teamId: number,
): Promise<TeamMember> {
  return apiRequest<TeamMember>(
    `/api/teams/${teamId}/membership`,
  )
}

export function getTeamMembers(
  teamId: number,
): Promise<TeamMemberManagement[]> {
  return apiRequest<TeamMemberManagement[]>(
    `/api/teams/${teamId}/members`,
  )
}

export function updateTeamMemberRole(
  teamId: number,
  memberId: number,
  role: TeamMemberRole,
): Promise<TeamMemberManagement> {
  return apiRequest<TeamMemberManagement>(
    `/api/teams/${teamId}/members/${memberId}`,
    {
      method: 'PATCH',
      body: { role },
    },
  )
}

export function removeTeamMember(
  teamId: number,
  memberId: number,
): Promise<TeamMemberManagement> {
  return apiRequest<TeamMemberManagement>(
    `/api/teams/${teamId}/members/${memberId}`,
    {
      method: 'DELETE',
    },
  )
}

export function getTeamInvitations(
  teamId: number,
): Promise<TeamInvitation[]> {
  return apiRequest<TeamInvitation[]>(
    `/api/teams/${teamId}/invitations`,
  )
}

export function createTeamInvitation(
  teamId: number,
  email: string,
): Promise<CreatedTeamInvitation> {
  return apiRequest<CreatedTeamInvitation>(
    `/api/teams/${teamId}/invitations`,
    {
      method: 'POST',
      body: { email },
    },
  )
}

export function revokeTeamInvitation(
  teamId: number,
  invitationId: number,
): Promise<TeamInvitationRevocation> {
  return apiRequest<TeamInvitationRevocation>(
    `/api/teams/${teamId}/invitations/${invitationId}`,
    {
      method: 'DELETE',
    },
  )
}

export function acceptTeamInvitation(
  data: AcceptTeamInvitationData,
): Promise<TeamMember> {
  return apiRequest<TeamMember>(
    '/api/team-invitations/accept',
    {
      method: 'POST',
      body: data,
    },
  )
}
