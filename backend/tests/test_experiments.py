
import pytest
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.models.workspace import Workspace
from tests.test_simulation_snapshot_builder import create_simulation_world


def create_test_experiment(
    client,
    version_id,
    name="Coimbatore Water Experiment",
):
    return client.post(
        "/api/experiments",
        json={
            "environment_version_id": version_id,
            "name": name,
            "description": "Testing water allocation strategies.",
        },
    )

def create_approved_proposal(
    client,
    experiment_id,
    strategy_key="priority_first",
    simulation_horizon_hours=24,
):
    generated = client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={
            "simulation_horizon_hours": simulation_horizon_hours,
        },
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        (
            item
            for item in generated.json()
            if item["strategy_key"] == strategy_key
        ),
        None,
    )

    assert proposal is not None

    approved = client.post(
        f"/api/experiments/{experiment_id}/proposals/{proposal['id']}/approve"
    )

    assert approved.status_code == 200, approved.text

    approved_data = approved.json()

    assert approved_data["status"] == "approved"
    assert approved_data["approved_by_user_id"] is not None
    assert approved_data["approved_at"] is not None
    assert approved_data["rejected_by_user_id"] is None
    assert approved_data["rejected_at"] is None

    return approved_data
def test_create_experiment(authenticated_client, db_session):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] > 0
    assert data["environment_version_id"] == world["version_id"]
    assert data["name"] == "Coimbatore Water Experiment"
    assert data["description"] == "Testing water allocation strategies."
    assert "created_at" in data
    assert "updated_at" in data


def test_create_experiment_rejects_missing_environment_version(
    authenticated_client,
):
    response = create_test_experiment(
        authenticated_client,
        999999,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Environment version not found."


@pytest.mark.parametrize(
    "name",
    ["", "AB", "   "],
)
def test_create_experiment_rejects_invalid_name(
    authenticated_client,
    db_session,
    name,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": name,
        },
    )

    assert response.status_code == 422


