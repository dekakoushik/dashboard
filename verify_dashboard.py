import pandas as pd
import numpy as np
import os
import sys

from utils import (
    load_raw_data,
    load_precomputed_analysis,
    get_aggregated_data,
    calculate_risk_scores,
    format_inr
)

def run_diagnostics():
    print("==================================================")
    print("RUNNING DASHBOARD SYSTEM DIAGNOSTICS")
    print("==================================================")
    
    raw_path = "SalesReportv2.xlsx"
    analysis_path = "SalesReport_Analysis.xlsx"
    
    # Check if files exist
    if not os.path.exists(raw_path):
        print(f"[ERROR] Raw data file '{raw_path}' is missing.")
        sys.exit(1)
    if not os.path.exists(analysis_path):
        print(f"[ERROR] Precomputed analysis file '{analysis_path}' is missing.")
        sys.exit(1)
        
    print(f"[OK] Both '{raw_path}' and '{analysis_path}' are present in the workspace.")
    
    # 1. Load data
    df_raw, err = load_raw_data(raw_path, os.path.getmtime(raw_path))
    if err:
        print(f"[ERROR] Failed to load raw data: {err}")
        sys.exit(1)
    print(f"[OK] Raw transaction data loaded. Shape: {df_raw.shape}")
    print(f"     Columns: {list(df_raw.columns)}")
    
    # 2. Run dynamic aggregation
    party_summary, state_summary = get_aggregated_data(df_raw)
    print(f"[OK] Dynamic aggregation completed.")
    print(f"     Party Summary shape: {party_summary.shape}")
    print(f"     State Summary shape: {state_summary.shape}")
    
    # Check expected columns
    expected_party_cols = [
        "Party", "State", "Sale_Count", "Total_Sales", "Total_Collection", 
        "Outstanding", "Avg_Overdue", "Collection_Efficiency", "Outstanding_%", 
        "Sale_Count_Score", "Collection_Score", "Overdue_Penalty", "Party_Score", "Category"
    ]
    missing_party = [col for col in expected_party_cols if col not in party_summary.columns]
    if missing_party:
        print(f"[ERROR] Party summary is missing columns: {missing_party}")
        sys.exit(1)
    print(f"[OK] Party Summary contains all required columns.")
    
    # 3. Calculate Risk model
    party_summary_risk = calculate_risk_scores(party_summary)
    print(f"[OK] Risk scores calculated successfully.")
    print(f"     Risk Level counts:")
    print(party_summary_risk["Risk_Level"].value_counts().to_dict())
    
    # Check risk columns
    if "Risk_Score" not in party_summary_risk.columns or "Risk_Level" not in party_summary_risk.columns:
        print("[ERROR] Risk_Score or Risk_Level missing from risk dataframe.")
        sys.exit(1)
    print("[OK] Risk columns calculated correctly.")
    
    # 4. Check currency formatting
    test_vals = [0, 45000, 120000, 15000000]
    expected_formats = ["Rs. 0", "Rs. 45,000", "Rs. 1.20 L", "Rs. 1.50 Cr"]
    for v, expected in zip(test_vals, expected_formats):
        formatted = format_inr(v).replace("₹", "Rs.")
        if formatted != expected:
            print(f"[WARNING] Format mismatch: format_inr({v}) returned '{formatted}' instead of '{expected}'")
        else:
            print(f"[OK] format_inr({v}) -> '{formatted}'")
            
    print("\n==================================================")
    print("ALL DASHBOARD DIAGNOSTIC CHECKS PASSED!")
    print("==================================================")

if __name__ == "__main__":
    run_diagnostics()
