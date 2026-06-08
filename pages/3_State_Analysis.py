import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from utils import format_inr, get_theme_palette

st.title("🗺️ State Performance Analysis")
st.markdown("### Regional Sales Contribution, Receivables Allocation and Collection Rankings")

# 1. Retrieve data
party_summary = st.session_state.get("party_summary", pd.DataFrame())
state_summary = st.session_state.get("state_summary", pd.DataFrame())
theme = st.session_state.get("theme", "Corporate Light")
palette = get_theme_palette(theme)

if state_summary.empty:
    st.warning("⚠️ No state records found. Please adjust filters in the sidebar.")
    st.stop()

# Merge state-level risk from party-level data
if not party_summary.empty:
    state_risk = party_summary.groupby("State")["Risk_Score"].mean().reset_index().rename(columns={"Risk_Score": "Avg_Customer_Risk"})
    state_summary = state_summary.merge(state_risk, on="State", how="left").fillna({"Avg_Customer_Risk": 0.0})
else:
    state_summary["Avg_Customer_Risk"] = 0.0

# 2. Compute State Metrics
best_state_row = state_summary.sort_values("State_Score", ascending=False).iloc[0]
worst_state_row = state_summary.sort_values("State_Score", ascending=True).iloc[0]
max_sales_state_row = state_summary.sort_values("Total_Sales", ascending=False).iloc[0]
max_coll_state_row = state_summary.sort_values("Total_Collection", ascending=False).iloc[0]
max_risk_state_row = state_summary.sort_values("Avg_Customer_Risk", ascending=False).iloc[0]

# Render State KPI metrics (5 cards: Best, Worst, Highest Sales, Highest Collection, Highest Risk)
kpi_state_html = f"""
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label">Top Performing State</div>
        <div class="kpi-value">{best_state_row['State']} <span style='font-size: 0.8rem; color: #10B981;'>({best_state_row['State_Score']:.1f})</span></div>
        <div class="kpi-icon">🏆</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Lowest Performing State</div>
        <div class="kpi-value">{worst_state_row['State']} <span style='font-size: 0.8rem; color: #EF4444;'>({worst_state_row['State_Score']:.1f})</span></div>
        <div class="kpi-icon">📉</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Highest Sales State</div>
        <div class="kpi-value">{max_sales_state_row['State']} <span style='font-size: 0.8rem; color: #3B82F6;'>({format_inr(max_sales_state_row['Total_Sales'])})</span></div>
        <div class="kpi-icon">💸</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Highest Collection State</div>
        <div class="kpi-value">{max_coll_state_row['State']} <span style='font-size: 0.8rem; color: #10B981;'>({format_inr(max_coll_state_row['Total_Collection'])})</span></div>
        <div class="kpi-icon">📥</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Highest Risk State</div>
        <div class="kpi-value">{max_risk_state_row['State']} <span style='font-size: 0.8rem; color: #EF4444;'>({max_risk_state_row['Avg_Customer_Risk']:.1f})</span></div>
        <div class="kpi-icon">⚠️</div>
    </div>
</div>
"""
st.markdown(kpi_state_html, unsafe_allow_html=True)
st.divider()

# =========================================================
# ROW 1: RANKINGS & COMPARATIVE CHARTS
# =========================================================
st.markdown("### 📊 State Ranking Dashboards")
tab_sales, tab_coll, tab_out, tab_eff, tab_score = st.tabs([
    "State Sales Ranking", "State Collection Ranking", "State Outstanding Ranking", "State Collection Efficiency Ranking", "State Score Ranking"
])

with tab_sales:
    fig_sales = px.bar(
        state_summary.sort_values("Total_Sales", ascending=True),
        x="Total_Sales",
        y="State",
        orientation="h",
        color="Total_Sales",
        color_continuous_scale="Viridis",
        labels={"Total_Sales": "Total Sales (₹)"}
    )
    fig_sales.update_layout(template=palette["template"], height=420, coloraxis_showscale=False)
    st.plotly_chart(fig_sales, use_container_width=True)

