"""Generate publication figures from the benchmark CSV and human ratings."""
import argparse
import csv
from collections import defaultdict
from math import log2
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

METHODS = ("bm25_alone", "bm25", "hybrid")
LABELS = ("BM25\nalone", "BM25\n+ filters", "BM25 + filters\n+ preferences")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def dcg(grades):
    return sum((2**grade - 1) / log2(rank + 2) for rank, grade in enumerate(grades[:5]))


def mean_ndcg(groups, ratings):
    pools = defaultdict(dict)
    for row in ratings:
        grade = row["grade_0_to_2"]
        pool = pools[row["scenario"]]
        key = row["space_id"]
        if grade not in {"0", "1", "2"} or key in pool:
            raise ValueError(f"Invalid or duplicate rating for {row['scenario']}: {key}")
        pool[key] = int(grade)
    results = []
    for group in groups:
        scores = []
        for row in group:
            pool = pools[row["scenario"]]
            grades = [pool[key] for key in row["top_5_ids"].split()]
            ideal = dcg(sorted(pool.values(), reverse=True))
            if ideal:
                scores.append(dcg(grades) / ideal)
        results.append(mean(scores))
    return results


def panel(ax, title, values, annotations, ticks, top):
    bars = ax.bar(range(3), values, width=.56, color=["#dedede", "#9e9e9e", "#4d4d4d"],
                  edgecolor="#222222", linewidth=.65)
    ax.set_title(title, loc="left", fontsize=10, pad=8)
    ax.set_xticks(range(3), LABELS, fontsize=8)
    ax.set_ylim(0, top)
    ax.set_yticks(ticks)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dddddd", linewidth=.45)
    ax.tick_params(axis="x", length=0, pad=5)
    ax.tick_params(axis="y", length=3, width=.65)
    ax.bar_label(bars, annotations, padding=3, fontsize=8.5)


def export(fig, directory, stem):
    pdf_dir = directory / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(pdf_dir / f"{stem}.pdf")
    fig.savefig(directory / f"{stem}.png", dpi=600)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metrics", type=Path, help="Path to results/scenario_metrics.csv")
    parser.add_argument("ratings", type=Path, help="Path to the completed relevance worksheet")
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()

    rows = read_csv(args.metrics)
    groups = [[row for row in rows if row["method"] == method] for method in METHODS]
    bad = [sum(int(row["constraint_violations_at_5"]) for row in group) for group in groups]
    total = [sum(int(row["returned_at_5"]) for row in group) for group in groups]
    preferences = [
        mean(float(row["preference_match_at_5"]) for row in group if row["preference_match_at_5"])
        for group in groups
    ]
    ndcg = mean_ndcg(groups, read_csv(args.ratings))

    plt.rcParams.update({
        "font.family": "DejaVu Serif", "font.size": 9, "pdf.fonttype": 42,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .65,
    })
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.8, 2.65), layout="constrained")
    panel(left, "(a) Requirement violations", bad, [f"{x}/{y}" for x, y in zip(bad, total)],
          range(0, max(50, max(bad) + 9) + 1, 10), max(51, max(bad) + 10))
    panel(right, "(b) Mean preference match", preferences, [f"{v:.0%}" for v in preferences],
          [0, .25, .5, .75, 1], 1.17)
    right.yaxis.set_major_formatter(PercentFormatter(1))
    export(fig, args.output, "automated_evaluation")

    fig, ax = plt.subplots(figsize=(3.5, 2.65), layout="constrained")
    panel(ax, "Mean pooled NDCG@5", ndcg, [f"{v:.3f}" for v in ndcg],
          [0, .25, .50, .75, 1], 1.17)
    export(fig, args.output, "human_evaluation")


if __name__ == "__main__":
    main()
