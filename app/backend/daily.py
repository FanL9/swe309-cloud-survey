"""Automated daily batch: export one day's responses, count them, publish the result.

This is what the scheduled task runs once a day (see app/daily_job.py):

1. export the responses submitted on one Malaysia-time day to
   EXPORT_DIR/daily/responses-YYYY-MM-DD.csv (the C3 CSV format);
2. clean and count that file with the C3 rules (aggregate.py, or the C3
   PySpark job itself with engine="spark");
3. write counts.csv, audit.csv, cleaned.csv and summary.json to
   REPORT_DIR/YYYY-MM-DD/, which the staff report page reads for that day.

Re-running a day replaces its result, so a failed or repeated run is safe.
The output is first written to a temporary folder and then renamed, so the
report page never sees a half-written result.
"""

import csv
import hashlib
import importlib.util
import json
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import aggregate
from .config import APP_DIR
from .export import EXPORT_FIELDS, write_rows
from .storage import now_myt
from .validation import RATINGS

ENGINES = ("python", "spark")
SPARK_JOB = APP_DIR.parent / "processing" / "spark" / "rating_count.py"


def previous_day(now=None):
    """Yesterday in Malaysia time: the day a run shortly after midnight reports on."""
    return (now or now_myt()).date() - timedelta(days=1)


def export_path(config, day):
    return Path(config["EXPORT_DIR"]) / "daily" / f"responses-{day.isoformat()}.csv"


def report_dir(config, day):
    return Path(config["REPORT_DIR"]) / day.isoformat()


def report_days(config):
    """Days that have a finished daily result, oldest first."""
    root = Path(config["REPORT_DIR"])
    if not root.is_dir():
        return []
    days = []
    for child in root.iterdir():
        try:
            day = date.fromisoformat(child.name)
        except ValueError:
            continue  # e.g. a leftover "<day>.tmp" folder
        if (child / "summary.json").is_file() and day.isoformat() == child.name:
            days.append(day)
    return sorted(days)


def _write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _run_python(csv_path, out_dir):
    with csv_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    audit = aggregate.classify(rows)
    summary = aggregate.summarise(audit)
    out_dir.mkdir(parents=True)
    _write_csv(out_dir / "counts.csv",
               [{"rating": r, "count": summary["counts"][r]} for r in RATINGS], ("rating", "count"))
    _write_csv(out_dir / "audit.csv", audit, aggregate.AUDIT_FIELDS)
    _write_csv(out_dir / "cleaned.csv", [a for a in audit if a["status"] == "accepted"], EXPORT_FIELDS)
    return summary


def _run_spark(csv_path, out_dir):
    if not SPARK_JOB.is_file():
        raise RuntimeError("engine=spark needs the repository's processing/spark/rating_count.py")
    spec = importlib.util.spec_from_file_location("c3_rating_count", SPARK_JOB)
    job = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(job)  # needs pyspark and Java installed
    spark = job.create_session(2)
    try:
        return job.run_job(spark, csv_path, out_dir, 2)
    finally:
        spark.stop()


def run_daily(config, store, day, engine="python"):
    """Export, count and publish one day. Returns the summary dict."""
    if engine not in ENGINES:
        raise ValueError(f"engine must be one of {ENGINES}")
    day_text = day.isoformat()
    csv_path = export_path(config, day)
    exported = write_rows(store.list_all(day_text, day_text), csv_path)

    out_dir = report_dir(config, day)
    tmp_dir = out_dir.with_name(out_dir.name + ".tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    summary = (_run_spark if engine == "spark" else _run_python)(csv_path, tmp_dir)
    summary.update({
        "day": day_text,
        "engine": engine,
        "exported_rows": exported,
        "input_name": csv_path.name,
        "input_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": f"responses submitted on {day_text} (Malaysia time)",
        "deduplication": "first CSV record per exact response_id, before rating validation",
        "rating_policy": "exact Good, OK, Poor; no trimming or case folding",
        "source": "automated daily job (app/daily_job.py)",
    })
    (tmp_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    tmp_dir.rename(out_dir)
    return summary
