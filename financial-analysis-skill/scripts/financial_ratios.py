"""
scripts/financial_ratios.py

Tính 51 mã chỉ tiêu chuẩn theo financial_formulas.md & data_dictionary.md
(Nhóm 1, 2, 3, 4, 5, 7, 9 và 11) và cung cấp helper dùng chung cho
cash_flow_analysis.py, dupont_analysis.py.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Optional

import numpy as np
import pandas as pd

# Đúng thứ tự 15 cột theo data_dictionary.md mục 9.2
RATIO_RESULTS_COLUMNS: list[str] = [
    "company_id",
    "year",
    "industry_icb_l3",
    "metric",
    "value",
    "unit",
    "industry_median",
    "industry_q1",
    "industry_q3",
    "peer_count",
    "peer_set_id",
    "gap",
    "status",
    "warning",
    "source",
]

# Đúng 6 mã status chuẩn theo data_dictionary.md mục 9.2
STATUS_OK = "ok"
STATUS_MISSING = "missing_input"
STATUS_ZERO_DENOM = "zero_denominator"
STATUS_INVALID_DENOM = "invalid_denominator"
STATUS_NOT_COMPARABLE = "not_comparable"
STATUS_NOT_APPLICABLE = "not_applicable"

DAYS_PER_YEAR: float = 365.0
RECON_REL_TOL: float = 1e-6
RECON_ABS_TOL: float = 1e-6

# Các cột tiền tệ trong Financials cần nhân hệ số `unit` nếu chưa chuẩn hóa trước
FINANCIAL_MONETARY_COLUMNS: set[str] = {
    "revenue", "credit_sales", "purchases", "cogs", "gross_profit",
    "selling_expenses", "admin_expenses", "financial_revenue",
    "financial_expenses", "interest_expense", "profit_before_tax",
    "income_tax", "net_income", "net_income_parent", "ebit",
    "depreciation_amortization", "ebitda",
    "assets_begin", "assets_end", "current_assets", "non_current_assets",
    "cash", "short_term_investments", "inventory_begin", "inventory_end",
    "receivables_begin", "receivables_end", "payables_begin", "payables_end",
    "net_ppe_begin", "net_ppe_end", "total_liabilities",
    "current_liabilities", "non_current_liabilities", "short_term_debt",
    "long_term_debt", "total_debt", "lease_liabilities",
    "equity_begin", "equity_end", "equity_parent_begin", "equity_parent_end",
    "operating_cash_flow", "investing_cash_flow", "financing_cash_flow",
    "capex", "dividends_paid", "net_cash_flow", "cash_begin", "cash_end",
    "fx_effect_on_cash",
}

TRANSPORT_MONETARY_COLUMNS: set[str] = {
    "segment_revenue", "segment_profit", "fuel_expense",
}

YOY_METRICS: list[tuple[str, str]] = [
    ("revenue_growth", "revenue"),
    ("net_income_growth", "net_income"),
    ("asset_growth", "assets_end"),
    ("equity_growth", "equity_end"),
    ("ocf_growth", "operating_cash_flow"),
]


# =============================================================================
# HELPER DÙNG CHUNG
# =============================================================================

def is_valid_number(val: Any) -> bool:
    if val is None or isinstance(val, bool):
        return False
    try:
        num = float(val)
    except (TypeError, ValueError):
        return False
    return math.isfinite(num)


def get_num(row: pd.Series | dict[str, Any], col: str) -> Optional[float]:
    val = row[col] if (isinstance(row, pd.Series) and col in row.index) else (
        row.get(col) if isinstance(row, dict) else None
    )
    return float(val) if is_valid_number(val) else None


def get_str(row: pd.Series | dict[str, Any], col: str) -> Optional[str]:
    val = row[col] if (isinstance(row, pd.Series) and col in row.index) else (
        row.get(col) if isinstance(row, dict) else None
    )
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    text = str(val).strip()
    return text if text and text.lower() != "nan" else None


def join_warnings(*messages: Optional[str]) -> Optional[str]:
    cleaned: list[str] = []
    for msg in messages:
        if msg:
            text = str(msg).strip()
            if text and text not in cleaned:
                cleaned.append(text)
    return "; ".join(cleaned) if cleaned else None


def compute_average(begin: Optional[float], end: Optional[float]) -> Optional[float]:
    if begin is None or end is None:
        return None
    return (begin + end) / 2.0


def normalize_monetary_units(
    df: pd.DataFrame,
    monetary_cols: Iterable[str] = FINANCIAL_MONETARY_COLUMNS,
) -> pd.DataFrame:
    """
    Nhân các cột tiền tệ với cột `unit` đúng 1 lần (khi đầu vào chưa được validate_data.py chuẩn hóa).
    Không nhân stock_price, shares_outstanding, eps hoặc biến sản lượng.
    """
    out = df.copy()
    if "unit" not in out.columns:
        return out
    unit_series = pd.to_numeric(out["unit"], errors="coerce").fillna(1.0)
    for col in monetary_cols:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce") * unit_series
    out["unit"] = 1
    return out


def safe_divide(
    numerator: Optional[float],
    denominator: Optional[float],
    *,
    require_positive_denom: bool = True,
    require_positive_num: bool = False,
    require_non_negative_num: bool = False,
    denom_label: str = "mẫu số",
    num_label: str = "tử số",
) -> tuple[Optional[float], str, Optional[str]]:
    if numerator is None or denominator is None:
        return None, STATUS_MISSING, f"Thiếu đầu vào ({num_label} hoặc {denom_label})"
    if denominator == 0:
        return None, STATUS_ZERO_DENOM, f"{denom_label} bằng 0"
    if require_positive_denom and denominator < 0:
        return None, STATUS_INVALID_DENOM, f"{denom_label} âm ({denominator})"
    if require_positive_num and numerator <= 0:
        return None, STATUS_NOT_COMPARABLE, f"{num_label} không dương ({numerator}), cần xác minh nguồn"
    if require_non_negative_num and numerator < 0:
        return None, STATUS_NOT_COMPARABLE, f"{num_label} âm bất thường ({numerator})"
    result = numerator / denominator
    if not math.isfinite(result):
        return None, STATUS_NOT_COMPARABLE, "Kết quả phép chia không hữu hạn"
    return result, STATUS_OK, None


def make_result_row(
    company_id: Any,
    year: Any,
    metric: str,
    value: Optional[float],
    unit: str,
    status: str,
    *,
    industry_icb_l3: Optional[str] = None,
    source: Optional[str] = None,
    warning: Optional[str] = None,
) -> dict[str, Any]:
    """Tạo 1 dòng kết quả chuẩn 15 cột Ratio_Results (cột benchmark để trống)."""
    final_val = float(value) if (status == STATUS_OK and is_valid_number(value)) else np.nan
    return {
        "company_id": company_id,
        "year": int(year) if is_valid_number(year) else year,
        "industry_icb_l3": industry_icb_l3,
        "metric": metric,
        "value": final_val,
        "unit": unit,
        "industry_median": np.nan,
        "industry_q1": np.nan,
        "industry_q3": np.nan,
        "peer_count": np.nan,
        "peer_set_id": None,
        "gap": np.nan,
        "status": status,
        "warning": warning,
        "source": source,
    }


def get_scope_key(row: pd.Series | dict[str, Any]) -> str:
    val = get_str(row, "statement_scope")
    if not val:
        return "unspecified"
    low = val.lower()
    if any(k in low for k in ("consolidated", "hop_nhat", "hợp nhất")):
        return "consolidated"
    if any(k in low for k in ("separate", "rieng", "riêng", "standalone")):
        return "separate"
    return low


def get_money_unit_label(row: pd.Series | dict[str, Any], default: str = "money") -> str:
    """Xác định nhãn đơn vị tiền tệ cho các chỉ tiêu dạng money (VD: VND nếu đã chuẩn hóa về unit=1)."""
    currency = get_str(row, "currency")
    unit_factor = get_num(row, "unit")
    if currency and (unit_factor is None or unit_factor == 1.0):
        return currency
    return default


def derive_intermediate_fields(
    row: pd.Series | dict[str, Any],
    *,
    money_unit_to_vnd: float = 1.0,
) -> dict[str, Any]:
    """Tính các biến trung gian theo Mục A.1 financial_formulas.md."""
    d: dict[str, Any] = {}
    notes: dict[str, Optional[str]] = {}

    d["avg_assets"] = compute_average(get_num(row, "assets_begin"), get_num(row, "assets_end"))
    d["avg_equity"] = compute_average(get_num(row, "equity_begin"), get_num(row, "equity_end"))
    d["avg_equity_parent"] = compute_average(
        get_num(row, "equity_parent_begin"), get_num(row, "equity_parent_end")
    )
    d["avg_inventory"] = compute_average(get_num(row, "inventory_begin"), get_num(row, "inventory_end"))
    d["avg_receivables"] = compute_average(get_num(row, "receivables_begin"), get_num(row, "receivables_end"))
    d["avg_payables"] = compute_average(get_num(row, "payables_begin"), get_num(row, "payables_end"))
    d["avg_net_ppe"] = compute_average(get_num(row, "net_ppe_begin"), get_num(row, "net_ppe_end"))

    # gross_profit
    rev, cogs, gp = get_num(row, "revenue"), get_num(row, "cogs"), get_num(row, "gross_profit")
    if gp is not None:
        d["gross_profit"] = gp
        if rev is not None and cogs is not None:
            gp_calc = rev - cogs
            if not math.isclose(gp, gp_calc, rel_tol=RECON_REL_TOL, abs_tol=RECON_ABS_TOL):
                notes["gross_profit"] = f"gross_profit công bố ({gp}) lệch revenue - cogs ({gp_calc})"
    elif rev is not None and cogs is not None:
        d["gross_profit"] = rev - cogs
        notes["gross_profit"] = "gross_profit dẫn xuất từ revenue - cogs"
    else:
        d["gross_profit"] = None

    # ebit
    ebit_rep = get_num(row, "ebit")
    pbt, interest = get_num(row, "profit_before_tax"), get_num(row, "interest_expense")
    if ebit_rep is not None:
        d["ebit"] = ebit_rep
    elif pbt is not None and interest is not None:
        d["ebit"] = pbt + interest
        notes["ebit"] = "EBIT dẫn xuất từ profit_before_tax + interest_expense"
    else:
        d["ebit"] = None

    # ebitda
    ebitda_rep, da = get_num(row, "ebitda"), get_num(row, "depreciation_amortization")
    if ebitda_rep is not None:
        d["ebitda"] = ebitda_rep
    elif d["ebit"] is not None and da is not None:
        d["ebitda"] = d["ebit"] + da
        notes["ebitda"] = join_warnings(notes.get("ebit"), "EBITDA dẫn xuất từ ebit + depreciation_amortization")
    else:
        d["ebitda"] = None

    # total_debt
    td_rep = get_num(row, "total_debt")
    st_debt, lt_debt = get_num(row, "short_term_debt"), get_num(row, "long_term_debt")
    if td_rep is not None:
        d["total_debt"] = td_rep
    elif st_debt is not None and lt_debt is not None:
        d["total_debt"] = st_debt + lt_debt
        notes["total_debt"] = "total_debt dẫn xuất từ short_term_debt + long_term_debt (cần xác minh không trùng nợ thuê)"
    else:
        d["total_debt"] = None

    # bv_equity quy về VND (khớp market_cap)
    scope = get_scope_key(row)
    eq_p_end, eq_end = get_num(row, "equity_parent_end"), get_num(row, "equity_end")
    if scope == "separate":
        if eq_p_end is not None:
            d["bv_equity"] = eq_p_end * money_unit_to_vnd
        elif eq_end is not None:
            d["bv_equity"] = eq_end * money_unit_to_vnd
            notes["bv_equity"] = "BCTC riêng lẻ: dùng equity_end cho bv_equity"
        else:
            d["bv_equity"] = None
    else:
        d["bv_equity"] = eq_p_end * money_unit_to_vnd if eq_p_end is not None else None

    d["_notes"] = notes
    return d


def _is_inventory_not_applicable(row: pd.Series | dict[str, Any]) -> bool:
    for col in ("inventory_applicable", "has_inventory"):
        val = row[col] if (isinstance(row, pd.Series) and col in row.index) else (
            row.get(col) if isinstance(row, dict) else None
        )
        if isinstance(val, bool) and val is False:
            return True
        if isinstance(val, str) and val.strip().lower() in ("false", "0", "no", "n", "not_applicable"):
            return True
    return False


# =============================================================================
# TÍNH CHỈ TIÊU TRÊN BẢNG FINANCIALS (NHÓM 1, 2, 3, 4, 7, 9, 11-PPE)
# =============================================================================

def _compute_single_row_ratios(
    row: pd.Series,
    *,
    money_unit_to_vnd: float = 1.0,
) -> list[dict[str, Any]]:
    cid = get_str(row, "company_id")
    year = row["year"]
    icb = get_str(row, "industry_icb_l3")
    src = get_str(row, "source")
    money_u = get_money_unit_label(row)

    derived = derive_intermediate_fields(row, money_unit_to_vnd=money_unit_to_vnd)
    notes: dict[str, Optional[str]] = derived["_notes"]
    out: list[dict[str, Any]] = []

    def add(metric: str, val: Optional[float], unit: str, status: str, warn: Optional[str] = None) -> None:
        out.append(make_result_row(cid, year, metric, val, unit, status, industry_icb_l3=icb, source=src, warning=warn))

    # Biến gốc
    rev = get_num(row, "revenue")
    cogs = get_num(row, "cogs")
    credit_sales = get_num(row, "credit_sales")
    purchases = get_num(row, "purchases")
    ni = get_num(row, "net_income")
    ni_p = get_num(row, "net_income_parent")
    interest = get_num(row, "interest_expense")

    assets_end = get_num(row, "assets_end")
    curr_a = get_num(row, "current_assets")
    curr_l = get_num(row, "current_liabilities")
    cash = get_num(row, "cash")
    inv_end = get_num(row, "inventory_end")
    tot_liab = get_num(row, "total_liabilities")
    eq_b, eq_e = get_num(row, "equity_begin"), get_num(row, "equity_end")
    eq_pb, eq_pe = get_num(row, "equity_parent_begin"), get_num(row, "equity_parent_end")
    ppe_end = get_num(row, "net_ppe_end")

    # Biến dẫn xuất
    gp = derived["gross_profit"]
    ebit = derived["ebit"]
    ebitda = derived["ebitda"]
    total_debt = derived["total_debt"]
    bv_equity = derived["bv_equity"]
    avg_a = derived["avg_assets"]
    avg_eq = derived["avg_equity"]
    avg_eq_p = derived["avg_equity_parent"]
    avg_inv = derived["avg_inventory"]
    avg_rec = derived["avg_receivables"]
    avg_pay = derived["avg_payables"]
    avg_ppe = derived["avg_net_ppe"]

    # --- NHÓM 1: KHẢ NĂNG SINH LỜI (7 mã) ---
    v, s, w = safe_divide(gp, rev, denom_label="revenue", num_label="gross_profit")
    add("gross_margin", v, "ratio", s, join_warnings(notes.get("gross_profit"), w))

    v, s, w = safe_divide(ebit, rev, denom_label="revenue", num_label="ebit")
    add("ebit_margin", v, "ratio", s, join_warnings(notes.get("ebit"), w))

    v, s, w = safe_divide(ebitda, rev, denom_label="revenue", num_label="ebitda")
    add("ebitda_margin", v, "ratio", s, join_warnings(notes.get("ebitda"), w))

    v, s, w = safe_divide(ni, rev, denom_label="revenue", num_label="net_income")
    add("ROS", v, "ratio", s, w)

    v, s, w = safe_divide(ni, avg_a, denom_label="avg_assets", num_label="net_income")
    add("ROA", v, "ratio", s, w)

    v, s, w = safe_divide(ni, avg_eq, denom_label="avg_equity", num_label="net_income")
    if s == STATUS_OK and eq_b is not None and eq_e is not None and (eq_b <= 0 or eq_e <= 0):
        w = join_warnings(
            w,
            f"VCSH đầu/cuối kỳ âm hoặc đổi dấu (begin={eq_b}, end={eq_e}) dù avg_equity > 0 "
            f"(giá trị số học={v:.6f}); đánh dấu not_comparable",
        )
        v, s = None, STATUS_NOT_COMPARABLE
    add("ROE", v, "ratio", s, w)

    v, s, w = safe_divide(ni_p, avg_eq_p, denom_label="avg_equity_parent", num_label="net_income_parent")
    if s == STATUS_OK and eq_pb is not None and eq_pe is not None and (eq_pb <= 0 or eq_pe <= 0):
        w = join_warnings(
            w,
            f"VCSH công ty mẹ đầu/cuối kỳ âm hoặc đổi dấu (begin={eq_pb}, end={eq_pe}) "
            f"(giá trị số học={v:.6f}); đánh dấu not_comparable",
        )
        v, s = None, STATUS_NOT_COMPARABLE
    add("ROE_PARENT", v, "ratio", s, w)

    # --- NHÓM 2: KHẢ NĂNG THANH TOÁN (4 mã) ---
    liq_w = join_warnings(
        "current_assets âm bất thường" if (curr_a is not None and curr_a < 0) else None,
        "inventory_end âm bất thường" if (inv_end is not None and inv_end < 0) else None,
        "cash âm bất thường" if (cash is not None and cash < 0) else None,
    )
    v, s, w = safe_divide(curr_a, curr_l, denom_label="current_liabilities", num_label="current_assets")
    add("current_ratio", v, "times", s, join_warnings(liq_w, w))

    q_num = (curr_a - inv_end) if (curr_a is not None and inv_end is not None) else None
    q_extra = "inventory_end > current_assets; cần xác minh" if (curr_a is not None and inv_end is not None and inv_end > curr_a) else None
    v, s, w = safe_divide(q_num, curr_l, denom_label="current_liabilities", num_label="current_assets - inventory_end")
    add("quick_ratio", v, "times", s, join_warnings(liq_w, q_extra, w))

    v, s, w = safe_divide(cash, curr_l, denom_label="current_liabilities", num_label="cash")
    add("cash_ratio", v, "times", s, join_warnings(liq_w, w))

    if curr_a is None or curr_l is None:
        add("working_capital", None, money_u, STATUS_MISSING, "Thiếu current_assets hoặc current_liabilities")
    else:
        add("working_capital", curr_a - curr_l, money_u, STATUS_OK, liq_w)

    # --- NHÓM 3: HIỆU QUẢ HOẠT ĐỘNG (5 mã) ---
    rev_neg_w = "revenue âm bất thường, cần xác minh" if (rev is not None and rev < 0) else None
    v, s, w = safe_divide(rev, avg_a, denom_label="avg_assets", num_label="revenue")
    add("ATO", v, "times", s, join_warnings(rev_neg_w, w))

    v, s, w = safe_divide(rev, avg_ppe, denom_label="avg_net_ppe", num_label="revenue")
    add("fixed_asset_turnover", v, "times", s, join_warnings(rev_neg_w, w))

    inv_na = _is_inventory_not_applicable(row)
    if inv_na:
        add("inventory_turnover", None, "times", STATUS_NOT_APPLICABLE, "Doanh nghiệp không có hàng tồn kho")
    else:
        v, s, w = safe_divide(cogs, avg_inv, require_positive_num=True, denom_label="avg_inventory", num_label="cogs")
        add("inventory_turnover", v, "times", s, w)

    v, s, w = safe_divide(rev, avg_rec, require_positive_num=True, denom_label="avg_receivables", num_label="revenue")
    add("receivables_turnover", v, "times", s, join_warnings("Proxy: revenue", w) if s == STATUS_OK else w)

    v, s, w = safe_divide(cogs, avg_pay, require_positive_num=True, denom_label="avg_payables", num_label="cogs")
    add("payables_turnover", v, "times", s, join_warnings("Proxy: cogs", w) if s == STATUS_OK else w)

    # --- NHÓM 4: CƠ CẤU VỐN & KHẢ NĂNG TRẢ NỢ (7 mã) ---
    debt_w = join_warnings(
        "total_debt > total_liabilities; cần xác minh nguồn" if (total_debt is not None and tot_liab is not None and total_debt > tot_liab) else None,
        "total_debt âm bất thường" if (total_debt is not None and total_debt < 0) else None,
    )
    v, s, w = safe_divide(tot_liab, assets_end, denom_label="assets_end", num_label="total_liabilities")
    add("liabilities_to_assets", v, "ratio", s, w)

    v, s, w = safe_divide(tot_liab, eq_e, denom_label="equity_end", num_label="total_liabilities")
    add("liabilities_to_equity", v, "times", s, w)

    v, s, w = safe_divide(total_debt, assets_end, denom_label="assets_end", num_label="total_debt")
    add("debt_to_assets", v, "ratio", s, join_warnings(notes.get("total_debt"), debt_w, w))

    v, s, w = safe_divide(total_debt, eq_e, denom_label="equity_end", num_label="total_debt")
    add("debt_to_equity", v, "times", s, join_warnings(notes.get("total_debt"), debt_w, w))

    v, s, w = safe_divide(ebit, interest, denom_label="interest_expense", num_label="ebit")
    if s == STATUS_ZERO_DENOM:
        w = "Không phát sinh chi phí lãi vay (interest_expense = 0)"
    add("interest_coverage", v, "times", s, join_warnings(notes.get("ebit"), w))

    if total_debt is None or cash is None:
        nd_val: Optional[float] = None
        add("net_debt", None, money_u, STATUS_MISSING, "Thiếu total_debt hoặc cash")
    else:
        nd_val = total_debt - cash
        add(
            "net_debt", nd_val, money_u, STATUS_OK,
            join_warnings(notes.get("total_debt"), debt_w, "Vị thế tiền ròng (net_debt < 0)" if nd_val < 0 else None),
        )

    v, s, w = safe_divide(nd_val, ebitda, denom_label="ebitda", num_label="net_debt")
    add(
        "net_debt_to_ebitda", v, "times", s,
        join_warnings(
            notes.get("total_debt"), notes.get("ebitda"), debt_w,
            "Vị thế tiền ròng (net_debt < 0)" if (s == STATUS_OK and nd_val is not None and nd_val < 0) else None,
            w,
        ),
    )

    # --- NHÓM 7: VỐN LƯU ĐỘNG & CHU KỲ TIỀN MẶT (9 mã) ---
    dso_v, dso_s, dso_w = safe_divide(avg_rec, rev, require_non_negative_num=True, denom_label="revenue", num_label="avg_receivables")
    if dso_s == STATUS_OK and dso_v is not None:
        dso_v *= DAYS_PER_YEAR
    add("DSO", dso_v, "days", dso_s, join_warnings("Proxy: revenue", dso_w) if dso_s == STATUS_OK else dso_w)

    if inv_na:
        dio_v, dio_s, dio_w = None, STATUS_NOT_APPLICABLE, "Doanh nghiệp không có hàng tồn kho"
    else:
        dio_v, dio_s, dio_w = safe_divide(avg_inv, cogs, require_non_negative_num=True, denom_label="cogs", num_label="avg_inventory")
        if dio_s == STATUS_OK and dio_v is not None:
            dio_v *= DAYS_PER_YEAR
    add("DIO", dio_v, "days", dio_s, dio_w)

    dpo_v, dpo_s, dpo_w = safe_divide(avg_pay, cogs, require_non_negative_num=True, denom_label="cogs", num_label="avg_payables")
    if dpo_s == STATUS_OK and dpo_v is not None:
        dpo_v *= DAYS_PER_YEAR
    add("DPO", dpo_v, "days", dpo_s, join_warnings("Proxy: cogs", dpo_w) if dpo_s == STATUS_OK else dpo_w)

    if dso_s == STATUS_OK and dio_s == STATUS_OK and dpo_s == STATUS_OK:
        add("CCC", dso_v + dio_v - dpo_v, "days", STATUS_OK, "Proxy: revenue/cogs")  # type: ignore[operator]
    else:
        ccc_s = STATUS_NOT_APPLICABLE if inv_na else STATUS_MISSING
        add("CCC", None, "days", ccc_s, f"Không đủ 3 thành phần proxy hợp lệ (DSO={dso_s}, DIO={dio_s}, DPO={dpo_s})")

    # Biến thể bán chịu / mua chịu (tách riêng, không trộn proxy)
    dsoc_v, dsoc_s, dsoc_w = safe_divide(avg_rec, credit_sales, require_non_negative_num=True, denom_label="credit_sales", num_label="avg_receivables")
    if dsoc_s == STATUS_OK and dsoc_v is not None:
        dsoc_v *= DAYS_PER_YEAR
    add("DSO_CREDIT", dsoc_v, "days", dsoc_s, dsoc_w)

    dpoc_v, dpoc_s, dpoc_w = safe_divide(avg_pay, purchases, require_non_negative_num=True, denom_label="purchases", num_label="avg_payables")
    if dpoc_s == STATUS_OK and dpoc_v is not None:
        dpoc_v *= DAYS_PER_YEAR
    add("DPO_CREDIT", dpoc_v, "days", dpoc_s, dpoc_w)

    if dsoc_s == STATUS_OK and dio_s == STATUS_OK and dpoc_s == STATUS_OK:
        add("CCC_CREDIT", dsoc_v + dio_v - dpoc_v, "days", STATUS_OK, "Phương pháp credit_sales/purchases")  # type: ignore[operator]
    else:
        cccc_s = STATUS_NOT_APPLICABLE if inv_na else STATUS_MISSING
        add("CCC_CREDIT", None, "days", cccc_s, f"Không đủ 3 thành phần credit hợp lệ (DSO_CREDIT={dsoc_s}, DIO={dio_s}, DPO_CREDIT={dpoc_s})")

    v, s, w = safe_divide(credit_sales, avg_rec, require_positive_num=True, denom_label="avg_receivables", num_label="credit_sales")
    add("receivables_turnover_credit", v, "times", s, w)

    v, s, w = safe_divide(purchases, avg_pay, require_positive_num=True, denom_label="avg_payables", num_label="purchases")
    add("payables_turnover_credit", v, "times", s, w)

    # --- NHÓM 9: CHỈ TIÊU THỊ TRƯỜNG (4 mã) ---
    eps = get_num(row, "eps")
    stock_price = get_num(row, "stock_price")
    shares = get_num(row, "shares_outstanding")
    mcap_rep = get_num(row, "market_cap")
    p_date = get_str(row, "price_date")
    p_note = f"price_date={p_date}" if p_date else None

    add("EPS", eps, "VND/share", STATUS_OK if eps is not None else STATUS_MISSING, None if eps is not None else "Thiếu EPS cơ bản công bố")

    if stock_price is not None and shares is not None:
        if stock_price <= 0 or shares <= 0:
            mcap_v, mcap_s, mcap_w = None, STATUS_NOT_COMPARABLE, "stock_price và shares_outstanding phải > 0"
        else:
            mcap_v, mcap_s, mcap_w = stock_price * shares, STATUS_OK, p_note
    elif mcap_rep is not None and mcap_rep > 0:
        mcap_v, mcap_s, mcap_w = mcap_rep * money_unit_to_vnd, STATUS_OK, join_warnings(p_note, "Dùng market_cap công bố sẵn")
    else:
        mcap_v, mcap_s, mcap_w = None, STATUS_MISSING, "Thiếu stock_price hoặc shares_outstanding"
    add("market_cap", mcap_v, "VND", mcap_s, mcap_w)

    if stock_price is None or eps is None:
        add("PE", None, "times", STATUS_MISSING, "Thiếu stock_price hoặc eps")
    elif stock_price <= 0:
        add("PE", None, "times", STATUS_NOT_COMPARABLE, "stock_price phải > 0")
    elif eps == 0:
        add("PE", None, "times", STATUS_ZERO_DENOM, "EPS = 0, P/E không xác định")
    elif eps < 0:
        add("PE", None, "times", STATUS_INVALID_DENOM, "EPS âm, P/E không có ý nghĩa định giá thông thường")
    else:
        add("PE", stock_price / eps, "times", STATUS_OK, p_note)

    v, s, w = safe_divide(mcap_v, bv_equity, denom_label="bv_equity", num_label="market_cap")
    add("PB", v, "times", s, join_warnings(notes.get("bv_equity"), p_note, w))

    # --- NHÓM 11 (từ Financials): fixed_asset_intensity (1 mã) ---
    v, s, w = safe_divide(ppe_end, assets_end, denom_label="assets_end", num_label="net_ppe_end")
    add("fixed_asset_intensity", v, "ratio", s, w)

    return out


# =============================================================================
# NHÓM 5: TĂNG TRƯỞNG (6 mã)
# =============================================================================

def calculate_growth_ratios(
    financials_df: pd.DataFrame,
    *,
    target_years: Optional[Iterable[int]] = None,
    cagr_base_year: Optional[int] = None,
    cagr_end_year: Optional[int] = None,
) -> pd.DataFrame:
    """Tính 5 mã tăng trưởng YoY theo năm liền kề (t, t-1) và 1 mã revenue_cagr."""
    if financials_df.empty:
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    df = financials_df.copy()
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["company_id", "year"]).copy()
    df["year"] = df["year"].astype(int)

    target_set = {int(y) for y in target_years} if target_years is not None else None
    rows: list[dict[str, Any]] = []

    for cid, grp in df.groupby("company_id", sort=False):
        by_year: dict[int, pd.Series] = {int(r["year"]): r for _, r in grp.sort_values("year").iterrows()}

        for yr, curr in by_year.items():
            if target_set is not None and yr not in target_set:
                continue
            icb, src = get_str(curr, "industry_icb_l3"), get_str(curr, "source")
            prev = by_year.get(yr - 1)

            for metric, col in YOY_METRICS:
                curr_v = get_num(curr, col)
                if prev is None:
                    rows.append(make_result_row(
                        cid, yr, metric, None, "ratio", STATUS_MISSING,
                        industry_icb_l3=icb, source=src, warning=f"Thiếu dữ liệu năm liền trước ({yr - 1})",
                    ))
                    continue

                c_scope, p_scope = get_scope_key(curr), get_scope_key(prev)
                c_ccy, p_ccy = get_str(curr, "currency"), get_str(prev, "currency")
                if (c_scope != "unspecified" and p_scope != "unspecified" and c_scope != p_scope) or (
                    c_ccy and p_ccy and c_ccy != p_ccy
                ):
                    rows.append(make_result_row(
                        cid, yr, metric, None, "ratio", STATUS_NOT_COMPARABLE,
                        industry_icb_l3=icb, source=src,
                        warning=f"Khác phạm vi/tiền tệ giữa {yr - 1} ({p_scope}/{p_ccy}) và {yr} ({c_scope}/{c_ccy})",
                    ))
                    continue

                prev_v = get_num(prev, col)
                if curr_v is None or prev_v is None:
                    rows.append(make_result_row(
                        cid, yr, metric, None, "ratio", STATUS_MISSING,
                        industry_icb_l3=icb, source=src, warning=f"Thiếu {col} tại năm {yr} hoặc {yr - 1}",
                    ))
                    continue

                diff = curr_v - prev_v
                if prev_v == 0:
                    rows.append(make_result_row(
                        cid, yr, metric, None, "ratio", STATUS_ZERO_DENOM,
                        industry_icb_l3=icb, source=src, warning=f"{col} năm {yr - 1} = 0; chênh lệch tuyệt đối = {diff:+.6g}",
                    ))
                elif prev_v < 0:
                    rows.append(make_result_row(
                        cid, yr, metric, None, "ratio", STATUS_INVALID_DENOM,
                        industry_icb_l3=icb, source=src, warning=f"{col} năm {yr - 1} âm ({prev_v}); chênh lệch tuyệt đối = {diff:+.6g}",
                    ))
                else:
                    rows.append(make_result_row(
                        cid, yr, metric, diff / prev_v, "ratio", STATUS_OK,
                        industry_icb_l3=icb, source=src,
                    ))

        # revenue_cagr
        avail = sorted(y for y in by_year if (target_set is None or y in target_set))
        base_yr = cagr_base_year if cagr_base_year is not None else (avail[0] if len(avail) >= 2 else None)
        end_yr = cagr_end_year if cagr_end_year is not None else (avail[-1] if len(avail) >= 2 else None)

        if base_yr is not None and end_yr is not None and end_yr > base_yr:
            b_row, e_row = by_year.get(base_yr), by_year.get(end_yr)
            icb = get_str(e_row, "industry_icb_l3") if e_row is not None else None
            src = get_str(e_row, "source") if e_row is not None else None
            n_years = end_yr - base_yr

            if b_row is None or e_row is None:
                rows.append(make_result_row(
                    cid, end_yr, "revenue_cagr", None, "ratio", STATUS_MISSING,
                    industry_icb_l3=icb, source=src, warning=f"Thiếu năm gốc ({base_yr}) hoặc năm cuối ({end_yr})",
                ))
            else:
                b_sc, e_sc = get_scope_key(b_row), get_scope_key(e_row)
                b_ccy, e_ccy = get_str(b_row, "currency"), get_str(e_row, "currency")
                rb, re = get_num(b_row, "revenue"), get_num(e_row, "revenue")
                if (b_sc != "unspecified" and e_sc != "unspecified" and b_sc != e_sc) or (b_ccy and e_ccy and b_ccy != e_ccy):
                    rows.append(make_result_row(
                        cid, end_yr, "revenue_cagr", None, "ratio", STATUS_NOT_COMPARABLE,
                        industry_icb_l3=icb, source=src, warning=f"Khác phạm vi/tiền tệ giữa {base_yr} và {end_yr}",
                    ))
                elif rb is None or re is None:
                    rows.append(make_result_row(
                        cid, end_yr, "revenue_cagr", None, "ratio", STATUS_MISSING,
                        industry_icb_l3=icb, source=src, warning=f"Thiếu revenue năm {base_yr} hoặc {end_yr}",
                    ))
                elif rb == 0:
                    rows.append(make_result_row(
                        cid, end_yr, "revenue_cagr", None, "ratio", STATUS_ZERO_DENOM,
                        industry_icb_l3=icb, source=src, warning=f"revenue năm gốc ({base_yr}) = 0",
                    ))
                elif rb < 0 or re <= 0:
                    rows.append(make_result_row(
                        cid, end_yr, "revenue_cagr", None, "ratio", STATUS_INVALID_DENOM,
                        industry_icb_l3=icb, source=src, warning=f"CAGR yêu cầu revenue gốc ({rb}) và cuối ({re}) đều > 0",
                    ))
                else:
                    cagr = (re / rb) ** (1.0 / n_years) - 1.0
                    rows.append(make_result_row(
                        cid, end_yr, "revenue_cagr", cagr, "ratio", STATUS_OK,
                        industry_icb_l3=icb, source=src, warning=f"Giai đoạn {base_yr}-{end_yr} (n_years={n_years})",
                    ))

    return pd.DataFrame(rows, columns=RATIO_RESULTS_COLUMNS)


# =============================================================================
# NHÓM 11: 8 CHỈ TIÊU ĐẶC THÙ TỪ BẢNG TRANSPORT_OPERATIONS
# =============================================================================

def calculate_transport_ratios(
    transport_df: Optional[pd.DataFrame],
    *,
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    include_segment_in_metric: bool = True,
    target_years: Optional[Iterable[int]] = None,
) -> pd.DataFrame:
    """
    Tính 8 mã chỉ tiêu đặc thù vận tải/cảng biển/logistics trên bảng Transport_Operations.
    - Nếu `include_segment_in_metric=True`, mã chỉ tiêu có dạng `<metric>__<segment_id>`
      để giữ khóa duy nhất (company_id, year, metric) khi ghép vào Ratio_Results.
    """
    if transport_df is None or transport_df.empty:
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    df = normalize_monetary_units(transport_df, TRANSPORT_MONETARY_COLUMNS) if apply_unit_multiplier else transport_df.copy()
    target_set = {int(y) for y in target_years} if target_years is not None else None
    rows: list[dict[str, Any]] = []

    for _, row in df.iterrows():
        yr = row.get("year")
        if not is_valid_number(yr):
            continue
        yr_int = int(yr)
        if target_set is not None and yr_int not in target_set:
            continue

        cid = get_str(row, "company_id")
        icb = get_str(row, "industry_icb_l3")
        src = get_str(row, "source")
        seg_id = get_str(row, "segment_id")
        seg_name = get_str(row, "segment_name") or ""
        seg_note = f"segment={seg_id or seg_name}" if (seg_id or seg_name) else None

        def mkey(base_metric: str) -> str:
            return f"{base_metric}__{seg_id}" if (include_segment_in_metric and seg_id) else base_metric

        def add(base_metric: str, val: Optional[float], unit: str, status: str, warn: Optional[str] = None) -> None:
            rows.append(make_result_row(
                cid, yr_int, mkey(base_metric), val, unit, status,
                industry_icb_l3=icb, source=src, warning=join_warnings(seg_note, warn),
            ))

        seg_rev = get_num(row, "segment_revenue")
        seg_prof = get_num(row, "segment_profit")
        fuel = get_num(row, "fuel_expense")
        port_teu = get_num(row, "port_throughput_teu")
        port_cap = get_num(row, "port_capacity_teu")
        ship_teu = get_num(row, "shipping_volume_teu")
        cargo_ton = get_num(row, "cargo_volume_ton")
        vessels = get_num(row, "fleet_vessels")
        dwt = get_num(row, "fleet_capacity_dwt")
        teu_cap = get_num(row, "fleet_capacity_teu")

        seg_rev_vnd = seg_rev * money_unit_to_vnd if seg_rev is not None else None

        # Chỉ xuất chỉ tiêu liên quan khi ít nhất 1 biến đặc thù của nhóm đó có dữ liệu (tránh ép chỉ tiêu vào DN không có hoạt động)
        if port_teu is not None or port_cap is not None:
            v, s, w = safe_divide(port_teu, port_cap, denom_label="port_capacity_teu", num_label="port_throughput_teu")
            if s == STATUS_OK and v is not None and v > 1.0:
                w = join_warnings(w, "Công suất vượt 100%; cần kiểm tra phạm vi cảng/kỳ, không tự cắt")
            add("port_utilization", v, "ratio", s, w)

        if port_teu is not None:
            v, s, w = safe_divide(seg_rev_vnd, port_teu, denom_label="port_throughput_teu", num_label="segment_revenue")
            add("port_revenue_per_teu", v, "VND/TEU", s, w)

        if ship_teu is not None:
            v, s, w = safe_divide(seg_rev_vnd, ship_teu, denom_label="shipping_volume_teu", num_label="segment_revenue")
            add("shipping_revenue_per_teu", v, "VND/TEU", s, w)

        if cargo_ton is not None:
            v, s, w = safe_divide(seg_rev_vnd, cargo_ton, denom_label="cargo_volume_ton", num_label="segment_revenue")
            add("revenue_per_ton", v, "VND/ton", s, w)

        if fuel is not None:
            v, s, w = safe_divide(fuel, seg_rev, denom_label="segment_revenue", num_label="fuel_expense")
            add("fuel_cost_ratio", v, "ratio", s, w)

        if seg_prof is not None or seg_rev is not None:
            v, s, w = safe_divide(seg_prof, seg_rev, denom_label="segment_revenue", num_label="segment_profit")
            add("segment_margin", v, "ratio", s, w)

        if dwt is not None:
            v, s, w = safe_divide(dwt, vessels, denom_label="fleet_vessels", num_label="fleet_capacity_dwt")
            add("fleet_dwt_per_vessel", v, "DWT/vessel", s, w)

        if teu_cap is not None:
            v, s, w = safe_divide(teu_cap, vessels, denom_label="fleet_vessels", num_label="fleet_capacity_teu")
            container_hint = any(k in seg_name.lower() for k in ("container", "tàu container", "shipping"))
            c_warn = None if container_hint else "Cần xác nhận fleet_vessels chỉ đếm tàu container cùng phạm vi tử số"
            add("fleet_teu_per_vessel", v, "TEU/vessel", s, join_warnings(c_warn, w))

    return pd.DataFrame(rows, columns=RATIO_RESULTS_COLUMNS)


# =============================================================================
# ENTRY POINT CHÍNH CỦA MODULE
# =============================================================================

def calculate_financial_ratios(
    financials_df: pd.DataFrame,
    *,
    transport_df: Optional[pd.DataFrame] = None,
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    target_years: Optional[Iterable[int]] = None,
    cagr_base_year: Optional[int] = None,
    cagr_end_year: Optional[int] = None,
    include_segment_in_metric: bool = True,
) -> pd.DataFrame:
    """
    Tính toàn bộ 51 mã chỉ tiêu thuộc financial_ratios.py (trừ 5 mã dòng tiền và 2 mã DuPont).
    Đầu vào mặc định là DataFrame đã chuẩn hóa từ validate_data.py.
    """
    if financials_df is None or financials_df.empty:
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    df = normalize_monetary_units(financials_df, FINANCIAL_MONETARY_COLUMNS) if apply_unit_multiplier else financials_df.copy()
    target_set = {int(y) for y in target_years} if target_years is not None else None

    row_records: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        yr = row.get("year")
        if not is_valid_number(yr):
            continue
        if target_set is not None and int(yr) not in target_set:
            continue
        row_records.extend(_compute_single_row_ratios(row, money_unit_to_vnd=money_unit_to_vnd))

    parts: list[pd.DataFrame] = [
        pd.DataFrame(row_records, columns=RATIO_RESULTS_COLUMNS),
        calculate_growth_ratios(
            df,
            target_years=target_years,
            cagr_base_year=cagr_base_year,
            cagr_end_year=cagr_end_year,
        ),
    ]

    if transport_df is not None and not transport_df.empty:
        parts.append(
            calculate_transport_ratios(
                transport_df,
                apply_unit_multiplier=apply_unit_multiplier,
                money_unit_to_vnd=money_unit_to_vnd,
                include_segment_in_metric=include_segment_in_metric,
                target_years=target_years,
            )
        )

    non_empty = [p for p in parts if not p.empty]
    if not non_empty:
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    result = pd.concat(non_empty, ignore_index=True)
    return result[RATIO_RESULTS_COLUMNS]
