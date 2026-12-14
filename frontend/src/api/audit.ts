import { apiRequest } from './client'

import type {
  AuditEvent,
  WorkspaceActivityParams,
} from '../types/audit'

export function getWorkspaceActivity(
  workspaceId: number,
  params: WorkspaceActivityParams = {},
): Promise<AuditEvent[]> {
  const query = new URLSearchParams()

  if (params.offset !== undefined) {
    query.set('offset', String(params.offset))
  }

  if (params.limit !== undefined) {
    query.set('limit', String(params.limit))
  }

  if (params.action) {
    query.set('action', params.action)
  }

  if (params.resource_type) {
    query.set('resource_type', params.resource_type)
  }

  const queryString = query.toString()

  return apiRequest<AuditEvent[]>(
    `/api/workspaces/${workspaceId}/activity${
      queryString ? `?${queryString}` : ''
    }`,
  )
}