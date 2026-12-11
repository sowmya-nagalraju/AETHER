from copy import deepcopy

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.environment import Environment
from app.models.environment_entity import EnvironmentEntity
from app.models.environment_relationship import EnvironmentRelationship
from app.models.environment_resource import EnvironmentResource
from app.models.environment_version import EnvironmentVersion
from app.models.workspace import Workspace
from app.schemas.environment import EnvironmentCreate, EnvironmentUpdate
from app.services.audit_service import record_audit_event
from app.services.workspace_access_service import workspace_access_condition


def create_environment(
    db: Session,
    owner_id: int,
    environment_data: EnvironmentCreate,
) -> Environment | None:
    workspace_statement = select(Workspace).where(
        Workspace.id == environment_data.workspace_id,
        workspace_access_condition(owner_id),
        Workspace.is_archived.is_(False),
    )

    workspace = db.scalar(workspace_statement)

    if workspace is None:
        return None

    environment = Environment(
        workspace_id=workspace.id,
        name=environment_data.name,
        description=environment_data.description,
    )

    try:
        db.add(environment)
        db.flush()

        initial_version = EnvironmentVersion(
            environment_id=environment.id,
            version_number=1,
            name=environment.name,
            description=environment.description,
            configuration=environment_data.configuration,
        )

        db.add(initial_version)

        record_audit_event(
            db,
            workspace_id=workspace.id,
            actor_id=owner_id,
            action="environment.created",
            resource_type="Environment",
            resource_id=environment.id,
            description=f"Created environment '{environment.name}'.",
        )

        db.commit()
        db.refresh(environment)

    except Exception:
        db.rollback()
        raise

    return environment


def get_environments(
    db: Session,
    owner_id: int,
    workspace_id: int,
) -> list[Environment]:
    statement = (
        select(Environment)
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            Environment.workspace_id == workspace_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
        .order_by(Environment.created_at.desc())
    )

    return list(db.scalars(statement).all())


