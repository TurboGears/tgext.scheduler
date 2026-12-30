__all__ = [
    "scheduler",
    "start_scheduler",
    "stop_scheduler",
    "add_interval_task",
    "add_monthday_task",
    "add_single_task",
    "add_weekday_task",
]

import atexit
import logging
import os
import sys

from tgext.scheduler import scheduler
from tgext.scheduler.scheduler import (
    add_interval_task,
    add_monthday_task,
    add_single_task,
    add_weekday_task,
)

log = logging.getLogger(__name__)

TGSHELL_MESSAGE = (
    "tgext.scheduler was not started because the code is running inside a "
    "tgshell session (TG_TGSHELL is set). If you need the scheduler here, "
    "start it manually by calling tgext.scheduler.scheduler._start_scheduler()."
)


def start_scheduler():
    if os.environ.get("TG_TGSHELL"):
        log.warning(TGSHELL_MESSAGE)
        print(TGSHELL_MESSAGE, file=sys.stderr)
        return
    log.debug("Starting Scheduler")
    scheduler._start_scheduler()
    atexit.register(stop_scheduler)


def stop_scheduler():
    log.debug("Shutting down scheduler")
    scheduler._stop_scheduler()
