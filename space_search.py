"""Shared keyword search for the study-space catalog."""

import json
import re
from collections import Counter
from copy import deepcopy
from datetime import date
from math import log1p
from pathlib import Path


CAPACITY_SUFFIX = re.compile(r"\s+capacity:\s*\d+\s*$", re.IGNORECASE)
TOKEN = re.compile(r"\w+")
ALIASES = {"monitor": "display", "screen": "display", "outlet": "outlets"}
STUDY_PHRASES = {
    "quiet_study": re.compile(r"\b(?:quiet|solo|individual)\s+stud(?:y|ying)\b"),
    "group_study": re.compile(r"\b(?:group|team)\s+stud(?:y|ying)\b"),
}
K1 = 1.2
B = 0.75


def tokenize(text):
    return [ALIASES.get(term, term) for term in TOKEN.findall(text.casefold())]


def study_modes(space):
    """App suitability labels, separate from UW's noise and conversation facts."""
    features = space["features"]
    kind = space.get("space_type")
    room_or_booth = kind in {"bookable_room_or_booth", "room", "pod", "booth"}
    return {
        "quiet_study": features.get("quiet") is True or room_or_booth,
        "group_study": features.get("conversation") is not False
        and (space.get("capacity") or 0) >= 2
        and (room_or_booth or features.get("conversation") is True),
    }


def query_modes(keywords):
    text = keywords.casefold()
    modes = set()
    for mode, phrase in STUDY_PHRASES.items():
        if phrase.search(text):
            modes.add(mode)
            text = phrase.sub(f" {mode} ", text)
    return text, modes


class SpaceIndex:
    """Build corpus statistics once and reuse them for every query."""

    def __init__(self, spaces):
        self._spaces = {}
        self.postings = {}
        self.document_lengths = {}

        for record in spaces:
            space = deepcopy(record)
            space_id = space["id"]
            if space_id in self._spaces:
                raise ValueError(f"Duplicate space ID: {space_id}")

            space["name"] = CAPACITY_SUFFIX.sub("", space["name"])
            space["features"].update(study_modes(space))
            self._spaces[space_id] = space

            terms = []
            for field in ("name", "building", "description"):
                terms.extend(tokenize(space.get(field) or ""))
            for feature, enabled in (space.get("features") or {}).items():
                if enabled is True:
                    terms.extend(tokenize(feature))

            self.document_lengths[space_id] = len(terms)
            for term, frequency in Counter(terms).items():
                self.postings.setdefault(term, {})[space_id] = frequency

        self.document_count = len(self._spaces)
        self.average_document_length = (
            sum(self.document_lengths.values()) / self.document_count
            if self.document_count
            else 0.0
        )
        self.document_frequencies = {
            term: len(posting) for term, posting in self.postings.items()
        }
        self._idf = {
            term: log1p((self.document_count - frequency + 0.5) / (frequency + 0.5))
            for term, frequency in self.document_frequencies.items()
        }

    def search(self, keywords="", *, keyword_overlap=False):
        """Return candidate spaces with keyword_score, ready for filtering."""
        if not keywords.strip():
            return [
                dict(deepcopy(space), keyword_score=0.0)
                for space in self._spaces.values()
            ]

        query, modes = query_modes(keywords)
        query_terms = dict.fromkeys(tokenize(query))
        scores = {}
        for term in query_terms:
            for space_id, frequency in self.postings.get(term, {}).items():
                length_ratio = (
                    self.document_lengths[space_id] / self.average_document_length
                )
                denominator = frequency + K1 * (1 - B + B * length_ratio)
                score = 1.0 if keyword_overlap else self._idf[term] * frequency * (K1 + 1) / denominator
                scores[space_id] = scores.get(space_id, 0.0) + score

        return [
            dict(deepcopy(self._spaces[space_id]), keyword_score=scores[space_id])
            for space_id in sorted(scores, key=lambda key: (-scores[key], key))
            if all(self._spaces[space_id]["features"].get(mode) is True for mode in modes)
        ]


DATA_DIR = Path(__file__).resolve().parent / "data"

with (DATA_DIR / "spaces.json").open(encoding="utf-8") as source:
    spaces = json.load(source)

LIBRARY_NAMES = {space["building"].casefold(): space["building"] for space in spaces}
LIBRARY_ALIASES = {
    **LIBRARY_NAMES,
    "foster": LIBRARY_NAMES["foster business library"],
    "foster business": LIBRARY_NAMES["foster business library"],
    "odegaard": LIBRARY_NAMES["odegaard undergraduate library"],
}
LIBRARY_PATTERN = "|".join(
    re.escape(name) for name in sorted(LIBRARY_ALIASES, key=len, reverse=True)
)


