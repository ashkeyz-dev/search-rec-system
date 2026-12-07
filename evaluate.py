"""Run the same scenarios against the three ranking methods."""
import csv
import json
import random
from pathlib import Path
from statistics import mean

from space_search import (
    hours_for_date, interpret_query, is_study_room, query_modes, ranking_keywords,
    search_spaces, spaces, visit_minutes,
)

ROOT = Path(__file__).resolve().parent
METHODS = {
    "bm25_alone": "BM25 alone",
    "bm25": "BM25 + required filters",
    "hybrid": "BM25 + required filters + preference ranking",
}
K = 5


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def meets_filters(row, filters):
    if filters.get("rooms_only") and not is_study_room(row):
        return False
    if filters.get("library") and row["building"] != filters["library"]:
        return False
    if filters.get("group_size", 0) > (row["capacity"] or 0):
        return False
    if any(row["features"].get(key) is not True for key in filters.get("must_have", [])):
        return False
    if "visit_date" in filters:
        day = filters["visit_date"]
        start, end = visit_minutes(day, filters["start_time"], filters["end_time"])
        intervals, _ = hours_for_date(row.get("hours_key"), day)
        return any(a <= start and end <= b for a, b in (intervals or []))
    return True


def load_scenarios():
    return json.loads((ROOT / "evaluation/scenarios.json").read_text(encoding="utf-8"))


def scenario_intent(case):
    filters = case.get("filters", {})
    intent = interpret_query(
        case["query"], filters.get("must_have", ()), filters.get("nice_to_have", ()),
        filters.get("group_size", 0),
    )
    keywords, library, rooms_only, required, preferred, group_size = intent
    _, study_modes = query_modes(ranking_keywords(keywords, library))
    expected = {
        **filters, "library": library, "rooms_only": rooms_only,
        "must_have": required, "group_size": group_size, "nice_to_have": preferred,
        **case.get("expected", {}),
    }
    expected["must_have"] = set(expected["must_have"]) | study_modes
    return intent, expected


def run():
    scenarios = load_scenarios()
    raw = {row["id"]: row for row in spaces}
    results, pool = [], []
    for case in scenarios:
        filters = case.get("filters", {})
        intent, expected = scenario_intent(case)
        preferred = set(expected["nice_to_have"]) - expected["must_have"]
        pooled_ids = set()
        for method in METHODS:
            matches = search_spaces(intent=intent, ranking=method, **filters)
            top = matches[:K]
            keys = [row["id"] for row in top]
            pooled_ids.update(keys)
            target = case.get("target_id")
            results.append({
                "scenario": case["id"], "method": method, "matches": len(matches),
                "top_5_ids": " ".join(keys),
                "returned_at_5": len(top),
                "constraint_violations_at_5": sum(not meets_filters(row, expected) for row in top),
                "reciprocal_rank_at_5": (1 / (keys.index(target) + 1) if target in keys else 0) if target else "",
                "preference_match_at_5": (
                    sum(sum(row["features"].get(k) is True for k in preferred) / len(preferred)
                        for row in top) / len(top)
                ) if preferred and top else (0.0 if preferred else ""),
                "expected_nonempty_pass": bool(matches) if case.get("expect_nonempty") else "",
                "expected_empty_pass": not matches if case.get("expect_empty") else "",
            })
        for key in sorted(pooled_ids):
            row = raw[key]
            pool.append({
                "scenario": case["id"], "task": case["task"], "space_id": key,
                "space": row["name"], "library": row["building"],
                "capacity": row["capacity"], "description": row["description"],
                "source": row["source"], "grade_0_to_2": "", "notes": "",
            })
    random.Random(376).shuffle(pool)
    worksheet = ROOT / "evaluation/relevance_worksheet.csv"
    if worksheet.exists():
        with worksheet.open(encoding="utf-8-sig", newline="") as source:
            if any(row["grade_0_to_2"].strip() or row["notes"].strip() for row in csv.DictReader(source)):
                raise SystemExit("Save the annotated worksheet to a separate file before regenerating the evaluation.")
    write_csv(ROOT / "results/scenario_metrics.csv", results)
    write_csv(worksheet, pool)
    print(f"BENCHMARK | {len(scenarios)} original scenarios | Top {K}")
    print("Method | MRR@5 | Mean preference match@5 | Violations / returned | Empty checks passed | Nonempty checks passed")
    for method, label in METHODS.items():
        rows = [row for row in results if row["method"] == method]
        rr = [row["reciprocal_rank_at_5"] for row in rows if row["reciprocal_rank_at_5"] != ""]
        pref = [row["preference_match_at_5"] for row in rows if row["preference_match_at_5"] != ""]
        violations = sum(row["constraint_violations_at_5"] for row in rows)
        returned = sum(row["returned_at_5"] for row in rows)
        empty = [row["expected_empty_pass"] for row in rows if row["expected_empty_pass"] != ""]
        nonempty = [row["expected_nonempty_pass"] for row in rows if row["expected_nonempty_pass"] != ""]
        print(f"{label} | {mean(rr):.3f} (n={len(rr)}) | {mean(pref):.1%} (n={len(pref)}) | "
              f"{violations}/{returned} | {sum(empty)}/{len(empty)} | "
              f"{sum(nonempty)}/{len(nonempty)}")


if __name__ == "__main__":
    run()
