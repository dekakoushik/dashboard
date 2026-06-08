import os
import pandas as pd
import numpy as np
import streamlit as st

def get_mtime(filepath):
    """Returns the modification time of a file, or 0 if it doesn't exist."""
    try:
        return os.path.getmtime(filepath)
    except Exception:
        return 0

@st.cache_data
def load_raw_data(filepath, mtime):
    """Loads the raw transactional sales data, converts dates, and cleans numeric columns."""
    try:
        if not os.path.exists(filepath):
            return pd.DataFrame(), f"Data source file '{filepath}' not found."
            
        df = pd.read_excel(filepath)
        
        # Standardize expected columns (case-insensitive search)
        required_cols = ["Party", "State", "Date of Sale", "Sale Amount", "Collection Amount", "Outstanding", "Overdue", "Coll Eff %"]
        column_mapping = {}
        for req in required_cols:
            matches = [col for col in df.columns if col.strip().lower() == req.lower()]
            if matches:
                column_mapping[matches[0]] = req
            else:
                return pd.DataFrame(), f"Required column '{req}' is missing in the Excel file."
                
        df = df.rename(columns=column_mapping)
        
        # Clean string columns
        df["Party"] = df["Party"].astype(str).str.strip()
        df["State"] = df["State"].astype(str).str.strip().str.upper()
        
        # Format Date columns
        df["Date of Sale"] = pd.to_datetime(df["Date of Sale"], errors="coerce")
        df["Date of Receipt"] = pd.to_datetime(df["Date of Receipt"], errors="coerce")
        
        # Expose Year and Month
        df["Year"] = df["Date of Sale"].dt.year
        df["Month"] = df["Date of Sale"].dt.strftime("%B")
        
        # Clean numeric columns
        num_cols = ["Sale Amount", "Collection Amount", "Outstanding", "Overdue", "Coll Eff %"]
        for col in num_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
            
        return df, None
    except Exception as e:
        return pd.DataFrame(), f"Error loading Excel data: {str(e)}"

@st.cache_data
def load_precomputed_analysis(filepath, mtime):
    """Loads precomputed analysis sheets from the generated output file."""
    try:
        if not os.path.exists(filepath):
            return {}, f"Precomputed file '{filepath}' not found."
        
        xl = pd.ExcelFile(filepath)
        sheets = {}
        for sheet_name in xl.sheet_names:
            sheets[sheet_name] = xl.parse(sheet_name)
        return sheets, None
    except Exception as e:
        return {}, f"Error loading precomputed sheets: {str(e)}"

def get_category(score):
    """Translates scores into executive segments."""
    if score >= 90:
        return "Platinum"
    elif score >= 70:
        return "Gold"
    elif score >= 50:
        return "Silver"
    elif score >= 30:
        return "Watchlist"
    else:
        return "Critical"

