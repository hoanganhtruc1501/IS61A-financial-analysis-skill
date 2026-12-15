import pandas as pd
import numpy as np

def safe_divide(num, denom, allow_negative_denom=False):
    """
    Hàm chia an toàn tuân thủ quy tắc financial_formulas.md:
    - Thiếu dữ liệu -> (np.nan, 'missing_input')
    - Mẫu số = 0 -> (np.nan, 'zero_denominator')
    - Mẫu số < 0 (khi không cho phép) -> (np.nan, 'invalid_denominator')
    """
    if pd.isna(num) or pd.isna(denom):
        return np.nan, "missing_input"
    if denom == 0:
        return np.nan, "zero_denominator"
    if not allow_negative_denom and denom < 0:
        return np.nan, "invalid_denominator"
    return float(num) / float(denom), "ok"

def compute_financial_ratios(df_norm):
    """
    Tính toán các nhóm chỉ tiêu tài chính cốt lõi (Sinh lời, Thanh toán, 
    Hiệu quả hoạt động, Cơ cấu vốn, Tăng trưởng, Dòng tiền, Vốn lưu động, DuPont)
    và xuất ra định dạng chuẩn bảng Ratio_Results.
    """
    df = df_norm.sort_values(["company_id", "year"]).copy()
    
    # 1. Tính các biến trung gian (số dư bình quân và EBIT/EBITDA bổ sung)
    df["avg_assets"] = (df["assets_begin"] + df["assets_end"]) / 2
    df["avg_equity"] = (df["equity_begin"] + df["equity_end"]) / 2
    df["avg_equity_parent"] = (df["equity_parent_begin"] + df["equity_parent_end"]) / 2
    df["avg_inventory"] = (df["inventory_begin"] + df["inventory_end"]) / 2
    df["avg_receivables"] = (df["receivables_begin"] + df["receivables_end"]) / 2
    df["avg_payables"] = (df["payables_begin"] + df["payables_end"]) / 2
    df["avg_net_ppe"] = (df["net_ppe_begin"] + df["net_ppe_end"]) / 2

    # Bổ sung gross_profit, ebit, ebitda nếu thiếu trên BCTC nhưng đủ thành phần
    df["gross_profit_calc"] = df["gross_profit"].fillna(df["revenue"] - df["cogs"])
    df["ebit_calc"] = df["ebit"].fillna(df["profit_before_tax"] + df["interest_expense"])
    df["ebitda_calc"] = df["ebitda"].fillna(df["ebit_calc"] + df["depreciation_amortization"])

    # Tạo biến kỳ trước (*_prev) theo từng công ty để tính tăng trưởng YoY
    for col in ["revenue", "net_income", "assets_end", "equity_end", "operating_cash_flow"]:
        df[f"{col}_prev"] = df.groupby("company_id")[col].shift(1)
        df["year_prev"] = df.groupby("company_id")["year"].shift(1)
        # Chỉ giữ giá trị kỳ trước nếu đúng là năm liền kề (year - year_prev == 1)
        df.loc[(df["year"] - df["year_prev"]) != 1, f"{col}_prev"] = np.nan

    results = []

    def add_metric(row, metric, val, unit, status, warning=""):
        results.append({
            "company_id": row["company_id"],
            "year": int(row["year"]),
            "industry_icb_l3": str(row["industry_icb_l3"]),
            "metric": metric,
            "value": val,
            "unit": unit,
            "status": status,
            "warning": warning,
            "source": row.get("source", "")
        })

    for _, r in df.iterrows():
        # --- NHÓM 1: KHẢ NĂNG SINH LỜI ---
        val, st = safe_divide(r["gross_profit_calc"], r["revenue"])
        add_metric(r, "gross_margin", val, "ratio", st)

        val, st = safe_divide(r["ebit_calc"], r["revenue"])
        add_metric(r, "ebit_margin", val, "ratio", st)

        val, st = safe_divide(r["ebitda_calc"], r["revenue"])
        add_metric(r, "ebitda_margin", val, "ratio", st)

        ros, st_ros = safe_divide(r["net_income"], r["revenue"])
        add_metric(r, "ROS", ros, "ratio", st_ros)

        roa, st_roa = safe_divide(r["net_income"], r["avg_assets"])
        add_metric(r, "ROA", roa, "ratio", st_roa)

        roe, st_roe = safe_divide(r["net_income"], r["avg_equity"])
        warn_roe = "VCSH âm hoặc bằng 0" if st_roe == "invalid_denominator" else ""
        add_metric(r, "ROE", roe, "ratio", st_roe, warn_roe)

        roe_p, st_roep = safe_divide(r["net_income_parent"], r["avg_equity_parent"])
        add_metric(r, "ROE_PARENT", roe_p, "ratio", st_roep)

        # --- NHÓM 2: KHẢ NĂNG THANH TOÁN ---
        cr, st_cr = safe_divide(r["current_assets"], r["current_liabilities"])
        add_metric(r, "current_ratio", cr, "times", st_cr)

        quick_num = r["current_assets"] - r["inventory_end"] if pd.notna(r["current_assets"]) and pd.notna(r["inventory_end"]) else np.nan
        qr, st_qr = safe_divide(quick_num, r["current_liabilities"])
        add_metric(r, "quick_ratio", qr, "times", st_qr)

        cash_r, st_cash = safe_divide(r["cash"], r["current_liabilities"])
        add_metric(r, "cash_ratio", cash_r, "times", st_cash)

        if pd.notna(r["current_assets"]) and pd.notna(r["current_liabilities"]) and r["current_liabilities"] >= 0:
            add_metric(r, "working_capital", float(r["current_assets"] - r["current_liabilities"]), "money", "ok")
        else:
            add_metric(r, "working_capital", np.nan, "money", "missing_input")

        # --- NHÓM 3: HIỆU QUẢ HOẠT ĐỘNG ---
        ato, st_ato = safe_divide(r["revenue"], r["avg_assets"])
        add_metric(r, "ATO", ato, "times", st_ato)

        fat, st_fat = safe_divide(r["revenue"], r["avg_net_ppe"])
        add_metric(r, "fixed_asset_turnover", fat, "times", st_fat)

        inv_t, st_inv = safe_divide(r["cogs"], r["avg_inventory"])
        add_metric(r, "inventory_turnover", inv_t, "times", st_inv)

        rec_t, st_rec = safe_divide(r["revenue"], r["avg_receivables"])
        add_metric(r, "receivables_turnover", rec_t, "times", st_rec)

        pay_t, st_pay = safe_divide(r["cogs"], r["avg_payables"])
        add_metric(r, "payables_turnover", pay_t, "times", st_pay)

        # --- NHÓM 4: CƠ CẤU VỐN & KHẢ NĂNG TRẢ NỢ ---
        val, st = safe_divide(r["total_liabilities"], r["assets_end"])
        add_metric(r, "liabilities_to_assets", val, "ratio", st)

        val, st = safe_divide(r["total_liabilities"], r["equity_end"])
        add_metric(r, "liabilities_to_equity", val, "times", st)

        val, st = safe_divide(r["total_debt"], r["assets_end"])
        add_metric(r, "debt_to_assets", val, "ratio", st)

        val, st = safe_divide(r["total_debt"], r["equity_end"])
        add_metric(r, "debt_to_equity", val, "times", st)

        val, st = safe_divide(r["ebit_calc"], r["interest_expense"])
        add_metric(r, "interest_coverage", val, "times", st)

        if pd.notna(r["total_debt"]) and pd.notna(r["cash"]):
            net_debt = float(r["total_debt"] - r["cash"])
            add_metric(r, "net_debt", net_debt, "money", "ok")
            nd_ebitda, st_nd = safe_divide(net_debt, r["ebitda_calc"])
            add_metric(r, "net_debt_to_ebitda", nd_ebitda, "times", st_nd)
        else:
            add_metric(r, "net_debt", np.nan, "money", "missing_input")
            add_metric(r, "net_debt_to_ebitda", np.nan, "times", "missing_input")

        # --- NHÓM 5: TĂNG TRƯỞNG (YoY) ---
        growth_pairs = [
            ("revenue_growth", "revenue", "revenue_prev"),
            ("net_income_growth", "net_income", "net_income_prev"),
            ("asset_growth", "assets_end", "assets_end_prev"),
            ("equity_growth", "equity_end", "equity_end_prev"),
            ("ocf_growth", "operating_cash_flow", "operating_cash_flow_prev"),
        ]
        for m_name, cur_col, prev_col in growth_pairs:
            diff = r[cur_col] - r[prev_col] if pd.notna(r[cur_col]) and pd.notna(r[prev_col]) else np.nan
            g_val, g_st = safe_divide(diff, r[prev_col])
            add_metric(r, m_name, g_val, "ratio", g_st)

        # --- NHÓM 6: DÒNG TIỀN ---
        val, st = safe_divide(r["operating_cash_flow"], r["revenue"])
        add_metric(r, "ocf_margin", val, "ratio", st)

        val, st = safe_divide(r["operating_cash_flow"], r["net_income"])
        add_metric(r, "ocf_to_net_income", val, "times", st)

        val, st = safe_divide(r["operating_cash_flow"], r["total_debt"])
        add_metric(r, "ocf_to_debt", val, "ratio", st)

        if pd.notna(r["operating_cash_flow"]) and pd.notna(r["capex"]):
            add_metric(r, "FCF", float(r["operating_cash_flow"] - r["capex"]), "money", "ok")
        else:
            add_metric(r, "FCF", np.nan, "money", "missing_input")

        val, st = safe_divide(r["capex"], r["revenue"])
        add_metric(r, "capex_to_revenue", val, "ratio", st)

        # --- NHÓM 7: VỐN LƯU ĐỘNG & CHU KỲ TIỀN MẶT (365 NGÀY) ---
        dso, st_dso = safe_divide(r["avg_receivables"] * 365, r["revenue"])
        add_metric(r, "DSO", dso, "days", st_dso)

        dio, st_dio = safe_divide(r["avg_inventory"] * 365, r["cogs"])
        add_metric(r, "DIO", dio, "days", st_dio)

        dpo, st_dpo = safe_divide(r["avg_payables"] * 365, r["cogs"])
        add_metric(r, "DPO", dpo, "days", st_dpo)

        if st_dso == "ok" and st_dio == "ok" and st_dpo == "ok":
            add_metric(r, "CCC", float(dso + dio - dpo), "days", "ok")
        else:
            add_metric(r, "CCC", np.nan, "days", "missing_input")

        # --- NHÓM 8: DUPONT 3 YẾU TỐ ---
        em, st_em = safe_divide(r["avg_assets"], r["avg_equity"])
        add_metric(r, "EM", em, "times", st_em)

        if st_ros == "ok" and st_ato == "ok" and st_em == "ok":
            add_metric(r, "ROE_DUPONT", float(ros * ato * em), "ratio", "ok")
        else:
            add_metric(r, "ROE_DUPONT", np.nan, "ratio", "missing_input")

    return pd.DataFrame(results)

if __name__ == "__main__":
    from validate_data import validate_and_normalize
    df_clean, _ = validate_and_normalize("assets/input_template_v2.xlsx")
    df_ratios = compute_financial_ratios(df_clean)
    print(df_ratios.head(15).to_string(index=False))