def split_library_query(keywords):
    """Recognize an explicit library at the end of a query."""
    text = re.sub(r"\bfoaster\b", "foster", keywords.strip().casefold())
    text = text.rstrip(".,?!").strip()
    if text in LIBRARY_ALIASES:
        return "", LIBRARY_ALIASES[text]
    match = re.search(rf"(?:\s+(?:in|at)\s+|,\s*)({LIBRARY_PATTERN})$", text)
    if match:
        return text[:match.start()].strip(), LIBRARY_ALIASES[match.group(1)]
    return text, None


SPACE_INDEX = SpaceIndex(spaces)
FEATURES = tuple(sorted(
    {key for space in spaces for key in space["features"]} | set(STUDY_PHRASES)
))

with (DATA_DIR / "hours.json").open(encoding="utf-8") as source:
    SCHEDULES = json.load(source)["schedules"]

# Keep explicit dates (including closures) ahead of the weekly estimate.
WEEKLY_HOURS = {
    key: {date.fromisoformat(day).weekday(): intervals
          for day, intervals in sorted(schedule.items())}
    for key, schedule in SCHEDULES.items()
}


def hours_for_date(hours_key, visit_date):
    schedule = SCHEDULES.get(hours_key, {})
    if visit_date in schedule:
        return schedule[visit_date], False
    weekday = date.fromisoformat(visit_date).weekday()
    return WEEKLY_HOURS.get(hours_key, {}).get(weekday), True


def visit_minutes(visit_date, start_time, end_time):
    if not any((visit_date, start_time, end_time)):
        return None
    if not all((visit_date, start_time, end_time)):
        raise ValueError("Enter a visit date, start time, and end time.")
    try:
        parsed_date = date.fromisoformat(visit_date)
    except ValueError:
        raise ValueError("Enter a valid visit date.") from None
    if parsed_date.isoformat() != visit_date:
        raise ValueError("Enter a valid visit date.")

    minutes = []
    for value in (start_time, end_time):
        if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError("Enter start and end times in HH:MM format.")
        hours, minute = map(int, value.split(":"))
        minutes.append(hours * 60 + minute)
    start, end = minutes
    if end == 0 and start > 0:
        end = 24 * 60
    if end <= start:
        raise ValueError("End time must be later than start time. Visits after midnight need a separate search.")
    return start, end


def search_spaces(keywords="", *, group_size=0, visit_date="", start_time="",
                  end_time="", must_have=(), nice_to_have=(), ranking="hybrid"):
    """Filter keyword candidates and rank them by relevance and preferences."""
    if type(group_size) is not int or group_size < 0:
        raise ValueError("Group size must be a nonnegative integer.")
    if ranking not in {"keyword", "bm25", "hybrid"}:
        raise ValueError("Unknown ranking method.")
    visit = visit_minutes(visit_date, start_time, end_time)
    required = set(must_have)
    preferred = set(nice_to_have)
    if (required | preferred).difference(FEATURES):
        raise ValueError("Choose facilities from the listed options.")
    preferred -= required
    if ranking != "hybrid":
        preferred.clear()

    keywords, library = split_library_query(keywords)
    if library:
        keywords = re.sub(r"\bquiet(?:\s+(?:spaces?|rooms?|areas?))?\b(?!\s+stud)", "quiet study", keywords)

    results = []
    for space in SPACE_INDEX.search(keywords, keyword_overlap=ranking == "keyword"):
        if library and space["building"] != library:
            continue
        capacity = space["capacity"]
        if group_size and (capacity is None or capacity < group_size):
            continue
        features = space["features"]
        if not all(features.get(key) is True for key in required):
            continue
        if visit:
            start, end = visit
            intervals, estimated = hours_for_date(space.get("hours_key"), visit_date)
            if not any(opens <= start and end <= closes for opens, closes in (intervals or [])):
                continue
            space["estimated_hours"] = estimated
        results.append(space)

    max_bm25 = max((space["keyword_score"] for space in results), default=0.0)
    has_keywords = bool(keywords.strip())
    for space in results:
        raw_score = space["keyword_score"]
        keyword_score = raw_score / max_bm25 if max_bm25 else 0.0
        features = space["features"]
        preference_score = (
            sum(features.get(key) is True for key in preferred) / len(preferred)
            if preferred else 0.0
        )
        if has_keywords and preferred:
            score = 0.75 * keyword_score + 0.25 * preference_score
        else:
            score = keyword_score + preference_score
        space.update(
            lexical_score=raw_score,
            bm25_score=raw_score if ranking != "keyword" else None,
            keyword_score=keyword_score,
            nice_to_have_score=preference_score,
            score=score,
        )
    return sorted(results, key=lambda space: (
        -space["score"], -space["lexical_score"], space["name"], space["id"]
    ))