def get_environment(
    db: Session,
    owner_id: int,
    environment_id: int,
) -> Environment | None:
    statement = (
        select(Environment)
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            Environment.id == environment_id,
           workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    return db.scalar(statement)


def get_environment_versions(
    db: Session,
    environment_id: int,
) -> list[EnvironmentVersion]:
    statement = (
        select(EnvironmentVersion)
        .where(
            EnvironmentVersion.environment_id == environment_id,
        )
        .order_by(EnvironmentVersion.version_number.asc())
    )

    return list(db.scalars(statement).all())



def update_environment(
    db: Session,
    owner_id: int,
    environment_id: int,
    environment_data: EnvironmentUpdate,
) -> Environment | None:
    statement = (
        select(Environment)
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            Environment.id == environment_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
        .with_for_update()
    )

    environment = db.scalar(statement)

    if environment is None:
        return None

    latest_version_statement = (
        select(EnvironmentVersion)
        .where(
            EnvironmentVersion.environment_id == environment.id,
        )
        .order_by(EnvironmentVersion.version_number.desc())
        .limit(1)
    )

    latest_version = db.scalar(latest_version_statement)

    if latest_version is None:
        raise RuntimeError(
            "Environment has no initial version."
        )

    update_data = environment_data.model_dump(
        exclude_unset=True,
    )

    new_name = update_data.get("name", environment.name)
    new_description = update_data.get(
        "description",
        environment.description,
    )
    new_configuration = update_data.get(
        "configuration",
        latest_version.configuration,
    )

    try:
        # Create the next immutable version.
        new_version = EnvironmentVersion(
            environment_id=environment.id,
            version_number=latest_version.version_number + 1,
            name=new_name,
            description=new_description,
            configuration=deepcopy(new_configuration),
        )

        db.add(new_version)
        db.flush()

        # Copy entities and build an old-ID to new-ID mapping.
        old_entities = list(
            db.scalars(
                select(EnvironmentEntity)
                .where(
                    EnvironmentEntity.environment_version_id
                    == latest_version.id
                )
                .order_by(EnvironmentEntity.id.asc())
            ).all()
        )

        entity_id_map: dict[int, int] = {}

        for old_entity in old_entities:
            new_entity = EnvironmentEntity(
                environment_version_id=new_version.id,
                entity_type=old_entity.entity_type,
                name=old_entity.name,
                description=old_entity.description,
                position_x=old_entity.position_x,
                position_y=old_entity.position_y,
                attributes=deepcopy(old_entity.attributes),
            )

            db.add(new_entity)
            db.flush()

            entity_id_map[old_entity.id] = new_entity.id

        # Copy resources using the newly created entity IDs.
        for old_entity_id, new_entity_id in entity_id_map.items():
            old_resources = db.scalars(
                select(EnvironmentResource)
                .where(
                    EnvironmentResource.entity_id == old_entity_id
                )
                .order_by(EnvironmentResource.id.asc())
            ).all()

            for old_resource in old_resources:
                db.add(
                    EnvironmentResource(
                        entity_id=new_entity_id,
                        resource_type=old_resource.resource_type,
                        quantity=old_resource.quantity,
                        unit=old_resource.unit,
                    )
                )

        # Copy relationships using the new entity IDs.
        old_relationships = db.scalars(
            select(EnvironmentRelationship)
            .join(
                EnvironmentEntity,
                EnvironmentRelationship.source_entity_id
                == EnvironmentEntity.id,
            )
            .where(
                EnvironmentEntity.environment_version_id
                == latest_version.id
            )
            .order_by(EnvironmentRelationship.id.asc())
        ).all()

        for old_relationship in old_relationships:
            new_source_id = entity_id_map.get(
                old_relationship.source_entity_id
            )
            new_target_id = entity_id_map.get(
                old_relationship.target_entity_id
            )

            if new_source_id is None or new_target_id is None:
                raise RuntimeError(
                    "Cannot copy a relationship with an entity "
                    "outside the source environment version."
                )

            db.add(
                EnvironmentRelationship(
                    source_entity_id=new_source_id,
                    target_entity_id=new_target_id,
                    relationship_type=old_relationship.relationship_type,
                    attributes=deepcopy(old_relationship.attributes),
                )
            )

        # Update the current environment metadata.
        environment.name = new_name
        environment.description = new_description

        record_audit_event(
            db,
            workspace_id=environment.workspace_id,
            actor_id=owner_id,
            action="environment.version_created",
            resource_type="Environment",
            resource_id=environment.id,
            description=(
                f"Created version {new_version.version_number} "
                f"of environment '{environment.name}'."
            ),
            metadata={
                "version_number": new_version.version_number,
            },
        )

        db.commit()
        db.refresh(environment)

    except Exception:
        db.rollback()
        raise

    return environment

def archive_environment(
    db: Session,
    owner_id: int,
    environment_id: int,
) -> Environment | None:
    statement = (
        select(Environment)
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            Environment.id == environment_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    environment = db.scalar(statement)

    if environment is None:
        return None

    try:
        environment.is_archived = True

        record_audit_event(
            db,
            workspace_id=environment.workspace_id,
            actor_id=owner_id,
            action="environment.archived",
            resource_type="Environment",
            resource_id=environment.id,
            description=f"Archived environment '{environment.name}'.",
        )

        db.commit()
        db.refresh(environment)

    except Exception:
        db.rollback()
        raise

    return environment

def get_archived_environments(
    db: Session,
    owner_id: int,
    workspace_id: int,
) -> list[Environment]:
    statement = (
        select(Environment)
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            Environment.workspace_id == workspace_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(True),
        )
        .order_by(Environment.updated_at.desc())
    )

    return list(db.scalars(statement).all())


def restore_environment(
    db: Session,
    owner_id: int,
    environment_id: int,
) -> Environment | None:
    statement = (
        select(Environment)
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            Environment.id == environment_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(True),
        )
        .with_for_update()
    )

    environment = db.scalar(statement)

    if environment is None:
        return None

    try:
        environment.is_archived = False

        record_audit_event(
            db,
            workspace_id=environment.workspace_id,
            actor_id=owner_id,
            action="environment.restored",
            resource_type="Environment",
            resource_id=environment.id,
            description=f"Restored environment '{environment.name}'.",
        )

        db.commit()
        db.refresh(environment)

    except Exception:
        db.rollback()
        raise

    return environment
