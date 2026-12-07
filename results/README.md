# Benchmark results

Run `python evaluate.py` from the project root. The ten scenarios, including four known-item searches and an impossible request, are in `evaluation/scenarios.json`. The CSV gives per-scenario results and the returned IDs.

| Method | MRR@5, 4 known items | Mean preference match in top 5, 3 tasks | Hard-filter violations in returned top 5 |
| --- | ---: | ---: | ---: |
| Keyword overlap + filters | 1.000 | 0.933 | 0 |
| BM25 + filters | 1.000 | 0.933 | 0 |
| BM25 + filters + preferences | 1.000 | 1.000 | 0 |

All three methods ranked each named target first. All correctly returned no results for the 100-seat request. Preference coverage is the fraction of requested optional attributes documented in returned results, averaged over results and then the three applicable scenarios. It is a diagnostic that uses the ranking features, so it does not demonstrate higher user satisfaction. The zero violations reflect shared hard filters checked against the same catalog; they cannot verify real-world availability.

To assess relevance independently, copy `evaluation/relevance_worksheet.csv` for each reviewer. The worksheet is the shuffled union of the three top-five lists, with no method names or ranks. Review each task and listing: **0** unsuitable or an essential requirement is unconfirmed, **1** usable but an imperfect fit, **2** strong fit. Use the linked listings and, for timed tasks, the saved hours snapshot. Review independently, then reconcile disagreements in a separate copy. Run `python score_relevance.py path/to/completed.csv` to calculate pooled NDCG@5. Scenarios with no positively rated candidate are omitted. No human ratings have been collected here.
