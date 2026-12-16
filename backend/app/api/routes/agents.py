
from fastapi import APIRouter, Depends, HTTPException, Query, status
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
from app.schemas.agents import (
    AgentExecutionCreate,
    AgentExecutionResponse,
    AgentExecutionStageResponse,
    ObserverRequest,
)
from app.services import agent_orchestration_service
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


def build_execution_response(execution, stages):
    response = AgentExecutionResponse.model_validate(execution)

    return response.model_copy(
        update={
            "stages": [
                AgentExecutionStageResponse.model_validate(stage)
                for stage in stages
            ]
        }
    )


@router.post(
    "/agent-executions",
    response_model=AgentExecutionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_agent_execution(
    request_data: AgentExecutionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    execution = agent_orchestration_service.create_agent_execution(
        db=db,
        user_id=current_user.id,
        environment_version_id=request_data.environment_version_id,
        simulation_horizon_hours=request_data.simulation_horizon_hours,
    )

    if execution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Environment version not found.",
        )

    stages = agent_orchestration_service.get_agent_execution_stages(
        db=db,
        execution_id=execution.id,
    )

    return build_execution_response(execution, stages)


@router.get(
    "/workspaces/{workspace_id}/agent-executions",
    response_model=list[AgentExecutionResponse],
)
def list_agent_executions(
    workspace_id: int,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    executions = agent_orchestration_service.list_agent_executions(
        db=db,
        user_id=current_user.id,
        workspace_id=workspace_id,
        offset=offset,
        limit=limit,
    )

    if executions is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )

    return [
        build_execution_response(
            execution,
            agent_orchestration_service.get_agent_execution_stages(
                db=db,
                execution_id=execution.id,
            ),
        )
        for execution in executions
    ]


@router.get(
    "/agent-executions/{execution_id}",
    response_model=AgentExecutionResponse,
)
def read_agent_execution(
    execution_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    execution = agent_orchestration_service.get_agent_execution(
        db=db,
        user_id=current_user.id,
        execution_id=execution_id,
    )

    if execution is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent execution not found.",
        )

    stages = agent_orchestration_service.get_agent_execution_stages(
        db=db,
        execution_id=execution.id,
    )

    return build_execution_response(execution, stages)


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
