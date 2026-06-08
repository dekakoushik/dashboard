import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from utils import format_inr, get_theme_palette

st.title("⚠️ Receivables & Collection Risk Dashboard")
st.markdown("### Identify Credit Concerns, Default Risks and Risky Customer Portfolios")

# 1. Retrieve session data
party_summary = st.session_state.get("party_summary", pd.DataFrame())
theme = st.session_state.get("theme", "Corporate Light")
palette = get_theme_palette(theme)

if party_summary.empty:
    st.warning("⚠️ No customer records available. Adjust filters in the sidebar.")
    st.stop()

# 2. Risk Metrics Overview
critical_risk_count = len(party_summary[party_summary["Risk_Level"] == "Critical"])
high_risk_count = len(party_summary[party_summary["Risk_Level"] == "High Risk"])
medium_risk_count = len(party_summary[party_summary["Risk_Level"] == "Medium Risk"])
low_risk_count = len(party_summary[party_summary["Risk_Level"] == "Low Risk"])

max_risk_party = party_summary.sort_values("Risk_Score", ascending=False).iloc[0]
avg_portfolio_risk = party_summary["Risk_Score"].mean()

kpi_risk_html = f"""
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label" style="color: #EF4444; font-weight: 700;">Critical Risk Parties</div>
        <div class="kpi-value" style="color: #EF4444;">{critical_risk_count}</div>
        <div class="kpi-icon" style="color: #EF4444;">🚨</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label" style="color: #F97316; font-weight: 700;">High Risk Parties</div>
        <div class="kpi-value" style="color: #F97316;">{high_risk_count}</div>
        <div class="kpi-icon" style="color: #F97316;">⚠️</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Avg Portfolio Risk</div>
        <div class="kpi-value">{avg_portfolio_risk:.1f} / 100</div>
        <div class="kpi-icon">📊</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Highest Risk Client</div>
        <div class="kpi-value" style="font-size: 1.1rem; font-weight: 700; padding-top: 5px;">
            {max_risk_party['Party'][:22]}...<br>
            <span style='font-size: 0.85rem; color: #EF4444; font-weight: bold;'>Score: {max_risk_party['Risk_Score']:.1f}</span>
        </div>
        <div class="kpi-icon">👤</div>
    </div>
</div>
"""
st.markdown(kpi_risk_html, unsafe_allow_html=True)
st.divider()

# =========================================================
# ROW 1: RISK BUBBLE CHART & 4x4 RISK MATRIX
# =========================================================
r1_c1, r1_c2 = st.columns([1.2, 1])

with r1_c1:
    st.markdown("#### Risk Profile Bubble Chart")
    st.caption("X = Overdue Days, Y = Outstanding %, Size = Total Sales, Color = Risk Level")
    
    risk_colors = {
        "Low Risk": "#10B981",       # Emerald Green
        "Medium Risk": "#F59E0B",    # Amber
        "High Risk": "#F97316",      # Orange
        "Critical": "#EF4444"        # Red
    }
    
    fig_bubble = px.scatter(
        party_summary,
        x="Avg_Overdue",
        y="Outstanding_%",
        size="Total_Sales",
        color="Risk_Level",
        color_discrete_map=risk_colors,
        category_orders={"Risk_Level": ["Low Risk", "Medium Risk", "High Risk", "Critical"]},
        hover_name="Party",
        size_max=45,
        labels={
            "Avg_Overdue": "Average Overdue Days",
            "Outstanding_%": "Outstanding % of Sales",
            "Risk_Level": "Risk Category"
        }
    )
    
    fig_bubble.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=20, r=20, t=10, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_bubble, use_container_width=True)

