"""Tests for the TG_TGSHELL marker set by gearbox tgshell.

When TG_TGSHELL is set (i.e. code runs inside a tgshell session),
start_scheduler() must not start the scheduler nor register the atexit
hook; it must explain why on stderr and via the module logger instead.
"""

import atexit

import pytest

import TGScheduler
from TGScheduler import scheduler


@pytest.fixture(autouse=True)
def _reset_scheduler_instance():
    # Ensure no real scheduler thread is ever started between tests.
    scheduler._scheduler_instance = None
    yield
    scheduler._scheduler_instance = None


def test_start_scheduler_skipped_inside_tgshell(monkeypatch, capsys):
    monkeypatch.setenv("TG_TGSHELL", "1")

    started = []
    monkeypatch.setattr(
        scheduler, "_start_scheduler", lambda: started.append(True)
    )
    registered = []
    monkeypatch.setattr(
        atexit, "register", lambda *a, **kw: registered.append((a, kw))
    )
    warnings = []
    monkeypatch.setattr(
        TGScheduler.log, "warning", lambda msg, *a, **kw: warnings.append(msg)
    )

    TGScheduler.start_scheduler()

    assert started == [], "scheduler._start_scheduler must not be called"
    assert registered == [], "atexit.register must not be called"
    assert len(warnings) == 1, "a warning must be logged via the module logger"
    assert "tgshell" in warnings[0].lower()

    captured = capsys.readouterr()
    assert "tgshell" in captured.err.lower()
    assert "TGScheduler.scheduler._start_scheduler()" in captured.err
    assert captured.out == ""


def test_start_scheduler_starts_normally_without_tgshell(monkeypatch, capsys):
    monkeypatch.delenv("TG_TGSHELL", raising=False)

    started = []
    monkeypatch.setattr(
        scheduler, "_start_scheduler", lambda: started.append(True)
    )
    registered = []
    monkeypatch.setattr(
        atexit, "register", lambda *a, **kw: registered.append((a, kw))
    )

    TGScheduler.start_scheduler()

    assert started == [True], "scheduler._start_scheduler must be called"
    assert len(registered) == 1, "atexit.register must be called once"
    assert registered[0][0][0] == TGScheduler.stop_scheduler

    captured = capsys.readouterr()
    assert captured.err == ""