def test_create_experiment_rejects_unknown_fields(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    response = authenticated_client.post(
        "/api/experiments",
        json={
            "environment_version_id": world["version_id"],
            "name": "Valid Experiment",
            "unexpected_field": True,
        },
    )

    assert response.status_code == 422


def test_list_experiments(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    first = create_test_experiment(
        authenticated_client,
        world["version_id"],
        "First Experiment",
    )

    second = create_test_experiment(
        authenticated_client,
        world["version_id"],
        "Second Experiment",
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = authenticated_client.get("/api/experiments")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert {
        experiment["name"]
        for experiment in data
    } == {
        "First Experiment",
        "Second Experiment",
    }


def test_list_experiments_filters_by_environment_version(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert created.status_code == 201

    response = authenticated_client.get(
        "/api/experiments",
        params={
            "environment_version_id": world["version_id"],
        },
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["environment_version_id"] == world["version_id"]


def test_read_experiment_includes_empty_runs(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = created.json()["id"]

    response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == experiment_id
    assert data["name"] == "Coimbatore Water Experiment"
    assert data["runs"] == []


def test_read_missing_experiment_returns_404(
    authenticated_client,
):
    response = authenticated_client.get(
        "/api/experiments/999999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experiment not found."


def test_experiment_routes_require_authentication(client):
    create_response = client.post(
        "/api/experiments",
        json={
            "environment_version_id": 1,
            "name": "Unauthenticated Experiment",
        },
    )

    list_response = client.get("/api/experiments")

    detail_response = client.get("/api/experiments/1")

    assert create_response.status_code == 401
    assert list_response.status_code == 401
    assert detail_response.status_code == 401


def test_experiment_is_not_accessible_to_another_user(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert created.status_code == 201

    experiment_id = created.json()["id"]

    authenticated_client.cookies.clear()

    password = "Aether-Second-Experiment-2026!"

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Experiment User",
            "email": "second.experiment@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "second.experiment@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    detail_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    list_response = authenticated_client.get("/api/experiments")

    assert detail_response.status_code == 404
    assert list_response.status_code == 200
    assert list_response.json() == []


def test_create_simulation_run_persists_actual_results(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert experiment_response.status_code == 201

    experiment_id = experiment_response.json()["id"]

    proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
    )

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["experiment_id"] == experiment_id
    assert data["run_number"] == 1
    assert data["strategy_name"] == "Priority-first greedy"
    assert data["status"] == "completed"
    assert data["simulation_horizon_hours"] == 24
    assert data["engine_version"] == "water-allocation-greedy-v1"

    assert data["input_snapshot"]["environment_version_id"] == world["version_id"]

    assert float(data["output"]["total_available_water"]) == 500000
    assert float(data["output"]["total_allocated_water"]) == 250000
    assert float(data["output"]["total_unmet_demand"]) == 0

    assert data["error_message"] is None
    assert data["started_at"] is not None
    assert data["completed_at"] is not None


def test_simulation_runs_receive_sequential_run_numbers(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = experiment_response.json()["id"]

    first_proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
        simulation_horizon_hours=24,
    )

    second_proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
        simulation_horizon_hours=48,
    )

    first = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": first_proposal["id"]},
    )

    second = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": second_proposal["id"]},
    )

    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    first_data = first.json()
    second_data = second.json()

    assert first_data["run_number"] == 1
    assert second_data["run_number"] == 2

    first_output = first_data["output"]
    second_output = second_data["output"]

    assert first_output["simulation_horizon_hours"] == 24
    assert second_output["simulation_horizon_hours"] == 48

    assert {
        key: value
        for key, value in first_output.items()
        if key != "simulation_horizon_hours"
    } == {
        key: value
        for key, value in second_output.items()
        if key != "simulation_horizon_hours"
    }


def test_read_experiment_includes_persisted_runs(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = experiment_response.json()["id"]

    proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
    )

    run_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert run_response.status_code == 201, run_response.text

    response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["runs"]) == 1
    assert data["runs"][0]["id"] == run_response.json()["id"]
    assert data["runs"][0]["run_number"] == 1
    assert data["runs"][0]["status"] == "completed"


def test_create_simulation_run_rejects_invalid_world(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
        reservoir_resources=False,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = experiment_response.json()["id"]

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert response.status_code == 422
    assert "must have exactly one Water resource" in response.json()["detail"]

    detail_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["runs"] == []


def test_create_simulation_run_requires_authentication(client):
    response = client.post(
        "/api/experiments/1/runs",
        json={"strategy_proposal_id": 1},
    )

    assert response.status_code == 401


def test_create_simulation_run_rejects_missing_experiment(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/experiments/999999/runs",
        json={"strategy_proposal_id": 1},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Experiment or strategy proposal not found."
    )


@pytest.mark.parametrize(
    ("strategy", "expected_name", "expected_engine"),
    [
        (
            "priority_first",
            "Priority-first greedy",
            "water-allocation-greedy-v1",
        ),
        (
            "proportional",
            "Proportional allocation",
            "water-allocation-proportional-v1",
        ),
        (
            "essential_services_first",
            "Essential-services-first",
            "water-allocation-essential-v1",
        ),
    ],
)
def test_simulation_run_persists_selected_strategy(
    authenticated_client,
    db_session,
    strategy,
    expected_name,
    expected_engine,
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

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert experiment_response.status_code == 201

    experiment_id = experiment_response.json()["id"]

    proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
        strategy_key=strategy,
    )

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert data["strategy_name"] == expected_name
    assert data["engine_version"] == expected_engine
    assert data["status"] == "completed"
    assert data["output"] is not None

    assert all(
        constraint["passed"]
        for constraint in data["output"]["constraints"]
    )

    if strategy == "proportional":
        destinations = {
            item["entity_id"]: item
            for item in data["output"]["destinations"]
        }

        assert float(
            destinations[world["zone_id"]]["allocated_water"]
        ) == 80000

        assert float(
            destinations[world["hospital_id"]]["allocated_water"]
        ) == 20000

    elif strategy == "essential_services_first":
        destinations = {
            item["entity_id"]: item
            for item in data["output"]["destinations"]
        }

        assert float(
            destinations[world["hospital_id"]]["allocated_water"]
        ) == 50000

        assert float(
            destinations[world["zone_id"]]["allocated_water"]
        ) == 50000


def test_simulation_run_rejects_unsupported_strategy(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = experiment_response.json()["id"]

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy": "unsupported_strategy"},
    )

    assert response.status_code == 422

    detail_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["runs"] == []


def test_simulation_run_requires_strategy_proposal_id(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = experiment_response.json()["id"]

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={},
    )

    assert response.status_code == 422

    detail_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["runs"] == []


def test_experiment_history_preserves_multiple_strategies(
    authenticated_client,
    db_session,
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

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = experiment_response.json()["id"]

    strategies = (
        "priority_first",
        "proportional",
        "essential_services_first",
    )

    for strategy in strategies:
        proposal = create_approved_proposal(
            authenticated_client,
            experiment_id,
            strategy_key=strategy,
        )

        response = authenticated_client.post(
            f"/api/experiments/{experiment_id}/runs",
            json={"strategy_proposal_id": proposal["id"]},
        )

        assert response.status_code == 201, response.text

    history_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert history_response.status_code == 200

    runs = history_response.json()["runs"]

    assert len(runs) == 3
    assert [run["run_number"] for run in runs] == [1, 2, 3]

    assert [run["strategy_name"] for run in runs] == [
        "Priority-first greedy",
        "Proportional allocation",
        "Essential-services-first",
    ]

    assert all(run["status"] == "completed" for run in runs)


def test_evaluate_experiment_returns_metrics_for_completed_runs(
    authenticated_client,
    db_session,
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

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert created.status_code == 201
    experiment_id = created.json()["id"]

    for strategy in (
        "priority_first",
        "proportional",
        "essential_services_first",
    ):
        proposal = create_approved_proposal(
            authenticated_client,
            experiment_id,
            strategy_key=strategy,
        )

        run_response = authenticated_client.post(
            f"/api/experiments/{experiment_id}/runs",
            json={"strategy_proposal_id": proposal["id"]},
        )

        assert run_response.status_code == 201, run_response.text

    response = authenticated_client.get(
        f"/api/experiments/{experiment_id}/evaluation"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["experiment_id"] == experiment_id
    assert data["evaluation_version"] == "water-allocation-evaluation-v1"
    assert len(data["runs"]) == 3

    assert [run["run_number"] for run in data["runs"]] == [1, 2, 3]

    priority, proportional, essential = data["runs"]

    assert priority["strategy_name"] == "Priority-first greedy"
    assert priority["metrics"]["overall_demand_satisfaction_rate"] == "40.00"
    assert priority["metrics"]["hospital_demand_satisfaction_rate"] == "0.00"
    assert priority["metrics"]["zone_demand_satisfaction_rate"] == "50.00"

    assert proportional["strategy_name"] == "Proportional allocation"
    assert proportional["metrics"]["hospital_demand_satisfaction_rate"] == "40.00"
    assert proportional["metrics"]["zone_demand_satisfaction_rate"] == "40.00"

    assert essential["strategy_name"] == "Essential-services-first"
    assert essential["metrics"]["hospital_demand_satisfaction_rate"] == "100.00"
    assert essential["metrics"]["zone_demand_satisfaction_rate"] == "25.00"

    assert all(
        run["metrics"]["constraint_compliance_rate"] == "100.00"
        for run in data["runs"]
    )


def test_persistent_run_rejects_pending_proposal(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = created.json()["id"]

    generated = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        item
        for item in generated.json()
        if item["strategy_key"] == "priority_first"
    )

    assert proposal["status"] == "pending"

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Only approved strategy proposals can be executed."
    )

    detail = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert detail.status_code == 200
    assert detail.json()["runs"] == []


def test_persistent_run_rejects_rejected_proposal(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = created.json()["id"]

    generated = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        item
        for item in generated.json()
        if item["strategy_key"] == "priority_first"
    )

    rejected = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/{proposal['id']}/reject"
    )

    assert rejected.status_code == 200, rejected.text

    rejected_data = rejected.json()

    assert rejected_data["status"] == "rejected"
    assert rejected_data["rejected_by_user_id"] is not None
    assert rejected_data["rejected_at"] is not None
    assert rejected_data["approved_by_user_id"] is None
    assert rejected_data["approved_at"] is None

    response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Only approved strategy proposals can be executed."
    )

    detail = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert detail.status_code == 200
    assert detail.json()["runs"] == []
@pytest.mark.parametrize(
    ("initial_decision", "second_decision"),
    [
        ("approve", "approve"),
        ("approve", "reject"),
        ("reject", "reject"),
        ("reject", "approve"),
    ],
)
def test_proposal_cannot_be_decided_more_than_once(
    authenticated_client,
    db_session,
    initial_decision,
    second_decision,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert created.status_code == 201

    experiment_id = created.json()["id"]

    generated = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        item
        for item in generated.json()
        if item["strategy_key"] == "priority_first"
    )

    first_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{proposal['id']}/{initial_decision}"
    )

    assert first_response.status_code == 200, first_response.text
    assert first_response.json()["status"] == (
        "approved" if initial_decision == "approve" else "rejected"
    )

    second_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{proposal['id']}/{second_decision}"
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "Only pending proposals can be decided."
    )


def test_another_user_cannot_decide_or_execute_proposal(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert created.status_code == 201

    experiment_id = created.json()["id"]

    generated = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposal = next(
        item
        for item in generated.json()
        if item["strategy_key"] == "priority_first"
    )

    authenticated_client.cookies.clear()

    password = "Aether-Second-Experiment-2026!"

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Experiment User",
            "email": "second.experiment@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "second.experiment@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    approve_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{proposal['id']}/approve"
    )

    reject_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{proposal['id']}/reject"
    )

    run_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert approve_response.status_code == 404
    assert reject_response.status_code == 404
    assert run_response.status_code == 404

def test_persistent_run_rejects_proposal_from_another_experiment(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    first_created = create_test_experiment(
        authenticated_client,
        world["version_id"],
        name="First experiment",
    )

    second_created = create_test_experiment(
        authenticated_client,
        world["version_id"],
        name="Second experiment",
    )

    assert first_created.status_code == 201
    assert second_created.status_code == 201

    first_id = first_created.json()["id"]
    second_id = second_created.json()["id"]

    proposal = create_approved_proposal(
        authenticated_client,
        first_id,
    )

    response = authenticated_client.post(
        f"/api/experiments/{second_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Experiment or strategy proposal not found."
    )

    second_detail = authenticated_client.get(
        f"/api/experiments/{second_id}"
    )

    assert second_detail.status_code == 200
    assert second_detail.json()["runs"] == []


def test_evaluate_experiment_with_no_runs_returns_empty_list(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = created.json()["id"]

    response = authenticated_client.get(
        f"/api/experiments/{experiment_id}/evaluation"
    )

    assert response.status_code == 200
    assert response.json()["experiment_id"] == experiment_id
    assert response.json()["runs"] == []


def test_experiment_evaluation_requires_authentication(client):
    response = client.get("/api/experiments/1/evaluation")

    assert response.status_code == 401


def test_experiment_evaluation_is_not_accessible_to_another_user(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    created = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    experiment_id = created.json()["id"]

    proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
    )

    run_response = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert run_response.status_code == 201, run_response.text

    authenticated_client.cookies.clear()

    password = "Aether-Second-Experiment-2026!"

    registration = authenticated_client.post(
        "/api/auth/register",
        json={
            "full_name": "Second Experiment User",
            "email": "second.experiment@example.com",
            "password": password,
        },
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/api/auth/login",
        json={
            "email": "second.experiment@example.com",
            "password": password,
        },
    )

    assert login.status_code == 200

    response = authenticated_client.get(
        f"/api/experiments/{experiment_id}/evaluation"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Experiment not found."

def test_same_approved_proposal_can_be_executed_multiple_times(
    authenticated_client,
    db_session,
):
    world = create_simulation_world(
        authenticated_client,
        db_session,
    )

    experiment_response = create_test_experiment(
        authenticated_client,
        world["version_id"],
    )

    assert experiment_response.status_code == 201

    experiment_id = experiment_response.json()["id"]

    proposal = create_approved_proposal(
        authenticated_client,
        experiment_id,
    )

    first_run = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    second_run = authenticated_client.post(
        f"/api/experiments/{experiment_id}/runs",
        json={"strategy_proposal_id": proposal["id"]},
    )

    assert first_run.status_code == 201, first_run.text
    assert second_run.status_code == 201, second_run.text

    first_data = first_run.json()
    second_data = second_run.json()

    # Both runs must reference the same approved proposal.
    assert first_data["strategy_proposal_id"] == proposal["id"]
    assert second_data["strategy_proposal_id"] == proposal["id"]

    # Each execution must create a separate run.
    assert first_data["id"] != second_data["id"]
    assert first_data["run_number"] == 1
    assert second_data["run_number"] == 2

    assert first_data["status"] == "completed"
    assert second_data["status"] == "completed"

    # Each run retains its own execution snapshot and output.
    assert first_data["input_snapshot"] == second_data["input_snapshot"]
    assert first_data["output"] == second_data["output"]

    # Executing the proposal must not alter its approval.
    proposals_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}/proposals"
    )

    assert proposals_response.status_code == 200

    saved_proposal = next(
        item
        for item in proposals_response.json()
        if item["id"] == proposal["id"]
    )

    assert saved_proposal["status"] == "approved"
    assert saved_proposal["approved_by_user_id"] == (
        proposal["approved_by_user_id"]
    )
    assert saved_proposal["approved_at"] == proposal["approved_at"]
    assert saved_proposal["rejected_by_user_id"] is None
    assert saved_proposal["rejected_at"] is None

    # Experiment history must contain both independent executions.
    history_response = authenticated_client.get(
        f"/api/experiments/{experiment_id}"
    )

    assert history_response.status_code == 200

    runs = history_response.json()["runs"]

    assert len(runs) == 2
    assert [run["run_number"] for run in runs] == [1, 2]
    assert {run["id"] for run in runs} == {
        first_data["id"],
        second_data["id"],
    }
def test_team_member_can_generate_and_read_proposals_but_only_leader_can_decide(
    authenticated_client,
    db_session,
):
    client = authenticated_client

    # -----------------------------------------------------
    # Create the leader's simulation environment.
    # -----------------------------------------------------

    world = create_simulation_world(
        client,
        db_session,
    )

    leader = db_session.query(User).filter_by(
        email="workspace.test@example.com",
    ).one()

    team = Team(
        name="Proposal Approval Team",
        creator_id=leader.id,
    )

    db_session.add(team)
    db_session.flush()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=leader.id,
            role="leader",
            status="active",
        )
    )

    workspace = db_session.query(Workspace).filter_by(
        owner_id=leader.id,
    ).one()

    workspace.team_id = team.id
    db_session.flush()

    # -----------------------------------------------------
    # Create an experiment in the shared workspace.
    # -----------------------------------------------------

    experiment_response = create_test_experiment(
        client,
        world["version_id"],
        "Shared Team Proposal Experiment",
    )

    assert experiment_response.status_code == 201

    experiment_id = experiment_response.json()["id"]

    # -----------------------------------------------------
    # Register and authenticate a team member.
    # -----------------------------------------------------

    client.cookies.clear()

    member_email = "proposal.team.member@example.com"
    member_password = "Aether-Proposal-Member-2026!"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Proposal Team Member",
            "email": member_email,
            "password": member_password,
        },
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={
            "email": member_email,
            "password": member_password,
        },
    )

    assert login.status_code == 200

    member = db_session.query(User).filter_by(
        email=member_email,
    ).one()

    db_session.add(
        TeamMember(
            team_id=team.id,
            user_id=member.id,
            role="member",
            status="active",
        )
    )

    db_session.flush()

    # -----------------------------------------------------
    # Active member can generate and read proposals.
    # -----------------------------------------------------

    generated = client.post(
        f"/api/experiments/{experiment_id}/proposals",
        json={"simulation_horizon_hours": 24},
    )

    assert generated.status_code == 201, generated.text

    proposals = generated.json()

    assert len(proposals) >= 2

    listed = client.get(
        f"/api/experiments/{experiment_id}/proposals"
    )

    assert listed.status_code == 200
    assert len(listed.json()) == len(proposals)

    first_proposal_id = proposals[0]["id"]
    second_proposal_id = proposals[1]["id"]

    # -----------------------------------------------------
    # Active member cannot approve or reject proposals.
    # -----------------------------------------------------

    member_approval = client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{first_proposal_id}/approve"
    )

    assert member_approval.status_code == 404

    member_rejection = client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{second_proposal_id}/reject"
    )

    assert member_rejection.status_code == 404

    # -----------------------------------------------------
    # Team leader retains approval and rejection authority.
    # -----------------------------------------------------

    client.cookies.clear()

    leader_login = client.post(
        "/api/auth/login",
        json={
            "email": "workspace.test@example.com",
            "password": "Aether-Workspace-Test-2026!",
        },
    )

    assert leader_login.status_code == 200

    leader_approval = client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{first_proposal_id}/approve"
    )

    assert leader_approval.status_code == 200
    assert leader_approval.json()["status"] == "approved"
    assert leader_approval.json()["approved_by_user_id"] == leader.id

    leader_rejection = client.post(
        f"/api/experiments/{experiment_id}/proposals/"
        f"{second_proposal_id}/reject"
    )

    assert leader_rejection.status_code == 200
    assert leader_rejection.json()["status"] == "rejected"
    assert leader_rejection.json()["rejected_by_user_id"] == leader.id