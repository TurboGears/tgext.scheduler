# tgext.scheduler

`tgext.scheduler` is a background task scheduler for TurboGears 2 / the
`tgext` extension ecosystem. It lets you schedule one-time or recurring
Python callables (interval, weekday, monthday, single-shot tasks) from
inside your application, without needing cron.

It requires **Python >= 3.10** and is the **2.0 successor of the old
TGScheduler package** (formerly published as `TGScheduler`).

## Installation

```bash
python -m pip install tgext.scheduler
```

## Usage

Import the scheduler from the `tgext` namespace and start it when your
application is configured (e.g. in `config/app_cfg.py` via the
`config_ready` milestone so it is not started twice):

```python
from tgext import scheduler
from tg.configuration import milestones


def update_stocks():
    ...  # your task


def start_scheduler():
    scheduler.start_scheduler()
    scheduler.add_interval_task(update_stocks, 60 * 15)  # every 15 minutes


milestones.config_ready.register(start_scheduler)
```

Available task registration functions:

- `scheduler.add_interval_task(action, interval, ...)` — every `interval` seconds
- `scheduler.add_single_task(action, ...)` — run once
- `scheduler.add_weekday_task(action, weekdays, timeonday, ...)` — given weekdays at a time of day
- `scheduler.add_monthday_task(action, monthdays, timeonday, ...)` — given days of month at a time of day

Stop it with `scheduler.stop_scheduler()`.

## Note on `gearbox tgshell`

When the code runs inside a `gearbox tgshell` session (which sets the
`TG_TGSHELL` environment variable), `scheduler.start_scheduler()` does
**not** start the scheduler automatically — it prints a notice instead.
If you need the scheduler inside the shell, start it manually with
`tgext.scheduler.scheduler._start_scheduler()`.
