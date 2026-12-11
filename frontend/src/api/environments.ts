import { apiRequest } from './client'

import type {
  CreateEnvironmentData,
  Environment,
  EnvironmentDetail,
  EnvironmentVersion,
  UpdateEnvironmentData,
} from '../types/environment'

export function getEnvironments(
  workspaceId: number,
): Promise<Environment[]> {
  return apiRequest<Environment[]>(
    `/api/environments?workspace_id=${workspaceId}`,
  )
}

export function getEnvironment(
  environmentId: number,
): Promise<EnvironmentDetail> {
  return apiRequest<EnvironmentDetail>(
    `/api/environments/${environmentId}`,
  )
}

export function getEnvironmentVersions(
  environmentId: number,
): Promise<EnvironmentVersion[]> {
  return apiRequest<EnvironmentVersion[]>(
    `/api/environments/${environmentId}/versions`,
  )
}

export function createEnvironment(
  data: CreateEnvironmentData,
): Promise<Environment> {
  return apiRequest<Environment>('/api/environments', {
    method: 'POST',
    body: data,
  })
}

export function updateEnvironment(
  environmentId: number,
  data: UpdateEnvironmentData,
): Promise<Environment> {
  return apiRequest<Environment>(
    `/api/environments/${environmentId}`,
    {
      method: 'PATCH',
      body: data,
    },
  )
}

export function archiveEnvironment(
  environmentId: number,
): Promise<Environment> {
  return apiRequest<Environment>(
    `/api/environments/${environmentId}`,
    {
      method: 'DELETE',
    },
  )
}

export function getArchivedEnvironments(
  workspaceId: number,
): Promise<Environment[]> {
  return apiRequest<Environment[]>(
    `/api/environments/archived?workspace_id=${workspaceId}`,
  )
}

export function restoreEnvironment(
  environmentId: number,
): Promise<Environment> {
  return apiRequest<Environment>(
    `/api/environments/${environmentId}/restore`,
    {
      method: 'POST',
    },
  )
}
