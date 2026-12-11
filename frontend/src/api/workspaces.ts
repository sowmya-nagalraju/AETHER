
import { apiRequest } from './client'

import type {
  CreateWorkspaceData,
  UpdateWorkspaceData,
  Workspace,
} from '../types/workspace'

export function getWorkspaces(): Promise<Workspace[]> {
  return apiRequest<Workspace[]>('/api/workspaces')
}

export function getArchivedWorkspaces(): Promise<Workspace[]> {
  return apiRequest<Workspace[]>('/api/workspaces/archived')
}

export function getWorkspace(
  workspaceId: number,
): Promise<Workspace> {
  return apiRequest<Workspace>(`/api/workspaces/${workspaceId}`)
}

export function createWorkspace(
  data: CreateWorkspaceData,
): Promise<Workspace> {
  return apiRequest<Workspace>('/api/workspaces', {
    method: 'POST',
    body: data,
  })
}

export function updateWorkspace(
  workspaceId: number,
  data: UpdateWorkspaceData,
): Promise<Workspace> {
  return apiRequest<Workspace>(`/api/workspaces/${workspaceId}`, {
    method: 'PATCH',
    body: data,
  })
}

export function archiveWorkspace(
  workspaceId: number,
): Promise<Workspace> {
  return apiRequest<Workspace>(`/api/workspaces/${workspaceId}`, {
    method: 'DELETE',
  })
}

export function restoreWorkspace(
  workspaceId: number,
): Promise<Workspace> {
  return apiRequest<Workspace>(
    `/api/workspaces/${workspaceId}/restore`,
    {
      method: 'POST',
    },
  )
}
