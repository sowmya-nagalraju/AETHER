
export interface Workspace {
  id: number
  name: string
  description: string | null
  owner_id: number
  is_archived: boolean
  created_at: string
  updated_at: string
}

export interface CreateWorkspaceData {
  name: string
  description?: string | null
}

export interface UpdateWorkspaceData {
  name?: string
  description?: string | null
}
