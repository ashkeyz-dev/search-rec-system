# Benchmark results

Run `python3 evaluate.py` from the project root. The benchmark uses all 14 original cases in `evaluation/scenarios.json`. The per-scenario CSV includes returned IDs, counts, and metrics. Run `python3 ranking_demo.py` to see the three top-five lists for a full-sentence variant of the `screen-engineering` case.

| Method | MRR@5 (4 known items) | Mean preference match@5 (4 tasks) | Violating results / returned results at top 5 | Expected-empty checks passed | Expected-nonempty checks passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 alone | 1.000 | 35% | 41/70 | 0/1 | 4/4 |
| BM25 + required filters | 1.000 | 85% | 0/65 | 1/1 | 4/4 |
| BM25 + required filters + preference ranking | 1.000 | 100% | 0/65 | 1/1 | 4/4 |

All three methods use the same parsed lexical query and index. BM25 alone bypasses required constraints, including any library or study mode requirement. If parsing leaves no keywords, its entire catalog has zero BM25 score and ties are ordered by name and ID. Both filtered methods correctly return no results for the 100-seat request.

The violation count counts each returned space once per scenario when it fails any required condition. A preference match is the fraction of requested optional attributes confirmed for a space. We average that fraction across the returned top five and then across applicable scenarios, counting an empty applicable result as zero. This measures documented preference coverage. Published catalog values determine both checks.

The benchmark regenerates the shuffled relevance worksheet from the union of the three top-five lists. Save human ratings separately before regenerating the pool. For independent relevance judgments, rate each candidate from 0 (unsuitable) to 2 (strong fit), then run `python3 score_relevance.py path/to/completed.csv` with a completed worksheet for this pool. These results use the automatic metrics above. Pooled NDCG@5 requires human judgments for this benchmark pool.