def get_aggregated_data(df):
    """
    Dynamically aggregates the transaction-level records to build Party Summary and State Summary,
    recalculating scores dynamically based on the filtered data using the approved scoring logic:
    Score = Sale_Count_Score * 80 + Collection_Score * 50 - Overdue_Penalty * 30
    """
    if df.empty:
        party_cols = ["Party", "State", "Sale_Count", "Total_Sales", "Total_Collection", "Outstanding", "Avg_Overdue", 
                      "Collection_Efficiency", "Outstanding_%", "Sale_Count_Score", "Collection_Score", 
                      "Overdue_Penalty", "Party_Score", "Category"]
        state_cols = ["State", "Sale_Count", "Total_Sales", "Total_Collection", "Outstanding", "Avg_Overdue", 
                      "Collection_Efficiency", "Outstanding_%", "Sale_Count_Score", "Collection_Score", 
                      "Overdue_Penalty", "State_Score", "Category"]
        return pd.DataFrame(columns=party_cols), pd.DataFrame(columns=state_cols)

    # Party Summary (maintain party and state level groupings)
    party_summary = (
        df.groupby(["Party", "State"])
        .agg(
            Sale_Count=("Party", "count"),
            Total_Sales=("Sale Amount", "sum"),
            Total_Collection=("Collection Amount", "sum"),
            Outstanding=("Outstanding", "sum"),
            Avg_Overdue=("Overdue", "mean"),
            Collection_Efficiency=("Coll Eff %", "mean")
        )
        .reset_index()
    )
    party_summary["Outstanding_%"] = np.where(
        party_summary["Total_Sales"] > 0,
        (party_summary["Outstanding"] / party_summary["Total_Sales"]) * 100,
        0
    )

    # Calculate Party Score dynamically using percentile ranks
    if len(party_summary) > 0:
        if len(party_summary) == 1:
            party_summary["Sale_Count_Score"] = 1.0
            party_summary["Collection_Score"] = 1.0
            party_summary["Overdue_Penalty"] = 0.0
        else:
            party_summary["Sale_Count_Score"] = party_summary["Sale_Count"].rank(pct=True)
            party_summary["Collection_Score"] = party_summary["Collection_Efficiency"].rank(pct=True)
            party_summary["Overdue_Penalty"] = party_summary["Avg_Overdue"].rank(pct=True)
        
        party_summary["Party_Score"] = (
              party_summary["Sale_Count_Score"] * 80
            + party_summary["Collection_Score"] * 50
            - party_summary["Overdue_Penalty"] * 30
        )
        party_summary["Category"] = party_summary["Party_Score"].apply(get_category)
        party_summary = party_summary.sort_values("Party_Score", ascending=False)
    else:
        for col in ["Sale_Count_Score", "Collection_Score", "Overdue_Penalty", "Party_Score"]:
            party_summary[col] = 0.0
        party_summary["Category"] = "Critical"

    # State Summary
    state_summary = (
        df.groupby("State")
        .agg(
            Sale_Count=("Party", "count"),
            Total_Sales=("Sale Amount", "sum"),
            Total_Collection=("Collection Amount", "sum"),
            Outstanding=("Outstanding", "sum"),
            Avg_Overdue=("Overdue", "mean"),
            Collection_Efficiency=("Coll Eff %", "mean")
        )
        .reset_index()
    )
    state_summary["Outstanding_%"] = np.where(
        state_summary["Total_Sales"] > 0,
        (state_summary["Outstanding"] / state_summary["Total_Sales"]) * 100,
        0
    )

    # Calculate State Score dynamically using percentile ranks
    if len(state_summary) > 0:
        if len(state_summary) == 1:
            state_summary["Sale_Count_Score"] = 1.0
            state_summary["Collection_Score"] = 1.0
            state_summary["Overdue_Penalty"] = 0.0
        else:
            state_summary["Sale_Count_Score"] = state_summary["Sale_Count"].rank(pct=True)
            state_summary["Collection_Score"] = state_summary["Collection_Efficiency"].rank(pct=True)
            state_summary["Overdue_Penalty"] = state_summary["Avg_Overdue"].rank(pct=True)
        
        state_summary["State_Score"] = (
              state_summary["Sale_Count_Score"] * 80
            + state_summary["Collection_Score"] * 50
            - state_summary["Overdue_Penalty"] * 30
        )
        state_summary["Category"] = state_summary["State_Score"].apply(get_category)
        state_summary = state_summary.sort_values("State_Score", ascending=False)
    else:
        for col in ["Sale_Count_Score", "Collection_Score", "Overdue_Penalty", "State_Score"]:
            state_summary[col] = 0.0
        state_summary["Category"] = "Critical"

    return party_summary, state_summary

