# C-I(a). Survey prototype

Markdown copy of `report.tex`, which is the source used in the group paper.
Citations use the keys of `submissions/final/member2/latex/references.tex`;
figures are in `appendix.tex` (Appendix: C-I(a) prototype screenshots and log).

The prototype is a Flask 3.1.3 application [flask], run locally with Python
3.13 and deployed on PythonAnywhere (C-I(b)). Respondents choose Good, OK or
Poor on the survey page, or a client posts JSON to `/api/responses`. The server
accepts exactly these three strings, without trimming or case folding, so the
rule matches C-II; any other value returns HTTP 400 and is not stored (Fig.
c1-valid).

Valid responses are written to SQLite through Python's `sqlite3` module
[pysqlite], each with a generated ID and a Malaysia-time timestamp. Because the
data lives in a file, the three test responses remained after the server was
stopped and started again (Fig. c1-restart). Python's `logging` module
[pylogging] records each request, every accepted or rejected submission with
its reason, and the stored count at start-up; comments and IP addresses are
never logged (Fig. c1-log). Responses are exported as
`response_id,rating,submitted_at`, the format C-II reads, and the CSV was
uploaded to XMDrive [xmdrive] as the shared copy (Fig. c1-xmdrive).

An automated daily job exports the previous day's responses, counts them with
the C-II rules and stores the result. The staff report shows that result beside
the live counts (Fig. c1-daily, in the body), and the dashboard warns when a
day is missing (Fig. c1-status). Staff also sign in to look up a response by ID
and filter responses; passwords are stored only as salted hashes [werkzeug].

## Executed and proposed

Executed and tested: everything above, with 85 automated tests and a Docker
build checked by GitHub Actions. Proposed only: Firestore in place of SQLite,
and Cloud Storage in place of the local export folder and the manual XMDrive
upload [firestore, storage].

Body: 257 words (headings, figure captions and citations excluded).
