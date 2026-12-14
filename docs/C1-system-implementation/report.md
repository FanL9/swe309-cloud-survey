# C-I(a). Survey prototype

Markdown copy of `report.tex`, which is the source used in the group paper.
Citations use the keys of `submissions/final/member2/latex/references.tex`;
figures are in `appendix.tex` (Appendix: C-I(a) prototype screenshots and log).

The prototype is a Flask 3.1.3 web application [flask], run locally with Python
3.13 and deployed on PythonAnywhere (C-I(b)).

A respondent chooses Good, OK or Poor on the survey page. Before anything is
stored, the server checks that the rating is exactly one of these three values,
the same rule C-II applies, so a value such as "Excellent" is rejected with HTTP
400 (Fig. c1-valid).

A valid response is then written to a SQLite database file [pysqlite] with a
Malaysia-time timestamp and a unique ID for support-desk lookup. Because the data
sits in a file, the three test responses were still present after the server was
stopped and restarted (Fig. c1-restart).

Each step is recorded with Python's `logging` module [pylogging]: every request
with its status code, every accepted or rejected rating with the reason, and the
number of stored responses at start-up. Comments and IP addresses are kept out
of the log to limit personal data (Fig. c1-log).

The stored responses are exported as a CSV file in the format C-II reads and
uploaded to XMDrive [xmdrive] as the shared copy (Fig. c1-xmdrive). A daily job
repeats this export for the previous day and counts the ratings with the C-II
rules. Signed-in staff see that result beside the live figures (Figs. c1-daily
and c1-status) and can look up or filter responses; their passwords are stored
only as salted hashes [werkzeug].

## Executed and proposed

Everything above was executed and tested, with 85 automated tests run on every
code change. Firestore in place of SQLite, and Cloud Storage in place of the
local export folder and the manual XMDrive upload, remain proposed [firestore,
storage].

Body: 262 words (headings, figure captions and citations excluded).
