from datetime import date

import streamlit as st

from search import FEATURE_LABELS, SearchRequest, search_spaces
from space_search import FIRST_VISIT_DATE, LAST_VISIT_DATE


RESULTS_PER_PAGE = 10


def show_space(space):
    st.subheader(space.name)
    capacity = space.capacity if space.capacity is not None else "Unknown"
    st.caption(f"{space.library} · Capacity {capacity}")
    if space.description:
        st.write(space.description)
    if space.study_modes:
        st.caption("Suggested uses: " + ", ".join(FEATURE_LABELS[key] for key in space.study_modes))
    if space.matched_required:
        st.text("Must-haves matched — " + ", ".join(
            FEATURE_LABELS[key] for key in space.matched_required
        ))
    if space.matched_preferred:
        st.text("Nice-to-haves matched — " + ", ".join(
            FEATURE_LABELS[key] for key in space.matched_preferred
        ))
    st.link_button("View source", space.source_url)


st.set_page_config(page_title="Find Your Study Spot", layout="wide")
st.markdown(
    """
    <div style="background:#F1E8FC; border:1px solid #DFD0F3;
                border-radius:18px; padding:1.5rem 1.75rem; margin-bottom:1rem;">
        <p style="color:#633E9A; font-size:0.8rem; font-weight:700;
                  letter-spacing:0.07em; margin:0;">UW SEATTLE</p>
        <h1 style="color:#2E2440; margin:0.3rem 0; padding:0;">Find Your Study Spot</h1>
        <p style="color:#524364; margin:0;">Find a space that fits how you want to study.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
search, browse, results, about = st.tabs(
    ["Search", "Browse Spaces", "Results", "About"]
)
features = sorted(FEATURE_LABELS, key=FEATURE_LABELS.__getitem__)

with search:
    st.subheader("Plan your study visit")
    with st.form("study_space_search"):
        query = st.text_input("Search study spaces", placeholder="e.g., group study near Foster")
        with st.expander("Filters", expanded=True):
            group_size = st.number_input("Group size (0 = any)", min_value=0, value=0, step=1)
            date_col, start_col, end_col = st.columns(3)
            visit_date = date_col.date_input(
                "Visit date", value=None, min_value=date.fromisoformat(FIRST_VISIT_DATE),
                max_value=date.fromisoformat(LAST_VISIT_DATE),
            )
            start_time = start_col.time_input("Start time", value=None, step=60)
            end_time = end_col.time_input("End time", value=None, step=60)
            st.caption(
                f"Pacific time. Published hours covered: {FIRST_VISIT_DATE} to {LAST_VISIT_DATE}."
            )
            required = st.multiselect("Must have", features, format_func=FEATURE_LABELS.__getitem__)
            preferred = st.multiselect("Nice to have", features, format_func=FEATURE_LABELS.__getitem__)
        submitted = st.form_submit_button("Search")
    if submitted:
        st.session_state.pop("results_page", None)
        request = SearchRequest(
            query=query, min_capacity=group_size, required=tuple(required),
            preferred=tuple(preferred), visit_date=visit_date,
            start_time=start_time, end_time=end_time,
        )
        try:
            st.session_state.search_matches = search_spaces(request)
        except ValueError as error:
            st.session_state.pop("search_matches", None)
            st.error(str(error))
        else:
            st.success(f"{len(st.session_state.search_matches)} matches. Open the Results tab to view them.")

with browse:
    st.subheader("Browse study spaces")
    catalog = search_spaces(SearchRequest())
    st.dataframe(
        [
            {"Space": space.name, "Library": space.library, "Capacity": space.capacity}
            for space in catalog
        ],
        hide_index=True,
    )

with results:
    st.subheader("Search results")
    matches = st.session_state.get("search_matches")
    if matches is None:
        st.info("Submit a search to view ranked spaces.")
    elif not matches:
        st.info("No spaces match your search and filters.")
    else:
        page_count = (len(matches) + RESULTS_PER_PAGE - 1) // RESULTS_PER_PAGE
        page = st.selectbox(
            "Results page", range(1, page_count + 1), key="results_page",
            disabled=page_count == 1,
        )
        offset = (page - 1) * RESULTS_PER_PAGE
        end = min(offset + RESULTS_PER_PAGE, len(matches))
        st.caption(f"Showing {offset + 1}–{end} of {len(matches)} matches")
        for space in matches[offset:end]:
            with st.container(border=True):
                show_space(space)

with about:
    st.subheader("How it works")
    st.write("Must-haves determine which spaces qualify. Nice-to-haves help order the matches.")
    st.write(
        "A room or booth can suit quiet individual study and group study. "
        "Suggested uses are based on space type and capacity and do not guarantee current noise levels. "
        "Use Designated quiet area or Conversation allowed (documented) for source-backed filters."
    )
    st.caption("Published hours help plan a visit. They do not guarantee a free seat.")