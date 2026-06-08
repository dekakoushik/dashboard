import streamlit as st
import pandas as pd
import io
import streamlit.components.v1 as components
from utils import format_inr, get_theme_palette

st.title("📋 Executive Management Summary")
st.markdown("### Executive Summary, Leaderboards and Automated Insights Report")

# 1. Retrieve session data
party_summary = st.session_state.get("party_summary", pd.DataFrame())
state_summary = st.session_state.get("state_summary", pd.DataFrame())
df_raw = st.session_state.get("df_raw_filtered", pd.DataFrame())
theme = st.session_state.get("theme", "Corporate Light")
palette = get_theme_palette(theme)

if party_summary.empty or state_summary.empty:
    st.warning("⚠️ No data available to generate the summary. Adjust filters in the sidebar.")
    st.stop()

# =========================================================
# UTILITY BAR: PDF PRINT & EXCEL DOWNLOAD
# =========================================================
ut_c1, ut_c2 = st.columns([1, 1])

with ut_c1:
    st.markdown("#### 📂 Export Report")
    st.caption("Download the compiled financial summaries based on active filters.")
    
    # Generate Excel in-memory matching the data source structure
    try:
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            # 1. Party Summary
            party_summary.to_excel(writer, sheet_name="Party Summary", index=False)
            # 2. State Summary
            state_summary.to_excel(writer, sheet_name="State Summary", index=False)
            # 3. Top 10 Best Parties
            party_summary.head(10).to_excel(writer, sheet_name="Top 10 Best Parties", index=False)
            # 4. Top 10 Worst Parties
            party_summary.tail(10).to_excel(writer, sheet_name="Top 10 Worst Parties", index=False)
            # 5. Top 10 Best States
            state_summary.head(10).to_excel(writer, sheet_name="Top 10 Best States", index=False)
            # 6. Top 10 Worst States
            state_summary.tail(10).to_excel(writer, sheet_name="Top 10 Worst States", index=False)
            
        excel_bytes = buffer.getvalue()
        
        st.download_button(
            label="📥 Download Structured Report (Excel)",
            data=excel_bytes,
            file_name="Sales_Collection_Management_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    except Exception as e:
        st.error(f"Error creating Excel export: {e}")

with ut_c2:
    st.markdown("#### 🖨️ Document Generation")
    st.caption("Export this page to a PDF document or trigger local printing.")
    
    print_btn_bg = "#2563EB" if theme == "Corporate Light" else "#3B82F6"
    print_btn_html = f"""
    <button onclick="window.parent.print()" style="
        background-color: {print_btn_bg};
        color: white;
        border: none;
        padding: 11px 20px;
        font-size: 14px;
        font-weight: 600;
        border-radius: 8px;
        cursor: pointer;
        font-family: 'Inter', sans-serif;
        width: 100%;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        transition: background-color 0.2s;
    " onmouseover="this.style.backgroundColor='#1d4ed8'" onmouseout="this.style.backgroundColor='{print_btn_bg}'">🖨️ Print / Save Dashboard to PDF</button>
    """
    components.html(print_btn_html, height=55)

st.divider()

# =========================================================
# SECTION 1: LEADERBOARDS (TOP 10 BEST & WORST)
# =========================================================
st.markdown("### 📊 Performance Leaderboards")

l_c1, l_c2 = st.columns(2)

with l_c1:
    st.markdown("#### Customer Performance Rankings")
    
    # Best 10 Parties
    top_parties = party_summary.head(10)[["Party", "Party_Score", "Total_Sales", "Outstanding_%"]].copy()
    top_parties.columns = ["Party Name", "Quality Score", "Sales Exposure", "Outstanding %"]
    top_parties["Quality Score"] = top_parties["Quality Score"].apply(lambda s: f"{s:.1f}")
    top_parties["Sales Exposure"] = top_parties["Sales Exposure"].apply(format_inr)
    top_parties["Outstanding %"] = top_parties["Outstanding %"].apply(lambda o: f"{o:.1f}%")
    
    st.markdown("**Top 10 Best Customers (Highest Scores)**")
    st.dataframe(top_parties.reset_index(drop=True), use_container_width=True)
    
    # Worst 10 Parties
    bottom_parties = party_summary.tail(10)[["Party", "Party_Score", "Total_Sales", "Outstanding_%"]].copy()
    bottom_parties.columns = ["Party Name", "Quality Score", "Sales Exposure", "Outstanding %"]
    bottom_parties["Quality Score"] = bottom_parties["Quality Score"].apply(lambda s: f"{s:.1f}")
    bottom_parties["Sales Exposure"] = bottom_parties["Sales Exposure"].apply(format_inr)
    bottom_parties["Outstanding %"] = bottom_parties["Outstanding %"].apply(lambda o: f"{o:.1f}%")
    
    st.markdown("**Top 10 Worst Customers (Lowest Scores)**")
    st.dataframe(bottom_parties.reset_index(drop=True), use_container_width=True)

with l_c2:
    st.markdown("#### State Performance Rankings")
    
    # Best 10 States
    top_states = state_summary.head(10)[["State", "State_Score", "Total_Sales", "Collection_Efficiency"]].copy()
    top_states.columns = ["State", "Performance Score", "Sales Volume", "Coll. Efficiency"]
    top_states["Performance Score"] = top_states["Performance Score"].apply(lambda s: f"{s:.1f}")
    top_states["Sales Volume"] = top_states["Sales Volume"].apply(format_inr)
    top_states["Coll. Efficiency"] = (top_states["Coll. Efficiency"] * 100).apply(lambda c: f"{c:.1f}%")
    
    st.markdown("**Top 10 Best Performing States**")
    st.dataframe(top_states.reset_index(drop=True), use_container_width=True)
    
    # Worst 10 States
    bottom_states = state_summary.tail(10)[["State", "State_Score", "Total_Sales", "Collection_Efficiency"]].copy()
    bottom_states.columns = ["State", "Performance Score", "Sales Volume", "Coll. Efficiency"]
    bottom_states["Performance Score"] = bottom_states["Performance Score"].apply(lambda s: f"{s:.1f}")
    bottom_states["Sales Volume"] = bottom_states["Sales Volume"].apply(format_inr)
    bottom_states["Coll. Efficiency"] = (bottom_states["Coll. Efficiency"] * 100).apply(lambda c: f"{c:.1f}%")
    
    st.markdown("**Top 10 Worst Performing States**")
    st.dataframe(bottom_states.reset_index(drop=True), use_container_width=True)

st.divider()

# =========================================================
# SECTION 2: EXECUTIVE INSIGHTS ENGINE
# =========================================================
st.markdown("### 🧠 Automated Executive Insights")

# 1. Party contributing highest repeat business (highest Sale_Count)
party_highest_repeat = party_summary.sort_values("Sale_Count", ascending=False).iloc[0]
p_repeat_name = party_highest_repeat["Party"]
p_repeat_val = party_highest_repeat["Sale_Count"]

# 2. Party with highest collection efficiency
party_highest_eff = party_summary.sort_values("Collection_Efficiency", ascending=False).iloc[0]
p_eff_name = party_highest_eff["Party"]
p_eff_val = party_highest_eff["Collection_Efficiency"] * 100

# 3. Party with highest overdue
party_highest_overdue = party_summary.sort_values("Avg_Overdue", ascending=False).iloc[0]
p_overdue_name = party_highest_overdue["Party"]
p_overdue_val = party_highest_overdue["Avg_Overdue"]

# 4. State generating highest sales
state_highest_sales = state_summary.sort_values("Total_Sales", ascending=False).iloc[0]
s_sales_name = state_highest_sales["State"]
s_sales_val = state_highest_sales["Total_Sales"]

# 5. State with best collection performance
state_highest_eff = state_summary.sort_values("Collection_Efficiency", ascending=False).iloc[0]
s_eff_name = state_highest_eff["State"]
s_eff_val = state_highest_eff["Collection_Efficiency"] * 100

# 6. State requiring management attention (lowest State Score)
state_worst_score = state_summary.sort_values("State_Score", ascending=True).iloc[0]
s_worst_name = state_worst_score["State"]
s_worst_val = state_worst_score["State_Score"]

# Format automated insights
insights_markdown = f"""
1. **Highest Repeat Business**: Customer **{p_repeat_name}** represents our most loyal relationship, recording the highest sale count of **{p_repeat_val} transactions**.
2. **Top Client Collection Efficiency**: Customer **{p_eff_name}** recorded the highest collection efficiency in the portfolio at **{p_eff_val:.2f}%**.
3. **Severe Payment Delay**: Customer **{p_overdue_name}** displays the worst payment behaviour with an average overdue period of **{p_overdue_val:.1f} Days** past agreed invoice terms.
4. **Highest Sales Regional Driver**: State **{s_sales_name}** generated our largest revenue footprint, recording a total sales volume of **{format_inr(s_sales_val)}**.
5. **Top Performing Collection Region**: State **{s_eff_name}** achieved the highest collection efficiency, recording **{s_eff_val:.2f}%** collection success.
6. **Region Requiring Management Attention**: State **{s_worst_name}** has been highlighted as the lowest performing region, exhibiting a Performance Score of **{s_worst_val:.1f} / 100**. Focus collections and credit reviews here.
"""

st.info("💡 **Automated Business Observations:**\n\n" + insights_markdown)

# CFO Action Plan
rec_markdown = f"""
* **Target Collection Campaigns in {s_worst_name}**: Direct local sales executives in state **{s_worst_name}** (Performance Score: **{s_worst_val:.1f}**) to run collection drives to release stuck working capital.
* **Escalate Collections for {p_overdue_name}**: Immediately issue collections notices to customer **{p_overdue_name}** to recover overdue balances currently averaging **{p_overdue_val:.0f} days overdue**.
* **Reward Loyalty at {p_repeat_name}**: Engage with customer **{p_repeat_name}** (**{p_repeat_val} transactions**) to secure key customer agreements or offer preferential supply terms.
* **Leverage Best Practices from {s_eff_name}**: Audit receivables workflows in state **{s_eff_name}** (**{s_eff_val:.1f}% efficiency**) to duplicate successful credit control operations in lower-performing states.
"""
st.warning("⚠️ **CFO Credit Control Actions:**\n\n" + rec_markdown)
