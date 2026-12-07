"""Export the app's JSON snapshot as a spreadsheet and coverage summary."""
import json
from collections import Counter
from pathlib import Path

from evaluate import write_csv
from space_search import spaces

DATA = Path(__file__).resolve().parent / "data"
features = sorted({name for row in spaces for name in row["features"]})
rows = []
for space in spaces:
    row = {key: space.get(key) for key in (
        "id", "name", "building", "space_type", "floor", "capacity", "access",
        "description", "hours_key", "source", "reservation_url", "checked_at",
    )}
    if row["space_type"] != "bookable_room_or_booth":
        row["reservation_url"] = None
    row.update({key: space["features"].get(key) for key in features})
    rows.append(row)
write_csv(DATA / "spaces.csv", rows)
summary = {
    "spaces": len(rows),
    "by_catalog_library": dict(sorted(Counter(row["building"] for row in rows).items())),
    "by_space_type": dict(sorted(Counter(row["space_type"] for row in rows).items())),
    "features": {key: {
        "yes": sum(row[key] is True for row in rows),
        "no": sum(row[key] is False for row in rows),
        "unknown": sum(row[key] is None for row in rows),
    } for key in features},
}
(DATA / "coverage.json").write_text(json.dumps(summary, indent=2) + "\n")
