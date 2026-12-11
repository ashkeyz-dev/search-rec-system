from dataclasses import replace
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from html import escape
from os import getenv
from urllib.parse import urlencode, urlsplit

import streamlit as st

from search import FEATURE_LABELS, SearchRequest, search_spaces
from semantic_query import semantic_keywords
from space_search import LIBRARY_ALIASES, WINDOW_REQUEST, interpret_query


STYLES = """
<style>
[data-testid="stMainBlockContainer"] {max-width:74rem; padding-top:3rem;}
.stTabs [role="tablist"] {gap:.35rem; padding:.3rem; background:#efe9f7;
    border-radius:14px; width:fit-content; max-width:100%;}
.stTabs [role="tab"] {border-radius:10px; padding:.5rem .95rem; color:#534365;
    border:0; min-height:2.35rem;}
.stTabs [role="tab"]:hover {background:#e7def2;}
.stTabs [role="tab"][aria-selected="true"] {background:#fff; color:#55338b;
    box-shadow:0 1px 4px #42296326;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}
.stTabs [role="tab"]:focus-visible {outline:2px solid #7148b8; outline-offset:-2px;}
.quick-label {margin:0; font-size:.8rem; color:#5d516a; font-weight:650;}
@media (max-width: 480px) {
    .stTabs [role="tab"] {padding:.4rem .55rem;}
}
.hero {background:linear-gradient(115deg,#eee5fa,#f9f5ff); border:1px solid #e0d3ef; border-radius:20px;
       padding:1.5rem clamp(1rem,4vw,2rem); margin-bottom:.55rem; color:#2e2440}
.hero h1 {padding:.15rem 0; margin:0}
.hero p {margin:0; color:#544562}
.eyebrow {font-size:.73rem; font-weight:750; letter-spacing:.12em; color:#633e9a}
.library {border-top:1px solid #e4daef; margin-top:.65rem; padding-top:.8rem}
.library h3 {margin:0; padding:0}
.library p {font-size:.88rem; margin:.22rem 0 .55rem; color:#5d516a}
.spot-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));
            gap:.9rem; margin:.35rem 0}
.spot {background:#fff; border:1px solid #e4daef; border-radius:15px; padding:1rem; box-shadow:0 2px 8px #371b5410;
       min-width:0; overflow-wrap:anywhere; color:#2e2440}
.spot:hover {border-color:#cfc0e1;}
.spot h4 {margin:0; padding:0; font-size:1.09rem}
.spot p {margin:.35rem 0; font-size:.89rem}
.spot .meta {color:#5d516a}
.spot .chip {display:inline-block; background:#f1eafa; color:#503478; border-radius:7px;
             margin:.15rem .27rem .1rem 0; padding:.14rem .43rem; font-size:.8rem}
.spot .actions {display:flex; gap:.5rem .9rem; flex-wrap:wrap; margin-top:.55rem; font-size:.88rem}
.spot .actions a {background:#f5effc; color:#503478; padding:.22rem .55rem;
                  border-radius:7px; text-decoration:none;}
.spot .actions a:hover {background:#e9dff6; text-decoration:underline;}
.spot details {font-size:.83rem; margin-top:.45rem; color:#5d516a}
.spot summary {cursor:pointer}
</style>
"""

SHORT_LABELS = {
    "quiet_study": "Solo / quiet study",
    "group_study": "Group study",
    "quiet": "Designated quiet area",
    "conversation": "Conversation allowed",
}


def label(key):
    return SHORT_LABELS.get(key, FEATURE_LABELS[key])


def library_name(space):
    # The catalog combines these two libraries; use stronger location clues
    # where a record supplies them and keep the joint name otherwise.
    if space.library != "Suzzallo and Allen Libraries":
        return space.library
    if space.hours_key == "Research Commons" or space.name.startswith("Allen "):
        return "Allen Library"
    if space.name.startswith("Suzzallo "):
        return "Suzzallo Library"
    return space.library


def map_url(library):
    return "https://www.google.com/maps/search/?" + urlencode(
        {"api": 1, "query": f"{library}, University of Washington, Seattle"}
    )


def link(title, url):
    if not url or urlsplit(url).scheme not in {"http", "https"}:
        return ""
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(title)}</a>'


