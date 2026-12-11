from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.environment import Environment
from app.models.environment_entity import EnvironmentEntity
from app.models.environment_relationship import EnvironmentRelationship
from app.models.environment_resource import EnvironmentResource
from app.models.environment_version import EnvironmentVersion
from app.models.workspace import Workspace
from app.services.workspace_access_service import workspace_access_condition
from app.simulation.contracts import (
    DemandInput,
    ReservoirInput,
    SupplyConnectionInput,
    WaterAllocationInput,
)


class SimulationSnapshotError(Exception):
    """Raised when an environment cannot produce a valid simulation snapshot."""


def _parse_decimal(
    value: object,
    *,
    description: str,
    allow_zero: bool = True,
) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise SimulationSnapshotError(
            f"{description} must be a valid decimal quantity."
        )

    if not isinstance(value, (str, int, Decimal)):
        raise SimulationSnapshotError(
            f"{description} must be a valid decimal quantity."
        )

    try:
        quantity = Decimal(value)
    except (InvalidOperation, ValueError, TypeError):
        raise SimulationSnapshotError(
            f"{description} must be a valid decimal quantity."
        ) from None

    if not quantity.is_finite() or quantity < 0:
        raise SimulationSnapshotError(
            f"{description} must be a valid decimal quantity."
        )

    if not allow_zero and quantity == 0:
        raise SimulationSnapshotError(
            f"{description} must be a capacity greater than zero."
        )

    return quantity


def build_water_allocation_snapshot(
    db: Session,
    owner_id: int,
    environment_version_id: int,
    simulation_horizon_hours: int = 24,
) -> WaterAllocationInput:
    """
    Build a deterministic, workspace-accessible snapshot from an immutable
    environment version.

    This function reads the World Model only. It does not modify
    environment data or execute a simulation.
    """

    version_statement = (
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

    version = db.scalar(version_statement)

    if version is None:
        raise SimulationSnapshotError(
            "Environment version not found."
        )

    entities_statement = (
        select(EnvironmentEntity)
        .where(
            EnvironmentEntity.environment_version_id == version.id,
        )
        .order_by(EnvironmentEntity.id.asc())
    )

    entities = list(db.scalars(entities_statement).all())

    reservoirs: list[ReservoirInput] = []
    demands: list[DemandInput] = []

    reservoir_ids: set[int] = set()
    demand_ids: set[int] = set()

    for entity in entities:
        if not isinstance(entity.attributes, dict):
            raise SimulationSnapshotError(
                f"Entity '{entity.name}' must have valid attributes."
            )

        if entity.entity_type == "Reservoir":
            resource_statement = (
                select(EnvironmentResource)
                .where(
                    EnvironmentResource.entity_id == entity.id,
                    EnvironmentResource.resource_type == "Water",
                )
                .order_by(EnvironmentResource.id.asc())
            )

            water_resources = list(
                db.scalars(resource_statement).all()
            )

            if len(water_resources) != 1:
                raise SimulationSnapshotError(
                    f"Reservoir '{entity.name}' must have exactly "
                    "one Water resource."
                )

            water_resource = water_resources[0]

            if water_resource.unit != "litres":
                raise SimulationSnapshotError(
                    f"Reservoir '{entity.name}' Water resource "
                    "must use litres."
                )

            available_water = _parse_decimal(
                water_resource.quantity,
                description=(
                    f"Reservoir '{entity.name}' available water"
                ),
            )

            reservoirs.append(
                ReservoirInput(
                    entity_id=entity.id,
                    name=entity.name,
                    available_water=available_water,
                    unit="litres",
                )
            )

            reservoir_ids.add(entity.id)

        elif entity.entity_type in {"Zone", "Hospital"}:
            if "required_water" not in entity.attributes:
                raise SimulationSnapshotError(
                    f"Entity '{entity.name}' is missing the "
                    "required_water attribute."
                )

            if "priority" not in entity.attributes:
                raise SimulationSnapshotError(
                    f"Entity '{entity.name}' is missing the "
                    "priority attribute."
                )

            required_water = _parse_decimal(
                entity.attributes["required_water"],
                description=(
                    f"Entity '{entity.name}' required_water"
                ),
            )

            priority = entity.attributes["priority"]

            if (
                isinstance(priority, bool)
                or not isinstance(priority, int)
                or not 1 <= priority <= 10
            ):
                raise SimulationSnapshotError(
                    f"Entity '{entity.name}' priority must be "
                    "between 1 and 10."
                )

            demands.append(
                DemandInput(
                    entity_id=entity.id,
                    name=entity.name,
                    entity_type=entity.entity_type,
                    required_water=required_water,
                    priority=priority,
                    unit="litres",
                )
            )

            demand_ids.add(entity.id)

        else:
            raise SimulationSnapshotError(
                f"Unsupported entity type '{entity.entity_type}' "
                f"for entity '{entity.name}'."
            )

    if not reservoirs:
        raise SimulationSnapshotError(
            "The environment must contain at least one Reservoir."
        )

    if not demands:
        raise SimulationSnapshotError(
            "The environment must contain at least one Zone or Hospital."
        )

    relationships_statement = (
        select(EnvironmentRelationship)
        .join(
            EnvironmentEntity,
            EnvironmentRelationship.source_entity_id
            == EnvironmentEntity.id,
        )
        .where(
            EnvironmentEntity.environment_version_id == version.id,
            EnvironmentRelationship.relationship_type == "supplies",
        )
        .order_by(EnvironmentRelationship.id.asc())
    )

    relationships = list(
        db.scalars(relationships_statement).all()
    )

    connections: list[SupplyConnectionInput] = []

    for relationship in relationships:
        if not isinstance(relationship.attributes, dict):
            raise SimulationSnapshotError(
                f"Supply relationship {relationship.id} "
                "must have valid attributes."
            )

        if "capacity" not in relationship.attributes:
            raise SimulationSnapshotError(
                f"Supply relationship {relationship.id} "
                "is missing its capacity attribute."
            )

        capacity = _parse_decimal(
            relationship.attributes["capacity"],
            description=(
                f"Supply relationship {relationship.id} capacity"
            ),
            allow_zero=False,
        )

        if relationship.source_entity_id not in reservoir_ids:
            raise SimulationSnapshotError(
                f"Supply relationship {relationship.id} "
                "must originate from a Reservoir."
            )

        if relationship.target_entity_id not in demand_ids:
            raise SimulationSnapshotError(
                f"Supply relationship {relationship.id} "
                "must target a Zone or Hospital."
            )

        connections.append(
            SupplyConnectionInput(
                source_entity_id=relationship.source_entity_id,
                target_entity_id=relationship.target_entity_id,
                relationship_type="supplies",
                capacity=capacity,
                unit="litres",
            )
        )

    if not connections:
        raise SimulationSnapshotError(
            "The environment must contain at least one valid "
            "supplies connection."
        )

    try:
        return WaterAllocationInput(
            environment_version_id=version.id,
            simulation_horizon_hours=simulation_horizon_hours,
            reservoirs=tuple(reservoirs),
            demands=tuple(demands),
            connections=tuple(connections),
        )
    except Exception as error:
        raise SimulationSnapshotError(
            f"Invalid water allocation environment: {error}"
        ) from error
