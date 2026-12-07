"""Print the three rankings for a full-sentence variant of the screen-engineering case."""

import argparse

from evaluate import K, METHODS, meets_filters, scenario_intent
from space_search import ranking_keywords, search_spaces


def print_table(rows):
    widths = [max(map(len, column)) for column in zip(*rows)]
    for row in rows:
        print("  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip())


def show_ranking(number, method, rows, expected):
    top = rows[:K]
    violations = sum(not meets_filters(row, expected) for row in top)
    preferred = sorted(set(expected["nice_to_have"]) - expected["must_have"])
    print(f"\n{number}. {METHODS[method].upper()}")
    print(f"Results: {len(rows)} | Top-{K} requirement violations: {violations}/{len(top)}")
    preference_label = ", ".join(preferred).capitalize()
    if preferred and top:
        match_rate = sum(row["features"].get(key) is True for row in top for key in preferred)
        print(f"Top-{K} preference match ({preference_label}): {match_rate / (len(top) * len(preferred)):.0%}")

    table = [("Rank", "Space", "Library", "Capacity", "Required OK", preference_label, "Raw BM25", "Final")]
    for rank, row in enumerate(top, 1):
        table.append((
            str(rank), row["name"].split(" (", 1)[0], row["building"],
            str(row["capacity"]) if row["capacity"] is not None else "Unknown",
            "Yes" if meets_filters(row, expected) else "No",
            ", ".join({True: "Yes", False: "No", None: "Unknown"}[row["features"].get(key)]
                      for key in preferred),
            f"{row['bm25_score']:.3f}", f"{row['score']:.3f}",
        ))
    print_table(table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("section", nargs="?", default="all", choices=("all", *METHODS))
    section = parser.parse_args().section
    query = "Find a meeting room in Engineering Library for four people with a screen and preferably a whiteboard."
    intent, expected = scenario_intent({"query": query})
    keywords, library, _, required, preferred, group_size = intent
    print(f"DEMO QUERY | {query}")
    print(f"Lexical query: {ranking_keywords(keywords, library)!r} | Required: {library}, "
          f"capacity >= {group_size}, {', '.join(required)} | Preferred: {', '.join(preferred)}")
    print("Final scores are normalized within each method; raw BM25 is comparable across methods.")
    for number, method in enumerate(METHODS, 1):
        if section in ("all", method):
            rows = search_spaces(intent=intent, ranking=method)
            show_ranking(number, method, rows, expected)


if __name__ == "__main__":
    main()