def calculate_risk_scores(df_party):
    """
    Computes a combined 0-100 risk score and tags each party with a Risk Level
    (Low, Medium, High, Critical Risk) based on financial metrics.
    """
    if df_party.empty:
        df_copy = df_party.copy()
        df_copy["Risk_Score"] = 0.0
        df_copy["Risk_Level"] = "Low Risk"
        return df_copy
        
    df_copy = df_party.copy()
    
    # 1. Outstanding % Risk (0 to 100)
    out_pct = df_copy["Outstanding_%"].clip(0, 100)
    
    # 2. Overdue Days Risk (scaled up to 180 days max risk)
    overdue_risk = (df_copy["Avg_Overdue"].clip(0, 180) / 180) * 100
    
    # 3. Collection Inefficiency Risk (inverse of efficiency, scaled 0 to 100)
    coll_ineff = (1.0 - df_copy["Collection_Efficiency"].clip(0.0, 1.0)) * 100
    
    # 4. Sales Exposure Risk (percentile rank of sales amount)
    sales_exposure = df_copy["Total_Sales"].rank(pct=True) * 100
    
    # Weighted Risk Score (0-100 scale)
    df_copy["Risk_Score"] = (
        0.3 * out_pct +
        0.3 * overdue_risk +
        0.3 * coll_ineff +
        0.1 * sales_exposure
    )
    
    def get_risk_label(score):
        if score < 30:
            return "Low Risk"
        elif score < 50:
            return "Medium Risk"
        elif score < 70:
            return "High Risk"
        else:
            return "Critical"
            
    df_copy["Risk_Level"] = df_copy["Risk_Score"].apply(get_risk_label)
    return df_copy

def apply_custom_css(theme):
    """Injects high-end, responsive HTML/CSS styling matching light/dark mode preference."""
    font_import = "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700&display=swap');"
    
    if theme == "Executive Dark":
        bg_color = "#0F172A"
        sidebar_bg = "#1E293B"
        card_bg = "#1E293B"
        text_color = "#F8FAFC"
        muted_text = "#94A3B8"
        border_color = "#334155"
        accent_color = "#3B82F6"
        metric_bg = "#1E293B"
        table_hdr_bg = "#334155"
    else:  # Corporate Light
        bg_color = "#F8FAFC"
        sidebar_bg = "#FFFFFF"
        card_bg = "#FFFFFF"
        text_color = "#0F172A"
        muted_text = "#64748B"
        border_color = "#E2E8F0"
        accent_color = "#2563EB"
        metric_bg = "#FFFFFF"
        table_hdr_bg = "#F1F5F9"
        
    css_code = f"""
    <style>
    {font_import}
    
    /* Global Background and Typography */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
        font-family: 'Inter', sans-serif !important;
        background-color: {bg_color} !important;
        color: {text_color} !important;
    }}
    
    /* Sidebar styling overrides */
    [data-testid="stSidebar"], [data-testid="stSidebarNav"] {{
        background-color: {sidebar_bg} !important;
        border-right: 1px solid {border_color} !important;
    }}
    
    /* Smooth fonts for headers */
    h1, h2, h3, h4, h5, h6 {{
        font-family: 'Outfit', sans-serif !important;
        color: {text_color} !important;
        font-weight: 600 !important;
    }}
    
    /* Custom KPI Metric Section */
    .kpi-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 16px;
        margin: 16px 0;
        width: 100%;
    }}
    
    .kpi-card {{
        flex: 1 1 calc(25% - 16px);
        min-width: 180px;
        background-color: {metric_bg};
        border: 1px solid {border_color};
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }}
    
    @media (max-width: 768px) {{
        .kpi-card {{
            flex: 1 1 calc(50% - 16px);
        }}
    }}
    
    @media (max-width: 480px) {{
        .kpi-card {{
            flex: 1 1 100%;
        }}
    }}
    
    .kpi-card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        border-color: {accent_color};
    }}
    
    .kpi-label {{
        font-size: 0.75rem;
        color: {muted_text};
        font-weight: 600;
        margin-bottom: 6px;
        text-transform: uppercase;
        letter-spacing: 0.075em;
    }}
    
    .kpi-value {{
        font-size: 1.625rem;
        font-weight: 700;
        color: {text_color};
        font-family: 'Outfit', sans-serif;
        line-height: 1.1;
    }}
    
    .kpi-icon {{
        position: absolute;
        right: 18px;
        bottom: 18px;
        font-size: 1.75rem;
        opacity: 0.15;
    }}
    
    /* Styled badging system */
    .badge {{
        display: inline-flex;
        align-items: center;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        line-height: 1.2;
    }}
    .badge-low {{
        background-color: rgba(16, 185, 129, 0.15);
        color: #10B981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }}
    .badge-medium {{
        background-color: rgba(245, 158, 11, 0.15);
        color: #F59E0B;
        border: 1px solid rgba(245, 158, 11, 0.3);
    }}
    .badge-high {{
        background-color: rgba(239, 68, 68, 0.15);
        color: #EF4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }}
    .badge-critical {{
        background-color: rgba(185, 28, 28, 0.2);
        color: #EF4444;
        font-weight: 700;
        border: 1px solid rgba(185, 28, 28, 0.4);
    }}
    
    /* Premium Styled Tables */
    .table-container {{
        width: 100%;
        overflow-x: auto;
        margin-top: 10px;
        border: 1px solid {border_color};
        border-radius: 8px;
    }}
    table.custom-table {{
        width: 100%;
        border-collapse: collapse;
        text-align: left;
    }}
    table.custom-table th {{
        background-color: {table_hdr_bg};
        color: {text_color};
        padding: 12px 16px;
        font-weight: 600;
        font-size: 0.85rem;
        border-bottom: 2px solid {border_color};
    }}
    table.custom-table td {{
        padding: 12px 16px;
        border-bottom: 1px solid {border_color};
        font-size: 0.875rem;
    }}
    table.custom-table tr:hover {{
        background-color: rgba(120, 120, 120, 0.05);
    }}
    
    /* Print Styles */
    @media print {{
        div[data-testid="stSidebar"] {{
            display: none !important;
        }}
        .no-print {{
            display: none !important;
        }}
        body, html, [data-testid="stAppViewContainer"] {{
            background-color: #FFFFFF !important;
            color: #000000 !important;
        }}
        .kpi-card {{
            border: 1px solid #CCCCCC !important;
            background-color: #FFFFFF !important;
            box-shadow: none !important;
            page-break-inside: avoid;
        }}
    }}
    </style>
    """
    st.markdown(css_code, unsafe_allow_html=True)

