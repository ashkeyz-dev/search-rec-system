"""Plot the two automated evaluation metrics as grouped bars. Requires Pillow."""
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
SERIES = [("Requirement violation rate", "#427cad"), ("Mean preference match", "#ff8050")]

with (ROOT / "results/scenario_metrics.csv").open(newline="") as source:
    rows = list(csv.DictReader(source))

image = Image.new("RGB", (1440, 800), "white")
draw = ImageDraw.Draw(image)
small, normal, heading = (ImageFont.load_default(size=size) for size in (23, 27, 36))
ink = "#171717"
left, top, right, bottom = 130, 90, 1380, 675
draw.text((755, 38), "Automated Evaluation by Search Method", font=heading, fill=ink, anchor="mt")
draw.rectangle((left, top, right, bottom), outline=ink, width=2)

for tick in range(0, 101, 25):
    y = bottom - (bottom - top) * tick / 120
    draw.line((left - 8, y, left, y), fill=ink, width=2)
    draw.text((left - 16, y), f"{tick}%", font=normal, fill=ink, anchor="rm")

for index, (name, color) in enumerate(SERIES):
    y = top + 24 + 34 * index
    draw.rectangle((left + 20, y, left + 54, y + 17), fill=color)
    draw.text((left + 67, y + 8), name, font=small, fill=ink, anchor="lm")

for index, (method, label) in enumerate(METHODS.items()):
    group = [row for row in rows if row["method"] == method]
    violations = sum(int(row["constraint_violations_at_5"]) for row in group)
    returned = sum(int(row["returned_at_5"]) for row in group)
    preference = mean(float(row["preference_match_at_5"]) for row in group
                      if row["preference_match_at_5"] != "")
    center = left + (index + 0.5) * (right - left) / len(METHODS)
    for offset, value, (_, color) in zip((-64, 64), (violations / returned, preference), SERIES):
        x = center + offset
        y = bottom - value * (bottom - top) / 1.2
        if value:
            draw.rectangle((x - 59, y, x + 59, bottom - 2), fill=color)
        draw.text((x, y - 8), f"{value:.1%}".replace(".0%", "%"),
                  font=small, fill=ink, anchor="mb")
    draw.multiline_text((center, bottom + 22), label, font=normal,
                        fill=ink, anchor="ma", align="center", spacing=6)

output = ROOT / "output/grouped_automated_evaluation.png"
output.parent.mkdir(exist_ok=True)
image.save(output, dpi=(300, 300))
