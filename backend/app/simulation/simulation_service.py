
from sqlalchemy.orm import Session

from app.simulation.contracts import WaterAllocationOutput
from app.simulation.engine import run_water_allocation
from app.simulation.snapshot_builder import (
    build_water_allocation_snapshot,
)


def execute_water_allocation(
    db: Session,
    owner_id: int,
    environment_version_id: int,
    simulation_horizon_hours: int = 24,
) -> WaterAllocationOutput:
    """
    Build a validated World Model snapshot and execute
    the deterministic water-allocation simulation.

    This service coordinates database-backed input preparation
    and pure simulation execution. It does not persist results.
    """

    simulation_input = build_water_allocation_snapshot(
        db=db,
        owner_id=owner_id,
        environment_version_id=environment_version_id,
        simulation_horizon_hours=simulation_horizon_hours,
    )

    return run_water_allocation(simulation_input)
