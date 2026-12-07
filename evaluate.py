"""Run the same scenarios against the three ranking methods."""
import csv
import json
import random
from pathlib import Path

from space_search import hours_for_date, is_study_room, search_spaces, spaces, visit_minutes

ROOT = Path(__file__).resolve().parent
METHODS = ("keyword", "bm25", "hybrid")
K = 5


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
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


def run():
    scenarios = json.loads((ROOT / "evaluation/scenarios.json").read_text())
    raw = {row["id"]: row for row in spaces}
    results, pool = [], []
    for case in scenarios:
        filters = case.get("filters", {})
        expected = {**filters, **case.get("expected", {})}
        required = expected.get("must_have", [])
        preferred = set(expected.get("nice_to_have", [])) - set(required)
        pooled_ids = set()
        for method in METHODS:
            matches = search_spaces(case["query"], ranking=method, **filters)
            top = matches[:K]
            keys = [row["id"] for row in top]
            pooled_ids.update(keys)
            target = case.get("target_id")
            results.append({
                "scenario": case["id"], "method": method, "matches": len(matches),
                "top_5_ids": " ".join(keys),
                "constraint_violations_at_5": sum(not meets_filters(row, expected) for row in top),
                "reciprocal_rank_at_5": (1 / (keys.index(target) + 1) if target in keys else 0) if target else "",
                "preference_match_at_5": (
                    sum(sum(row["features"].get(k) is True for k in preferred) / len(preferred)
                        for row in top) / len(top)
                ) if preferred and top else "",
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
    write_csv(ROOT / "results/scenario_metrics.csv", results)
    write_csv(ROOT / "evaluation/relevance_worksheet.csv", pool)
    for method in METHODS:
        rows = [row for row in results if row["method"] == method]
        rr = [row["reciprocal_rank_at_5"] for row in rows if row["reciprocal_rank_at_5"] != ""]
        pref = [row["preference_match_at_5"] for row in rows if row["preference_match_at_5"] != ""]
        print(f"{method}: MRR@5={sum(rr)/len(rr):.3f}; "
              f"preference match={sum(pref)/len(pref):.3f}; "
              f"constraint violations={sum(row['constraint_violations_at_5'] for row in rows)}; "
              f"unexpected empty results={sum(row['expected_nonempty_pass'] is False for row in rows)}")


if __name__ == "__main__":
    run()
