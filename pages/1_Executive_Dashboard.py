import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils import format_inr, get_theme_palette

st.title("📊 Executive Dashboard")

# 1. Retrieve session states
df_raw = st.session_state.get("df_raw_filtered", pd.DataFrame())
party_summary = st.session_state.get("party_summary", pd.DataFrame())
state_summary = st.session_state.get("state_summary", pd.DataFrame())
theme = st.session_state.get("theme", "Corporate Light")
palette = get_theme_palette(theme)

if df_raw.empty or party_summary.empty or state_summary.empty:
    st.warning("⚠️ No data available for the selected filters. Please adjust your criteria.")
    st.stop()

# 2. Calculate values for KPI cards
total_sales = party_summary["Total_Sales"].sum()
total_collection = party_summary["Total_Collection"].sum()
total_outstanding = party_summary["Outstanding"].sum()

# Overall Collection Efficiency: (Total Collection / Total Sales) * 100
overall_eff = (total_collection / total_sales * 100) if total_sales > 0 else 0.0
overall_eff = min(overall_eff, 100.0)

# Avg Overdue Days
avg_overdue = party_summary["Avg_Overdue"].mean()
total_states = len(state_summary)
total_parties = len(party_summary)

# Render premium custom KPI cards using CSS grid
kpi_html = f"""
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label">Total Sales</div>
        <div class="kpi-value">{format_inr(total_sales)}</div>
        <div class="kpi-icon">💸</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Total Collection</div>
        <div class="kpi-value">{format_inr(total_collection)}</div>
        <div class="kpi-icon">📥</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Total Outstanding</div>
        <div class="kpi-value">{format_inr(total_outstanding)}</div>
        <div class="kpi-icon">📤</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Collection Efficiency</div>
        <div class="kpi-value">{overall_eff:.2f}%</div>
        <div class="kpi-icon">📈</div>
    </div>
</div>
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label">Avg Overdue Days</div>
        <div class="kpi-value">{avg_overdue:.1f} Days</div>
        <div class="kpi-icon">⏳</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Total States</div>
        <div class="kpi-value">{total_states}</div>
        <div class="kpi-icon">🗺️</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Total Parties</div>
        <div class="kpi-value">{total_parties}</div>
        <div class="kpi-icon">👥</div>
    </div>
</div>
"""
st.markdown(kpi_html, unsafe_allow_html=True)
st.divider()

# =========================================================
# ROW 1: SALES VS COLLECTION & OUTSTANDING SHARE
# =========================================================
r1_c1, r1_c2 = st.columns([2, 1])

with r1_c1:
    st.markdown("#### Sales vs Collection Comparison")
    
    unique_months = df_raw["Month"].dropna().unique()
    unique_years = df_raw["Year"].dropna().unique()
    
    if len(unique_months) > 1 or len(unique_years) > 1:
        months_order = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        grouped_time = df_raw.groupby(["Year", "Month"]).agg(
            Sales=("Sale Amount", "sum"),
            Collection=("Collection Amount", "sum")
        ).reset_index()
        grouped_time["Period"] = grouped_time["Month"].astype(str) + " " + grouped_time["Year"].astype(str)
        grouped_time["Month_Idx"] = grouped_time["Month"].apply(lambda m: months_order.index(m) if m in months_order else 99)
        grouped_time = grouped_time.sort_values(["Year", "Month_Idx"])
        chart_df = grouped_time
        x_col = "Period"
    else:
        grouped_state = df_raw.groupby("State").agg(
            Sales=("Sale Amount", "sum"),
            Collection=("Collection Amount", "sum")
        ).reset_index().sort_values("Sales", ascending=False)
        chart_df = grouped_state
        x_col = "State"
        
    fig_compare = go.Figure()
    fig_compare.add_trace(go.Bar(
        x=chart_df[x_col],
        y=chart_df["Sales"],
        name="Sales",
        marker_color=palette["colors"][0]
    ))
    fig_compare.add_trace(go.Bar(
        x=chart_df[x_col],
        y=chart_df["Collection"],
        name="Collection",
        marker_color=palette["colors"][1]
    ))
    
    fig_compare.update_layout(
        template=palette["template"],
        barmode="group",
        height=380,
        margin=dict(l=20, r=20, t=10, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis=dict(title="Amount (₹)")
    )
    st.plotly_chart(fig_compare, use_container_width=True)

with r1_c2:
    st.markdown("#### Outstanding Share by State")
    state_out = state_summary[state_summary["Outstanding"] > 0].sort_values("Outstanding", ascending=False)
    
    if not state_out.empty:
        fig_donut = px.pie(
            state_out,
            values="Outstanding",
            names="State",
            hole=0.4,
            color_discrete_sequence=palette["colors"]
        )
        fig_donut.update_layout(
            template=palette["template"],
            height=380,
            margin=dict(l=10, r=10, t=10, b=10),
            legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02)
        )
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("No outstanding balance recorded.")

