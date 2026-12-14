# C-I(a). Survey prototype

Markdown copy of `report.tex`, which is the source used in the group paper.
Citations use the keys of `submissions/final/member2/latex/references.tex`;
figures are in `appendix.tex` (Appendix: C-I(a) prototype screenshots and log).

The prototype is a small web application built with Flask 3.1.3 [flask]. It
runs locally with Python 3.13 and is also deployed on PythonAnywhere (C-I(b)).
It meets the four requirements of the brief as follows.

**Validation.** Respondents choose Good, OK or Poor on the survey page. The
server accepts only these three exact values, the same rule C-II uses; any other
value is rejected with HTTP 400 and nothing is stored (Fig. c1-valid).

**Persistence.** Each valid response is saved in a SQLite database file
[pysqlite] with a unique ID and a Malaysia-time timestamp. Because the data is
kept in a file, all three test responses were still there after the server was
stopped and restarted (Fig. c1-restart).

**Logging.** Python's `logging` module [pylogging] records every request, every
accepted or rejected rating with the reason, and the number of stored responses
at start-up. Comments and IP addresses are not logged, to protect personal data
(Fig. c1-log).

**Export.** Responses are exported as a CSV file with the columns C-II reads,
and the file was uploaded to XMDrive [xmdrive] as the shared copy (Fig.
c1-xmdrive).

Beyond the brief, a daily job exports the previous day's responses and counts
them with the C-II rules. Signed-in staff see this result beside the live
figures (Figs. c1-daily and c1-status), look up a response by its ID and filter
responses. Staff passwords are stored only as salted hashes [werkzeug].

## Executed and proposed

Executed and tested: all of the above, checked by 85 automated tests that run on
every code change. Proposed only: Firestore instead of SQLite, and Cloud Storage
instead of the local export folder and the manual XMDrive upload [firestore,
storage].

Body: 264 words (headings, figure captions and citations excluded; the four bold
labels included).
