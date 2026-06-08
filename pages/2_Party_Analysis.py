import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils import format_inr, get_theme_palette

st.title("👤 Party Analysis & Deep Dive")
st.markdown("### Client-level Sales, Collection Efficiency and Payment Risk Profiling")

# 1. Retrieve data states
party_summary = st.session_state.get("party_summary", pd.DataFrame())
theme = st.session_state.get("theme", "Corporate Light")
palette = get_theme_palette(theme)

if party_summary.empty:
    st.warning("⚠️ No party records found. Please adjust filters in the sidebar.")
    st.stop()

# 2. Party Search Box
st.markdown("#### Search Client Profile")
selected_party = st.selectbox(
    "Select a customer to view specific profile details:",
    options=sorted(party_summary["Party"].unique()),
    index=0
)

# Extract selected party record
party_row = party_summary[party_summary["Party"] == selected_party].iloc[0]

# 3. Render client metrics
st.markdown(f"### Profile: **{selected_party}**")

p_sales = party_row["Total_Sales"]
p_coll = party_row["Total_Collection"]
p_out = party_row["Outstanding"]
p_out_pct = party_row["Outstanding_%"]
p_eff = party_row["Collection_Efficiency"] * 100
p_overdue = party_row["Avg_Overdue"]
p_score = party_row["Party_Score"]
p_risk_level = party_row.get("Risk_Level", "Unknown")
p_sales_count = party_row["Sale_Count"]

# Risk badge HTML mapping
badge_class = "badge-low"
if p_risk_level == "Medium Risk":
    badge_class = "badge-medium"
elif p_risk_level == "High Risk":
    badge_class = "badge-high"
elif p_risk_level == "Critical":
    badge_class = "badge-critical"

kpi_party_html = f"""
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label">Sales Exposure</div>
        <div class="kpi-value">{format_inr(p_sales)} <span style='font-size: 0.8rem; color: #64748B;'>({p_sales_count} Sales)</span></div>
        <div class="kpi-icon">💼</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Total Collection</div>
        <div class="kpi-value">{format_inr(p_coll)}</div>
        <div class="kpi-icon">📥</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Total Outstanding</div>
        <div class="kpi-value">{format_inr(p_out)} <span style='font-size: 0.8rem; color: #EF4444;'>({p_out_pct:.1f}%)</span></div>
        <div class="kpi-icon">📤</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Collection Efficiency</div>
        <div class="kpi-value">{p_eff:.2f}%</div>
        <div class="kpi-icon">📈</div>
    </div>
</div>
<div class="kpi-row">
    <div class="kpi-card">
        <div class="kpi-label">Avg Overdue Days</div>
        <div class="kpi-value">{p_overdue:.1f} Days</div>
        <div class="kpi-icon">⏳</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Quality Index (Score)</div>
        <div class="kpi-value">{p_score:.1f} / 100</div>
        <div class="kpi-icon">🌟</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">Risk Category</div>
        <div class="kpi-value" style="padding-top: 5px;">
            <span class="badge {badge_class}">{p_risk_level}</span>
        </div>
        <div class="kpi-icon">⚠️</div>
    </div>
</div>
"""
st.markdown(kpi_party_html, unsafe_allow_html=True)
st.divider()

# =========================================================
# ADVANCED VISUALS: SCATTER PLOTS WITH ANCHORING
# =========================================================
st.markdown("### 🔍 Customer Risk & Performance Map")
st.caption("The bubble chart displays all parties. The currently selected customer is highlighted with an orange ring and pointer.")

sc_c1, sc_c2 = st.columns(2)