st.divider()

# =========================================================
# ROW 2: STATE FINANCIALS & EFFICIENCY
# =========================================================
r2_c1, r2_c2 = st.columns(2)

with r2_c1:
    st.markdown("#### State-wise Sales, Collection & Outstanding")
    state_sorted = state_summary.sort_values("Total_Sales", ascending=True)
    fig_state_fin = go.Figure()
    fig_state_fin.add_trace(go.Bar(
        y=state_sorted["State"],
        x=state_sorted["Total_Sales"],
        name="Total Sales",
        orientation="h",
        marker_color=palette["colors"][0]
    ))
    fig_state_fin.add_trace(go.Bar(
        y=state_sorted["State"],
        x=state_sorted["Total_Collection"],
        name="Total Collection",
        orientation="h",
        marker_color=palette["colors"][1]
    ))
    fig_state_fin.add_trace(go.Bar(
        y=state_sorted["State"],
        x=state_sorted["Outstanding"],
        name="Outstanding",
        orientation="h",
        marker_color=palette["colors"][2]
    ))
    fig_state_fin.update_layout(
        template=palette["template"],
        barmode="group",
        height=400,
        margin=dict(l=120, r=20, t=10, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(title="Amount (₹)")
    )
    st.plotly_chart(fig_state_fin, use_container_width=True)

with r2_c2:
    st.markdown("#### Collection Efficiency by State")
    state_eff_sorted = state_summary.sort_values("Collection_Efficiency", ascending=True)
    
    fig_state_eff = px.bar(
        state_eff_sorted,
        x=state_eff_sorted["Collection_Efficiency"] * 100,
        y="State",
        orientation="h",
        color=state_eff_sorted["Collection_Efficiency"] * 100,
        color_continuous_scale="Viridis",
        labels={"x": "Collection Efficiency (%)", "State": "State"}
    )
    fig_state_eff.update_layout(
        template=palette["template"],
        height=400,
        margin=dict(l=120, r=20, t=10, b=20),
        coloraxis_showscale=False
    )
    st.plotly_chart(fig_state_eff, use_container_width=True)

st.divider()

# =========================================================
# ROW 3: PARTY LEADERBOARDS (BEST & WORST PARTIES)
# =========================================================
r3_c1, r3_c2 = st.columns(2)

best_parties = party_summary.head(10).sort_values("Party_Score", ascending=True)
worst_parties = party_summary.tail(10).sort_values("Party_Score", ascending=True)

with r3_c1:
    st.markdown("#### Top 10 Best Parties (Customer Score)")
    fig_best = px.bar(
        best_parties,
        x="Party_Score",
        y="Party",
        orientation="h",
        text=best_parties["Party_Score"].apply(lambda s: f"{s:.1f}"),
        color="Party_Score",
        color_continuous_scale="emrld" if theme == "Corporate Light" else "Greens"
    )
    fig_best.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=150, r=20, t=10, b=20),
        coloraxis_showscale=False,
        xaxis=dict(title="Customer Score")
    )
    fig_best.update_traces(textposition="inside")
    st.plotly_chart(fig_best, use_container_width=True)

