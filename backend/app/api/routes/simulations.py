
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.simulation import WaterAllocationRequest
from app.simulation.contracts import WaterAllocationOutput
from app.simulation.snapshot_builder import SimulationSnapshotError
from app.simulation.simulation_service import execute_water_allocation


router = APIRouter(
    prefix="/api",
    tags=["Simulations"],
)


@router.post(
    "/environment-versions/{version_id}/simulate",
    response_model=WaterAllocationOutput,
)
def simulate_water_allocation(
    version_id: int,
    request_data: WaterAllocationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return execute_water_allocation(
            db=db,
            owner_id=current_user.id,
            environment_version_id=version_id,
            simulation_horizon_hours=request_data.simulation_horizon_hours,
        )

    except SimulationSnapshotError as error:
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
