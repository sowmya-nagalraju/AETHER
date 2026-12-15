
from copy import deepcopy
from decimal import Decimal

import pytest

from app.simulation.evaluation import evaluate_water_allocation
from tests.test_simulation_snapshot_builder import create_simulation_world


def build_evaluation_data(
    authenticated_client,
    db_session,
    strategy="priority_first",
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_quantity="100000",
        zone_attributes={
            "required_water": "200000",
            "priority": 10,
        },
        hospital_attributes={
            "required_water": "50000",
            "priority": 5,
        },
    )

    simulation_input = {
        "environment_version_id": world["version_id"],
        "simulation_horizon_hours": 24,
        "reservoirs": [
            {
                "entity_id": world["reservoir_id"],
                "name": "Test Reservoir",
                "available_water": "100000",
                "unit": "litres",
            }
        ],
        "demands": [
            {
                "entity_id": world["zone_id"],
                "name": "Test Zone",
                "entity_type": "Zone",
                "required_water": "200000",
                "priority": 10,
                "unit": "litres",
            },
            {
                "entity_id": world["hospital_id"],
                "name": "Test Hospital",
                "entity_type": "Hospital",
                "required_water": "50000",
                "priority": 5,
                "unit": "litres",
            },
        ],
        "connections": [
            {
                "source_entity_id": world["reservoir_id"],
                "target_entity_id": world["zone_id"],
                "relationship_type": "supplies",
                "capacity": "200000",
                "unit": "litres",
            },
            {
                "source_entity_id": world["reservoir_id"],
                "target_entity_id": world["hospital_id"],
                "relationship_type": "supplies",
                "capacity": "50000",
                "unit": "litres",
            },
        ],
    }

    experiment = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": "Evaluation Test Experiment",
        },
    )

    assert experiment.status_code == 201

    experiment_id = experiment.json()["id"]

    proposals = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert proposals.status_code == 201, proposals.text

    proposal = next(
        (
            item
            for item in proposals.json()
            if item["strategy_key"] == strategy
        ),
        None,
    )

    assert proposal is not None

    approval = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/{proposal['id']}/approve"
    )

    assert approval.status_code == 200, approval.text

    run = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert run.status_code == 201

    return simulation_input, run.json()["output"]


def test_evaluation_calculates_priority_first_metrics(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
        "priority_first",
    )

    metrics = evaluate_water_allocation(
        input_snapshot,
        output,
    )

    assert metrics.total_required_water == Decimal("250000")
    assert metrics.total_allocated_water == Decimal("100000")
    assert metrics.total_unmet_demand == Decimal("150000")

    assert metrics.overall_demand_satisfaction_rate == Decimal("40.00")
    assert metrics.hospital_demand_satisfaction_rate == Decimal("0.00")
    assert metrics.zone_demand_satisfaction_rate == Decimal("50.00")

    assert metrics.water_utilization_rate == Decimal("100.00")

    assert metrics.constraints_passed == 4
    assert metrics.constraints_total == 4
    assert metrics.constraint_compliance_rate == Decimal("100.00")


def test_evaluation_calculates_hospital_priority_metrics(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
        "essential_services_first",
    )

    metrics = evaluate_water_allocation(
        input_snapshot,
        output,
    )

    assert metrics.overall_demand_satisfaction_rate == Decimal("40.00")
    assert metrics.hospital_demand_satisfaction_rate == Decimal("100.00")
    assert metrics.zone_demand_satisfaction_rate == Decimal("25.00")


def test_evaluation_calculates_proportional_metrics(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
        "proportional",
    )

    metrics = evaluate_water_allocation(
        input_snapshot,
        output,
    )

    assert metrics.overall_demand_satisfaction_rate == Decimal("40.00")
    assert metrics.hospital_demand_satisfaction_rate == Decimal("40.00")
    assert metrics.zone_demand_satisfaction_rate == Decimal("40.00")


