
export interface Team {
  id: number
  name: string
  description: string | null
  creator_id: number
  is_archived: boolean
  created_at: string
  updated_at: string
}

export type TeamMemberRole = 'leader' | 'member'

export interface TeamMember {
  id: number
  team_id: number
  user_id: number
  role: TeamMemberRole
  status: string
  joined_at: string | null
  left_at: string | null
  created_at: string
}

export interface TeamMemberManagement extends TeamMember {
  full_name: string
  email: string
}

export interface TeamInvitation {
  id: number
  team_id: number
  email: string
  status: string
  expires_at: string
  accepted_at: string | null
  revoked_at: string | null
  created_at: string
}

export interface CreatedTeamInvitation extends TeamInvitation {
  token: string
}

export interface AcceptTeamInvitationData {
  token: string
}

export interface TeamInvitationRevocation {
  invitation_id: number
  status: string
}
