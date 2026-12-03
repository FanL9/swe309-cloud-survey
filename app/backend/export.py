"""CSV export in the format agreed with C3: response_id,rating,submitted_at."""

import csv
import io
from pathlib import Path

EXPORT_FIELDS = ("response_id", "rating", "submitted_at")


def _write(fh, rows):
    writer = csv.DictWriter(fh, fieldnames=EXPORT_FIELDS, extrasaction="ignore",
                            lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def export_text(store):
    """All stored responses as CSV text (used by the staff download)."""
    buffer = io.StringIO()
    rows = store.list_all()
    _write(buffer, rows)
    return buffer.getvalue(), len(rows)


def write_rows(rows, path):
    """Write `rows` (dicts) to `path` as CSV; return the number of rows."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        _write(fh, rows)
    return len(rows)


def write_export(store, path):
    """Write all stored responses to `path`; return the number of rows."""
    return write_rows(store.list_all(), path)
