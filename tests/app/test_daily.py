"""Automated daily job: counting rules, export/publish, report page and CLI."""

import csv
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from backend import aggregate
from backend.daily import export_path, previous_day, report_dir, report_days, run_daily
from backend.storage import now_myt
from test_staff import _login

ROOT = Path(__file__).resolve().parents[2]
APP_DIR = ROOT / "app"
EXPECTED = json.loads((ROOT / "tests/processing/expected-counts.json").read_text(encoding="utf-8"))


def _read(path):
    with Path(path).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _at(days_ago, hour=12):
    return (now_myt() - timedelta(days=days_ago)).replace(hour=hour, minute=0, second=0)


def _store(app):
    return app.extensions["response_store"]


# --- same rules as the C3 PySpark job --------------------------------------------------

@pytest.mark.parametrize("name,source", [("table2", "c3-table2.csv"),
                                         ("extended", "c3-responses.csv")])
def test_matches_c3_reference_counts_and_row_ledger(name, source):
    audit = aggregate.classify(_read(ROOT / "data/synthetic" / source))
    assert aggregate.summarise(audit) == EXPECTED[name]
    ledger = _read(ROOT / "tests/processing/expected-ledger.csv")[:len(audit)]
    assert [{k: str(row[k]) for k in ledger[0]} for row in audit] == ledger


def _rows(*pairs):
    return [{"response_id": i, "rating": r, "submitted_at": ""} for i, r in pairs]


def test_invalid_first_record_is_not_repaired_by_a_later_valid_duplicate():
    audit = aggregate.classify(_rows(("x", "Gd"), ("x", "Good"), ("y", "Poor")))
    assert [a["status"] for a in audit] == ["invalid_rating", "duplicate", "accepted"]


def test_exact_ratings_and_blank_ids():
    audit = aggregate.classify(_rows(("", "Good"), (" ", "OK"), ("a", "good"),
                                     ("b", " Good "), ("c", ""), ("d", "OK")))
    summary = aggregate.summarise(audit)
    assert summary["invalid_id"] == 2 and summary["invalid_rating"] == 3
    assert summary["counts"] == {"Good": 0, "OK": 1, "Poor": 0}


# --- export and publish one day --------------------------------------------------------

def test_run_daily_exports_only_that_day_and_publishes_counts(app):
    s = _store(app)
    s.add("Good", submitted=_at(1))
    s.add("Poor", submitted=_at(1, hour=23))
    s.add("OK", submitted=_at(2))
    s.add("Good", submitted=_at(0))
    day = _at(1).date()

    summary = run_daily(app.config, s, day)

    exported = _read(export_path(app.config, day))
    assert [r["rating"] for r in exported] == ["Good", "Poor"]
    assert list(exported[0]) == ["response_id", "rating", "submitted_at"]  # no comments (PDPA)
    assert summary["counts"] == {"Good": 1, "OK": 0, "Poor": 1}
    assert summary["day"] == day.isoformat() and summary["engine"] == "python"
    out = report_dir(app.config, day)
    assert _read(out / "counts.csv") == [{"rating": "Good", "count": "1"},
                                         {"rating": "OK", "count": "0"},
                                         {"rating": "Poor", "count": "1"}]
    assert json.loads((out / "summary.json").read_text())["input_rows"] == 2
    assert report_days(app.config) == [day]


def test_rerun_replaces_the_result_and_leaves_no_temp_folder(app):
    s = _store(app)
    day = _at(1).date()
    run_daily(app.config, s, day)
    s.add("OK", submitted=_at(1))
    summary = run_daily(app.config, s, day)
    assert summary["counts"]["OK"] == 1
    assert not report_dir(app.config, day).with_name(day.isoformat() + ".tmp").exists()
    assert report_days(app.config) == [day]


def test_empty_day_gives_zero_counts(app):
    summary = run_daily(app.config, _store(app), _at(3).date())
    assert summary["input_rows"] == 0
    assert summary["counts"] == {"Good": 0, "OK": 0, "Poor": 0}


