"""Daily batch job: export yesterday's responses, count them, publish the report.

Run it once a day from a scheduler, shortly after midnight Malaysia time:
- PythonAnywhere: a daily Scheduled task (see deploy/alternative/pythonanywhere/README.md);
- proposed Google Cloud design: the command of a Cloud Run job triggered by
  Cloud Scheduler.

Usage (from the app/ folder):
    python daily_job.py                      # yesterday (Malaysia time)
    python daily_job.py --date 2026-11-23    # a given day (re-running replaces it)
    python daily_job.py --catch-up 7         # yesterday, plus any of the last 7 days still missing
    python daily_job.py --engine spark       # use the C3 PySpark job (needs pyspark + Java)

Exit code 0 on success, 1 on failure (the scheduler's log shows the error).
"""

import argparse
import sys
import time
from datetime import date, timedelta

from backend.config import load_config
from backend.daily import ENGINES, previous_day, report_days, run_daily
from backend.logging_setup import setup_logging
from backend.storage import make_store


def _days_to_run(args, config):
    if args.date:
        return [date.fromisoformat(args.date)]
    yesterday = previous_day()
    if args.catch_up:
        done = set(report_days(config))
        wanted = [yesterday - timedelta(days=n) for n in range(args.catch_up - 1, -1, -1)]
        return [d for d in wanted if d not in done or d == yesterday]
    return [yesterday]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", help="day to process, YYYY-MM-DD (default: yesterday, MYT)")
    parser.add_argument("--catch-up", type=int, default=0, metavar="N",
                        help="also process any of the last N days that have no result yet")
    parser.add_argument("--engine", choices=ENGINES, default="python")
    args = parser.parse_args()
    if args.catch_up < 0:
        parser.error("--catch-up must not be negative")

    config = load_config()
    log = setup_logging(config)
    store = make_store(config)
    store.init_schema()

    try:
        days = _days_to_run(args, config)
    except ValueError:
        parser.error("--date must be YYYY-MM-DD")
    failed = 0
    for day in days:
        started = time.perf_counter()
        try:
            summary = run_daily(config, store, day, engine=args.engine)
        except Exception:  # noqa: BLE001 - log it, try the next day, exit non-zero
            log.exception("daily job failed day=%s engine=%s", day, args.engine)
            failed += 1
            continue
        c = summary["counts"]
        log.info(
            "daily job finished day=%s engine=%s rows=%d accepted=%d duplicate=%d "
            "invalid=%d good=%d ok=%d poor=%d duration_ms=%.1f",
            day, args.engine, summary["input_rows"], summary["accepted"], summary["duplicate"],
            summary["invalid_rating"] + summary["invalid_id"], c["Good"], c["OK"], c["Poor"],
            (time.perf_counter() - started) * 1000,
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
