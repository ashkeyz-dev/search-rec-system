"""Compare keyword rewriting against the same search without rewriting."""
import argparse
from os import getenv
from statistics import mean
from time import perf_counter

from evaluate import load_scenarios, scenario_intent
from semantic_query import semantic_keywords
from space_search import search_spaces

PARAPHRASES = {
    "reading-room": "large historic hall for silent reading in Suzzallo",
    "zoom-pods": "private booths for video calls in Odegaard",
    "computer-lab": "shared computers upstairs on floor two at Odegaard",
    "balcony": "upstairs seating overlooking the north side of Allen",
}


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-only", action="store_true")
    args = parser.parse_args()
    api_key = getenv("OPENAI_API_KEY")
    if not args.baseline_only and not api_key:
        parser.error("OPENAI_API_KEY is required for the paired run. Use --baseline-only for BM25.")

    print("Task | Query type | Without LLM rank@5 | With LLM rank@5 | Rewrite | Rewrite ms")
    for kind in ("catalog terms", "paraphrase"):
        pairs = []
        for case in load_scenarios():
            if "target_id" not in case:
                continue
            if kind == "paraphrase":
                case = {**case, "query": PARAPHRASES[case["id"]]}
            intent, _ = scenario_intent(case)
            keywords, library, *_ = intent
            baseline = rank(case, intent)
            rewritten = None
            elapsed = "-"
            if not args.baseline_only:
                start = perf_counter()
                rewritten = semantic_keywords(keywords, library, api_key)
                elapsed = f"{(perf_counter() - start) * 1000:.0f}"
            assisted = rank(case, (rewritten, *intent[1:])) if rewritten else None
            pairs.append((baseline, assisted))
            status = rewritten or ("-" if args.baseline_only else "unavailable")
            print(f"{case['id']} | {kind} | {baseline or 'miss'} | "
                  f"{'-' if assisted is None else assisted or 'miss'} | {status} | {elapsed}")

        baseline_mrr = mean(1 / before if before else 0 for before, _ in pairs)
        print(f"{kind}: baseline MRR@5 = {baseline_mrr:.3f} (n={len(pairs)})")
        matched = [(before, after) for before, after in pairs if after is not None]
        if matched:
            before = mean(1 / rank if rank else 0 for rank, _ in matched)
            after = mean(1 / rank if rank else 0 for _, rank in matched)
            print(f"{kind}: paired MRR@5 = {before:.3f} vs {after:.3f} "
                  f"(successful rewrites: {len(matched)}/{len(pairs)})")


def rank(case, intent):
    results = search_spaces(intent=intent, **case.get("filters", {}))[:5]
    return next((index for index, row in enumerate(results, 1)
                 if row["id"] == case["target_id"]), 0)


if __name__ == "__main__":
    run()
