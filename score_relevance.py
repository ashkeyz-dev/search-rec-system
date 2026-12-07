"""Compute pooled NDCG@5 from a completed relevance worksheet."""
import argparse
import csv
from collections import defaultdict
from math import log2
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent


def dcg(grades):
    return sum((2**grade - 1) / log2(rank + 2)
               for rank, grade in enumerate(grades[:5]))


def score(path):
    expected = set()
    with (ROOT / "evaluation/relevance_worksheet.csv").open(encoding="utf-8") as source:
        for row in csv.DictReader(source):
            expected.add((row["scenario"], row["space_id"]))
    grades = defaultdict(dict)
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            key = (row["scenario"], row["space_id"])
            grade = row["grade_0_to_2"].strip()
            if key not in expected or key in seen or grade not in {"0", "1", "2"}:
                raise ValueError(f"Unexpected, duplicate, or ungraded worksheet row: {key}.")
            seen.add(key)
            grades[key[0]][key[1]] = int(grade)
    if seen != expected:
        raise ValueError(f"The worksheet is missing {len(expected - seen)} ratings.")

    values = defaultdict(list)
    with (ROOT / "results/scenario_metrics.csv").open(encoding="utf-8") as source:
        for row in csv.DictReader(source):
            pool = grades[row["scenario"]]
            ideal = dcg(sorted(pool.values(), reverse=True))
            if ideal:
                ranked = [pool[space_id] for space_id in row["top_5_ids"].split()]
                values[row["method"]].append(dcg(ranked) / ideal)
    for method, scores in values.items():
        print(f"{method}: pooled NDCG@5 = {mean(scores):.3f} ({len(scores)} scored scenarios)")
    if not values:
        print("NDCG@5 is undefined: no scenario has a positive rating.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worksheet", type=Path)
    args = parser.parse_args()
    try:
        score(args.worksheet)
    except ValueError as error:
        parser.exit(2, f"{error}\n")
