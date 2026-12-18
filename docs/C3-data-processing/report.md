# C-II. Data processing

In the assignment’s [Table 2](hand-trace.md), r07 appears in splits 2 and 3. Checking each split in isolation would count this Poor rating twice. We kept the first row for each ID across all three splits, then excluded r11 because Gd is invalid. That left 5 Good, 3 OK and 2 Poor.

The [28 synthetic records](../../data/synthetic/c3-responses.csv) we added include two ratings for r13. We kept its first rating, OK, and discarded the later Poor entry. Of the 40 rows, five were duplicates and five had invalid ratings. [PySpark 3.5.7](../../data/aggregated/c3/extended/counts.csv) matched our [hand count](reference-count.md) of 12 Good, 10 OK and 8 Poor.

Spark checks the date in Malaysia time (UTC+08:00) before comparing IDs, so entries from other days cannot affect the count. The daily job exported four of six test responses for 23 November 2026. Spark, the [staff report](../../evidence/C3/run.txt) and the live database agreed on 2 Good, 1 OK and 1 Poor.

A partition is a group of rows processed by [one Spark task](https://spark.apache.org/docs/3.5.7/rdd-programming-guide.html) in a stage. In local[2], [two threads](https://spark.apache.org/docs/3.5.7/submitting-applications.html) processed four partitions on one computer. Since both threads shared memory and disk, we could not measure the speedup from adding machines.

Hadoop MapReduce often wrote each job’s output to disk for the next job to read. Spark became popular for repeated calculations because it can plan several steps together and [reuse data in memory](https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia). Our audit and count used the same cached rows.

At 500 responses of about 1 KB each, Company A collects roughly 0.5 MB a day. The existing [Python job](../../app/daily_job.py) can count that volume on one machine.
