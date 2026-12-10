
export interface Environment {
  id: number
  workspace_id: number
  name: string
  description: string | null
  is_archived: boolean
  created_at: string
  updated_at: string
}

export interface EnvironmentVersion {
  id: number
  environment_id: number
  version_number: number
  name: string
  description: string | null
  configuration: Record<string, unknown>
  created_at: string
}

export interface EnvironmentDetail extends Environment {
  versions: EnvironmentVersion[]
}

export interface CreateEnvironmentData {
  workspace_id: number
  name: string
  description?: string | null
  configuration?: Record<string, unknown>
}

export interface UpdateEnvironmentData {
  name?: string
  description?: string | null
  configuration?: Record<string, unknown>
}
