
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.experiment import (
    ExperimentCreate,
    ExperimentDetailResponse,
    ExperimentEvaluationResponse,
    ExperimentResponse,
    ExperimentRunCreate,
    SimulationReplayResponse,
    SimulationRunResponse,
)
from app.schemas.strategy_proposal import (
    StrategyProposalGenerate,
    StrategyProposalImportFromExecution,
    StrategyProposalResponse,
)
from app.services import (
    agent_proposal_import_service,
    experiment_service,
    strategy_proposal_service,
)
from app.simulation.snapshot_builder import SimulationSnapshotError


router = APIRouter(
    prefix="/api/experiments",
    tags=["Experiments"],
)


def handle_proposal_snapshot_error(error: SimulationSnapshotError):
    message = str(error)

    if message == "Environment version not found.":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
        ) from error

    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=message,
    ) from error


@router.post(
    "",
    response_model=ExperimentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_experiment(
    experiment_data: ExperimentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    experiment = experiment_service.create_experiment(
        db,
        current_user.id,
        experiment_data,
    )

    if experiment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment version not found.",
        )

    return experiment


@router.get(
    "",
    response_model=list[ExperimentResponse],
)
def list_experiments(
    environment_version_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return experiment_service.get_experiments(
        db,
        current_user.id,
        environment_version_id,
    )


@router.get(
    "/{experiment_id}",
    response_model=ExperimentDetailResponse,
)
def read_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    experiment = experiment_service.get_experiment(
        db,
        current_user.id,
        experiment_id,
    )

    if experiment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found.",
        )

    return experiment


@router.post(
    "/{experiment_id}/runs",
    response_model=SimulationRunResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_experiment_run(
    experiment_id: int,
    run_data: ExperimentRunCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        simulation_run = experiment_service.create_simulation_run(
            db=db,
            owner_id=current_user.id,
            experiment_id=experiment_id,
            strategy_proposal_id=run_data.strategy_proposal_id,
        )
    except SimulationSnapshotError as error:
        handle_proposal_snapshot_error(error)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if simulation_run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment or strategy proposal not found.",
        )

    return simulation_run


@router.get(
    "/{experiment_id}/evaluation",
    response_model=ExperimentEvaluationResponse,
)
def evaluate_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    evaluation = experiment_service.evaluate_experiment_runs(
        db=db,
        owner_id=current_user.id,
        experiment_id=experiment_id,
    )

    if evaluation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found.",
        )

    return evaluation


@router.post(
    "/{experiment_id}/proposals",
    response_model=list[StrategyProposalResponse],
    status_code=status.HTTP_201_CREATED,
)
def generate_experiment_proposals(
    experiment_id: int,
    request_data: StrategyProposalGenerate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        proposals = strategy_proposal_service.generate_proposals(
            db=db,
            owner_id=current_user.id,
            experiment_id=experiment_id,
            simulation_horizon_hours=request_data.simulation_horizon_hours,
        )
    except SimulationSnapshotError as error:
        handle_proposal_snapshot_error(error)

    if proposals is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found.",
        )

    return proposals


@router.get(
    "/{experiment_id}/proposals",
    response_model=list[StrategyProposalResponse],
)
def list_experiment_proposals(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposals = strategy_proposal_service.get_proposals(
        db=db,
        owner_id=current_user.id,
        experiment_id=experiment_id,
    )

    if proposals is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found.",
        )

    return proposals


@router.post(
    "/{experiment_id}/proposals/from-agent-execution",
    response_model=list[StrategyProposalResponse],
    status_code=status.HTTP_201_CREATED,
)
def import_agent_execution_proposals(
    experiment_id: int,
    request_data: StrategyProposalImportFromExecution,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        proposals = (
            agent_proposal_import_service.import_proposals_from_execution(
                db=db,
                owner_id=current_user.id,
                experiment_id=experiment_id,
                agent_execution_id=request_data.agent_execution_id,
            )
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if proposals is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment or agent execution not found.",
        )

    return proposals

def list_experiment_proposals(
    experiment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposals = strategy_proposal_service.get_proposals(
        db=db,
        owner_id=current_user.id,
        experiment_id=experiment_id,
    )

    if proposals is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment not found.",
        )

    return proposals


@router.post(
    "/{experiment_id}/proposals/{proposal_id}/approve",
    response_model=StrategyProposalResponse,
)
def approve_experiment_proposal(
    experiment_id: int,
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        proposal = strategy_proposal_service.decide_proposal(
            db=db,
            owner_id=current_user.id,
            experiment_id=experiment_id,
            proposal_id=proposal_id,
            decision="approve",
            user_id=current_user.id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if proposal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment or proposal not found.",
        )

    return proposal


@router.post(
    "/{experiment_id}/proposals/{proposal_id}/reject",
    response_model=StrategyProposalResponse,
)
def reject_experiment_proposal(
    experiment_id: int,
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        proposal = strategy_proposal_service.decide_proposal(
            db=db,
            owner_id=current_user.id,
            experiment_id=experiment_id,
            proposal_id=proposal_id,
            decision="reject",
            user_id=current_user.id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if proposal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment or proposal not found.",
        )

    return proposal


@router.post(
    "/{experiment_id}/runs/{run_id}/replay",
    response_model=SimulationReplayResponse,
)
def replay_experiment_run(
    experiment_id: int,
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        replay = experiment_service.replay_simulation_run(
            db=db,
            owner_id=current_user.id,
            experiment_id=experiment_id,
            run_id=run_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if replay is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experiment or simulation run not found.",
        )

    return replay