with r3_c2:
    st.markdown("#### Top 10 Worst Parties (Customer Score)")
    fig_worst = px.bar(
        worst_parties,
        x="Party_Score",
        y="Party",
        orientation="h",
        text=worst_parties["Party_Score"].apply(lambda s: f"{s:.1f}"),
        color="Party_Score",
        color_continuous_scale="Reds"
    )
    fig_worst.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=150, r=20, t=10, b=20),
        coloraxis_showscale=False,
        xaxis=dict(title="Customer Score")
    )
    fig_worst.update_traces(textposition="inside")
    st.plotly_chart(fig_worst, use_container_width=True)

st.divider()

# =========================================================
# ROW 4: STATE LEADERBOARDS (BEST & WORST STATES)
# =========================================================
r4_c1, r4_c2 = st.columns(2)

best_states = state_summary.head(10).sort_values("State_Score", ascending=True)
worst_states = state_summary.tail(10).sort_values("State_Score", ascending=True)

with r4_c1:
    st.markdown("#### Top 10 Best States (State Score)")
    fig_best_states = px.bar(
        best_states,
        x="State_Score",
        y="State",
        orientation="h",
        text=best_states["State_Score"].apply(lambda s: f"{s:.1f}"),
        color="State_Score",
        color_continuous_scale="emrld" if theme == "Corporate Light" else "Greens"
    )
    fig_best_states.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=120, r=20, t=10, b=20),
        coloraxis_showscale=False,
        xaxis=dict(title="State Score")
    )
    fig_best_states.update_traces(textposition="inside")
    st.plotly_chart(fig_best_states, use_container_width=True)

with r4_c2:
    st.markdown("#### Top 10 Worst States (State Score)")
    fig_worst_states = px.bar(
        worst_states,
        x="State_Score",
        y="State",
        orientation="h",
        text=worst_states["State_Score"].apply(lambda s: f"{s:.1f}"),
        color="State_Score",
        color_continuous_scale="Reds"
    )
    fig_worst_states.update_layout(
        template=palette["template"],
        height=380,
        margin=dict(l=120, r=20, t=10, b=20),
        coloraxis_showscale=False,
        xaxis=dict(title="State Score")
    )
    fig_worst_states.update_traces(textposition="inside")
    st.plotly_chart(fig_worst_states, use_container_width=True)

st.divider()

# =========================================================
# ROW 5: SCORE DISTRIBUTION MAPS
# =========================================================
r5_c1, r5_c2 = st.columns(2)

with r5_c1:
    st.markdown("#### Customer Score Distribution")
    fig_dist = px.histogram(
        party_summary,
        x="Party_Score",
        nbins=20,
        color_discrete_sequence=[palette["accent"]],
        marginal="box",
        labels={"Party_Score": "Customer Quality Index Score", "count": "Number of Parties"}
    )
    fig_dist.update_layout(
        template=palette["template"],
        height=350,
        margin=dict(l=20, r=20, t=10, b=20),
        bargap=0.05
    )
    st.plotly_chart(fig_dist, use_container_width=True)

with r5_c2:
    st.markdown("#### State Score Distribution")
    fig_state_dist = px.histogram(
        state_summary,
        x="State_Score",
        nbins=10,
        color_discrete_sequence=[palette["colors"][3]],
        marginal="box",
        labels={"State_Score": "State Performance Score", "count": "Number of States"}
    )
    fig_state_dist.update_layout(
        template=palette["template"],
        height=350,
        margin=dict(l=20, r=20, t=10, b=20),
        bargap=0.05
    )
    st.plotly_chart(fig_state_dist, use_container_width=True)