def test_evaluation_does_not_modify_saved_data(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    original_input = deepcopy(input_snapshot)
    original_output = deepcopy(output)

    evaluate_water_allocation(input_snapshot, output)

    assert input_snapshot == original_input
    assert output == original_output


def test_evaluation_rejects_mismatched_environment_versions(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["environment_version_id"] += 100

    with pytest.raises(ValueError, match="same environment version"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_unknown_output_destination(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["destinations"][0]["entity_id"] = 999999

    with pytest.raises(ValueError, match="missing from the input snapshot"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_handles_zero_required_demand(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    input_snapshot["demands"][0]["required_water"] = "0"
    input_snapshot["demands"][1]["required_water"] = "0"

    output["total_allocated_water"] = "0"
    output["total_unmet_demand"] = "0"
    output["allocations"] = []

    for destination in output["destinations"]:
        destination["required_water"] = "0"
        destination["allocated_water"] = "0"
        destination["unmet_demand"] = "0"

    metrics = evaluate_water_allocation(
        input_snapshot,
        output,
    )

    assert metrics.overall_demand_satisfaction_rate is None
    assert metrics.hospital_demand_satisfaction_rate is None
    assert metrics.zone_demand_satisfaction_rate is None


def test_evaluation_handles_zero_constraints(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["constraints"] = []

    metrics = evaluate_water_allocation(
        input_snapshot,
        output,
    )

    assert metrics.constraints_passed == 0
    assert metrics.constraints_total == 0
    assert metrics.constraint_compliance_rate is None


def test_evaluation_rejects_unknown_allocation_reservoir(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["allocations"][0]["source_entity_id"] = 999999

    with pytest.raises(ValueError, match="unknown reservoir"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_unknown_allocation_destination(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["allocations"][0]["target_entity_id"] = 999999

    with pytest.raises(ValueError, match="unknown demand destination"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_missing_supply_connection(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    allocation = output["allocations"][0]

    input_snapshot["connections"] = [
        connection
        for connection in input_snapshot["connections"]
        if not (
            connection["source_entity_id"]
            == allocation["source_entity_id"]
            and connection["target_entity_id"]
            == allocation["target_entity_id"]
        )
    ]

    with pytest.raises(ValueError, match="missing supply connection"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_duplicate_allocation_records(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["allocations"].append(
        deepcopy(output["allocations"][0])
    )

    with pytest.raises(ValueError, match="duplicate allocation records"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_allocation_exceeding_reservoir_supply(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    allocation = output["allocations"][0]
    destination = next(
        item
        for item in output["destinations"]
        if item["entity_id"] == allocation["target_entity_id"]
    )

    allocation["allocated_water"] = "100001"
    destination["allocated_water"] = "100001"
    destination["unmet_demand"] = str(
        Decimal(destination["required_water"]) - Decimal("100001")
    )

    output["total_allocated_water"] = "100001"
    output["total_unmet_demand"] = str(
        Decimal(output["total_unmet_demand"]) - Decimal("1")
    )

    with pytest.raises(ValueError, match="exceed available supply"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_allocation_exceeding_connection_capacity(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    allocation = output["allocations"][0]

    connection = next(
        item
        for item in input_snapshot["connections"]
        if (
            item["source_entity_id"] == allocation["source_entity_id"]
            and item["target_entity_id"] == allocation["target_entity_id"]
        )
    )

    connection["capacity"] = "99999"

    with pytest.raises(ValueError, match="exceeds connection capacity"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_destination_allocation_mismatch(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["allocations"][0]["allocated_water"] = str(
        Decimal(output["allocations"][0]["allocated_water"]) - Decimal("1")
    )

    with pytest.raises(ValueError, match="do not reconcile with destination"):
        evaluate_water_allocation(input_snapshot, output)


def test_evaluation_rejects_zero_allocation_records(
    authenticated_client,
    db_session,
):
    input_snapshot, output = build_evaluation_data(
        authenticated_client,
        db_session,
    )

    output["allocations"][0]["allocated_water"] = "0"

    with pytest.raises(ValueError, match="greater than zero"):
        evaluate_water_allocation(input_snapshot, output)