# Scatter 1: X = Sale Count, Y = Collection Efficiency, Size = Sales
with sc_c1:
    st.markdown("#### Sale Count vs Collection Efficiency")
    
    # Create highlighting column
    party_summary["Is_Selected"] = party_summary["Party"] == selected_party
    party_summary["Highlight_Size"] = party_summary["Is_Selected"].apply(lambda sel: 30 if sel else 10)
    
    fig_sc1 = go.Figure()
    
    # Trace for all other parties
    other_parties = party_summary[~party_summary["Is_Selected"]]
    fig_sc1.add_trace(go.Scatter(
        x=other_parties["Sale_Count"],
        y=other_parties["Collection_Efficiency"] * 100,
        mode="markers",
        name="Other Clients",
        marker=dict(
            size=other_parties["Total_Sales"],
            sizemode="area",
            sizeref=2. * max(party_summary["Total_Sales"]) / (40.**2) if max(party_summary["Total_Sales"]) > 0 else 1.0,
            sizemin=5,
            color=palette["colors"][0],
            opacity=0.6,
            line=dict(width=1, color=palette["grid"])
        ),
        text=other_parties["Party"],
        hovertemplate="<b>%{text}</b><br>Sale Count (Repeat): %{x}<br>Collection Efficiency: %{y:.1f}%<br><extra></extra>"
    ))
    
    # Trace for selected party
    sel_party_df = party_summary[party_summary["Is_Selected"]]
    if not sel_party_df.empty:
        fig_sc1.add_trace(go.Scatter(
            x=sel_party_df["Sale_Count"],
            y=sel_party_df["Collection_Efficiency"] * 100,
            mode="markers+text",
            name=selected_party,
            marker=dict(
                size=sel_party_df["Total_Sales"],
                sizemode="area",
                sizeref=2. * max(party_summary["Total_Sales"]) / (40.**2) if max(party_summary["Total_Sales"]) > 0 else 1.0,
                sizemin=18,
                color="#EA580C", # deep orange
                opacity=1.0,
                line=dict(width=3, color="#FFFFFF" if theme == "Executive Dark" else "#0F172A")
            ),
            text=[f"📍 {selected_party}"],
            textposition="top center",
            textfont=dict(weight="bold", color="#EA580C"),
            hovertemplate="<b>%{text}</b><br>Sale Count (Repeat): %{x}<br>Collection Efficiency: %{y:.1f}%<br><extra></extra>"
        ))
        
    fig_sc1.update_layout(
        template=palette["template"],
        xaxis=dict(title="Sale Count (Repeat Business)", gridcolor=palette["grid"]),
        yaxis=dict(title="Collection Efficiency (%)", gridcolor=palette["grid"]),
        height=380,
        margin=dict(l=20, r=20, t=10, b=20),
        showlegend=False
    )
    st.plotly_chart(fig_sc1, use_container_width=True)

# Scatter 2: X = Overdue Days, Y = Outstanding, Size = Sales
with sc_c2:
    st.markdown("#### Overdue Days vs Outstanding Balance")
    
    fig_sc2 = go.Figure()
    
    # Trace for all other parties
    fig_sc2.add_trace(go.Scatter(
        x=other_parties["Avg_Overdue"],
        y=other_parties["Outstanding"],
        mode="markers",
        name="Other Clients",
        marker=dict(
            size=other_parties["Total_Sales"],
            sizemode="area",
            sizeref=2. * max(party_summary["Total_Sales"]) / (40.**2) if max(party_summary["Total_Sales"]) > 0 else 1.0,
            sizemin=5,
            color=palette["colors"][2],
            opacity=0.6,
            line=dict(width=1, color=palette["grid"])
        ),
        text=other_parties["Party"],
        hovertemplate="<b>%{text}</b><br>Avg Overdue: %{x:.1f} Days<br>Outstanding: ₹%{y:,.0f}<br><extra></extra>"
    ))
    
    # Trace for selected party
    if not sel_party_df.empty:
        fig_sc2.add_trace(go.Scatter(
            x=sel_party_df["Avg_Overdue"],
            y=sel_party_df["Outstanding"],
            mode="markers+text",
            name=selected_party,
            marker=dict(
                size=sel_party_df["Total_Sales"],
                sizemode="area",
                sizeref=2. * max(party_summary["Total_Sales"]) / (40.**2) if max(party_summary["Total_Sales"]) > 0 else 1.0,
                sizemin=18,
                color="#EA580C",
                opacity=1.0,
                line=dict(width=3, color="#FFFFFF" if theme == "Executive Dark" else "#0F172A")
            ),
            text=[f"📍 {selected_party}"],
            textposition="top center",
            textfont=dict(weight="bold", color="#EA580C"),
            hovertemplate="<b>%{text}</b><br>Avg Overdue: %{x:.1f} Days<br>Outstanding: ₹%{y:,.0f}<br><extra></extra>"
        ))
        
    fig_sc2.update_layout(
        template=palette["template"],
        xaxis=dict(title="Average Overdue Days", gridcolor=palette["grid"]),
        yaxis=dict(title="Outstanding (₹)", gridcolor=palette["grid"]),
        height=380,
        margin=dict(l=20, r=20, t=10, b=20),
        showlegend=False
    )
    st.plotly_chart(fig_sc2, use_container_width=True)

st.divider()

# =========================================================
# LEADERBOARDS: TOP 20 PARTIES
# =========================================================
st.markdown("### 📊 Client Ranking Charts (Top 20)")

tab_sales, tab_coll, tab_out, tab_eff, tab_score = st.tabs([
    "Top 20 Sales", "Top 20 Collection", "Top 20 Outstanding", "Top 20 Efficiency", "Quality Index (Score)"
])

