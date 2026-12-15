
from datetime import timedelta

import pytest

from app.workers import simulation_recovery


class FakeSession:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def test_run_recovery_cycle_returns_count_and_closes_session(
    monkeypatch,
):
    session = FakeSession()
    captured = {}

    def fake_recovery(db, *, stale_after, batch_size):
        captured["db"] = db
        captured["stale_after"] = stale_after
        captured["batch_size"] = batch_size
        return 3

    monkeypatch.setattr(
        simulation_recovery,
        "recover_stale_simulation_runs",
        fake_recovery,
    )
    monkeypatch.setattr(
        simulation_recovery.settings,
        "SIMULATION_RECOVERY_STALE_AFTER_MINUTES",
        15,
    )
    monkeypatch.setattr(
        simulation_recovery.settings,
        "SIMULATION_RECOVERY_BATCH_SIZE",
        100,
    )

    result = simulation_recovery.run_recovery_cycle(
        lambda: session
    )

    assert result == 3
    assert captured["db"] is session
    assert captured["stale_after"] == timedelta(minutes=15)
    assert captured["batch_size"] == 100
    assert session.closed is True


def test_run_recovery_cycle_closes_session_when_recovery_fails(
    monkeypatch,
):
    session = FakeSession()

    def failing_recovery(*args, **kwargs):
        raise RuntimeError("Database connection failed.")

    monkeypatch.setattr(
        simulation_recovery,
        "recover_stale_simulation_runs",
        failing_recovery,
    )

    with pytest.raises(
        RuntimeError,
        match="Database connection failed.",
    ):
        simulation_recovery.run_recovery_cycle(
            lambda: session
        )

    assert session.closed is True


def test_worker_retries_after_recovery_failure_and_stops(
    monkeypatch,
    caplog,
):
    class FakeStopEvent:
        def __init__(self):
            self.wait_calls = 0
            self.stopped = False

        def is_set(self):
            return self.stopped

        def wait(self, timeout):
            self.wait_calls += 1

            if self.wait_calls == 2:
                self.stopped = True
                return True

            return False

    stop_event = FakeStopEvent()
    cycle_calls = []

    def fake_recovery_cycle(session_factory):
        cycle_calls.append(session_factory)

        if len(cycle_calls) == 1:
            raise RuntimeError("Temporary database failure.")

        return 0

    monkeypatch.setattr(
        simulation_recovery,
        "run_recovery_cycle",
        fake_recovery_cycle,
    )
    monkeypatch.setattr(
        simulation_recovery.settings,
        "SIMULATION_RECOVERY_POLL_INTERVAL_SECONDS",
        1,
    )

    with caplog.at_level("ERROR"):
        simulation_recovery.run_worker(
            stop_event,
            session_factory=lambda: FakeSession(),
        )

    assert len(cycle_calls) == 2
    assert stop_event.wait_calls == 2
    assert stop_event.stopped is True
    assert "Simulation recovery cycle failed" in caplog.text
    assert "Temporary database failure." in caplog.text


def test_worker_exits_without_running_cycle_when_already_stopped(
    monkeypatch,
):
    class StoppedEvent:
        def is_set(self):
            return True

        def wait(self, timeout):
            pytest.fail("Stopped worker must not wait.")

    def unexpected_recovery_cycle(session_factory):
        pytest.fail("Stopped worker must not run recovery.")

    monkeypatch.setattr(
        simulation_recovery,
        "run_recovery_cycle",
        unexpected_recovery_cycle,
    )

    simulation_recovery.run_worker(StoppedEvent())
