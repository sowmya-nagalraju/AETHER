
import { apiRequest } from './client'

import type {
  EnvironmentEntity,
  EnvironmentEntityCreate,
  EnvironmentEntityUpdate,
  EnvironmentResource,
  EnvironmentResourceCreate,
  EnvironmentRelationship,
  EnvironmentRelationshipCreate,
  EnvironmentRelationshipUpdate,
  EnvironmentResourceUpdate,
} from '../features/world-model/types'

export function updateEnvironmentResource(
  resourceId: number,
  data: EnvironmentResourceUpdate,
): Promise<EnvironmentResource> {
  return apiRequest<EnvironmentResource>(
    `/api/environment-resources/${resourceId}`,
    {
      method: 'PATCH',
      body: data,
    },
  )
}

export function getEnvironmentEntities(
  versionId: number,
): Promise<EnvironmentEntity[]> {
  return apiRequest<EnvironmentEntity[]>(
    `/api/environment-versions/${versionId}/entities`,
  )
}

export function getEnvironmentEntity(
  entityId: number,
): Promise<EnvironmentEntity> {
  return apiRequest<EnvironmentEntity>(
    `/api/environment-entities/${entityId}`,
  )
}

export function createEnvironmentEntity(
  versionId: number,
  data: EnvironmentEntityCreate,
): Promise<EnvironmentEntity> {
  return apiRequest<EnvironmentEntity>(
    `/api/environment-versions/${versionId}/entities`,
    {
      method: 'POST',
      body: data,
    },
  )
}

export function updateEnvironmentEntity(
  entityId: number,
  data: EnvironmentEntityUpdate,
): Promise<EnvironmentEntity> {
  return apiRequest<EnvironmentEntity>(
    `/api/environment-entities/${entityId}`,
    {
      method: 'PATCH',
      body: data,
    },
  )
}

export function getEnvironmentResources(
  entityId: number,
): Promise<EnvironmentResource[]> {
  return apiRequest<EnvironmentResource[]>(
    `/api/environment-entities/${entityId}/resources`,
  )
}

export function getEnvironmentResource(
  resourceId: number,
): Promise<EnvironmentResource> {
  return apiRequest<EnvironmentResource>(
    `/api/environment-resources/${resourceId}`,
  )
}

export function createEnvironmentResource(
  entityId: number,
  data: EnvironmentResourceCreate,
): Promise<EnvironmentResource> {
  return apiRequest<EnvironmentResource>(
    `/api/environment-entities/${entityId}/resources`,
    {
      method: 'POST',
      body: data,
    },
  )
}

export function getEnvironmentRelationships(
  versionId: number,
): Promise<EnvironmentRelationship[]> {
  return apiRequest<EnvironmentRelationship[]>(
    `/api/environment-versions/${versionId}/relationships`,
  )
}

export function createEnvironmentRelationship(
  data: EnvironmentRelationshipCreate,
): Promise<EnvironmentRelationship> {
  return apiRequest<EnvironmentRelationship>(
    '/api/environment-relationships',
    {
      method: 'POST',
      body: data,
    },
  )
}
export function updateEnvironmentRelationship(
  relationshipId: number,
  data: EnvironmentRelationshipUpdate,
): Promise<EnvironmentRelationship> {
  return apiRequest<EnvironmentRelationship>(
    `/api/environment-relationships/${relationshipId}`,
    {
      method: 'PATCH',
      body: data,
    },
  )
}