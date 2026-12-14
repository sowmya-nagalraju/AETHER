export interface AuditEvent {
  id: number
  workspace_id: number
  actor_id: number | null
  action: string
  resource_type: string
  resource_id: number
  description: string
  metadata: Record<string, unknown>
  created_at: string
}

export interface WorkspaceActivityParams {
  offset?: number
  limit?: number
  action?: string
  resource_type?: string
}