import pandas as pd
import numpy as np
from pathlib import Path

# Danh sách các cột bắt buộc và cột dữ liệu BCTC chuẩn theo data_dictionary.md
REQUIRED_METADATA = [
    "company_id", "industry_icb_l3", "year", "statement_scope", 
    "audited", "currency", "unit", "source"
]

FINANCIAL_COLUMNS = [
    # Báo cáo KQKD
    "revenue", "cogs", "gross_profit", "selling_expenses", "admin_expenses",
    "financial_revenue", "financial_expenses", "interest_expense", 
    "profit_before_tax", "income_tax", "net_income", "net_income_parent",
    "ebit", "depreciation_amortization", "ebitda",
    # Bảng CĐKT
    "assets_begin", "assets_end", "current_assets", "non_current_assets",
    "cash", "short_term_investments", "inventory_begin", "inventory_end",
    "receivables_begin", "receivables_end", "payables_begin", "payables_end",
    "net_ppe_begin", "net_ppe_end", "total_liabilities", "current_liabilities",
    "non_current_liabilities", "short_term_debt", "long_term_debt", "total_debt",
    "equity_begin", "equity_end", "equity_parent_begin", "equity_parent_end",
    # Lưu chuyển tiền tệ
    "operating_cash_flow", "investing_cash_flow", "financing_cash_flow",
    "capex", "dividends_paid", "net_cash_flow", "cash_begin", "cash_end",
    # Thị trường (theo năm)
    "stock_price", "shares_outstanding", "eps"
]

def create_standard_template(output_path="assets/input_template.xlsx"):
    """Tạo file input_template.xlsx chuẩn hóa đầy đủ các sheet và cột."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Sheet 1: Financials (dữ liệu mẫu mô phỏng SIM_A để test)
    df_fin = pd.DataFrame(columns=REQUIRED_METADATA + FINANCIAL_COLUMNS)
    df_fin.loc[0] = {
        "company_id": "SIM_A", "industry_icb_l3": "502060", "year": 2024,
        "statement_scope": "consolidated", "audited": True, "currency": "VND",
        "unit": 1000000000, "source": "Dữ liệu mô phỏng kiểm thử",
        "revenue": 1000, "cogs": 600, "gross_profit": 400, "interest_expense": 20,
        "profit_before_tax": 125, "net_income": 100, "assets_begin": 1300,
        "assets_end": 1400, "current_assets": 500, "cash": 120, "inventory_begin": 80,
        "inventory_end": 90, "receivables_begin": 150, "receivables_end": 160,
        "payables_begin": 60, "payables_end": 70, "total_liabilities": 850,
        "current_liabilities": 350, "total_debt": 450, "equity_begin": 500,
        "equity_end": 550, "operating_cash_flow": 150, "capex": 200
    }
    
    # Sheet 2: Market_Monthly (cho mô hình CAPM)
    df_mkt = pd.DataFrame(columns=[
        "company_id", "period_month", "adjusted_close", 
        "market_index_id", "market_close", "risk_free_rate_annual"
    ])
    
    # Sheet 3: Transport_Operations (chỉ tiêu đặc thù Vận tải - Cảng biển)
    df_ops = pd.DataFrame(columns=[
        "company_id", "year", "segment_id", "segment_name", "segment_revenue",
        "segment_profit", "port_throughput_teu", "port_capacity_teu",
        "shipping_volume_teu", "cargo_volume_ton", "fleet_vessels",
        "fleet_capacity_dwt", "fuel_expense", "warehouse_area_m2"
    ])

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df_fin.to_excel(writer, sheet_name="Financials", index=False)
        df_mkt.to_excel(writer, sheet_name="Market_Monthly", index=False)
        df_ops.to_excel(writer, sheet_name="Transport_Operations", index=False)
    print(f"Đã tạo thành công mẫu chuẩn tại: {output_path}")

def validate_and_normalize(input_path="assets/input_template.xlsx"):
    """Kiểm tra chất lượng, phát hiện lỗi logic và chuẩn hóa đơn vị tiền tệ."""
    df = pd.read_excel(input_path, sheet_name="Financials")
    warnings = []

    # 1. Kiểm tra cột bắt buộc
    missing_cols = [c for c in REQUIRED_METADATA if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Thiếu cột metadata bắt buộc: {missing_cols}")

    # 2. Kiểm tra trùng khóa (company_id + year)
    duplicates = df[df.duplicated(subset=["company_id", "year"], keep=False)]
    if not duplicates.empty:
        warnings.append(f"CẢNH BÁO TRÙNG KHÓA: Phát hiện bản ghi trùng company_id + year.")

    # 3. Kiểm tra phạm vi BCTC đồng nhất
    for cid, group in df.groupby("company_id"):
        if group["statement_scope"].nunique() > 1:
            warnings.append(f"[{cid}] Lỗi not_comparable: Trộn lẫn BCTC hợp nhất và riêng lẻ.")

    # 4. Chuẩn hóa đơn vị tiền tệ (giá trị gốc * unit đúng 1 lần)
    df_norm = df.copy()
    money_cols = [c for c in FINANCIAL_COLUMNS if c not in ["stock_price", "shares_outstanding", "eps"]]
    for col in money_cols:
        if col in df_norm.columns:
            df_norm[col] = pd.to_numeric(df_norm[col], errors="coerce") * df_norm["unit"]

    # 5. Kiểm tra cân đối kế toán và logic số học
    for idx, row in df_norm.iterrows():
        cid, yr = row["company_id"], row["year"]
        # Kiểm tra phương trình kế toán cơ bản (sai số cho phép 1% đơn vị)
        if pd.notna(row.get("assets_end")) and pd.notna(row.get("total_liabilities")) and pd.notna(row.get("equity_end")):
            diff = abs(row["assets_end"] - (row["total_liabilities"] + row["equity_end"]))
            if diff > row["unit"]:
                warnings.append(f"[{cid}-{yr}] Lệch BCĐKT: Tổng TS != Nợ phải trả + VCSH (Lệch: {diff:,.0f}).")
        
        # Kiểm tra các khoản mục không được âm
        for non_neg in ["revenue", "assets_end", "current_assets", "current_liabilities", "cash"]:
            if pd.notna(row.get(non_neg)) and row[non_neg] < 0:
                warnings.append(f"[{cid}-{yr}] Lỗi invalid_input: {non_neg} mang giá trị âm ({row[non_neg]}).")

    return df_norm, warnings

if __name__ == "__main__":
    # Bước 1: Tạo file Excel chuẩn mới (bỏ comment dòng dưới nếu muốn tạo lại file mẫu)
    create_standard_template("assets/input_template_v2.xlsx")
    
    # Bước 2: Chạy kiểm thử hàm validate
    df_clean, logs = validate_and_normalize("assets/input_template_v2.xlsx")
    print("Hoàn tất chuẩn hóa dữ liệu. Số dòng hợp lệ:", len(df_clean))
    for w in logs:
        print("-", w)
