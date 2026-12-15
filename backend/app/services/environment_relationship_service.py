
from copy import deepcopy

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.environment import Environment
from app.models.environment_entity import EnvironmentEntity
from app.models.environment_relationship import EnvironmentRelationship
from app.models.environment_resource import EnvironmentResource
from app.models.environment_version import EnvironmentVersion
from app.models.workspace import Workspace
from app.schemas.environment_relationship import (
    EnvironmentRelationshipCreate,
)
from app.services.workspace_access_service import workspace_access_condition


def create_environment_relationship(
    db: Session,
    owner_id: int,
    relationship_data: EnvironmentRelationshipCreate,
) -> EnvironmentRelationship | None:

    source_entity = db.scalar(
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
            EnvironmentEntity.id
            == relationship_data.source_entity_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    if source_entity is None:
        return None

    target_entity = db.scalar(
        select(EnvironmentEntity).where(
            EnvironmentEntity.id
            == relationship_data.target_entity_id,
        )
    )

    if target_entity is None:
        return None

    if source_entity.id == target_entity.id:
        raise ValueError(
            "An entity cannot be related to itself."
        )

    if (
        source_entity.environment_version_id
        != target_entity.environment_version_id
    ):
        raise ValueError(
            "Both entities must belong to the same environment version."
        )

    # Lock the parent environment before checking the latest version.
    environment = db.scalar(
        select(Environment)
        .join(
            EnvironmentVersion,
            EnvironmentVersion.environment_id == Environment.id,
        )
        .where(
            EnvironmentVersion.id == source_entity.environment_version_id,
        )
        .with_for_update()
    )

    if environment is None:
        return None

    latest_version_id = db.scalar(
        select(EnvironmentVersion.id)
        .where(
            EnvironmentVersion.environment_id == environment.id,
        )
        .order_by(EnvironmentVersion.version_number.desc())
        .limit(1)
    )

    if latest_version_id != source_entity.environment_version_id:
        raise ValueError(
            "Relationships can only be created in the latest environment version."
        )

    duplicate = db.scalar(
        select(EnvironmentRelationship).where(
            EnvironmentRelationship.source_entity_id
            == source_entity.id,
            EnvironmentRelationship.target_entity_id
            == target_entity.id,
            EnvironmentRelationship.relationship_type
            == relationship_data.relationship_type,
        )
    )

    if duplicate is not None:
        raise ValueError(
            "This relationship already exists."
        )

    relationship = EnvironmentRelationship(
        source_entity_id=source_entity.id,
        target_entity_id=target_entity.id,
        relationship_type=relationship_data.relationship_type,
        attributes=relationship_data.attributes,
    )

    try:
        db.add(relationship)
        db.commit()
        db.refresh(relationship)

    except Exception:
        db.rollback()
        raise

    return relationship


def get_environment_relationships(
    db: Session,
    owner_id: int,
    environment_version_id: int,
) -> list[EnvironmentRelationship]:

    statement = (
        select(EnvironmentRelationship)
        .join(
            EnvironmentEntity,
            EnvironmentRelationship.source_entity_id
            == EnvironmentEntity.id,
        )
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
            EnvironmentEntity.environment_version_id
            == environment_version_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
        .order_by(EnvironmentRelationship.created_at.asc())
    )

    return list(db.scalars(statement).all())


def get_environment_relationship(
    db: Session,
    owner_id: int,
    relationship_id: int,
) -> EnvironmentRelationship | None:

    statement = (
        select(EnvironmentRelationship)
        .join(
            EnvironmentEntity,
            EnvironmentRelationship.source_entity_id
            == EnvironmentEntity.id,
        )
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
            EnvironmentRelationship.id == relationship_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    return db.scalar(statement)


def update_environment_relationship(
    db: Session,
    owner_id: int,
    relationship_id: int,
    relationship_data,
) -> EnvironmentRelationship | None:

    relationship_statement = (
        select(EnvironmentRelationship)
        .join(
            EnvironmentEntity,
            EnvironmentRelationship.source_entity_id
            == EnvironmentEntity.id,
        )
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
            EnvironmentRelationship.id == relationship_id,
            workspace_access_condition(owner_id),
            Workspace.is_archived.is_(False),
            Environment.is_archived.is_(False),
        )
    )

    old_relationship = db.scalar(relationship_statement)

    if old_relationship is None:
        return None

    environment_statement = (
        select(Environment)
        .where(
            Environment.id
            == (
                select(EnvironmentVersion.environment_id)
                .where(
                    EnvironmentVersion.id
                    == (
                        select(EnvironmentEntity.environment_version_id)
                        .where(
                            EnvironmentEntity.id
                            == old_relationship.source_entity_id
                        )
                        .scalar_subquery()
                    )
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

    source_entity = db.get(
        EnvironmentEntity,
        old_relationship.source_entity_id,
    )

    if (
        source_entity is None
        or source_entity.environment_version_id != latest_version.id
    ):
        raise ValueError(
            "Only relationships in the latest environment version "
            "can be updated."
        )

    update_data = relationship_data.model_dump(exclude_unset=True)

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

        updated_relationship = None

        for old_item in old_relationships:
            new_source_id = entity_id_map.get(old_item.source_entity_id)
            new_target_id = entity_id_map.get(old_item.target_entity_id)

            if new_source_id is None or new_target_id is None:
                raise RuntimeError(
                    "Cannot copy a relationship with an entity "
                    "outside the source environment version."
                )

            new_attributes = deepcopy(old_item.attributes)
            new_type = old_item.relationship_type

            if old_item.id == relationship_id:
                if "attributes" in update_data:
                    new_attributes = update_data["attributes"]

                if "relationship_type" in update_data:
                    new_type = update_data["relationship_type"]

            new_item = EnvironmentRelationship(
                source_entity_id=new_source_id,
                target_entity_id=new_target_id,
                relationship_type=new_type,
                attributes=new_attributes,
            )

            db.add(new_item)
            db.flush()

            if old_item.id == relationship_id:
                updated_relationship = new_item

        if updated_relationship is None:
            raise RuntimeError(
                "Updated relationship could not be retrieved."
            )

        db.commit()
        db.refresh(updated_relationship)

    except Exception:
        db.rollback()
        raise

    return updated_relationship
