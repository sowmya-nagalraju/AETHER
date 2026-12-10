
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.agents.contracts import ObserverReport
from app.agents.research_contracts import ResearchReport
from app.agents.service import (
    execute_observer,
    execute_research,
    execute_strategist,
)
from app.agents.strategist_contracts import StrategistReport
from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.agents import ObserverRequest
from app.simulation.snapshot_builder import SimulationSnapshotError


router = APIRouter(
    prefix="/api",
    tags=["Agents"],
)


def handle_snapshot_error(error: SimulationSnapshotError):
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
    "/environment-versions/{version_id}/observe",
    response_model=ObserverReport,
)
def observe_environment(
    version_id: int,
    request_data: ObserverRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return execute_observer(
            db=db,
            owner_id=current_user.id,
            environment_version_id=version_id,
            simulation_horizon_hours=request_data.simulation_horizon_hours,
        )

    except SimulationSnapshotError as error:
        handle_snapshot_error(error)


@router.post(
    "/environment-versions/{version_id}/research",
    response_model=ResearchReport,
)
def research_environment(
    version_id: int,
    request_data: ObserverRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return execute_research(
            db=db,
            owner_id=current_user.id,
            environment_version_id=version_id,
            simulation_horizon_hours=request_data.simulation_horizon_hours,
        )

    except SimulationSnapshotError as error:
        handle_snapshot_error(error)


@router.post(
    "/environment-versions/{version_id}/strategize",
    response_model=StrategistReport,
)
def strategize_environment(
    version_id: int,
    request_data: ObserverRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return execute_strategist(
            db=db,
            owner_id=current_user.id,
            environment_version_id=version_id,
            simulation_horizon_hours=request_data.simulation_horizon_hours,
        )

    except SimulationSnapshotError as error:
        handle_snapshot_error(error)
