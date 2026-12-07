"""Plot benchmark metrics from results/scenario_metrics.csv."""

import csv
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from evaluate import METHODS, ROOT


def main():
    with (ROOT / "results/scenario_metrics.csv").open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))

    groups = [[row for row in rows if row["method"] == method] for method in METHODS]
    violations = [sum(int(row["constraint_violations_at_5"]) for row in group) for group in groups]
    returned = [sum(int(row["returned_at_5"]) for row in group) for group in groups]
    preference_scores = [
        [float(row["preference_match_at_5"]) for row in group if row["preference_match_at_5"]]
        for group in groups
    ]
    preferences = [100 * mean(scores) for scores in preference_scores]

    labels = ["BM25", "+ Filters", "+ Preferences"]
    colors = ["#8E79B4", "#544080", "#2A7067"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4), facecolor="#FAF8F4")
    fig.subplots_adjust(left=0.07, right=0.97, top=0.83, bottom=0.16, wspace=0.22)
    for ax in (left, right):
        ax.set_facecolor("#FAF8F4")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#DED8E4")
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.spines["bottom"].set_color("#A79CB4")
        ax.tick_params(length=0, colors="#332B42", labelsize=11)

    bars = left.bar(labels, violations, color=colors, width=0.60)
    left.set_title("Requirement violations", loc="left", fontsize=15, weight="bold", pad=13)
    left.set_ylim(0, max(50, max(violations) + 10))
    left.bar_label(bars, [f"{bad}/{total}" for bad, total in zip(violations, returned)],
                   padding=5, fontsize=13, weight="bold")

    bars = right.bar(labels, preferences, color=colors, width=0.60)
    right.set_title("Preference match", loc="left", fontsize=15, weight="bold", pad=13)
    right.set_ylim(0, 116)
    right.set_yticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
    right.bar_label(bars, [f"{score:.0f}%" for score in preferences],
                    padding=5, fontsize=13, weight="bold")

    output = ROOT / "results/evaluation_results.png"
    fig.savefig(output, dpi=240)
    plt.close(fig)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
