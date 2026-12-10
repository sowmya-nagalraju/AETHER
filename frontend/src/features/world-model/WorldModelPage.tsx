
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import {
  createEnvironmentEntity,
  createEnvironmentResource,
  createEnvironmentRelationship,
  getEnvironmentEntities,
  getEnvironmentRelationships,
    getEnvironmentResources,
    updateEnvironmentEntity,
  updateEnvironmentRelationship,
  updateEnvironmentResource,
} from '../../api/worldModel'

import { getEnvironmentVersions } from '../../api/environments'

import type {
  Environment,
  EnvironmentVersion,
} from '../../types/environment'

import type {
  EnvironmentEntity,
  EnvironmentEntityUpdate,
    EnvironmentRelationship,
    EnvironmentRelationshipUpdate,
  EnvironmentResource,
} from './types'

import SimulationConsole from '../experiments/SimulationConsole'

import './WorldModelPage.css'

interface WorldModelPageProps {
  environment: Environment
  initialVersion: EnvironmentVersion
  onBack: () => void
}

type FormMode =
  | 'entity'
  | 'edit-entity'
   | 'resource'
  | 'edit-resource'
  | 'relationship'
  | 'edit-relationship'
  | null
export default function WorldModelPage({
  environment,
  initialVersion,
  onBack,
}: WorldModelPageProps) {
  const [versions, setVersions] = useState<EnvironmentVersion[]>([])
  const [selectedVersionId, setSelectedVersionId] =
    useState(initialVersion.id)

  const [entities, setEntities] = useState<EnvironmentEntity[]>([])
  const [relationships, setRelationships] =
    useState<EnvironmentRelationship[]>([])
  const [resources, setResources] = useState<EnvironmentResource[]>([])

  const [selectedEntityId, setSelectedEntityId] =
    useState<number | null>(null)

  const [isLoading, setIsLoading] = useState(true)
  const [isResourceLoading, setIsResourceLoading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [editingEntityId, setEditingEntityId] = useState<number | null>(null)
  const [editingRelationshipId, setEditingRelationshipId] =
    useState<number | null>(null)
  const [editingResourceId, setEditingResourceId] =
    useState<number | null>(null)
  const [formMode, setFormMode] = useState<FormMode>(null)
  const [pageError, setPageError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')

  const [entityType, setEntityType] = useState('')
  const [entityName, setEntityName] = useState('')
  const [entityDescription, setEntityDescription] = useState('')
  const [entityAttributes, setEntityAttributes] = useState('{}')
  const [positionX, setPositionX] = useState('')
  const [positionY, setPositionY] = useState('')

  const [resourceType, setResourceType] = useState('')
  const [resourceQuantity, setResourceQuantity] = useState('')
  const [resourceUnit, setResourceUnit] = useState('')

  const [sourceEntityId, setSourceEntityId] = useState('')
  const [targetEntityId, setTargetEntityId] = useState('')
  const [relationshipType, setRelationshipType] = useState('')
  const [relationshipAttributes, setRelationshipAttributes] =
    useState('{}')

  const latestVersion = versions.reduce<EnvironmentVersion | null>(
    (latest, version) =>
      !latest || version.version_number > latest.version_number
        ? version
        : latest,
    null,
  )

  const isLatestVersion =
    latestVersion?.id === selectedVersionId

  const selectedEntity =
    entities.find((entity) => entity.id === selectedEntityId) ?? null

  useEffect(() => {
    let active = true

    async function loadVersions() {
      try {
        const data = await getEnvironmentVersions(environment.id)

        if (!active) return

        setVersions(data)

        const initialExists = data.some(
          (version) => version.id === initialVersion.id,
        )

        if (!initialExists && data.length > 0) {
          setSelectedVersionId(data[data.length - 1].id)
        }
      } catch {
        if (active) {
          setPageError('Unable to load environment versions.')
        }
      }
    }

    void loadVersions()

    return () => {
      active = false
    }
  }, [environment.id, initialVersion.id])

  useEffect(() => {
    let active = true

    async function loadWorldModel() {
      setIsLoading(true)
      setPageError('')
      setNotice('')
      setSelectedEntityId(null)
      setResources([])

      try {
        const [entityData, relationshipData] = await Promise.all([
          getEnvironmentEntities(selectedVersionId),
          getEnvironmentRelationships(selectedVersionId),
        ])

        if (!active) return

        setEntities(entityData)
        setRelationships(relationshipData)
      } catch {
        if (active) {
          setPageError(
            'Unable to load the World Model. Please try again.',
          )
        }
      } finally {
        if (active) {
          setIsLoading(false)
        }
      }
    }

    void loadWorldModel()

    return () => {
      active = false
    }
  }, [selectedVersionId])

 useEffect(() => {
  if (selectedEntityId === null) {
    return
  }

  const entityId = selectedEntityId
  let active = true

  async function loadResources() {
    setIsResourceLoading(true)

    try {
      const data = await getEnvironmentResources(entityId)

        if (active) {
          setResources(data)
        }
      } catch {
        if (active) {
          setPageError('Unable to load resources for this entity.')
        }
      } finally {
        if (active) {
          setIsResourceLoading(false)
        }
      }
    }

    void loadResources()

    return () => {
      active = false
    }
  }, [selectedEntityId])

  function openForm(mode: FormMode) {
    setFormError('')
    setNotice('')
    setFormMode(mode)

    setEntityType('')
    setEntityName('')
    setEntityDescription('')
    setEntityAttributes('{}')
    setPositionX('')
    setPositionY('')

    setResourceType('')
    setResourceQuantity('')
    setResourceUnit('')

    setSourceEntityId('')
    setTargetEntityId('')
    setRelationshipType('')
    setRelationshipAttributes('{}')
  }
function openEditEntityForm() {
  if (!selectedEntity || !isLatestVersion) return

  setFormError('')
  setNotice('')
  setEditingEntityId(selectedEntity.id)

  setEntityType(selectedEntity.entity_type)
  setEntityName(selectedEntity.name)
  setEntityDescription(selectedEntity.description ?? '')
  setEntityAttributes(
    JSON.stringify(selectedEntity.attributes, null, 2),
  )
  setPositionX(
    selectedEntity.position_x === null
      ? ''
      : String(selectedEntity.position_x),
  )
  setPositionY(
    selectedEntity.position_y === null
      ? ''
      : String(selectedEntity.position_y),
  )

  setFormMode('edit-entity')
}
  function openEditRelationshipForm(
    relationship: EnvironmentRelationship,
  ) {
    if (!isLatestVersion) return

    setFormError('')
    setNotice('')
    setEditingRelationshipId(relationship.id)

    setRelationshipType(relationship.relationship_type)
    setRelationshipAttributes(
      JSON.stringify(relationship.attributes, null, 2),
    )

    setFormMode('edit-relationship')
  }
  function openEditResourceForm(resource: EnvironmentResource) {
  if (!isLatestVersion) return

  setFormError('')
  setNotice('')
  setEditingResourceId(resource.id)

  setResourceType(resource.resource_type)
  setResourceQuantity(resource.quantity)
  setResourceUnit(resource.unit)

  setFormMode('edit-resource')
}
  function closeForm() {
    if (isSaving) return
    setFormMode(null)
    setFormError('')
  }

  function parseAttributes(value: string): Record<string, unknown> {
    const parsed: unknown = JSON.parse(value)

    if (
      typeof parsed !== 'object' ||
      parsed === null ||
      Array.isArray(parsed)
    ) {
      throw new Error('Attributes must be a JSON object.')
    }

    return parsed as Record<string, unknown>
  }

  async function handleEntitySubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!isLatestVersion) return

    setIsSaving(true)
    setFormError('')
    setNotice('')

    try {
      const attributes = parseAttributes(entityAttributes)

      const data = await createEnvironmentEntity(selectedVersionId, {
        entity_type: entityType.trim(),
        name: entityName.trim(),
        description: entityDescription.trim() || null,
        position_x: positionX.trim() ? Number(positionX) : null,
        position_y: positionY.trim() ? Number(positionY) : null,
        attributes,
      })

      setEntities((current) => [...current, data])
      setSelectedEntityId(data.id)
      setResources([])
      setFormMode(null)
      setNotice('Entity created successfully.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to create entity.',
      )
    } finally {
      setIsSaving(false)
    }
  }
    async function handleResourceUpdateSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!isLatestVersion || editingResourceId === null) return

    setIsSaving(true)
    setFormError('')
    setNotice('')

    try {
      const updatedResource = await updateEnvironmentResource(
        editingResourceId,
        {
          resource_type: resourceType.trim(),
          quantity: resourceQuantity,
          unit: resourceUnit.trim(),
        },
      )

      const versionData = await getEnvironmentVersions(environment.id)

      const newVersionId = versionData.reduce<EnvironmentVersion | null>(
        (latest, version) =>
          !latest || version.version_number > latest.version_number
            ? version
            : latest,
        null,
      )?.id

      if (newVersionId === undefined || newVersionId === null) {
        throw new Error('Unable to find the newly created environment version.')
      }

      const [
        entityData,
        relationshipData,
        resourceData,
      ] = await Promise.all([
        getEnvironmentEntities(newVersionId),
        getEnvironmentRelationships(newVersionId),
        getEnvironmentResources(updatedResource.entity_id),
      ])

      setVersions(versionData)
      setSelectedVersionId(newVersionId)
      setEntities(entityData)
      setRelationships(relationshipData)
      setSelectedEntityId(updatedResource.entity_id)
      setResources(resourceData)

      setEditingResourceId(null)
      setFormMode(null)
      setNotice('Resource updated. A new immutable version was created.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to update resource.',
      )
    } finally {
      setIsSaving(false)
    }
  }
    async function handleEntityUpdateSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!isLatestVersion || editingEntityId === null) return

    setIsSaving(true)
    setFormError('')
    setNotice('')

    try {
      const attributes = parseAttributes(entityAttributes)

      const updateData: EnvironmentEntityUpdate = {
        entity_type: entityType.trim(),
        name: entityName.trim(),
        description: entityDescription.trim() || null,
        position_x: positionX.trim() ? Number(positionX) : null,
        position_y: positionY.trim() ? Number(positionY) : null,
        attributes,
      }

      const updatedEntity = await updateEnvironmentEntity(
        editingEntityId,
        updateData,
      )

      const newVersionId = updatedEntity.environment_version_id

      const [versionData, entityData, relationshipData, resourceData] =
        await Promise.all([
          getEnvironmentVersions(environment.id),
          getEnvironmentEntities(newVersionId),
          getEnvironmentRelationships(newVersionId),
          getEnvironmentResources(updatedEntity.id),
        ])

      setVersions(versionData)
      setSelectedVersionId(newVersionId)
      setEntities(entityData)
      setRelationships(relationshipData)
      setSelectedEntityId(updatedEntity.id)
      setResources(resourceData)

      setEditingEntityId(null)
      setFormMode(null)
      setNotice('Entity updated. A new immutable version was created.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to update entity.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function handleResourceSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!isLatestVersion || selectedEntityId === null) return

    setIsSaving(true)
    setFormError('')
    setNotice('')

    try {
      const data = await createEnvironmentResource(selectedEntityId, {
        resource_type: resourceType.trim(),
        quantity: resourceQuantity,
        unit: resourceUnit.trim(),
      })

      setResources((current) => [...current, data])
      setFormMode(null)
      setNotice('Resource added successfully.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to add resource.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function handleRelationshipSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!isLatestVersion) return

    setIsSaving(true)
    setFormError('')
    setNotice('')

    try {
      const attributes = parseAttributes(relationshipAttributes)

      const data = await createEnvironmentRelationship({
        source_entity_id: Number(sourceEntityId),
        target_entity_id: Number(targetEntityId),
        relationship_type: relationshipType.trim(),
        attributes,
      })

      setRelationships((current) => [...current, data])
      setFormMode(null)
      setNotice('Relationship created successfully.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to create relationship.',
      )
    } finally {
      setIsSaving(false)
    }
  }
    async function handleRelationshipUpdateSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!isLatestVersion || editingRelationshipId === null) return

    setIsSaving(true)
    setFormError('')
    setNotice('')

    try {
      const attributes = parseAttributes(relationshipAttributes)

      const updateData: EnvironmentRelationshipUpdate = {
        relationship_type: relationshipType.trim(),
        attributes,
      }

      const updatedRelationship = await updateEnvironmentRelationship(
        editingRelationshipId,
        updateData,
      )

      const newVersionId = (
        await getEnvironmentVersions(environment.id)
      ).reduce<EnvironmentVersion | null>(
        (latest, version) =>
          !latest || version.version_number > latest.version_number
            ? version
            : latest,
        null,
      )?.id

      if (newVersionId === undefined || newVersionId === null) {
        throw new Error('Unable to find the newly created environment version.')
      }

      const [versionData, entityData, relationshipData, resourceData] =
        await Promise.all([
          getEnvironmentVersions(environment.id),
          getEnvironmentEntities(newVersionId),
          getEnvironmentRelationships(newVersionId),
          getEnvironmentResources(updatedRelationship.source_entity_id),
        ])

      setVersions(versionData)
      setSelectedVersionId(newVersionId)
      setEntities(entityData)
      setRelationships(relationshipData)
      setSelectedEntityId(updatedRelationship.source_entity_id)
      setResources(resourceData)

      setEditingRelationshipId(null)
      setFormMode(null)
      setNotice('Relationship updated. A new immutable version was created.')
    } catch (error) {
      setFormError(
        error instanceof Error
          ? error.message
          : 'Unable to update relationship.',
      )
    } finally {
      setIsSaving(false)
    }
  }

  function getEntityName(id: number) {
    return entities.find((entity) => entity.id === id)?.name ??
      `Entity #${id}`
  }

  return (
    <section className="world-model-page">
      <div className="world-model-toolbar">
        <div>
          <span className="world-model-kicker">ENVIRONMENT MODEL</span>
          <h2>{environment.name}</h2>
          <p>
            Define the entities, resources and connections that make up
            this virtual environment.
          </p>
        </div>

        <button
          type="button"
          className="secondary-button"
          onClick={onBack}
        >
          Back to environments
        </button>
      </div>

      <div className="world-model-version-bar">
        <div>
          <span className="world-model-field-label">
            ENVIRONMENT VERSION
          </span>

          <select
            value={selectedVersionId}
            onChange={(event) =>
              setSelectedVersionId(Number(event.target.value))
            }
            aria-label="Select environment version"
          >
            {versions.map((version) => (
              <option key={version.id} value={version.id}>
                Version {version.version_number}
                {version.id === latestVersion?.id ? ' — Latest' : ''}
              </option>
            ))}
          </select>
        </div>

        <span
          className={`world-model-version-status ${
            isLatestVersion ? 'version-current' : 'version-readonly'
          }`}
        >
          {isLatestVersion ? 'Editable version' : 'Read-only version'}
        </span>
      </div>

      {pageError && (
        <div className="world-model-message message-error" role="alert">
          {pageError}
        </div>
      )}

      {notice && (
        <div className="world-model-message message-success" role="status">
          {notice}
        </div>
      )}

      {!isLoading && !isLatestVersion && (
        <div className="world-model-readonly-notice">
          You are viewing an older immutable version. Switch to the latest
          version to add entities, resources or relationships.
        </div>
      )}

      <div className="world-model-summary">
        <article className="world-model-stat">
          <span>ENTITIES</span>
          <strong>{entities.length}</strong>
        </article>

        <article className="world-model-stat">
          <span>RELATIONSHIPS</span>
          <strong>{relationships.length}</strong>
        </article>

        <article className="world-model-stat">
          <span>SELECTED ENTITY RESOURCES</span>
          <strong>{selectedEntity ? resources.length : '—'}</strong>
        </article>
      </div>

      <div className="world-model-layout">
        <section className="world-model-panel">
          <div className="world-model-panel-heading">
            <div>
              <h3>Entities</h3>
              <p>Objects defined in this environment version.</p>
            </div>

            <button
              type="button"
              className="primary-button"
              disabled={!isLatestVersion || isLoading}
              onClick={() => openForm('entity')}
            >
              + Add entity
            </button>
          </div>

          {isLoading ? (
            <div className="world-model-empty">Loading entities...</div>
          ) : entities.length === 0 ? (
            <div className="world-model-empty">
              <strong>No entities defined</strong>
              <span>
                Add the first entity to begin building this virtual world.
              </span>
            </div>
          ) : (
            <div className="world-model-entity-list">
              {entities.map((entity) => (
                <button
                  type="button"
                  key={entity.id}
                  className={`world-model-entity ${
                    selectedEntityId === entity.id
                      ? 'world-model-entity-selected'
                      : ''
                  }`}
                  onClick={() => {
                    setSelectedEntityId(entity.id)
                    setResources([])
                  }}
                >
                  <span className="world-model-entity-icon">
                    {entity.entity_type.charAt(0).toUpperCase()}
                  </span>

                  <span className="world-model-entity-copy">
                    <strong>{entity.name}</strong>
                    <span>{entity.entity_type}</span>
                  </span>

                  <span className="world-model-entity-id">
                    #{entity.id}
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="world-model-panel">
          <div className="world-model-panel-heading">
  <div>
    <h3>
      {selectedEntity ? selectedEntity.name : 'Entity details'}
    </h3>
    <p>
      {selectedEntity
        ? `Entity type: ${selectedEntity.entity_type}`
        : 'Select an entity to inspect its details and resources.'}
    </p>
  </div>

  {selectedEntity && (
    <button
      type="button"
      className="secondary-button"
      disabled={!isLatestVersion || isSaving}
      onClick={openEditEntityForm}
    >
      Edit entity
    </button>
  )}
</div>

          {!selectedEntity ? (
            <div className="world-model-empty">
              <strong>No entity selected</strong>
              <span>Select an entity from the list to inspect its resources.</span>
            </div>
          ) : (
            <>
              <div className="world-model-detail">
                <span>DESCRIPTION</span>
                <p>{selectedEntity.description || 'No description provided.'}</p>

                <span>POSITION</span>
                <p>
                  {selectedEntity.position_x ?? '—'} /{' '}
                  {selectedEntity.position_y ?? '—'}
                </p>

                <span>ATTRIBUTES</span>
                <pre>
                  {JSON.stringify(selectedEntity.attributes, null, 2)}
                </pre>
              </div>

              <div className="world-model-resource-heading">
                <div>
                  <h4>Resources</h4>
                  <p>Resources assigned to this entity.</p>
                </div>

                <button
  type="button"
  className="primary-button"
  disabled={!isLatestVersion}
  onClick={() => openForm('resource')}
>
  + Add resource
</button>
              </div>

              {isResourceLoading ? (
                <div className="world-model-empty">Loading resources...</div>
              ) : resources.length === 0 ? (
                <div className="world-model-inline-empty">
                  No resources assigned.
                </div>
              ) : (
               <div className="world-model-resource-list">
  {resources.map((resource) => (
    <div className="world-model-resource" key={resource.id}>
      <strong>{resource.resource_type}</strong>
      <span>
        {resource.quantity} {resource.unit}
      </span>
      <button
        type="button"
        className="secondary-button"
        disabled={!isLatestVersion || isSaving}
        onClick={() => openEditResourceForm(resource)}
      >
        Edit
      </button>
    </div>
  ))}
</div>
              )}
            </>
          )}
        </section>
      </div>

      <section className="world-model-panel world-model-relationships">
        <div className="world-model-panel-heading">
          <div>
            <h3>Relationships</h3>
            <p>Connections between entities in this version.</p>
          </div>

          <button
            type="button"
            className="primary-button"
            disabled={!isLatestVersion || entities.length < 2}
            onClick={() => openForm('relationship')}
          >
            + Add relationship
          </button>
        </div>

        {relationships.length === 0 ? (
          <div className="world-model-inline-empty">
            No relationships defined yet.
          </div>
        ) : (
          <div className="world-model-relationship-list">
                        {relationships.map((relationship) => (
              <div
                className="world-model-relationship"
                key={relationship.id}
              >
                <strong>
                  {getEntityName(relationship.source_entity_id)}
                </strong>

                <span className="relationship-type">
                  {relationship.relationship_type}
                </span>

                <strong>
                  {getEntityName(relationship.target_entity_id)}
                </strong>

                <pre>
                  {JSON.stringify(relationship.attributes, null, 2)}
                </pre>

                <button
                  type="button"
                  className="secondary-button"
                  disabled={!isLatestVersion || isSaving}
                  onClick={() => openEditRelationshipForm(relationship)}
                >
                  Edit relationship
                </button>
              </div>
            ))}
          </div>
                )}
      </section>

      <SimulationConsole
        versionId={selectedVersionId}
      />

      {formMode && (
        <div className="world-model-modal-backdrop">
          <section
            className="world-model-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="world-model-form-title"
          >
            <div className="world-model-modal-heading">
              <div>
                <span className="world-model-kicker">WORLD MODEL</span>
                <h3 id="world-model-form-title">
                                   {formMode === 'entity'
                    ? 'Add entity'
                    : formMode === 'edit-entity'
                      ? 'Edit entity'
                      : formMode === 'resource'
  ? 'Add resource'
  : formMode === 'edit-resource'
    ? 'Edit resource'
    : formMode === 'edit-relationship'
                          ? 'Edit relationship'
                          : 'Create relationship'}
                </h3>
              </div>

              <button
                type="button"
                className="world-model-modal-close"
                onClick={closeForm}
                disabled={isSaving}
                aria-label="Close form"
              >
                ×
              </button>
            </div>

            {formError && (
              <div className="world-model-message message-error" role="alert">
                {formError}
              </div>
            )}

            {(formMode === 'entity' || formMode === 'edit-entity') && (
  <form
    onSubmit={
      formMode === 'edit-entity'
        ? handleEntityUpdateSubmit
        : handleEntitySubmit
    }
  >
                <label>
                  Entity type
                  <input
                    value={entityType}
                    onChange={(event) => setEntityType(event.target.value)}
                    minLength={2}
                    maxLength={50}
                    required
                    placeholder="e.g. Reservoir, Hospital, Zone"
                  />
                </label>

                <label>
                  Entity name
                  <input
                    value={entityName}
                    onChange={(event) => setEntityName(event.target.value)}
                    minLength={2}
                    maxLength={100}
                    required
                    placeholder="Enter entity name"
                  />
                </label>

                <label>
                  Description
                  <textarea
                    value={entityDescription}
                    onChange={(event) =>
                      setEntityDescription(event.target.value)
                    }
                    maxLength={1000}
                    rows={3}
                    placeholder="Describe this entity"
                  />
                </label>

                <div className="world-model-form-grid">
                  <label>
                    Position X
                    <input
                      type="number"
                      step="any"
                      value={positionX}
                      onChange={(event) => setPositionX(event.target.value)}
                      placeholder="Optional"
                    />
                  </label>

                  <label>
                    Position Y
                    <input
                      type="number"
                      step="any"
                      value={positionY}
                      onChange={(event) => setPositionY(event.target.value)}
                      placeholder="Optional"
                    />
                  </label>
                </div>

                <label>
                  Attributes (JSON object)
                  <textarea
                    value={entityAttributes}
                    onChange={(event) =>
                      setEntityAttributes(event.target.value)
                    }
                    rows={4}
                    spellCheck={false}
                    required
                  />
                </label>

                <div className="world-model-form-actions">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={closeForm}
                    disabled={isSaving}
                  >
                    Cancel
                  </button>

                  <button
  type="submit"
  className="primary-button"
  disabled={isSaving}
>
  {isSaving
    ? formMode === 'edit-entity'
      ? 'Saving...'
      : 'Creating...'
    : formMode === 'edit-entity'
      ? 'Save changes'
      : 'Create entity'}
</button>
                </div>
              </form>
            )}

            {(formMode === 'resource' || formMode === 'edit-resource') && (
  <form
    onSubmit={
      formMode === 'edit-resource'
        ? handleResourceUpdateSubmit
        : handleResourceSubmit
    }
  >
                <label>
                  Resource type
                  <input
                    value={resourceType}
                    onChange={(event) => setResourceType(event.target.value)}
                    minLength={2}
                    maxLength={100}
                    required
                    placeholder="e.g. Water, Energy, Capacity"
                  />
                </label>

                <label>
                  Quantity
                  <input
                    type="number"
                    min="0"
                    max="99999999999999"
                    step="0.0001"
                    value={resourceQuantity}
                    onChange={(event) =>
                      setResourceQuantity(event.target.value)
                    }
                    required
                    placeholder="Enter quantity"
                  />
                </label>

                <label>
                  Unit
                  <input
                    value={resourceUnit}
                    onChange={(event) => setResourceUnit(event.target.value)}
                    minLength={1}
                    maxLength={30}
                    required
                    placeholder="e.g. litres, kWh, units"
                  />
                </label>

                <div className="world-model-form-actions">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={closeForm}
                    disabled={isSaving}
                  >
                    Cancel
                  </button>

                  <button
                    type="submit"
                    className="primary-button"
                    disabled={isSaving}
                  >
                    {isSaving
  ? 'Saving...'
  : formMode === 'edit-resource'
    ? 'Save changes'
    : 'Add resource'}
                  </button>
                </div>
              </form>
            )}

                       {(formMode === 'relationship' ||
              formMode === 'edit-relationship') && (
              <form
                onSubmit={
                  formMode === 'edit-relationship'
                    ? handleRelationshipUpdateSubmit
                    : handleRelationshipSubmit
                }
              >
                {formMode === 'relationship' && (
                  <>
                    <label>
                      Source entity
                      <select
                        value={sourceEntityId}
                        onChange={(event) =>
                          setSourceEntityId(event.target.value)
                        }
                        required
                      >
                        <option value="">Select source entity</option>
                        {entities.map((entity) => (
                          <option key={entity.id} value={entity.id}>
                            {entity.name}
                          </option>
                        ))}
                      </select>
                    </label>

                    <label>
                      Target entity
                      <select
                        value={targetEntityId}
                        onChange={(event) =>
                          setTargetEntityId(event.target.value)
                        }
                        required
                      >
                        <option value="">Select target entity</option>
                        {entities
                          .filter(
                            (entity) => String(entity.id) !== sourceEntityId,
                          )
                          .map((entity) => (
                            <option key={entity.id} value={entity.id}>
                              {entity.name}
                            </option>
                          ))}
                      </select>
                    </label>
                  </>
                )}

                <label>
                  Relationship type
                  <input
                    value={relationshipType}
                    onChange={(event) =>
                      setRelationshipType(event.target.value)
                    }
                    minLength={2}
                    maxLength={50}
                    required
                    placeholder="e.g. supplies, serves, connected_to"
                  />
                </label>

                <label>
                  Attributes (JSON object)
                  <textarea
                    value={relationshipAttributes}
                    onChange={(event) =>
                      setRelationshipAttributes(event.target.value)
                    }
                    rows={4}
                    spellCheck={false}
                    required
                  />
                </label>

                <div className="world-model-form-actions">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={closeForm}
                    disabled={isSaving}
                  >
                    Cancel
                  </button>

                  <button
                    type="submit"
                    className="primary-button"
                    disabled={isSaving}
                  >
                    {isSaving
                      ? formMode === 'edit-relationship'
                        ? 'Saving...'
                        : 'Creating...'
                      : formMode === 'edit-relationship'
                        ? 'Save changes'
                        : 'Create relationship'}
                  </button>
                </div>
              </form>
            )}
          </section>
        </div>
      )}
    </section>
  )
}