def card(space, rank=None, show_library=False, preferred=()):
    name = space.name
    # Remove only a trailing duplicate library label from the display title.
    prefix, sep, suffix = name.rpartition(" (")
    if sep and suffix.endswith(")") and suffix[:-1].startswith(space.library):
        name = prefix

    library = library_name(space)
    title = f"#{rank} · {name}" if rank is not None else name
    capacity = f"Up to {space.capacity}" if space.capacity is not None else "Capacity not listed"
    metadata = [capacity]
    if show_library:
        metadata.insert(0, library)
    if space.reservation_url:
        metadata.append("Reservable")
    if space.estimated_hours:
        metadata.append("Estimated hours")

    # Use each fact once; matches get priority over general amenities.
    matched = set(space.matched_required + space.matched_preferred)
    amenities = [
        key for key in space.confirmed_features
        if key not in matched and key not in space.study_modes
    ]
    badges = "".join(f'<span class="chip">{escape(label(key))}</span>' for key in amenities)
    lines = []
    for heading, keys in (("Matches requirements", space.matched_required),
                          ("Matches preferences", space.matched_preferred)):
        if keys:
            lines.append(f"<p><strong>{heading}:</strong> {escape(', '.join(map(label, keys)))}</p>")
    modes = [key for key in space.study_modes if key not in matched]
    if modes:
        lines.append(f'<p class="meta">Suggested for: {escape(", ".join(map(label, modes)))}</p>')
    unverified = [key for key in preferred if key in space.unknown_features]
    details = []
    if unverified:
        details.append("Not documented: " + ", ".join(map(label, unverified)))
    if space.description:
        details.append(space.description)
    disclosure = (
        "<details><summary>Space details</summary>"
        + "".join(f"<p>{escape(item)}</p>" for item in details)
        + "</details>"
    ) if details else ""
    actions = "".join((
        link("Check booking", space.reservation_url),
        link("Map", map_url(library)) if show_library else "",
        link("UW listing", space.source_url),
    ))
    return (
        f'<article class="spot"><h4>{escape(title)}</h4>'
        f'<p class="meta">{escape(" · ".join(metadata))}</p>'
        + (f'<p><strong>Access:</strong> {escape(space.access)}</p>' if space.access else "")
        + "".join(lines) + badges + f'<div class="actions">{actions}</div>'
        + disclosure + "</article>"
    )


def grid(spaces, preferred=(), ranked=False, offset=0):
    cards = "".join(
        card(space, offset + index if ranked else None, ranked, preferred)
        for index, space in enumerate(spaces, start=1)
    )
    st.markdown(f'<div class="spot-grid">{cards}</div>', unsafe_allow_html=True)


def group_spaces(spaces):
    groups = {}
    for space in spaces:
        groups.setdefault(library_name(space), []).append(space)
    return groups


def library_header(library, count):
    st.markdown(
        f'<div class="library"><h3>{escape(library)}</h3><p>'
        f'{count} {"space" if count == 1 else "spaces"} · '
        f'{link("View library on map", map_url(library))}</p></div>',
        unsafe_allow_html=True,
    )