with tab_coll:
    fig_coll = px.bar(
        state_summary.sort_values("Total_Collection", ascending=True),
        x="Total_Collection",
        y="State",
        orientation="h",
        color="Total_Collection",
        color_continuous_scale="Blues",
        labels={"Total_Collection": "Total Collection (₹)"}
    )
    fig_coll.update_layout(template=palette["template"], height=420, coloraxis_showscale=False)
    st.plotly_chart(fig_coll, use_container_width=True)

with tab_out:
    fig_out = px.bar(
        state_summary.sort_values("Outstanding", ascending=True),
        x="Outstanding",
        y="State",
        orientation="h",
        color="Outstanding",
        color_continuous_scale="Reds",
        labels={"Outstanding": "Outstanding Balance (₹)"}
    )
    fig_out.update_layout(template=palette["template"], height=420, coloraxis_showscale=False)
    st.plotly_chart(fig_out, use_container_width=True)

with tab_eff:
    fig_eff = px.bar(
        state_summary.sort_values("Collection_Efficiency", ascending=True),
        x=state_summary["Collection_Efficiency"] * 100,
        y="State",
        orientation="h",
        color=state_summary["Collection_Efficiency"] * 100,
        color_continuous_scale="Greens",
        labels={"x": "Collection Efficiency (%)"}
    )
    fig_eff.update_layout(template=palette["template"], height=420, coloraxis_showscale=False)
    st.plotly_chart(fig_eff, use_container_width=True)

with tab_score:
    fig_score = px.bar(
        state_summary.sort_values("State_Score", ascending=True),
        x="State_Score",
        y="State",
        orientation="h",
        color="State_Score",
        color_continuous_scale="Cividis",
        labels={"State_Score": "State Score"}
    )
    fig_score.update_layout(template=palette["template"], height=420, coloraxis_showscale=False)
    st.plotly_chart(fig_score, use_container_width=True)

st.divider()

# =========================================================
# ROW 2: HEATMAP & COMPARE MATRIX
# =========================================================
r2_c1, r2_c2 = st.columns([1, 1.2])

with r2_c1:
    st.markdown("#### State Performance Heatmap")
    st.caption("Each metric is normalized from 0 (poor) to 1 (excellent) for visual alignment.")
    
    # Structure data for heatmap
    hm_df = state_summary.set_index("State")[["Total_Sales", "Total_Collection", "Outstanding", "Collection_Efficiency", "Avg_Overdue"]].copy()
    
    # Normalize values for plotting (Higher is better, so invert Outstanding and Overdue)
    norm_df = pd.DataFrame(index=hm_df.index)
    norm_df["Total Sales"] = (hm_df["Total_Sales"] - hm_df["Total_Sales"].min()) / (hm_df["Total_Sales"].max() - hm_df["Total_Sales"].min() + 1e-9)
    norm_df["Total Collection"] = (hm_df["Total_Collection"] - hm_df["Total_Collection"].min()) / (hm_df["Total_Collection"].max() - hm_df["Total_Collection"].min() + 1e-9)
    norm_df["Outstanding (Inv)"] = 1.0 - ((hm_df["Outstanding"] - hm_df["Outstanding"].min()) / (hm_df["Outstanding"].max() - hm_df["Outstanding"].min() + 1e-9))
    norm_df["Collection Eff"] = (hm_df["Collection_Efficiency"] - hm_df["Collection_Efficiency"].min()) / (hm_df["Collection_Efficiency"].max() - hm_df["Collection_Efficiency"].min() + 1e-9)
    norm_df["Avg Overdue (Inv)"] = 1.0 - ((hm_df["Avg_Overdue"] - hm_df["Avg_Overdue"].min()) / (hm_df["Avg_Overdue"].max() - hm_df["Avg_Overdue"].min() + 1e-9))
    
    # Transpose for layout X = State, Y = Metric
    fig_hm = px.imshow(
        norm_df.T,
        labels=dict(x="State", y="Metric", color="Normalized Score"),
        x=norm_df.index,
        y=norm_df.columns,
        color_continuous_scale="RdYlGn" if theme == "Corporate Light" else "Viridis",
        aspect="auto"
    )
    fig_hm.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=120, r=20, t=10, b=20),
        coloraxis_showscale=False
    )
    st.plotly_chart(fig_hm, use_container_width=True)

