from dataclasses import dataclass


@dataclass(frozen=True)
class SearchRequest:
    query: str = ""
    min_capacity: int = 0
    required: tuple[str, ...] = ()
    preferred: tuple[str, ...] = ()


@dataclass(frozen=True)
class SearchResult:
    space_id: str
    name: str
    library: str
    source_url: str


def search_spaces(request: SearchRequest) -> list[SearchResult]:
    """Placeholder for the catalog, eligibility filters, and ranking."""
    return []
