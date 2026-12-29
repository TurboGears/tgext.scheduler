"""Tests for tgext.scheduler.scheduler: the method enum, the Scheduler class,
the Task classes, and low-level schedule/cancel behavior."""

import os
import time
from unittest import mock

import pytest

from tgext.scheduler import scheduler
from tgext.scheduler.scheduler import (
    DayTaskRescheduler,
    IntervalTask,
    MonthdayTask,
    Scheduler,
    SingleTask,
    WeekdayTask,
    method,
)

HAS_FORK = hasattr(os, "fork")


def _forked(cls_name):
    """Reference a Forked* class, skipping the test if os.fork is missing."""
    return pytest.param(
        method.forked,
        getattr(scheduler, cls_name),
        marks=pytest.mark.skipif(not HAS_FORK, reason="os.fork not available"),
    )


def test_method_enum():
    assert method.sequential.value == 0
    assert method.forked.value == 1
    assert method.threaded.value == 2
    assert len(method) == 3
    assert list(method) == [method.sequential, method.forked, method.threaded]
    assert method["sequential"] is method.sequential
    assert method["threaded"] is method.threaded
    assert method.threaded == method.threaded
    assert method.threaded != method.sequential


@pytest.fixture
def sched():
    return Scheduler()


class TestSchedulerValidation:
    def test_add_interval_task_negative_initialdelay(self, sched):
        with pytest.raises(ValueError):
            sched.add_interval_task(
                action=lambda: None,
                taskname="t",
                initialdelay=-1,
                interval=10,
                processmethod=method.sequential,
                args=None,
                kw=None,
            )

    def test_add_interval_task_interval_below_one(self, sched):
        with pytest.raises(ValueError):
            sched.add_interval_task(
                action=lambda: None,
                taskname="t",
                initialdelay=0,
                interval=0,
                processmethod=method.sequential,
                args=None,
                kw=None,
            )

    def test_add_single_task_negative_initialdelay(self, sched):
        with pytest.raises(ValueError):
            sched.add_single_task(
                action=lambda: None,
                taskname="t",
                initialdelay=-5,
                processmethod=method.sequential,
                args=None,
                kw=None,
            )

    def test_add_daytime_task_weekdays_and_monthdays(self, sched):
        with pytest.raises(ValueError):
            sched.add_daytime_task(
                action=lambda: None,
                taskname="t",
                weekdays=[1],
                monthdays=[1],
                timeonday=(10, 0),
                processmethod=method.sequential,
                args=None,
                kw=None,
            )

    def test_add_interval_task_invalid_processmethod(self, sched):
        with pytest.raises(ValueError):
            sched.add_interval_task(
                action=lambda: None,
                taskname="t",
                initialdelay=0,
                interval=5,
                processmethod="bogus",
                args=None,
                kw=None,
            )

    def test_add_single_task_invalid_processmethod(self, sched):
        with pytest.raises(ValueError):
            sched.add_single_task(
                action=lambda: None,
                taskname="t",
                initialdelay=0,
                processmethod="bogus",
                args=None,
                kw=None,
            )

    def test_add_weekday_task_invalid_processmethod(self, sched):
        with pytest.raises(ValueError):
            sched.add_daytime_task(
                action=lambda: None,
                taskname="t",
                weekdays=[1],
                monthdays=None,
                timeonday=(10, 0),
                processmethod="bogus",
                args=None,
                kw=None,
            )

    def test_add_monthday_task_invalid_processmethod(self, sched):
        with pytest.raises(ValueError):
            sched.add_daytime_task(
                action=lambda: None,
                taskname="t",
                weekdays=None,
                monthdays=[1],
                timeonday=(10, 0),
                processmethod="bogus",
                args=None,
                kw=None,
            )