with r2_c2:
    st.markdown("#### State Comparison Matrix")
    
    # State selection (default to top 2 states by Sales)
    default_states = sorted(state_summary["State"].unique())[:2]
    compare_states = st.multiselect(
        "Select States to compare side-by-side:",
        options=sorted(state_summary["State"].unique()),
        default=default_states
    )
    
    if compare_states:
        comp_df = state_summary[state_summary["State"].isin(compare_states)].copy()
        
        # Format comparison table columns
        comp_df["Sales"] = comp_df["Total_Sales"].apply(format_inr)
        comp_df["Collection"] = comp_df["Total_Collection"].apply(format_inr)
        comp_df["Outstanding Balance"] = comp_df["Outstanding"].apply(format_inr)
        comp_df["Efficiency"] = (comp_df["Collection_Efficiency"] * 100).apply(lambda e: f"{e:.2f}%")
        comp_df["Avg Overdue"] = comp_df["Avg_Overdue"].apply(lambda d: f"{d:.1f} Days")
        comp_df["Risk Score"] = comp_df["Avg_Customer_Risk"].apply(lambda r: f"{r:.1f}")
        comp_df["State Score"] = comp_df["State_Score"].apply(lambda s: f"{s:.1f}")
        
        comp_display = comp_df[[
            "State", "State Score", "Sales", "Collection", "Outstanding Balance", 
            "Efficiency", "Avg Overdue", "Risk Score"
        ]].set_index("State")
        
        st.markdown("<div class='table-container'>", unsafe_allow_html=True)
        st.table(comp_display)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.info("Please select at least one State to compare.")

st.divider()

# =========================================================
# STATE SCORE LEADERBOARD
# =========================================================
st.markdown("### 📋 State Score Leaderboard")
st.caption("Ranked region performance table showing aggregated sales and credit risk parameters.")

state_display = state_summary.copy().sort_values("State_Score", ascending=False)
state_display["Total Sales"] = state_display["Total_Sales"].apply(format_inr)
state_display["Total Collection"] = state_display["Total_Collection"].apply(format_inr)
state_display["Outstanding Balance"] = state_display["Outstanding"].apply(format_inr)
state_display["Collection Efficiency"] = (state_display["Collection_Efficiency"] * 100).apply(lambda e: f"{e:.2f}%")
state_display["Avg Overdue"] = state_display["Avg_Overdue"].apply(lambda d: f"{d:.1f} Days")
state_display["Performance Score"] = state_display["State_Score"].apply(lambda s: f"{s:.1f}")

state_display = state_display[[
    "State", "Performance Score", "Total Sales", "Total Collection", "Outstanding Balance", 
    "Collection Efficiency", "Avg Overdue", "Category"
]].rename(columns={"Category": "Category Class"})

# Highlight categories visually
def get_state_cat_color(val):
    if val in ["Platinum", "Gold"]:
        return "background-color: rgba(16, 185, 129, 0.12); color: #10B981; font-weight: bold;"
    elif val in ["Silver"]:
        return "background-color: rgba(245, 158, 11, 0.12); color: #F59E0B; font-weight: bold;"
    else:
        return "background-color: rgba(239, 68, 68, 0.12); color: #EF4444; font-weight: bold;"

styled_state_df = state_display.style.map(
    get_state_cat_color,
    subset=["Category Class"]
)

st.dataframe(
    styled_state_df,
    use_container_width=True
)
