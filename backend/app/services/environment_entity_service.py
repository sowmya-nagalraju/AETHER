
from copy import deepcopy
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.environment import Environment
from app.models.environment_entity import EnvironmentEntity
from app.models.environment_relationship import EnvironmentRelationship
from app.models.environment_resource import EnvironmentResource
from app.services.workspace_access_service import workspace_access_condition
from app.models.environment_version import EnvironmentVersion
from app.models.workspace import Workspace
from app.schemas.environment import (
    EnvironmentEntityCreate,
    EnvironmentEntityResponse,
    EnvironmentEntityUpdate,
)


def get_owned_environment_version(
    db: Session,
    owner_id: int,
    environment_version_id: int,
) -> EnvironmentVersion | None:
    statement = (
        select(EnvironmentVersion)
        .join(
            Environment,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            EnvironmentVersion.id == environment_version_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    return db.scalar(statement)



def create_environment_entity(
    db: Session,
    owner_id: int,
    environment_version_id: int,
    entity_data: EnvironmentEntityCreate,
) -> EnvironmentEntity | None:
    version = get_owned_environment_version(
        db,
        owner_id,
        environment_version_id,
    )

    if version is None:
        return None

    latest_version_id = db.scalar(
        select(EnvironmentVersion.id)
        .where(
            EnvironmentVersion.environment_id
            == version.environment_id
        )
        .order_by(EnvironmentVersion.version_number.desc())
        .limit(1)
    )

    if latest_version_id != environment_version_id:
        raise ValueError(
            "Entities can only be added to the latest environment version."
        )

    entity = EnvironmentEntity(
        environment_version_id=environment_version_id,
        entity_type=entity_data.entity_type,
        name=entity_data.name,
        description=entity_data.description,
        position_x=entity_data.position_x,
        position_y=entity_data.position_y,
        attributes=entity_data.attributes,
    )

    try:
        db.add(entity)
        db.commit()
        db.refresh(entity)
    except Exception:
        db.rollback()
        raise

    return entity



def get_environment_entities(
    db: Session,
    owner_id: int,
    environment_version_id: int,
) -> list[EnvironmentEntity]:
    version = get_owned_environment_version(
        db,
        owner_id,
        environment_version_id,
    )

    if version is None:
        return []

    statement = (
        select(EnvironmentEntity)
        .where(
            EnvironmentEntity.environment_version_id
            == environment_version_id
        )
        .order_by(EnvironmentEntity.id.asc())
    )

    return list(db.scalars(statement).all())


def get_environment_entity(
    db: Session,
    owner_id: int,
    entity_id: int,
) -> EnvironmentEntity | None:
    statement = (
        select(EnvironmentEntity)
        .join(
            EnvironmentVersion,
            EnvironmentEntity.environment_version_id
            == EnvironmentVersion.id,
        )
        .join(
            Environment,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            EnvironmentEntity.id == entity_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    return db.scalar(statement)
def update_environment_entity(
    db: Session,
    owner_id: int,
    entity_id: int,
    entity_data: EnvironmentEntityUpdate,
) -> EnvironmentEntity | None:
    entity_statement = (
        select(EnvironmentEntity)
        .join(
            EnvironmentVersion,
            EnvironmentEntity.environment_version_id
            == EnvironmentVersion.id,
        )
        .join(
            Environment,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .join(
            Workspace,
            Environment.workspace_id == Workspace.id,
        )
        .where(
            EnvironmentEntity.id == entity_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    old_entity = db.scalar(entity_statement)

    if old_entity is None:
        return None

    environment_statement = (
        select(Environment)
        .where(
            Environment.id
            == (
                select(EnvironmentVersion.environment_id)
                .where(
                    EnvironmentVersion.id
                    == old_entity.environment_version_id
                )
                .scalar_subquery()
            )
        )
        .with_for_update()
    )

    environment = db.scalar(environment_statement)

    if environment is None:
        return None

    latest_version = db.scalar(
        select(EnvironmentVersion)
        .where(
            EnvironmentVersion.environment_id == environment.id,
        )
        .order_by(EnvironmentVersion.version_number.desc())
        .limit(1)
    )

    if latest_version is None:
        raise RuntimeError("Environment has no initial version.")

    if old_entity.environment_version_id != latest_version.id:
        raise ValueError(
            "Only entities in the latest environment version can be updated."
        )

    update_data = entity_data.model_dump(exclude_unset=True)

    try:
        new_version = EnvironmentVersion(
            environment_id=environment.id,
            version_number=latest_version.version_number + 1,
            name=latest_version.name,
            description=latest_version.description,
            configuration=deepcopy(latest_version.configuration),
        )

        db.add(new_version)
        db.flush()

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

        for source_entity in old_entities:
            new_entity = EnvironmentEntity(
                environment_version_id=new_version.id,
                entity_type=source_entity.entity_type,
                name=source_entity.name,
                description=source_entity.description,
                position_x=source_entity.position_x,
                position_y=source_entity.position_y,
                attributes=deepcopy(source_entity.attributes),
            )

            db.add(new_entity)
            db.flush()

            entity_id_map[source_entity.id] = new_entity.id

        old_resources = db.scalars(
            select(EnvironmentResource)
            .join(
                EnvironmentEntity,
                EnvironmentResource.entity_id == EnvironmentEntity.id,
            )
            .where(
                EnvironmentEntity.environment_version_id
                == latest_version.id
            )
            .order_by(EnvironmentResource.id.asc())
        ).all()

        for old_resource in old_resources:
            new_entity_id = entity_id_map.get(old_resource.entity_id)

            if new_entity_id is None:
                raise RuntimeError(
                    "Cannot copy a resource with an entity "
                    "outside the source environment version."
                )

            db.add(
                EnvironmentResource(
                    entity_id=new_entity_id,
                    resource_type=old_resource.resource_type,
                    quantity=old_resource.quantity,
                    unit=old_resource.unit,
                )
            )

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

        new_entity_id = entity_id_map[entity_id]

        updated_entity = db.get(EnvironmentEntity, new_entity_id)

        if updated_entity is None:
            raise RuntimeError("Updated entity could not be retrieved.")

        for field, value in update_data.items():
            setattr(updated_entity, field, value)

        db.commit()

        db.refresh(updated_entity)

    except Exception:
        db.rollback()
        raise

    return updated_entity


def remove_environment_entity(
    db: Session,
    owner_id: int,
    entity_id: int,
) -> EnvironmentVersion | None:
    entity = get_environment_entity(db, owner_id, entity_id)

    if entity is None:
        return None

    try:
        environment = db.scalar(
            select(Environment)
            .join(
                EnvironmentVersion,
                EnvironmentVersion.environment_id == Environment.id,
            )
            .where(
                EnvironmentVersion.id == entity.environment_version_id,
            )
            .with_for_update()
        )

        if environment is None:
            return None

        latest_version = db.scalar(
            select(EnvironmentVersion)
            .where(
                EnvironmentVersion.environment_id == environment.id,
            )
            .order_by(EnvironmentVersion.version_number.desc())
            .limit(1)
        )

        if latest_version is None:
            raise RuntimeError("Environment has no initial version.")

        if entity.environment_version_id != latest_version.id:
            raise ValueError(
                "Only entities in the latest environment version "
                "can be removed."
            )

        new_version = EnvironmentVersion(
            environment_id=environment.id,
            version_number=latest_version.version_number + 1,
            name=latest_version.name,
            description=latest_version.description,
            configuration=deepcopy(latest_version.configuration),
        )

        db.add(new_version)
        db.flush()

        old_entities = list(
            db.scalars(
                select(EnvironmentEntity)
                .where(
                    EnvironmentEntity.environment_version_id
                    == latest_version.id,
                    EnvironmentEntity.id != entity_id,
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

        old_resources = db.scalars(
            select(EnvironmentResource)
            .join(
                EnvironmentEntity,
                EnvironmentResource.entity_id == EnvironmentEntity.id,
            )
            .where(
                EnvironmentEntity.environment_version_id
                == latest_version.id,
            )
            .order_by(EnvironmentResource.id.asc())
        ).all()

        for resource in old_resources:
            new_entity_id = entity_id_map.get(resource.entity_id)

            if new_entity_id is None:
                continue

            db.add(
                EnvironmentResource(
                    entity_id=new_entity_id,
                    resource_type=resource.resource_type,
                    quantity=resource.quantity,
                    unit=resource.unit,
                )
            )

        old_relationships = db.scalars(
            select(EnvironmentRelationship)
            .join(
                EnvironmentEntity,
                EnvironmentRelationship.source_entity_id
                == EnvironmentEntity.id,
            )
            .where(
                EnvironmentEntity.environment_version_id
                == latest_version.id,
            )
            .order_by(EnvironmentRelationship.id.asc())
        ).all()

        for relationship in old_relationships:
            new_source_id = entity_id_map.get(
                relationship.source_entity_id
            )
            new_target_id = entity_id_map.get(
                relationship.target_entity_id
            )

            if new_source_id is None or new_target_id is None:
                continue

            db.add(
                EnvironmentRelationship(
                    source_entity_id=new_source_id,
                    target_entity_id=new_target_id,
                    relationship_type=relationship.relationship_type,
                    attributes=deepcopy(relationship.attributes),
                )
            )

        db.commit()
        db.refresh(new_version)

    except Exception:
        db.rollback()
        raise

    return new_version
