"""Rating count for the scheduled daily job, using the same rules as C3.

The C3 PySpark job (processing/spark/rating_count.py) is the verified batch
implementation. PythonAnywhere's free tier cannot run Spark (no Java, small
disk), and at Company A's volume (about 500 responses a day) one process is
enough, so the daily job uses this plain-Python version by default. It applies
exactly the same rules and is tested against the same reference fixtures as
the Spark job (tests/processing/expected-*.{json,csv}):

- rows are taken in file order; the first record per exact response_id wins,
  before the rating is checked (a later valid copy cannot repair an invalid
  first record);
- an ID that is empty or only spaces is invalid (Spark's trim() removes spaces
  only, so other whitespace is kept as part of the ID);
- a rating is valid only if it is exactly Good, OK or Poor (no trimming or
  case folding).
"""

from .validation import RATINGS

STATUSES = ("accepted", "duplicate", "invalid_rating", "invalid_id")
AUDIT_FIELDS = ("source_row", "response_id", "rating", "submitted_at", "id_occurrence", "status")


def classify(rows):
    """Return the audit list: each input row plus id_occurrence and status."""
    occurrences = {}
    audit = []
    for number, row in enumerate(rows, start=1):
        response_id = row["response_id"]
        occurrence = occurrences.get(response_id, 0) + 1
        occurrences[response_id] = occurrence
        if not response_id.strip(" "):
            status = "invalid_id"
        elif occurrence > 1:
            status = "duplicate"
        elif row["rating"] in RATINGS:
            status = "accepted"
        else:
            status = "invalid_rating"
        audit.append({
            "source_row": number,
            "response_id": response_id,
            "rating": row["rating"],
            "submitted_at": row["submitted_at"],
            "id_occurrence": occurrence,
            "status": status,
        })
    return audit


def summarise(audit):
    """Totals per status and the rating counts of accepted rows."""
    statuses = {name: sum(r["status"] == name for r in audit) for name in STATUSES}
    counts = {r: sum(1 for a in audit if a["status"] == "accepted" and a["rating"] == r)
              for r in RATINGS}
    assert len(audit) == sum(statuses.values()), "row conservation failed"
    assert sum(counts.values()) == statuses["accepted"], "rating total failed"
    return {"input_rows": len(audit), **statuses, "counts": counts}
