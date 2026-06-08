import streamlit as st
import os
import pandas as pd
from utils import (
    get_mtime, 
    load_raw_data, 
    load_precomputed_analysis, 
    get_aggregated_data, 
    calculate_risk_scores,
    apply_custom_css
)

# 1. Config page settings
st.set_page_config(
    page_title="Sales, Collection & Risk Management Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Track Excel file modification times for auto-refresh
raw_file = "SalesReportv2.xlsx"
analysis_file = "SalesReport_Analysis.xlsx"

mtime_raw = get_mtime(raw_file)
mtime_analysis = get_mtime(analysis_file)

# 3. Theme Toggle selection
theme = st.sidebar.radio("Theme Mode", ["Corporate Light", "Executive Dark"], index=0, horizontal=True)
st.session_state["theme"] = theme

# Apply CSS styling globally
apply_custom_css(theme)

# 4. Load Data
df_raw, error_raw = load_raw_data(raw_file, mtime_raw)
precomputed_sheets, error_analysis = load_precomputed_analysis(analysis_file, mtime_analysis)

# Handle errors and display notifications
if error_raw:
    st.error(f"Failed to load raw sales data: {error_raw}")
    st.stop()

# 5. Sidebar Filters Setup
st.sidebar.markdown("### 🔍 Interactive Filters")

# Year filter
years = sorted([int(y) for y in df_raw["Year"].dropna().unique()])
selected_years = st.sidebar.multiselect("Select Year", options=years, default=[])

# Month filter
months_order = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
available_months = sorted(df_raw["Month"].dropna().unique(), key=lambda m: months_order.index(m) if m in months_order else 99)
selected_months = st.sidebar.multiselect("Select Month", options=available_months, default=[])

# State filter
states = sorted(df_raw["State"].dropna().unique())
selected_states = st.sidebar.multiselect("Select State", options=states, default=[])

# Party filter (dynamically filtered by selected states to make UI responsive)
if selected_states:
    parties_available = sorted(df_raw[df_raw["State"].isin(selected_states)]["Party"].dropna().unique())
else:
    parties_available = sorted(df_raw["Party"].dropna().unique())
selected_parties = st.sidebar.multiselect("Select Party", options=parties_available, default=[])

# Category filter
categories = ["Platinum", "Gold", "Silver", "Watchlist", "Critical"]
selected_categories = st.sidebar.multiselect("Select Category", options=categories, default=[])

# Score Range filter
score_range = st.sidebar.slider(
    "Select Score Range", 
    min_value=-30.0, 
    max_value=130.0, 
    value=(-30.0, 130.0), 
    step=1.0
)

# 6. Apply dynamic filters to raw transactional records
df_filtered = df_raw.copy()

if selected_years:
    df_filtered = df_filtered[df_filtered["Year"].isin(selected_years)]
if selected_months:
    df_filtered = df_filtered[df_filtered["Month"].isin(selected_months)]
if selected_states:
    df_filtered = df_filtered[df_filtered["State"].isin(selected_states)]
if selected_parties:
    df_filtered = df_filtered[df_filtered["Party"].isin(selected_parties)]

# 7. Compute summaries on the fly matching the business logic
party_summary, state_summary = get_aggregated_data(df_filtered)

# Apply Risk Model to the aggregated party summary
party_summary = calculate_risk_scores(party_summary)

# Apply Post-filters (Category and Score Range) to party summary
if selected_categories:
    party_summary = party_summary[party_summary["Category"].isin(selected_categories)]
party_summary = party_summary[
    (party_summary["Party_Score"] >= score_range[0]) & 
    (party_summary["Party_Score"] <= score_range[1])
]

# Apply Post-filters to state summary
if selected_categories:
    state_summary = state_summary[state_summary["Category"].isin(selected_categories)]
state_summary = state_summary[
    (state_summary["State_Score"] >= score_range[0]) & 
    (state_summary["State_Score"] <= score_range[1])
]

# 8. Cache summaries and filters in session state for pages
st.session_state["df_raw_filtered"] = df_filtered
st.session_state["party_summary"] = party_summary
st.session_state["state_summary"] = state_summary
st.session_state["df_raw_all"] = df_raw
st.session_state["precomputed_sheets"] = precomputed_sheets

# Helper check to display reset filters button
has_filters = (
    len(selected_years) > 0 or 
    len(selected_months) > 0 or 
    len(selected_states) > 0 or 
    len(selected_parties) > 0 or 
    len(selected_categories) > 0 or 
    score_range != (-30.0, 130.0)
)
if has_filters:
    if st.sidebar.button("Clear All Filters", type="primary", use_container_width=True):
        st.rerun()

# 9. Display Data Auto-Refresh indicator
st.sidebar.markdown("---")
st.sidebar.caption(f"🟢 Data Engine Active\nLast Modified: {pd.to_datetime(mtime_raw, unit='s').strftime('%Y-%m-%d %H:%M:%S') if mtime_raw else 'N/A'}")

# 10. Page Navigation Routing using Streamlit navigation API
page_exec = st.Page("pages/1_Executive_Dashboard.py", title="Executive Dashboard", icon="📊", default=True)
page_party = st.Page("pages/2_Party_Analysis.py", title="Party Analysis", icon="👤")
page_state = st.Page("pages/3_State_Analysis.py", title="State Analysis", icon="🗺️")
page_risk = st.Page("pages/4_Risk_Dashboard.py", title="Risk Dashboard", icon="⚠️")
page_summary = st.Page("pages/5_Management_Summary.py", title="Management Summary", icon="📋")

pg = st.navigation({
    "Management Dashboard": [page_exec, page_summary],
    "Detailed Analytics": [page_party, page_state, page_risk]
})

pg.run()
