
from decimal import Decimal

import pytest

from app.models.environment_entity import EnvironmentEntity
from app.models.environment_relationship import EnvironmentRelationship
from app.models.environment_resource import EnvironmentResource
from app.models.workspace import Workspace
from app.simulation.snapshot_builder import (
    SimulationSnapshotError,
    build_water_allocation_snapshot,
)


def create_simulation_world(
    client,
    db_session,
    *,
    reservoir_quantity="500000",
    zone_attributes=None,
    hospital_attributes=None,
    reservoir_resources=True,
    zone_connection_capacity="200000",
    hospital_connection_capacity="50000",
):
    workspace_response = client.post(
        "/api/workspaces",
        json={"name": "Simulation Snapshot Workspace"},
    )
    assert workspace_response.status_code == 201

    workspace_id = workspace_response.json()["id"]

    environment_response = client.post(
        "/api/environments",
        json={
            "workspace_id": workspace_id,
            "name": "Water Allocation Simulation",
            "description": "Snapshot builder test environment.",
            "configuration": {"domain": "water_allocation"},
        },
    )
    assert environment_response.status_code == 201

    environment_id = environment_response.json()["id"]

    versions_response = client.get(
        f"/api/environments/{environment_id}/versions"
    )
    assert versions_response.status_code == 200

    version_id = versions_response.json()[0]["id"]

    workspace = db_session.get(Workspace, workspace_id)
    assert workspace is not None

    reservoir = EnvironmentEntity(
        environment_version_id=version_id,
        entity_type="Reservoir",
        name="Siruvani Reservoir",
        attributes={},
    )

    zone = EnvironmentEntity(
        environment_version_id=version_id,
        entity_type="Zone",
        name="Central Zone",
        attributes=(
            zone_attributes
            if zone_attributes is not None
            else {
                "required_water": "200000",
                "priority": 5,
            }
        ),
    )

    hospital = EnvironmentEntity(
        environment_version_id=version_id,
        entity_type="Hospital",
        name="Central Hospital",
        attributes=(
            hospital_attributes
            if hospital_attributes is not None
            else {
                "required_water": "50000",
                "priority": 10,
            }
        ),
    )

    db_session.add_all([reservoir, zone, hospital])
    db_session.flush()

    if reservoir_resources:
        db_session.add(
            EnvironmentResource(
                entity_id=reservoir.id,
                resource_type="Water",
                quantity=Decimal(reservoir_quantity),
                unit="litres",
            )
        )

    db_session.add_all(
        [
            EnvironmentRelationship(
                source_entity_id=reservoir.id,
                target_entity_id=zone.id,
                relationship_type="supplies",
                attributes={"capacity": zone_connection_capacity},
            ),
            EnvironmentRelationship(
                source_entity_id=reservoir.id,
                target_entity_id=hospital.id,
                relationship_type="supplies",
                attributes={"capacity": hospital_connection_capacity},
            ),
        ]
    )

    db_session.flush()

    return {
        "owner_id": workspace.owner_id,
        "version_id": version_id,
        "reservoir_id": reservoir.id,
        "zone_id": zone.id,
        "hospital_id": hospital.id,
    }


def test_build_valid_water_allocation_snapshot(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    snapshot = build_water_allocation_snapshot(
        db=db_session,
        owner_id=world["owner_id"],
        environment_version_id=world["version_id"],
    )

    assert snapshot.environment_version_id == world["version_id"]
    assert snapshot.simulation_horizon_hours == 24

    assert len(snapshot.reservoirs) == 1
    assert snapshot.reservoirs[0].entity_id == world["reservoir_id"]
    assert snapshot.reservoirs[0].name == "Siruvani Reservoir"
    assert snapshot.reservoirs[0].available_water == Decimal("500000")

    assert len(snapshot.demands) == 2

    zone = next(
        demand
        for demand in snapshot.demands
        if demand.entity_id == world["zone_id"]
    )
    hospital = next(
        demand
        for demand in snapshot.demands
        if demand.entity_id == world["hospital_id"]
    )

    assert zone.entity_type == "Zone"
    assert zone.required_water == Decimal("200000")
    assert zone.priority == 5

    assert hospital.entity_type == "Hospital"
    assert hospital.required_water == Decimal("50000")
    assert hospital.priority == 10

    assert len(snapshot.connections) == 2
    assert {
        (
            connection.source_entity_id,
            connection.target_entity_id,
            connection.capacity,
        )
        for connection in snapshot.connections
    } == {
        (
            world["reservoir_id"],
            world["zone_id"],
            Decimal("200000"),
        ),
        (
            world["reservoir_id"],
            world["hospital_id"],
            Decimal("50000"),
        ),
    }


def test_snapshot_is_deterministic(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    first = build_water_allocation_snapshot(
        db_session,
        world["owner_id"],
        world["version_id"],
    )

    second = build_water_allocation_snapshot(
        db_session,
        world["owner_id"],
        world["version_id"],
    )

    assert first == second


def test_snapshot_rejects_wrong_owner(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    with pytest.raises(
        SimulationSnapshotError,
        match="Environment version not found",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"] + 1,
            world["version_id"],
        )


def test_snapshot_rejects_missing_water_resource(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_resources=False,
    )

    with pytest.raises(
        SimulationSnapshotError,
        match="must have exactly one Water resource",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"],
            world["version_id"],
        )


def test_snapshot_rejects_missing_required_water(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        zone_attributes={"priority": 5},
    )

    with pytest.raises(
        SimulationSnapshotError,
        match="missing the required_water attribute",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"],
            world["version_id"],
        )


def test_snapshot_rejects_invalid_priority(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        zone_attributes={
            "required_water": "200000",
            "priority": 11,
        },
    )

    with pytest.raises(
        SimulationSnapshotError,
        match="priority must be between 1 and 10",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"],
            world["version_id"],
        )


def test_snapshot_rejects_invalid_demand_quantity(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        zone_attributes={
            "required_water": "not-a-number",
            "priority": 5,
        },
    )

    with pytest.raises(
        SimulationSnapshotError,
        match="valid decimal quantity",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"],
            world["version_id"],
        )


def test_snapshot_rejects_missing_connection_capacity(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        zone_connection_capacity=None,
    )

    relationship = db_session.query(
        EnvironmentRelationship
    ).filter_by(
        target_entity_id=world["zone_id"],
    ).one()

    relationship.attributes = {}

    with pytest.raises(
        SimulationSnapshotError,
        match="is missing its capacity attribute",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"],
            world["version_id"],
        )


def test_snapshot_rejects_zero_connection_capacity(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        zone_connection_capacity="0",
    )

    with pytest.raises(
        SimulationSnapshotError,
        match="capacity greater than zero",
    ):
        build_water_allocation_snapshot(
            db_session,
            world["owner_id"],
            world["version_id"],
        )