def show_results(matches, request):
    st.subheader("Search results")
    summary = []
    if request.query.strip():
        summary.append(f'Query: “{request.query.strip()}”')
    remaining, library, rooms_only, required, preferred, seats = request.intent()
    if rooms_only:
        summary.append("Space type: Study rooms")
    if library:
        summary.append(f"Library: {library}")
    if seats:
        summary.append(f"Seats needed: {seats}")
    if request.visit_date:
        summary.append(f"{request.visit_date:%b %d} · {request.start_time:%H:%M}–{request.end_time:%H:%M} PT")
    if required:
        summary.append("Must have: " + ", ".join(map(label, required)))
    if preferred:
        summary.append("Nice to have: " + ", ".join(map(label, preferred)))
    for item in summary:
        st.text(item)
    if WINDOW_REQUEST.search(request.query.casefold()):
        st.warning("Window or natural-light requests cannot be verified from the catalog and were not used as filters.")
    if remaining:
        st.caption(f"Search keywords: {remaining}")
    if request.visit_date:
        without_hours = search_spaces(replace(
            request, visit_date=None, start_time=None, end_time=None
        ))
        excluded = len(without_hours) - len(matches)
        if excluded:
            st.caption(
                f"The visit-time filter excluded {excluded} spaces that match your other filters. "
                "A space must have listed or estimated hours covering your entire visit. "
                "Try a shorter visit or clear the date and times to see more options."
            )
    if not matches:
        if request.visit_date:
            st.caption("Spaces without hours for that weekday are excluded. Try changing the visit time or clearing the date and times.")
        if library:
            st.info(f"No spaces match in {library}. Try changing the filters or removing the library from your search.")
            return
        st.info(
            "No spaces match this search. Try fewer keywords, removing a must-have, "
            "or changing your visit time."
        )
        return

    groups = group_spaces(matches)
    st.caption(f"{len(matches)} matching spaces · {len(groups)} libraries or locations")
    if request.visit_date:
        if any(space.estimated_hours for space in matches):
            st.warning("Estimated hours repeat the last saved schedule for that weekday. Check UW hours before visiting, especially on holidays or during breaks.")
        st.caption("Opening hours do not confirm that a room is available to book.")
    view = st.radio("View results", ("Best matches", "By library"), horizontal=True)
    if view == "Best matches":
        st.caption("All spaces in search rank order.")
        page = 1
        if len(matches) > 12:
            page = st.selectbox("Page", range(1, (len(matches) - 1) // 12 + 2), key="results_page")
        offset = (page - 1) * 12
        grid(matches[offset:offset + 12], preferred, ranked=True, offset=offset)
        return

    st.caption("Libraries are ordered by their highest-ranked match. Each library shows its best options first.")
    for library, spaces in groups.items():
        library_header(library, len(spaces))
        grid(spaces[:2], preferred)
        if len(spaces) > 2:
            with st.expander(f"See {len(spaces) - 2} more at {library}"):
                grid(spaces[2:], preferred)


st.set_page_config(page_title="Find Your Study Spot", page_icon="📚", layout="wide")
st.markdown(STYLES, unsafe_allow_html=True)
st.markdown(
    '<div class="hero"><span class="eyebrow">UW SEATTLE · STUDY SPACES</span>'
    '<h1>Find Your Study Spot</h1><p>Compare campus study spaces and find one that fits your visit.</p></div>',
    unsafe_allow_html=True,
)
search, browse, about = st.tabs(["Search", "Browse Spaces", "About"])
catalog_spaces = search_spaces(SearchRequest())
# Avoid offering filters for features no listing documents.
features = sorted(
    {key for space in catalog_spaces for key in space.confirmed_features},
    key=FEATURE_LABELS.__getitem__,
)
today = datetime.now(ZoneInfo("America/Los_Angeles")).date()

def parse_query():
    state = st.session_state
    state.pop("search_response", None)
    state.pop("query_error", None)
    try:
        keywords, library, rooms_only, required, preferred, seats = interpret_query(state.study_query)
    except ValueError as error:
        state.query_error = str(error)
        return

    state.update(
        study_keywords=keywords, study_library=library, study_rooms_only=rooms_only,
        study_size=seats, study_required=list(required), study_preferred=list(preferred),
    )


def set_query(query):
    st.session_state.study_query = query
    parse_query()


def reset_search():
    for key in ("study_query", "study_size", "study_day", "study_start",
                "study_end", "study_required", "study_preferred",
                "study_keywords", "study_library", "study_rooms_only",
                "query_error", "search_response", "results_page"):
        st.session_state.pop(key, None)


def load_example():
    reset_search()
    next_tuesday = today + timedelta(days=(1 - today.weekday()) % 7)
    set_query("group study")
    st.session_state.update({
        "study_size": 4,
        "study_day": next_tuesday,
        "study_start": time(18),
        "study_end": time(20),
        "study_required": ["outlets", "conversation"],
        "study_preferred": ["whiteboard"],
    })


with search:
    st.markdown('<p class="quick-label">Try a search</p>', unsafe_allow_html=True)
    for column, example in zip(st.columns(3), ("Quiet study", "Group study", "Whiteboards")):
        column.button(
            example, on_click=set_query,
            args=("whiteboard" if example == "Whiteboards" else example,),
            help="Fills the search box. Select Find spaces to see results.",
        )

    example, clear = st.columns(2)
    example.button("Load group-study example", on_click=load_example,
                   help="Fills in a Tuesday evening search. Select Find spaces to run it.")
    clear.button("Clear search", on_click=reset_search)

    query = st.text_input(
        "Search study spaces", placeholder="e.g., quiet study in Odegaard",
        key="study_query", on_change=parse_query,
        help="Press Enter or click outside the search box to review the parsed filters. Enter visit dates and times below.",
    )
    query_error = st.session_state.get("query_error")
    if query_error:
        st.error(query_error)

    semantic_key = getenv("OPENAI_API_KEY")
    with st.form("study_space_search"):
        use_semantic = bool(semantic_key) and st.checkbox(
            "Use AI keyword matching", value=True,
            help="Sends the keyword portion of your query to OpenAI to find related catalog terms.",
        )
        with st.expander("Visit details and filters", expanded=True):
            keywords = st.session_state.get("study_keywords", "")
            if keywords and not query_error:
                st.text(f"Keywords: {keywords}")
            location, space_type = st.columns(2)
            library = location.selectbox(
                "Library", [None, *sorted(set(LIBRARY_ALIASES.values()))],
                format_func=lambda value: value or "Any library", key="study_library",
            )
            rooms_only = space_type.checkbox("Study rooms only", key="study_rooms_only")
            size, day, start, end = st.columns(4)
            group_size = size.number_input("Seats needed (0 = any)", min_value=0, value=0, step=1, key="study_size")
            visit_date = day.date_input(
                "Visit date", value=None, min_value=today,
                max_value=today + timedelta(days=365), key="study_day",
            )
            start_time = start.time_input("Start", value=None, step=1800, key="study_start")
            end_time = end.time_input("End", value=None, step=1800, key="study_end")
            st.caption("Optional: enter all three fields to filter by hours (Pacific time). End at 00:00 means midnight at the end of your visit date.")
            must, nice = st.columns(2)
            required = must.multiselect(
                "Must have", features, key="study_required", format_func=FEATURE_LABELS.__getitem__,
                help="Spaces without documented or supported matches for these options are excluded.",
            )
            preferred = nice.multiselect(
                "Nice to have", features, key="study_preferred", format_func=FEATURE_LABELS.__getitem__,
                help="Matching preferences improve a space’s rank.",
            )
        submitted = st.form_submit_button("Find spaces", type="primary", disabled=bool(query_error))

    if submitted:
        st.session_state.pop("results_page", None)
        if use_semantic and keywords.strip():
            with st.spinner("Finding related search terms…"):
                rewritten = semantic_keywords(keywords, library, semantic_key)
            if rewritten is None:
                st.caption("AI keyword matching was unavailable. Using your original keywords.")
            else:
                keywords = rewritten
        request = SearchRequest(
            query=query, min_capacity=group_size, required=tuple(required),
            preferred=tuple(preferred), visit_date=visit_date,
            start_time=start_time, end_time=end_time,
            keywords=keywords, library=library, rooms_only=rooms_only,
        )
        try:
            st.session_state.search_response = (request, search_spaces(request))
        except ValueError as error:
            st.session_state.pop("search_response", None)
            st.error(str(error))
    if "search_response" in st.session_state:
        request, matches = st.session_state.search_response
        show_results(matches, request)
    elif not submitted:
        st.caption("Search by keyword, add filters, or leave both blank to see all spaces.")

with browse:
    st.subheader("Browse by library")
    st.caption("Pick a library to see its study spaces, features, and directions.")
    catalog = group_spaces(catalog_spaces)
    if catalog:
        library = st.selectbox("Library", sorted(catalog))
        library_header(library, len(catalog[library]))
        grid(catalog[library])

with about:
    st.subheader("How it works")
    st.write("Must-haves determine which spaces qualify. Nice-to-haves help order the matches.")
    st.write(
        "A room or booth can suit both solo and group study. Suggested uses do not guarantee current "
        "noise levels. Use Designated quiet area or Conversation allowed (documented) for source-backed filters."
    )
    st.caption("Hours outside the saved dates are estimates based on weekday schedules. Check the UW listing for current hours, access, and booking.")
