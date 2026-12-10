
export interface EnvironmentEntity {
  id: number
  environment_version_id: number
  entity_type: string
  name: string
  description: string | null
  position_x: number | null
  position_y: number | null
  attributes: Record<string, unknown>
  created_at: string
}

export interface EnvironmentResource {
  id: number
  entity_id: number
  resource_type: string
  quantity: string
  unit: string
  created_at: string
}

export interface EnvironmentRelationship {
  id: number
  source_entity_id: number
  target_entity_id: number
  relationship_type: string
  attributes: Record<string, unknown>
  created_at: string
}

export interface EnvironmentEntityCreate {
  entity_type: string
  name: string
  description?: string | null
  position_x?: number | null
  position_y?: number | null
  attributes?: Record<string, unknown>
}

export interface EnvironmentRelationshipUpdate {
  relationship_type?: string
  attributes?: Record<string, unknown>
}

export interface EnvironmentResourceCreate {
  resource_type: string
  quantity: string
  unit: string
}

export interface EnvironmentResourceUpdate {
  resource_type?: string
  quantity?: string
  unit?: string
}

export interface EnvironmentRelationshipCreate {
  source_entity_id: number
  target_entity_id: number
  relationship_type: string
  attributes?: Record<string, unknown>
}
export interface EnvironmentEntityUpdate {
  entity_type?: string
  name?: string
  description?: string | null
  position_x?: number | null
  position_y?: number | null
  attributes?: Record<string, unknown>
}