
import logging
import signal
from datetime import timedelta
from threading import Event
from typing import Callable

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import SessionLocal
from app.services.experiment_service import (
    recover_stale_simulation_runs,
)


logger = logging.getLogger("aether.simulation_recovery")


SessionFactory = Callable[[], Session]


def run_recovery_cycle(
    session_factory: SessionFactory = SessionLocal,
) -> int:
    """
    Execute one simulation recovery cycle.

    A fresh database session is created for each cycle and
    always closed, including when recovery raises an exception.
    """
    db = session_factory()

    try:
        recovered_count = recover_stale_simulation_runs(
            db,
            stale_after=timedelta(
                minutes=settings.SIMULATION_RECOVERY_STALE_AFTER_MINUTES
            ),
            batch_size=settings.SIMULATION_RECOVERY_BATCH_SIZE,
        )

        if recovered_count:
            logger.warning(
                "Recovered %s interrupted simulation run(s).",
                recovered_count,
            )
        else:
            logger.debug("No stale simulation runs found.")

        return recovered_count

    finally:
        db.close()


def run_worker(
    stop_event: Event,
    session_factory: SessionFactory = SessionLocal,
) -> None:
    """
    Run periodic simulation recovery until shutdown is requested.

    The first recovery cycle runs immediately. Subsequent cycles
    run after the configured polling interval.
    """
    poll_interval = (
        settings.SIMULATION_RECOVERY_POLL_INTERVAL_SECONDS
    )

    logger.info(
        "Simulation recovery worker started. "
        "Polling interval: %s seconds; stale threshold: %s minutes; "
        "batch size: %s.",
        poll_interval,
        settings.SIMULATION_RECOVERY_STALE_AFTER_MINUTES,
        settings.SIMULATION_RECOVERY_BATCH_SIZE,
    )

    while not stop_event.is_set():
        try:
            run_recovery_cycle(session_factory)
        except Exception:
            logger.exception(
                "Simulation recovery cycle failed. "
                "The worker will retry after the polling interval."
            )

        if stop_event.wait(poll_interval):
            break

    logger.info("Simulation recovery worker stopped.")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s %(levelname)s "
            "%(name)s: %(message)s"
        ),
    )

    stop_event = Event()

    def request_shutdown(signum, frame) -> None:
        logger.info(
            "Received shutdown signal %s.",
            signum,
        )
        stop_event.set()

    signal.signal(signal.SIGINT, request_shutdown)
    signal.signal(signal.SIGTERM, request_shutdown)

    run_worker(stop_event)


if __name__ == "__main__":
    main()