with r1_c2:
    st.markdown("#### 4x4 Risk Matrix (Customer Counts)")
    st.caption("Distribution of customers by Overdue Days and Outstanding %")
    
    def get_out_bucket(val):
        if val < 10: return "0-10% (Low)"
        elif val < 30: return "10-30% (Mid)"
        elif val < 60: return "30-60% (High)"
        else: return ">=60% (Severe)"
        
    def get_overdue_bucket(val):
        if val < 30: return "<30d (Within)"
        elif val < 90: return "30-90d (Short)"
        elif val < 180: return "90-180d (Med)"
        else: return ">=180d (Long)"
        
    party_matrix = party_summary.copy()
    party_matrix["Out_Bucket"] = party_matrix["Outstanding_%"].apply(get_out_bucket)
    party_matrix["Overdue_Bucket"] = party_matrix["Avg_Overdue"].apply(get_overdue_bucket)
    
    y_labels = [">=60% (Severe)", "30-60% (High)", "10-30% (Mid)", "0-10% (Low)"]
    x_labels = ["<30d (Within)", "30-90d (Short)", "90-180d (Med)", ">=180d (Long)"]
    
    matrix_counts = np.zeros((4, 4))
    for i, y_l in enumerate(y_labels):
        for j, x_l in enumerate(x_labels):
            subset = party_matrix[
                (party_matrix["Out_Bucket"] == y_l) & 
                (party_matrix["Overdue_Bucket"] == x_l)
            ]
            matrix_counts[i, j] = len(subset)
            
    fig_matrix = px.imshow(
        matrix_counts,
        labels=dict(x="Average Overdue Days", y="Outstanding % Ratio", color="Customer Count"),
        x=x_labels,
        y=y_labels,
        color_continuous_scale="Reds",
        text_auto=True
    )
    
    fig_matrix.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=100, r=20, t=10, b=20),
        coloraxis_showscale=False
    )
    st.plotly_chart(fig_matrix, use_container_width=True)

st.divider()

# =========================================================
# ROW 2: RISK HEATMAP
# =========================================================
st.markdown("#### Risk Heatmap")
st.caption("Distribution of average Risk Scores across States and Customer Categories.")

# Create state-category risk average pivot
risk_pivot_df = party_summary.groupby(["State", "Category"])["Risk_Score"].mean().unstack(fill_value=0.0)

# Sort states by average risk score descending
state_avg_risk = party_summary.groupby("State")["Risk_Score"].mean().sort_values(ascending=False)
risk_pivot_df = risk_pivot_df.reindex(state_avg_risk.index)

# Reorder columns to rank Platinum -> Critical
expected_cats = ["Platinum", "Gold", "Silver", "Watchlist", "Critical"]
actual_cols = [col for col in expected_cats if col in risk_pivot_df.columns]
risk_pivot_df = risk_pivot_df[actual_cols]

fig_risk_hm = px.imshow(
    risk_pivot_df,
    labels=dict(x="Customer Category", y="State", color="Avg Risk Score"),
    x=risk_pivot_df.columns,
    y=risk_pivot_df.index,
    color_continuous_scale="OrRd",
    text_auto=".1f"
)
fig_risk_hm.update_layout(
    template=palette["template"],
    height=450,
    margin=dict(l=120, r=20, t=10, b=20)
)
st.plotly_chart(fig_risk_hm, use_container_width=True)

st.divider()

# =========================================================
# ROW 3: DETAILED RISK COMPONENT RANKS
# =========================================================
st.markdown("### 📊 Receivables Concerns Ranking")

tab_out, tab_over, tab_eff, tab_score = st.tabs([
    "Highest Outstanding Parties", "Highest Overdue Parties", "Lowest Collection Efficiency Parties", "Lowest Score Parties"
])

with tab_out:
    high_out = party_summary.nlargest(10, "Outstanding").sort_values("Outstanding", ascending=True)
    fig_ho = px.bar(
        high_out,
        x="Outstanding",
        y="Party",
        orientation="h",
        color="Outstanding",
        color_continuous_scale="Reds",
        labels={"Outstanding": "Outstanding Amount (₹)"}
    )
    fig_ho.update_layout(template=palette["template"], height=380, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_ho, use_container_width=True)