class TestAddTasks:
    @pytest.mark.parametrize(
        "pm,cls",
        [
            (method.sequential, IntervalTask),
            (method.threaded, scheduler.ThreadedIntervalTask),
            _forked("ForkedIntervalTask"),
        ],
    )
    def test_add_interval_task_returns_task_class(self, sched, pm, cls):
        task = sched.add_interval_task(
            action=lambda: None,
            taskname="t",
            initialdelay=0,
            interval=5,
            processmethod=pm,
            args=None,
            kw=None,
        )
        assert type(task) is cls
        assert task.interval == 5
        assert task.name == "t"

    @pytest.mark.parametrize(
        "pm,cls",
        [
            (method.sequential, SingleTask),
            (method.threaded, scheduler.ThreadedSingleTask),
            _forked("ForkedSingleTask"),
        ],
    )
    def test_add_single_task_returns_task_class(self, sched, pm, cls):
        task = sched.add_single_task(
            action=lambda: None,
            taskname="t",
            initialdelay=0,
            processmethod=pm,
            args=None,
            kw=None,
        )
        assert type(task) is cls

    @pytest.mark.parametrize(
        "pm,cls",
        [
            (method.sequential, WeekdayTask),
            (method.threaded, scheduler.ThreadedWeekdayTask),
            _forked("ForkedWeekdayTask"),
        ],
    )
    def test_add_weekday_task_returns_task_class(self, sched, pm, cls):
        task = sched.add_daytime_task(
            action=lambda: None,
            taskname="t",
            weekdays=[1, 3],
            monthdays=None,
            timeonday=(10, 0),
            processmethod=pm,
            args=None,
            kw=None,
        )
        assert type(task) is cls
        assert task.days == [1, 3]

    @pytest.mark.parametrize(
        "pm,cls",
        [
            (method.sequential, MonthdayTask),
            (method.threaded, scheduler.ThreadedMonthdayTask),
            _forked("ForkedMonthdayTask"),
        ],
    )
    def test_add_monthday_task_returns_task_class(self, sched, pm, cls):
        task = sched.add_daytime_task(
            action=lambda: None,
            taskname="t",
            weekdays=None,
            monthdays=[15],
            timeonday=(10, 0),
            processmethod=pm,
            args=None,
            kw=None,
        )
        assert type(task) is cls
        assert task.days == [15]

    def test_args_kw_default_to_empty(self, sched):
        task = sched.add_single_task(
            action=lambda: None,
            taskname="t",
            initialdelay=0,
            processmethod=method.sequential,
            args=None,
            kw=None,
        )
        assert task.args == []
        assert task.kw == {}

    def test_args_kw_passed_through(self, sched):
        task = sched.add_interval_task(
            action=lambda *a, **k: None,
            taskname="t",
            initialdelay=0,
            interval=5,
            processmethod=method.sequential,
            args=[1, 2],
            kw={"x": 3},
        )
        assert task.args == [1, 2]
        assert task.kw == {"x": 3}


class TestTaskExecution:
    def test_execute_calls_action_with_args_and_kw(self):
        calls = []
        task = SingleTask("t", lambda *a, **k: calls.append((a, k)), [1, 2], {"x": 3})
        task.execute()
        assert calls == [((1, 2), {"x": 3})]

    def test_call_routes_exception_to_handle_exception(self):
        handled = []
        task = SingleTask("t", mock.Mock(side_effect=RuntimeError("boom")), [], {})
        task.handle_exception = handled.append
        sched = mock.Mock()
        task(lambda: sched)  # must not propagate the exception
        assert len(handled) == 1
        assert isinstance(handled[0], RuntimeError)
        assert str(handled[0]) == "boom"

    def test_single_task_reschedule_does_nothing(self):
        task = SingleTask("t", lambda: None, [], {})
        sched = mock.Mock()
        task.reschedule(sched)
        assert sched.mock_calls == []

    def test_interval_task_reschedule_uses_interval(self):
        task = IntervalTask("t", 42, lambda: None, [], {})
        sched = mock.Mock()
        task.reschedule(sched)
        sched.schedule_task.assert_called_once_with(task, 42)

    def test_base_task_reschedule_not_implemented(self):
        from tgext.scheduler.scheduler import Task

        task = Task("t", lambda: None, [], {})
        with pytest.raises(NotImplementedError):
            task.reschedule(mock.Mock())


def _fixed_localtime(monkeypatch, year, month, day, hour, minute):
    """Freeze time.localtime to the given wall-clock time and return the
    struct_time that is now returned (with correct tm_wday/tm_yday)."""
    probe = time.struct_time((year, month, day, hour, minute, 0, 0, 0, -1))
    real = time.localtime(time.mktime(probe))
    fixed = time.struct_time(
        (year, month, day, hour, minute, 0, real.tm_wday, real.tm_yday, -1)
    )
    monkeypatch.setattr(time, "localtime", lambda *a: fixed)
    return fixed


class TestDayTaskRescheduler:
    def test_get_schedule_time_today_before_timeonday(self, monkeypatch):
        # 2024-01-15 08:00, task at 10:30 -> today at 10:30
        _fixed_localtime(monkeypatch, 2024, 1, 15, 8, 0)
        r = DayTaskRescheduler((10, 30))
        expected = time.mktime((2024, 1, 15, 10, 30, 0, 0, 15, -1))
        assert r.get_schedule_time(True) == expected

    def test_get_schedule_time_today_after_timeonday_rolls_over(self, monkeypatch):
        # 2024-01-15 11:00, task at 10:30 -> already past, so tomorrow
        _fixed_localtime(monkeypatch, 2024, 1, 15, 11, 0)
        r = DayTaskRescheduler((10, 30))
        expected = time.mktime((2024, 1, 16, 10, 30, 0, 1, 16, -1))
        assert r.get_schedule_time(True) == expected

    def test_get_schedule_time_tomorrow(self, monkeypatch):
        _fixed_localtime(monkeypatch, 2024, 1, 15, 8, 0)
        r = DayTaskRescheduler((10, 30))
        expected = time.mktime((2024, 1, 16, 10, 30, 0, 1, 16, -1))
        assert r.get_schedule_time(False) == expected

    def test_get_schedule_time_rolls_over_month(self, monkeypatch):
        # 2024-01-31 08:00 -> tomorrow is 2024-02-01
        _fixed_localtime(monkeypatch, 2024, 1, 31, 8, 0)
        r = DayTaskRescheduler((9, 15))
        expected = time.mktime((2024, 2, 1, 9, 15, 0, 3, 32, -1))
        assert r.get_schedule_time(False) == expected