def test_previous_day_is_yesterday_in_malaysia_time():
    now = now_myt().replace(hour=0, minute=15)
    assert previous_day(now) == now.date() - timedelta(days=1)


# --- staff pages -----------------------------------------------------------------------

def test_report_prefers_the_daily_result_and_checks_it_against_live_data(client, app):
    s = _store(app)
    s.add("Good", submitted=_at(1))
    day = _at(1).date()
    run_daily(app.config, s, day)
    _login(client)

    html = client.get(f"/staff/report?date={day}").get_data(as_text=True)
    assert f"Daily batch result · {day}" in html
    assert "Matches the live counts" in html
    assert "Download the exported CSV" in html

    s.add("Poor", submitted=_at(1))  # arrives after the job ran
    html = client.get(f"/staff/report?date={day}").get_data(as_text=True)
    assert "Differs from the live counts" in html


def test_report_without_daily_result_labels_the_c3_fallback(client):
    _login(client)
    html = client.get("/staff/report").get_data(as_text=True)
    assert "Batch result (C3, PySpark)" in html
    assert "no daily job result for this day yet" in html


def test_daily_csv_download(client, app):
    day = _at(1).date()
    _store(app).add("OK", submitted=_at(1))
    assert client.get(f"/staff/daily/{day}.csv").status_code == 302  # login required
    run_daily(app.config, _store(app), day)
    _login(client)
    resp = client.get(f"/staff/daily/{day}.csv")
    assert resp.status_code == 200 and resp.mimetype == "text/csv"
    assert resp.get_data(as_text=True).startswith("response_id,rating,submitted_at\n")
    assert client.get("/staff/daily/2000-01-01.csv").status_code == 404
    assert client.get("/staff/daily/not-a-date.csv").status_code == 404
    log = Path(app.config["LOG_FILE"]).read_text(encoding="utf-8")
    assert f"staff export daily user=staff day={day}" in log


def test_dashboard_shows_job_status(client, app):
    _login(client)
    assert "Yesterday's report is missing" in client.get("/staff/").get_data(as_text=True)
    run_daily(app.config, _store(app), previous_day())
    html = client.get("/staff/").get_data(as_text=True)
    assert "Up to date" in html and previous_day().isoformat() in html


# --- command line (what the scheduler runs) ---------------------------------------------

def _cli(tmp_path, *args):
    env = {**os.environ, "APP_ENV": "development",
           "DATABASE_PATH": str(tmp_path / "survey.db"), "LOG_FILE": str(tmp_path / "app.log"),
           "EXPORT_DIR": str(tmp_path / "exports"), "REPORT_DIR": str(tmp_path / "reports")}
    return subprocess.run([sys.executable, "daily_job.py", *args], cwd=APP_DIR, env=env,
                          capture_output=True, text=True, timeout=60)


def test_cli_runs_yesterday_and_catch_up(tmp_path, make_app):
    app = make_app()
    _store(app).add("Good", submitted=_at(1))
    result = _cli(tmp_path)
    assert result.returncode == 0, result.stderr
    assert "daily job finished" in result.stdout and "good=1" in result.stdout
    result = _cli(tmp_path, "--catch-up", "3")
    assert result.returncode == 0, result.stderr
    assert len(report_days(app.config)) == 3


def test_cli_rejects_a_bad_date(tmp_path):
    result = _cli(tmp_path, "--date", "yesterday")
    assert result.returncode == 2 and "YYYY-MM-DD" in result.stderr


# --- optional: the C3 PySpark job gives the same result ----------------------------------

def test_spark_engine_gives_the_same_result(app):
    pytest.importorskip("pyspark")
    s = _store(app)
    for rating in ("Good", "Good", "OK", "Poor"):
        s.add(rating, submitted=_at(1))
    day = _at(1).date()
    python_counts = run_daily(app.config, s, day)["counts"]
    spark = run_daily(app.config, s, day, engine="spark")
    assert spark["counts"] == python_counts == {"Good": 2, "OK": 1, "Poor": 1}
    assert spark["engine"] == "spark"
    assert (report_dir(app.config, day) / "execution-plan.txt").is_file()
