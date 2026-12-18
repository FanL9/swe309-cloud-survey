"""Check the C1 daily command and authenticated staff report with real Spark."""

import csv
from datetime import datetime, timedelta
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from flask import template_rendered

APP_DIR = Path(__file__).resolve().parents[2] / "app"
sys.path.insert(0, str(APP_DIR))

from backend import create_app
from backend.auth import DEV_PASSWORD, DEV_USERNAME
from backend.storage import MYT


class DailyStaffReportTest(unittest.TestCase):
    def test_c1_daily_export_spark_and_staff_page_agree(self):
        with TemporaryDirectory() as folder:
            self.check_report(Path(folder))

    def check_report(self, folder: Path):
        config = {
            "APP_ENV": "development",
            "STORAGE_BACKEND": "sqlite",
            "DATABASE_PATH": str(folder / "survey.db"),
            "EXPORT_DIR": str(folder / "exports"),
            "REPORT_DIR": str(folder / "reports"),
            "C3_COUNTS_PATH": "",
            "STAFF_USERNAME": "",
            "STAFF_PASSWORD_HASH": "",
            "LOG_FILE": "",
        }
        app = create_app(config)
        store = app.extensions["response_store"]
        start = datetime(2026, 11, 23, tzinfo=MYT)
        day = start.date().isoformat()
        next_day = (start + timedelta(days=1)).date().isoformat()
        # The surrounding two records must be absent from the daily C1 export.
        store.add("Poor", submitted=start - timedelta(seconds=1))
        on_day = [store.add(rating, comment="Fictional test comment",
                            submitted=start + timedelta(seconds=seconds))
                  for seconds, rating in [(0, "Good"), (3600, "Good"),
                                          (43200, "OK"), (86399, "Poor")]]
        store.add("OK", submitted=start + timedelta(days=1))
        expected = {"Good": 2, "OK": 1, "Poor": 1}

        result = subprocess.run(
            [sys.executable, "daily_job.py", "--date", day, "--engine", "spark"],
            cwd=APP_DIR, env={**os.environ, **config}, capture_output=True,
            encoding="utf-8", timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        export = Path(config["EXPORT_DIR"]) / "daily" / f"responses-{day}.csv"
        output = Path(config["REPORT_DIR"]) / day
        raw_csv = export.read_bytes()
        rows = list(csv.DictReader(io.StringIO(raw_csv.decode("utf-8"))))
        fields = ("response_id", "rating", "submitted_at")
        self.assertEqual(rows, [{key: row[key] for key in fields} for row in on_day])
        self.assertEqual((output / "cleaned.csv").read_bytes(), raw_csv)

        summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["input_sha256"], hashlib.sha256(raw_csv).hexdigest())
        self.assertEqual((summary["day"], summary["engine"], summary["report_timezone"]),
                         (day, "spark", "UTC+08:00"))
        self.assertEqual((summary["exported_rows"], summary["input_rows"], summary["in_day_rows"],
                          summary["accepted"], summary["outside_day"], summary["invalid_timestamp"]),
                         (4, 4, 4, 4, 0, 0))
        self.assertEqual(summary["counts"], expected)
        with (output / "counts.csv").open(newline="", encoding="utf-8") as stream:
            self.assertEqual({row["rating"]: int(row["count"]) for row in csv.DictReader(stream)}, expected)

        client = app.test_client()
        report_url = f"/staff/report?date={day}"
        download_url = f"/staff/daily/{day}.csv"
        self.assertEqual(client.get(report_url).status_code, 302)
        self.assertEqual(client.get(download_url).status_code, 302)
        login_form = client.get("/staff/login").get_data(as_text=True)
        token = re.search(r'name="csrf_token" value="([^"]+)"', login_form)[1]
        login = client.post("/staff/login", data={
            "csrf_token": token, "username": DEV_USERNAME, "password": DEV_PASSWORD,
        })
        self.assertEqual(login.status_code, 302)

        rendered = []

        def capture(sender, template, context, **extra):
            rendered.append(context)

        with template_rendered.connected_to(capture, app):
            page = client.get(report_url)
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertIn(f"Daily batch result · {day}", html)
        self.assertIn("Matches the live counts above.", html)
        self.assertIn("Engine: spark", html)
        self.assertIn(download_url, html)
        self.assertEqual(rendered[0]["counts"], expected)
        self.assertEqual(rendered[0]["batch"]["counts"], expected)
        self.assertEqual(rendered[0]["batch"]["total"], 4)

        download = client.get(download_url)
        try:
            self.assertEqual((download.status_code, download.mimetype), (200, "text/csv"))
            self.assertEqual(download.data, raw_csv)
        finally:
            download.close()
        next_page = client.get(f"/staff/report?date={next_day}").get_data(as_text=True)
        self.assertIn(f"Whole exported file, not filtered to {next_day}", next_page)
        self.assertNotIn("Daily batch result ·", next_page)

        print(result.stdout.strip())
        print(json.dumps({
            "day": summary["day"], "engine": summary["engine"], "exported_rows": len(rows),
            "counts": summary["counts"], "staff_report_counts": rendered[0]["batch"]["counts"],
            "staff_report_http": page.status_code, "staff_csv_http": download.status_code,
            "matches_live_counts": rendered[0]["batch_matches_live"],
            "adjacent_day_rows_excluded": store.count() - len(rows),
            "download_matches_export": True, "next_day_shows_fallback": True,
        }, sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