class TestWeekdayTask:
    def test_timeonday_must_be_2_tuple(self):
        with pytest.raises(TypeError):
            WeekdayTask("t", [1], 10, lambda: None)
        with pytest.raises(TypeError):
            WeekdayTask("t", [1], (10, 0, 0), lambda: None)

    def test_weekdays_must_be_sequence(self):
        with pytest.raises(TypeError):
            WeekdayTask("t", 1, (10, 0), lambda: None)

    def test_execute_runs_on_matching_weekday(self, monkeypatch):
        # 2024-01-15 is a Monday -> tm_wday 0 -> weekday 1
        _fixed_localtime(monkeypatch, 2024, 1, 15, 10, 0)
        calls = []
        task = WeekdayTask(
            "t", [1], (10, 0), lambda *a, **k: calls.append((a, k)), [7], {"k": 8}
        )
        task.execute()
        assert calls == [((7,), {"k": 8})]

    def test_execute_skips_non_matching_weekday(self, monkeypatch):
        # 2024-01-17 is a Wednesday -> tm_wday 2 -> weekday 3
        _fixed_localtime(monkeypatch, 2024, 1, 17, 10, 0)
        calls = []
        task = WeekdayTask("t", [1], (10, 0), lambda: calls.append("run"), [], {})
        task.execute()
        assert calls == []


class TestMonthdayTask:
    def test_timeonday_must_be_2_tuple(self):
        with pytest.raises(TypeError):
            MonthdayTask("t", [15], 10, lambda: None)

    def test_monthdays_must_be_sequence(self):
        with pytest.raises(TypeError):
            MonthdayTask("t", 15, (10, 0), lambda: None)

    def test_execute_runs_on_matching_monthday(self, monkeypatch):
        # 2024-01-15 -> tm_mday 15
        _fixed_localtime(monkeypatch, 2024, 1, 15, 10, 0)
        calls = []
        task = MonthdayTask("t", [15], (10, 0), lambda: calls.append("run"), [], {})
        task.execute()
        assert calls == ["run"]

    def test_execute_skips_non_matching_monthday(self, monkeypatch):
        _fixed_localtime(monkeypatch, 2024, 1, 15, 10, 0)
        calls = []
        task = MonthdayTask("t", [16], (10, 0), lambda: calls.append("run"), [], {})
        task.execute()
        assert calls == []


class TestScheduleAndCancel:
    def test_schedule_task_adds_event_to_queue(self, sched):
        task = SingleTask("t", lambda: None, [], {})
        before = time.time()
        sched.schedule_task(task, 100)
        assert len(sched.sched.queue) == 1
        event = sched.sched.queue[0]
        assert event is task.event
        assert event.action is task
        assert before + 100 <= event.time <= time.time() + 100

    def test_schedule_task_abs_uses_absolute_time(self, sched):
        task = SingleTask("t", lambda: None, [], {})
        abstime = time.time() + 500
        sched.schedule_task_abs(task, abstime)
        assert len(sched.sched.queue) == 1
        assert sched.sched.queue[0] is task.event
        assert task.event.time == abstime

    def test_cancel_removes_task_from_queue(self, sched):
        task = SingleTask("t", lambda: None, [], {})
        sched.schedule_task(task, 100)
        assert len(sched.sched.queue) == 1
        sched.cancel(task)
        assert len(sched.sched.queue) == 0

    def test_cancel_twice_raises(self, sched):
        task = SingleTask("t", lambda: None, [], {})
        sched.schedule_task(task, 100)
        sched.cancel(task)
        with pytest.raises(ValueError):
            sched.cancel(task)

    def test_stop_sets_running_false_and_empties_queue(self, sched):
        task = SingleTask("t", lambda: None, [], {})
        other = SingleTask("u", lambda: None, [], {})
        sched.schedule_task(task, 100)
        sched.schedule_task(other, 200)
        assert len(sched.sched.queue) == 2
        assert sched.running is True
        sched.stop()
        assert sched.running is False
        # the pending events must actually be cancelled, on every
        # supported Python version (3.12+ queue is a property returning
        # a copy, so in-place mutation would be a no-op)
        assert len(sched.sched.queue) == 0

    @pytest.mark.parametrize("absolute", [False, True])
    def test_schedule_after_stop_does_not_repopulate_queue(self, sched, absolute):
        task = SingleTask("t", lambda: None, [], {})
        sched.stop()
        if absolute:
            sched.schedule_task_abs(task, time.time() + 100)
        else:
            sched.schedule_task(task, 100)
        assert sched.sched.empty()
