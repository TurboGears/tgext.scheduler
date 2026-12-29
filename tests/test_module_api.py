"""Tests for the module-level API of tgext.scheduler.scheduler (the _get_scheduler
singleton, the add_*_task/cancel wrappers, _start/_stop_scheduler) and for
tgext.scheduler/__init__.py's start_scheduler/stop_scheduler."""

import threading
import time
from contextlib import suppress

import pytest

import tgext.scheduler
from tgext.scheduler import scheduler
from tgext.scheduler.scheduler import (
    IntervalTask,
    MonthdayTask,
    SingleTask,
    WeekdayTask,
    method,
)


@pytest.fixture
def fresh_scheduler(monkeypatch):
    """Reset the module-level singleton around each test."""
    monkeypatch.setattr(scheduler, "_scheduler_instance", None)
    yield scheduler
    # do not leak a running scheduler thread into other tests
    instance = scheduler._scheduler_instance
    if instance is not None and getattr(instance, "running", False):
        with suppress(Exception):
            instance.stop()
    monkeypatch.setattr(scheduler, "_scheduler_instance", None)


class TestSingleton:
    def test_get_scheduler_returns_threaded_scheduler_singleton(self, fresh_scheduler):
        first = fresh_scheduler._get_scheduler()
        assert isinstance(first, fresh_scheduler.ThreadedScheduler)
        second = fresh_scheduler._get_scheduler()
        assert first is second
        assert fresh_scheduler._scheduler_instance is first


class TestModuleLevelTaskFunctions:
    def test_add_single_task(self, fresh_scheduler):
        task = fresh_scheduler.add_single_task(
            lambda: None, initialdelay=0, processmethod=method.sequential
        )
        assert isinstance(task, SingleTask)
        assert type(task) is SingleTask
        assert len(fresh_scheduler._scheduler_instance.sched.queue) == 1

    def test_add_interval_task(self, fresh_scheduler):
        task = fresh_scheduler.add_interval_task(
            lambda: None, interval=30, initialdelay=0, processmethod=method.sequential
        )
        assert isinstance(task, IntervalTask)
        assert task.interval == 30

    def test_add_weekday_task(self, fresh_scheduler):
        task = fresh_scheduler.add_weekday_task(
            lambda: None,
            weekdays=[1, 5],
            timeonday=(9, 0),
            processmethod=method.sequential,
        )
        assert type(task) is WeekdayTask
        assert task.days == [1, 5]

    def test_add_monthday_task(self, fresh_scheduler):
        task = fresh_scheduler.add_monthday_task(
            lambda: None,
            monthdays=[1, 15],
            timeonday=(9, 0),
            processmethod=method.sequential,
        )
        assert type(task) is MonthdayTask
        assert task.days == [1, 15]

    def test_module_functions_share_one_scheduler(self, fresh_scheduler):
        fresh_scheduler.add_single_task(lambda: None, initialdelay=0)
        fresh_scheduler.add_interval_task(lambda: None, interval=30)
        instance = fresh_scheduler._scheduler_instance
        assert instance is not None
        assert len(instance.sched.queue) == 2

    def test_cancel(self, fresh_scheduler):
        task = fresh_scheduler.add_single_task(
            lambda: None, initialdelay=100, processmethod=method.sequential
        )
        assert len(fresh_scheduler._scheduler_instance.sched.queue) == 1
        fresh_scheduler.cancel(task)
        assert len(fresh_scheduler._scheduler_instance.sched.queue) == 0

    def test_default_processmethod_is_threaded(self, fresh_scheduler):
        task = fresh_scheduler.add_single_task(lambda: None, initialdelay=0)
        assert type(task) is fresh_scheduler.ThreadedSingleTask


class TestStartStopScheduler:
    def test_stop_without_instance_is_noop(self, fresh_scheduler):
        fresh_scheduler._stop_scheduler()  # must not raise

    def test_start_and_stop_threaded_scheduler(self, fresh_scheduler, monkeypatch):
        # keep the scheduler loop fast: cap every sleep at 10ms
        real_sleep = time.sleep
        monkeypatch.setattr(time, "sleep", lambda s: real_sleep(min(s, 0.01)))

        done = threading.Event()
        fresh_scheduler.add_single_task(
            done.set, initialdelay=0, processmethod=method.sequential
        )
        fresh_scheduler._start_scheduler()

        instance = fresh_scheduler._scheduler_instance
        assert isinstance(instance, fresh_scheduler.ThreadedScheduler)
        assert instance.thread.is_alive()
        # the scheduled single task runs in the scheduler thread
        assert done.wait(timeout=5)

        fresh_scheduler._stop_scheduler()
        assert instance.running is False
        instance.thread.join(timeout=5)
        assert not instance.thread.is_alive()

    def test_stop_during_interval_task_reschedule(self, fresh_scheduler, monkeypatch):
        fired = threading.Event()
        rescheduling = threading.Event()
        resume = threading.Event()
        completed = threading.Event()
        task = fresh_scheduler.add_interval_task(fired.set, interval=1)
        instance = fresh_scheduler._scheduler_instance
        original = task.reschedule

        def pause_reschedule(sched):
            rescheduling.set()
            if resume.wait(timeout=10):
                original(sched)
                completed.set()

        monkeypatch.setattr(task, "reschedule", pause_reschedule)
        # Run one non-blocking scheduler tick. This allows stop() to return
        # before the paused reschedule and cannot hang even on the old code.
        runner = threading.Thread(
            target=instance.sched.run, kwargs={"blocking": False}, daemon=True
        )
        runner.start()
        try:
            assert fired.wait(timeout=5)
            assert rescheduling.wait(timeout=5)
            fresh_scheduler._stop_scheduler()
        finally:
            resume.set()
            runner.join(timeout=5)

        assert not runner.is_alive()
        assert completed.is_set()
        assert instance.running is False
        assert instance.sched.empty()


class TestPackageInit:
    def test_start_scheduler_starts_and_registers_atexit(self, monkeypatch):
        calls = []
        monkeypatch.setattr(
            scheduler, "_start_scheduler", lambda: calls.append("start")
        )
        monkeypatch.setattr(scheduler, "_stop_scheduler", lambda: calls.append("stop"))
        registered = []
        monkeypatch.setattr(
            tgext.scheduler.atexit, "register", lambda fn: registered.append(fn)
        )

        tgext.scheduler.start_scheduler()
        assert calls == ["start"]
        assert registered == [tgext.scheduler.stop_scheduler]

        tgext.scheduler.stop_scheduler()
        assert calls == ["start", "stop"]
