import streamlit as st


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
st.caption("UI preview · Study space data is not connected yet")

search, browse, results, about = st.tabs(
    ["Search", "Browse Spaces", "Results", "About"]
)
features = ["Outlets", "Can talk", "Quiet", "Whiteboard", "Display"]

with search:
    st.subheader("Plan your study visit")
    st.text_input("Search study spaces", placeholder="e.g., group study near Foster")
    with st.expander("Filters", expanded=True):
        st.number_input("Group size (0 = any)", min_value=0, value=0, step=1)
        date, start, end = st.columns(3)
        date.date_input("Visit date", value=None)
        start.time_input("Start time", value=None)
        end.time_input("End time", value=None)
        st.multiselect("Must have", features)
        st.multiselect("Nice to have", features)
    st.button("Search", disabled=True)

with browse:
    st.subheader("Browse study spaces")
    st.info("The study space catalog will appear here once it is connected.")

with results:
    st.subheader("Search results")
    st.info("Ranked spaces and match explanations will appear here in a later update.")

with about:
    st.subheader("How it works")
    st.write("Must-haves determine which spaces qualify. Nice-to-haves help order the matches.")
    st.caption("Published hours will help plan a visit. They do not guarantee a free seat.")