def get_theme_palette(theme):
    """Returns a color schema and template standard for Plotly graphs based on selected theme."""
    if theme == "Executive Dark":
        return {
            "bg": "#1E293B",
            "text": "#F8FAFC",
            "grid": "#334155",
            "accent": "#3B82F6",
            "colors": ["#3B82F6", "#10B981", "#EF4444", "#F59E0B", "#8B5CF6", "#EC4899", "#14B8A6"],
            "template": "plotly_dark"
        }
    else:
        return {
            "bg": "#FFFFFF",
            "text": "#0F172A",
            "grid": "#E2E8F0",
            "accent": "#2563EB",
            "colors": ["#2563EB", "#10B981", "#EF4444", "#F59E0B", "#8B5CF6", "#EC4899", "#14B8A6"],
            "template": "plotly"
        }

def format_inr(val):
    """Formats numbers in Indian style (Lakhs / Crores) or Standard currency formats."""
    if pd.isna(val) or val is None:
        return "₹ 0"
    
    abs_val = abs(val)
    sign = "-" if val < 0 else ""
    
    # Financial scaling for corporate presentations
    if abs_val >= 10_000_000: # 1 Crore
        return f"{sign}₹ {(abs_val / 10_000_000):,.2f} Cr"
    elif abs_val >= 100_000: # 1 Lakh
        return f"{sign}₹ {(abs_val / 100_000):,.2f} L"
    else:
        return f"{sign}₹ {abs_val:,.0f}"