with tab_sales:
    top20_sales = party_summary.nlargest(20, "Total_Sales").sort_values("Total_Sales", ascending=True)
    fig_t20_sales = px.bar(
        top20_sales,
        x="Total_Sales",
        y="Party",
        orientation="h",
        color="Total_Sales",
        color_continuous_scale="Viridis",
        labels={"Total_Sales": "Total Sales (₹)"}
    )
    fig_t20_sales.update_layout(template=palette["template"], height=500, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_t20_sales, use_container_width=True)

with tab_coll:
    top20_coll = party_summary.nlargest(20, "Total_Collection").sort_values("Total_Collection", ascending=True)
    fig_t20_coll = px.bar(
        top20_coll,
        x="Total_Collection",
        y="Party",
        orientation="h",
        color="Total_Collection",
        color_continuous_scale="Blues",
        labels={"Total_Collection": "Total Collection (₹)"}
    )
    fig_t20_coll.update_layout(template=palette["template"], height=500, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_t20_coll, use_container_width=True)

with tab_out:
    top20_out = party_summary.nlargest(20, "Outstanding").sort_values("Outstanding", ascending=True)
    fig_t20_out = px.bar(
        top20_out,
        x="Outstanding",
        y="Party",
        orientation="h",
        color="Outstanding",
        color_continuous_scale="Reds",
        labels={"Outstanding": "Outstanding Balance (₹)"}
    )
    fig_t20_out.update_layout(template=palette["template"], height=500, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_t20_out, use_container_width=True)

with tab_eff:
    top20_eff = party_summary.nlargest(20, "Collection_Efficiency").sort_values("Collection_Efficiency", ascending=True)
    fig_t20_eff = px.bar(
        top20_eff,
        x=top20_eff["Collection_Efficiency"] * 100,
        y="Party",
        orientation="h",
        color=top20_eff["Collection_Efficiency"] * 100,
        color_continuous_scale="Greens",
        labels={"x": "Collection Efficiency (%)"}
    )
    fig_t20_eff.update_layout(template=palette["template"], height=500, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_t20_eff, use_container_width=True)

with tab_score:
    top20_score = party_summary.nlargest(20, "Party_Score").sort_values("Party_Score", ascending=True)
    fig_t20_score = px.bar(
        top20_score,
        x="Party_Score",
        y="Party",
        orientation="h",
        color="Party_Score",
        color_continuous_scale="Cividis",
        labels={"Party_Score": "Customer Quality Index Score"}
    )
    fig_t20_score.update_layout(template=palette["template"], height=500, coloraxis_showscale=False, margin=dict(l=150))
    st.plotly_chart(fig_t20_score, use_container_width=True)

st.divider()

# =========================================================
# PARTY LEADERBOARD TABLE WITH CONDITIONAL FORMATTING
# =========================================================
st.markdown("### 📋 Advanced Customer Performance Leaderboard")
st.caption("Fully ranked customer table showing financial parameters. Highlighted by category colors: Green (Platinum/Gold), Yellow (Silver), Red (Watchlist/Critical).")

# Prepare styled dataframe
party_table_df = party_summary.copy()

# Sort by Score descending
party_table_df = party_table_df.sort_values("Party_Score", ascending=False)

# Custom color styling mapping
def get_category_color(val):
    if val in ["Platinum", "Gold"]:
        return "background-color: rgba(16, 185, 129, 0.12); color: #10B981; font-weight: bold;"
    elif val in ["Silver"]:
        return "background-color: rgba(245, 158, 11, 0.12); color: #F59E0B; font-weight: bold;"
    else:  # Watchlist or Critical
        return "background-color: rgba(239, 68, 68, 0.12); color: #EF4444; font-weight: bold;"

# Reorder and format columns
party_display = party_table_df[[
    "Party", "Sale_Count", "Total_Sales", "Total_Collection", "Outstanding", 
    "Avg_Overdue", "Collection_Efficiency", "Party_Score", "Category"
]].copy()

# Rename columns for UI presentation
party_display.columns = [
    "Party Name", "Sale Count", "Total Sales", "Total Collection", "Outstanding", 
    "Avg Overdue", "Collection Efficiency", "Party Score", "Category"
]

# Apply styling mapping specifically to the Category column
styled_df = party_display.style.map(
    get_category_color, 
    subset=["Category"]
).format({
    "Total Sales": lambda x: f"₹ {x:,.2f}",
    "Total Collection": lambda x: f"₹ {x:,.2f}",
    "Outstanding": lambda x: f"₹ {x:,.2f}",
    "Avg Overdue": "{:.1f} Days",
    "Collection Efficiency": lambda x: f"{x*100:.2f}%",
    "Party Score": "{:.1f}"
})

st.dataframe(
    styled_df,
    use_container_width=True,
    height=480
)
