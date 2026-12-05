import os
import sys
import time

import pytest

# Make the TGScheduler package importable without installation.
# The package lives in TGScheduler/src (packaging modernization is a
# separate, later change), so put it on sys.path here.
SRC = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "TGScheduler", "src")
)
if SRC not in sys.path:
    sys.path.insert(0, SRC)


@pytest.fixture(autouse=True)
def _mktime_accepts_lists(monkeypatch):
    # DayTaskRescheduler.get_schedule_time passes list(time.localtime())
    # to time.mktime; Python 3's mktime only accepts tuples/struct_time.
    # Coerce so the day-rollover logic itself can be tested unchanged.
    real_mktime = time.mktime
    monkeypatch.setattr(time, "mktime", lambda t: real_mktime(tuple(t)))