with tab_over:
    high_overdue = party_summary.nlargest(10, "Avg_Overdue").sort_values("Avg_Overdue", ascending=True)
    fig_hov = px.bar(
        high_overdue,
        x="Avg_Overdue",
        y="Party",
        orientation="h",
        color="Avg_Overdue",
        color_continuous_scale="Oranges",
        labels={"Avg_Overdue": "Average Overdue Days"}
    )
    fig_hov.update_layout(template=palette["template"], height=380, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_hov, use_container_width=True)

with tab_eff:
    low_eff = party_summary.nsmallest(10, "Collection_Efficiency").sort_values("Collection_Efficiency", ascending=False)
    fig_le = px.bar(
        low_eff,
        x=low_eff["Collection_Efficiency"] * 100,
        y="Party",
        orientation="h",
        color=low_eff["Collection_Efficiency"] * 100,
        color_continuous_scale="Reds_r",
        labels={"x": "Collection Efficiency (%)"}
    )
    fig_le.update_layout(template=palette["template"], height=380, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_le, use_container_width=True)

with tab_score:
    low_score = party_summary.nsmallest(10, "Party_Score").sort_values("Party_Score", ascending=False)
    fig_ls = px.bar(
        low_score,
        x="Party_Score",
        y="Party",
        orientation="h",
        color="Party_Score",
        color_continuous_scale="Reds_r",
        labels={"Party_Score": "Party Score"}
    )
    fig_ls.update_layout(template=palette["template"], height=380, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_ls, use_container_width=True)

st.divider()

# =========================================================
# ROW 4: DETAILED RISK TABLE
# =========================================================
st.markdown("### 📋 Customer Receivables & Risk Ledger")
st.caption("Sorted by combined Risk Score in descending order. Critical concerns are highlighted at the top.")

# Prepare styled dataframe
risk_ledger = party_summary.sort_values("Risk_Score", ascending=False).copy()
risk_ledger["Sales Exposure"] = risk_ledger["Total_Sales"].apply(format_inr)
risk_ledger["Collections"] = risk_ledger["Total_Collection"].apply(format_inr)
risk_ledger["Outstanding Amt"] = risk_ledger["Outstanding"].apply(format_inr)
risk_ledger["Outstanding %"] = risk_ledger["Outstanding_%"].apply(lambda p: f"{p:.1f}%")
risk_ledger["Coll. Efficiency"] = (risk_ledger["Collection_Efficiency"] * 100).apply(lambda e: f"{e:.1f}%")
risk_ledger["Avg Overdue"] = risk_ledger["Avg_Overdue"].apply(lambda d: f"{d:.0f} Days")
risk_ledger["Risk Score"] = risk_ledger["Risk_Score"].apply(lambda s: f"{s:.1f} / 100")

risk_display = risk_ledger[[
    "Party", "Risk Score", "Risk_Level", "Sales Exposure", "Collections", 
    "Outstanding Amt", "Outstanding %", "Coll. Efficiency", "Avg Overdue"
]].rename(columns={"Risk_Level": "Risk Category"})

# Highlight categories visually
def get_risk_cat_color(val):
    if val == "Critical":
        return "background-color: rgba(185, 28, 28, 0.15); color: #EF4444; font-weight: bold;"
    elif val == "High Risk":
        return "background-color: rgba(239, 68, 68, 0.12); color: #EF4444; font-weight: bold;"
    elif val == "Medium Risk":
        return "background-color: rgba(245, 158, 11, 0.12); color: #F59E0B; font-weight: bold;"
    else:  # Low Risk
        return "background-color: rgba(16, 185, 129, 0.12); color: #10B981; font-weight: bold;"

styled_risk_df = risk_display.style.map(
    get_risk_cat_color,
    subset=["Risk Category"]
)

st.dataframe(
    styled_risk_df,
    use_container_width=True,
    height=480
)
