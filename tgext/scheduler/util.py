"""Utility types for tgext.scheduler."""

import enum


class Method(enum.Enum):
    """The process method used to execute a task or run the scheduler."""

    sequential = 0
    forked = 1
    threaded = 2
