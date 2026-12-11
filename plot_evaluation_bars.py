"""Export three standalone evaluation bar charts. Requires Pillow."""
import csv
from pathlib import Path
from statistics import mean

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
METHODS = {
    "bm25_alone": "BM25 alone",
    "bm25": "BM25 + filters",
    "hybrid": "BM25 + filters\n+ preferences",
}
COLORS = ("#427cad", "#ff8050", "#50936f")


def draw_chart(title, values, labels, tick_label, filename):
    image = Image.new("RGB", (1440, 800), "white")
    draw = ImageDraw.Draw(image)
    small, normal, heading = (ImageFont.load_default(size=size) for size in (23, 27, 36))
    ink = "#171717"
    left, top, right, bottom = 130, 90, 1380, 675
    draw.text((755, 38), title, font=heading, fill=ink, anchor="mt")
    draw.rectangle((left, top, right, bottom), outline=ink, width=2)
    scale = (bottom - top) / 1.15

    for index in range(5):
        value = index / 4
        y = bottom - scale * value
        draw.line((left - 8, y, left, y), fill=ink, width=2)
        draw.text((left - 16, y), tick_label(value), font=normal, fill=ink, anchor="rm")

    for index, (method, value, label, color) in enumerate(
        zip(METHODS.values(), values, labels, COLORS)
    ):
        x = left + (index + 0.5) * (right - left) / len(METHODS)
        y = bottom - scale * value
        if value:
            draw.rectangle((x - 86, y, x + 86, bottom - 2), fill=color)
        draw.text((x, y - 9), label, font=small, fill=ink, anchor="mb")
        draw.multiline_text((x, bottom + 22), method, font=normal, fill=ink,
                            anchor="ma", align="center", spacing=6)

    output = ROOT / "output" / filename
    output.parent.mkdir(exist_ok=True)
    image.save(output, dpi=(300, 300))


def main():
    with (ROOT / "results/scenario_metrics.csv").open(newline="") as source:
        rows = list(csv.DictReader(source))
    rates, counts, preferences = [], [], []
    for method in METHODS:
        group = [row for row in rows if row["method"] == method]
        violations = sum(int(row["constraint_violations_at_5"]) for row in group)
        returned = sum(int(row["returned_at_5"]) for row in group)
        rates.append(violations / returned)
        counts.append(f"{violations}/{returned}")
        preferences.append(mean(float(row["preference_match_at_5"]) for row in group
                                if row["preference_match_at_5"] != ""))

    def percent(value):
        return f"{value:.0%}"

    draw_chart("Requirement Violation Rate", rates,
               [f"{value:.1%} ({count})".replace(".0%", "%")
                for value, count in zip(rates, counts)],
               percent, "requirement_violations_bars.png")
    draw_chart("Mean Preference Match", preferences, [percent(v) for v in preferences],
               percent, "mean_preference_match_bars.png")

    # Values transcribed from the supplied NDCG figure.
    ndcg = (0.500, 0.959, 1.000)
    draw_chart("Mean Pooled NDCG@5", ndcg, [f"{v:.3f}" for v in ndcg],
               lambda v: f"{v:.2f}", "ndcg_bars.png")


if __name__ == "__main__":
    main()
