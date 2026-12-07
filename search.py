from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time

from space_search import FEATURES, interpret_query, search_spaces as search_catalog


FEATURE_LABELS = {key: key.replace("_", " ").capitalize() for key in FEATURES}
FEATURE_LABELS.update(
    quiet="Designated quiet area",
    quiet_study="Suitable for quiet study",
    group_study="Suitable for group study",
    conversation="Conversation allowed (documented)",
)


@dataclass(frozen=True)
class SearchRequest:
    query: str = ""
    min_capacity: int = 0
    required: tuple[str, ...] = ()
    preferred: tuple[str, ...] = ()
    visit_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    keywords: str | None = None
    library: str | None = None
    rooms_only: bool = False

    def intent(self):
        if self.keywords is None:
            return interpret_query(self.query, self.required, self.preferred, self.min_capacity)
        preferred = tuple(key for key in self.preferred if key not in self.required)
        return self.keywords, self.library, self.rooms_only, self.required, preferred, self.min_capacity


@dataclass(frozen=True)
class SearchResult:
    space_id: str
    name: str
    library: str
    source_url: str
    capacity: int | None = None
    description: str = ""
    matched_required: tuple[str, ...] = ()
    matched_preferred: tuple[str, ...] = ()
    score: float = 0.0
    study_modes: tuple[str, ...] = ()
    confirmed_features: tuple[str, ...] = ()
    unknown_features: tuple[str, ...] = ()
    reservation_url: str | None = None
    hours_key: str | None = None
    estimated_hours: bool = False
    access: str | None = None


def search_spaces(request: SearchRequest) -> list[SearchResult]:
    """Return ranked catalog matches for the Streamlit app."""
    intent = request.intent()
    matches = search_catalog(
        intent=intent,
        group_size=request.min_capacity,
        visit_date=request.visit_date.isoformat() if request.visit_date else "",
        start_time=request.start_time.strftime("%H:%M") if request.start_time else "",
        end_time=request.end_time.strftime("%H:%M") if request.end_time else "",
    )
    _, _, _, required, preferred, _ = intent
    return [
        SearchResult(
            space_id=space["id"],
            name=space["name"],
            library=space["building"],
            source_url=space["source"],
            capacity=space["capacity"],
            description=space["description"],
            matched_required=required,
            matched_preferred=tuple(
                key for key in preferred
                if space["features"].get(key) is True
            ),
            score=space["score"],
            confirmed_features=tuple(
                key for key in FEATURES if space["features"].get(key) is True
            ),
            unknown_features=tuple(
                key for key in FEATURES if space["features"].get(key) is None
            ),
            # Some catalog records store a general information page here.
            reservation_url=(
                space.get("reservation_url")
                if space.get("space_type") == "bookable_room_or_booth"
                else None
            ),
            hours_key=space.get("hours_key"),
            estimated_hours=space.get("estimated_hours", False),
            access=space.get("access"),
            study_modes=tuple(
                key for key in ("quiet_study", "group_study")
                if space["features"].get(key) is True
            ),
        )
        for space in matches
    ]
