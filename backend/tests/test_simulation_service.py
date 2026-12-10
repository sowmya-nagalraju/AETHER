
from decimal import Decimal

import pytest

from app.simulation.snapshot_builder import SimulationSnapshotError
from app.simulation.simulation_service import execute_water_allocation
from tests.test_simulation_snapshot_builder import create_simulation_world


def test_execute_water_allocation_success(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    result = execute_water_allocation(
        db=db_session,
        owner_id=world["owner_id"],
        environment_version_id=world["version_id"],
    )

    assert result.environment_version_id == world["version_id"]
    assert result.simulation_horizon_hours == 24

    assert result.total_available_water == Decimal("500000")
    assert result.total_allocated_water == Decimal("250000")
    assert result.total_unmet_demand == Decimal("0")

    assert len(result.allocations) == 2
    assert len(result.destinations) == 2
    assert all(constraint.passed for constraint in result.constraints)


def test_execute_water_allocation_respects_priority(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_quantity="100000",
    )

    result = execute_water_allocation(
        db=db_session,
        owner_id=world["owner_id"],
        environment_version_id=world["version_id"],
    )

    hospital = next(
        destination
        for destination in result.destinations
        if destination.entity_id == world["hospital_id"]
    )

    zone = next(
        destination
        for destination in result.destinations
        if destination.entity_id == world["zone_id"]
    )

    assert hospital.allocated_water == Decimal("50000")
    assert hospital.unmet_demand == Decimal("0")

    assert zone.allocated_water == Decimal("50000")
    assert zone.unmet_demand == Decimal("150000")

    assert result.total_allocated_water == Decimal("100000")
    assert result.total_unmet_demand == Decimal("150000")


def test_execute_water_allocation_custom_horizon(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    result = execute_water_allocation(
        db=db_session,
        owner_id=world["owner_id"],
        environment_version_id=world["version_id"],
        simulation_horizon_hours=48,
    )

    assert result.simulation_horizon_hours == 48
    assert result.total_available_water == Decimal("500000")


def test_execute_water_allocation_rejects_wrong_owner(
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
        execute_water_allocation(
            db=db_session,
            owner_id=world["owner_id"] + 1,
            environment_version_id=world["version_id"],
        )


def test_execute_water_allocation_rejects_invalid_world(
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
        execute_water_allocation(
            db=db_session,
            owner_id=world["owner_id"],
            environment_version_id=world["version_id"],
        )


def test_execute_water_allocation_is_deterministic(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    first = execute_water_allocation(
        db=db_session,
        owner_id=world["owner_id"],
        environment_version_id=world["version_id"],
    )

    second = execute_water_allocation(
        db=db_session,
        owner_id=world["owner_id"],
        environment_version_id=world["version_id"],
    )

    assert first == second
