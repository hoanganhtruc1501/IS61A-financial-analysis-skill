"""
Tính toán các nhóm chỉ tiêu tài chính chuẩn (IS61A) khớp 100% Formula_Index (input_template_hoan_thien.xlsx):
- 1. Khả năng sinh lời: gross_margin, ebit_margin, ebitda_margin, ROS, ROA, ROE, ROE_PARENT
- 2. Khả năng thanh toán: current_ratio, quick_ratio, cash_ratio, working_capital
- 3. Hiệu quả hoạt động: ATO, fixed_asset_turnover, inventory_turnover, receivables_turnover, payables_turnover
- 4. Cơ cấu vốn & trả nợ: liabilities_to_assets, liabilities_to_equity, debt_to_assets, debt_to_equity, interest_coverage, net_debt, net_debt_to_ebitda
- 5. Tăng trưởng: revenue_growth, net_income_growth, asset_growth, equity_growth, ocf_growth, revenue_cagr
- 7. Vốn lưu động & CCC: DSO, DIO, DPO, CCC, DSO_CREDIT, DPO_CREDIT, CCC_CREDIT, receivables_turnover_credit, payables_turnover_credit
- 9. Chỉ tiêu thị trường: EPS, market_cap, PE, PB

Xuất theo schema 15 cột Ratio_Results (để trống các cột benchmark).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

RATIO_RESULT_COLUMNS = [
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

DAYS_IN_YEAR = 365.0


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return False


def _parse_number(val: Any) -> Tuple[Optional[float], str]:
    if _is_missing(val):
        return None, "missing_input"
    if isinstance(val, bool):
        return None, "invalid_input"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None, "invalid_input"
    if not math.isfinite(num):
        return None, "invalid_input"
    return num, "ok"


def _avg(begin_val: Any, end_val: Any) -> Tuple[Optional[float], str, str]:
    b_num, b_st = _parse_number(begin_val)
    e_num, e_st = _parse_number(end_val)
    if b_st != "ok" or e_st != "ok":
        st = "missing_input" if "missing_input" in (b_st, e_st) else "invalid_input"
        return None, st, "Thiếu hoặc sai định dạng số dư đầu/cuối kỳ"
    return (b_num + e_num) / 2.0, "ok", ""


def _make_row(
    company_id: str,
    year: int,
    industry_icb_l3: str,
    metric: str,
    value: Optional[float],
    unit: str,
    status: str,
    warning: str = "",
    source: str = "",
) -> Dict[str, Any]:
    return {
        "company_id": company_id,
        "year": year,
        "industry_icb_l3": industry_icb_l3,
        "metric": metric,
        "value": "" if value is None else value,
        "unit": unit,
        "industry_median": "",
        "industry_q1": "",
        "industry_q3": "",
        "peer_count": "",
        "peer_set_id": "",
        "gap": "",
        "status": status,
        "warning": warning,
        "source": source,
    }


def _safe_div(
    num_raw: Any,
    den_raw: Any,
    *,
    allow_zero_num: bool = True,
    allow_neg_num: bool = True,
    neg_den_status: str = "invalid_denominator",
) -> Tuple[Optional[float], str, str]:
    num, n_st = _parse_number(num_raw)
    den, d_st = _parse_number(den_raw)

    if n_st != "ok" or d_st != "ok":
        st = "missing_input" if "missing_input" in (n_st, d_st) else "invalid_input"
        return None, st, "Thiếu hoặc sai định dạng tử số/mẫu số"

    if not allow_neg_num and num < 0:
        return None, "invalid_input", "Tử số âm không hợp lệ"
    if not allow_zero_num and num == 0:
        return None, "invalid_input", "Tử số bằng 0 không hợp lệ"

    if den == 0:
        return None, "zero_denominator", "Mẫu số bằng 0"
    if den < 0:
        return None, neg_den_status, "Mẫu số âm"

    return num / den, "ok", ""


def _growth_yoy(
    record: Dict[str, Any],
    prev_record: Optional[Dict[str, Any]],
    field: str,
) -> Tuple[Optional[float], str, str]:
    if prev_record is None:
        return None, "missing_input", "Thiếu dữ liệu năm trước (prev_record)"
    cur_v, cur_st = _parse_number(record.get(field))
    prv_v, prv_st = _parse_number(prev_record.get(field))
    if cur_st != "ok" or prv_st != "ok":
        st = "missing_input" if "missing_input" in (cur_st, prv_st) else "invalid_input"
        return None, st, f"Thiếu/lỗi {field} kỳ hiện tại hoặc kỳ trước"
    if prv_v == 0:
        return None, "zero_denominator", f"{field} kỳ trước bằng 0"
    if prv_v < 0:
        return None, "invalid_denominator", f"{field} kỳ trước âm"
    return (cur_v - prv_v) / prv_v, "ok", ""


def compute_ratios_for_row(
    record: Dict[str, Any],
    prev_record: Optional[Dict[str, Any]] = None,
    base_record: Optional[Dict[str, Any]] = None,
    n_years: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Tính các chỉ tiêu chuẩn theo Formula_Index cho 1 doanh nghiệp - 1 năm."""
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(record.get("industry_icb_l3", ""))
    source = str(record.get("source", ""))
    money_unit = str(record.get("money_unit", "money"))

    if record.get("not_comparable_flag", False):
        reason = str(record.get("warning", "Không cùng phạm vi BCTC, kỳ hoặc đơn vị"))
        metrics = [
            ("gross_margin", "ratio"), ("ebit_margin", "ratio"), ("ebitda_margin", "ratio"),
            ("ROS", "ratio"), ("ROA", "ratio"), ("ROE", "ratio"), ("ROE_PARENT", "ratio"),
            ("current_ratio", "times"), ("quick_ratio", "times"), ("cash_ratio", "times"), ("working_capital", money_unit),
            ("ATO", "times"), ("fixed_asset_turnover", "times"), ("inventory_turnover", "times"),
            ("receivables_turnover", "times"), ("payables_turnover", "times"),
            ("liabilities_to_assets", "ratio"), ("liabilities_to_equity", "times"),
            ("debt_to_assets", "ratio"), ("debt_to_equity", "times"),
            ("interest_coverage", "times"), ("net_debt", money_unit), ("net_debt_to_ebitda", "times"),
            ("revenue_growth", "ratio"), ("net_income_growth", "ratio"), ("asset_growth", "ratio"),
            ("equity_growth", "ratio"), ("ocf_growth", "ratio"), ("revenue_cagr", "ratio"),
            ("DSO", "days"), ("DIO", "days"), ("DPO", "days"), ("CCC", "days"),
            ("DSO_CREDIT", "days"), ("DPO_CREDIT", "days"), ("CCC_CREDIT", "days"),
            ("receivables_turnover_credit", "times"), ("payables_turnover_credit", "times"),
            ("EPS", "VND/share"), ("market_cap", "VND"), ("PE", "times"), ("PB", "times"),
        ]
        return [_make_row(company_id, year, industry, m, None, u, "not_comparable", reason, source) for m, u in metrics]

    rows: List[Dict[str, Any]] = []

    def add(metric: str, unit: str, res: Tuple[Optional[float], str, str]) -> None:
        val, st, warn = res
        rows.append(_make_row(company_id, year, industry, metric, val, unit, st, warn, source))

    # --- Biến dẫn xuất (mục A.1) ---
    gross_profit, gp_st = _parse_number(record.get("gross_profit"))
    if gp_st == "missing_input":
        rev, r_st = _parse_number(record.get("revenue"))
        cogs, c_st = _parse_number(record.get("cogs"))
        gp_raw = (rev - cogs) if (r_st == "ok" and c_st == "ok") else None
    else:
        gp_raw = gross_profit

    ebit, ebit_st = _parse_number(record.get("ebit"))
    if ebit_st == "missing_input":
        pbt, pbt_st = _parse_number(record.get("profit_before_tax"))
        ie, ie_st = _parse_number(record.get("interest_expense"))
        ebit_raw = (pbt + ie) if (pbt_st == "ok" and ie_st == "ok") else None
    else:
        ebit_raw = ebit

    ebitda, eb_st = _parse_number(record.get("ebitda"))
    if eb_st == "missing_input":
        e_v, e_st = _parse_number(ebit_raw)
        da, da_st = _parse_number(record.get("depreciation_amortization"))
        ebitda_raw = (e_v + da) if (e_st == "ok" and da_st == "ok") else None
    else:
        ebitda_raw = ebitda

    avg_assets, aa_st, _ = _avg(record.get("assets_begin"), record.get("assets_end"))
    avg_equity, ae_st, _ = _avg(record.get("equity_begin"), record.get("equity_end"))
    avg_equity_parent, aep_st, _ = _avg(record.get("equity_parent_begin"), record.get("equity_parent_end"))

    # --- 1. Khả năng sinh lời ---
    add("gross_margin", "ratio", _safe_div(gp_raw, record.get("revenue")))
    add("ebit_margin", "ratio", _safe_div(ebit_raw, record.get("revenue")))
    add("ebitda_margin", "ratio", _safe_div(ebitda_raw, record.get("revenue")))
    add("ROS", "ratio", _safe_div(record.get("net_income"), record.get("revenue")))
    add("ROA", "ratio", _safe_div(record.get("net_income"), avg_assets if aa_st == "ok" else None))
    add("ROE", "ratio", _safe_div(record.get("net_income"), avg_equity if ae_st == "ok" else None))
    add("ROE_PARENT", "ratio", _safe_div(record.get("net_income_parent"), avg_equity_parent if aep_st == "ok" else None))

    # --- 2. Khả năng thanh toán ---
    add("current_ratio", "times", _safe_div(record.get("current_assets"), record.get("current_liabilities")))
    ca, ca_st = _parse_number(record.get("current_assets"))
    inv_end, inv_st = _parse_number(record.get("inventory_end"))
    if ca_st != "ok" or inv_st != "ok":
        q_res = (None, "missing_input" if "missing_input" in (ca_st, inv_st) else "invalid_input", "Thiếu/lỗi current_assets hoặc inventory_end")
    else:
        q_res = _safe_div(ca - inv_end, record.get("current_liabilities"))
    add("quick_ratio", "times", q_res)
    add("cash_ratio", "times", _safe_div(record.get("cash"), record.get("current_liabilities")))

    cl, cl_st = _parse_number(record.get("current_liabilities"))
    if ca_st != "ok" or cl_st != "ok":
        wc_res = (None, "missing_input" if "missing_input" in (ca_st, cl_st) else "invalid_input", "Thiếu/lỗi current_assets hoặc current_liabilities")
    else:
        wc_res = (ca - cl, "ok", "")
    add("working_capital", money_unit, wc_res)

    # --- 3. Hiệu quả hoạt động ---
    add("ATO", "times", _safe_div(record.get("revenue"), avg_assets if aa_st == "ok" else None, allow_neg_num=False))
    avg_ppe, _, _ = _avg(record.get("net_ppe_begin"), record.get("net_ppe_end"))
    add("fixed_asset_turnover", "times", _safe_div(record.get("revenue"), avg_ppe, allow_neg_num=False))
    avg_inv, _, _ = _avg(record.get("inventory_begin"), record.get("inventory_end"))
    add("inventory_turnover", "times", _safe_div(record.get("cogs"), avg_inv, allow_zero_num=False, allow_neg_num=False))
    avg_rec, _, _ = _avg(record.get("receivables_begin"), record.get("receivables_end"))
    add("receivables_turnover", "times", _safe_div(record.get("revenue"), avg_rec, allow_zero_num=False, allow_neg_num=False))
    avg_pay, _, _ = _avg(record.get("payables_begin"), record.get("payables_end"))
    add("payables_turnover", "times", _safe_div(record.get("cogs"), avg_pay, allow_zero_num=False, allow_neg_num=False))

    # --- 4. Cơ cấu vốn & khả năng trả nợ ---
    assets_end = record.get("assets_end")
    equity_end = record.get("equity_end")
    add("liabilities_to_assets", "ratio", _safe_div(record.get("total_liabilities"), assets_end))
    add("liabilities_to_equity", "times", _safe_div(record.get("total_liabilities"), equity_end))

    total_debt, td_st = _parse_number(record.get("total_debt"))
    if td_st == "missing_input":
        st_debt, sd_st = _parse_number(record.get("short_term_debt"))
        lt_debt, ld_st = _parse_number(record.get("long_term_debt"))
        if sd_st == "ok" and ld_st == "ok":
            total_debt, td_st = st_debt + lt_debt, "ok"

    add("debt_to_assets", "ratio", _safe_div(total_debt if td_st == "ok" else None, assets_end))
    add("debt_to_equity", "times", _safe_div(total_debt if td_st == "ok" else None, equity_end))
    add("interest_coverage", "times", _safe_div(ebit_raw, record.get("interest_expense")))

    cash, c_st = _parse_number(record.get("cash"))
    if td_st != "ok" or c_st != "ok":
        nd_res = (None, "missing_input" if "missing_input" in (td_st, c_st) else "invalid_input", "Thiếu/lỗi total_debt hoặc cash")
    else:
        nd_res = (total_debt - cash, "ok", "")
    add("net_debt", money_unit, nd_res)
    add("net_debt_to_ebitda", "times", _safe_div(nd_res[0], ebitda_raw))

    # --- 5. Tăng trưởng ---
    add("revenue_growth", "ratio", _growth_yoy(record, prev_record, "revenue"))
    add("net_income_growth", "ratio", _growth_yoy(record, prev_record, "net_income"))
    add("asset_growth", "ratio", _growth_yoy(record, prev_record, "assets_end"))
    add("equity_growth", "ratio", _growth_yoy(record, prev_record, "equity_end"))
    add("ocf_growth", "ratio", _growth_yoy(record, prev_record, "operating_cash_flow"))

    if base_record is None:
        cagr_res = (None, "missing_input", "Thiếu dữ liệu năm gốc (base_record)")
    else:
        rev_cur, rc_st = _parse_number(record.get("revenue"))
        rev_base, rb_st = _parse_number(base_record.get("revenue"))
        span = n_years if n_years is not None else (year - int(base_record.get("year", year)))
        if rc_st != "ok" or rb_st != "ok":
            st = "missing_input" if "missing_input" in (rc_st, rb_st) else "invalid_input"
            cagr_res = (None, st, "Thiếu/lỗi revenue hiện tại hoặc năm gốc")
        elif span is None or span <= 0:
            cagr_res = (None, "invalid_input", "n_years phải > 0")
        elif rev_base <= 0 or rev_cur <= 0:
            cagr_res = (None, "invalid_denominator" if rev_base < 0 else ("zero_denominator" if rev_base == 0 else "invalid_input"), "CAGR yêu cầu đầu kỳ và cuối kỳ > 0")
        else:
            cagr_res = ((rev_cur / rev_base) ** (1.0 / span) - 1.0, "ok", "")
    add("revenue_cagr", "ratio", cagr_res)

    # --- 7. Vốn lưu động & CCC ---
    def _days_metric(avg_val: Optional[float], den_raw: Any) -> Tuple[Optional[float], str, str]:
        if avg_val is None:
            return None, "missing_input", "Thiếu số dư bình quân"
        if avg_val < 0:
            return None, "invalid_input", "Số dư bình quân âm"
        r_v, r_st, r_w = _safe_div(avg_val, den_raw)
        if r_st != "ok":
            return None, r_st, r_w
        return r_v * DAYS_IN_YEAR, "ok", ""

    dso_res = _days_metric(avg_rec, record.get("revenue"))
    dio_res = _days_metric(avg_inv, record.get("cogs"))
    dpo_res = _days_metric(avg_pay, record.get("cogs"))
    add("DSO", "days", dso_res)
    add("DIO", "days", dio_res)
    add("DPO", "days", dpo_res)
    if dso_res[1] == "ok" and dio_res[1] == "ok" and dpo_res[1] == "ok":
        add("CCC", "days", (dso_res[0] + dio_res[0] - dpo_res[0], "ok", ""))
    else:
        add("CCC", "days", (None, "missing_input", "Cần đủ DSO, DIO, DPO hợp lệ"))

    dso_c_res = _days_metric(avg_rec, record.get("credit_sales"))
    dpo_c_res = _days_metric(avg_pay, record.get("purchases"))
    add("DSO_CREDIT", "days", dso_c_res)
    add("DPO_CREDIT", "days", dpo_c_res)
    if dso_c_res[1] == "ok" and dio_res[1] == "ok" and dpo_c_res[1] == "ok":
        add("CCC_CREDIT", "days", (dso_c_res[0] + dio_res[0] - dpo_c_res[0], "ok", ""))
    else:
        add("CCC_CREDIT", "days", (None, "missing_input", "Cần đủ DSO_CREDIT, DIO, DPO_CREDIT hợp lệ"))
    add("receivables_turnover_credit", "times", _safe_div(record.get("credit_sales"), avg_rec, allow_zero_num=False, allow_neg_num=False))
    add("payables_turnover_credit", "times", _safe_div(record.get("purchases"), avg_pay, allow_zero_num=False, allow_neg_num=False))

    # --- 9. Chỉ tiêu thị trường ---
    price, p_st = _parse_number(record.get("stock_price"))
    shares, s_st = _parse_number(record.get("shares_outstanding"))
    price_date = record.get("price_date")
    shares_date = record.get("shares_date", price_date)

    if _is_missing(price_date):
        add("market_cap", "VND", (None, "missing_input", "Thiếu price_date"))
        add("EPS", "VND/share", (None, "missing_input", "Thiếu price_date"))
        add("PE", "times", (None, "missing_input", "Thiếu price_date"))
        add("PB", "times", (None, "missing_input", "Thiếu price_date"))
    elif price_date != shares_date:
        msg = "price_date không khớp shares_date"
        add("market_cap", "VND", (None, "not_comparable", msg))
        add("EPS", "VND/share", (None, "not_comparable", msg))
        add("PE", "times", (None, "not_comparable", msg))
        add("PB", "times", (None, "not_comparable", msg))
    elif p_st != "ok" or s_st != "ok":
        st = "missing_input" if "missing_input" in (p_st, s_st) else "invalid_input"
        add("market_cap", "VND", (None, st, "Thiếu/lỗi stock_price hoặc shares_outstanding"))
        add("EPS", "VND/share", (None, st, "Thiếu/lỗi stock_price hoặc shares_outstanding"))
        add("PE", "times", (None, st, "Thiếu/lỗi stock_price hoặc shares_outstanding"))
        add("PB", "times", (None, st, "Thiếu/lỗi stock_price hoặc shares_outstanding"))
    elif not float(shares).is_integer():
        msg = "shares_outstanding phải là số nguyên"
        add("market_cap", "VND", (None, "invalid_input", msg))
        add("EPS", "VND/share", (None, "invalid_input", msg))
        add("PE", "times", (None, "invalid_input", msg))
        add("PB", "times", (None, "invalid_input", msg))
    elif price <= 0 or shares <= 0:
        msg = "stock_price hoặc shares_outstanding <= 0"
        add("market_cap", "VND", (None, "invalid_input", msg))
        add("EPS", "VND/share", (None, "invalid_input", msg))
        add("PE", "times", (None, "invalid_input", msg))
        add("PB", "times", (None, "invalid_input", msg))
    else:
        mcap = price * shares
        add("market_cap", "VND", (mcap, "ok", ""))

        eps, e_st = _parse_number(record.get("eps"))
        if e_st != "ok":
            add("EPS", "VND/share", (None, e_st, "Thiếu/lỗi EPS công bố"))
            add("PE", "times", (None, e_st, "Không có EPS hợp lệ"))
        else:
            add("EPS", "VND/share", (eps, "ok", ""))
            if eps == 0:
                add("PE", "times", (None, "zero_denominator", "EPS bằng 0"))
            elif eps < 0:
                add("PE", "times", (None, "invalid_denominator", "EPS âm"))
            else:
                add("PE", "times", (price / eps, "ok", ""))

        if record.get("missing_fx_for_bv_equity", False):
            add("PB", "times", (None, "not_comparable", "Thiếu tỷ giá quy đổi bv_equity về VND"))
        else:
            bv_eq, bv_st = _parse_number(record.get("bv_equity"))
            if bv_st == "missing_input":
                # Fallback theo data_dictionary: ưu tiên equity_parent_end, sau đó equity_end
                ep_end, ep_st = _parse_number(record.get("equity_parent_end"))
                if ep_st == "ok":
                    bv_eq, bv_st = ep_end, "ok"
                else:
                    eq_end, eq_st = _parse_number(record.get("equity_end"))
                    if eq_st == "ok":
                        bv_eq, bv_st = eq_end, "ok"
            if bv_st != "ok":
                add("PB", "times", (None, bv_st, "Thiếu/lỗi bv_equity"))
            elif bv_eq == 0:
                add("PB", "times", (None, "zero_denominator", "bv_equity bằng 0"))
            elif bv_eq < 0:
                add("PB", "times", (None, "invalid_denominator", "bv_equity âm"))
            else:
                add("PB", "times", (mcap / bv_eq, "ok", ""))

    return rows


def merge_ratio_results(
    base_rows: List[Dict[str, Any]],
    extra_rows: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Gộp kết quả từ dupont_analysis.py / cash_flow_analysis.py theo khóa
    (company_id, year, metric), ưu tiên bản ghi mới nếu trùng khóa.
    """
    indexed: Dict[Tuple[str, int, str], Dict[str, Any]] = {}
    order: List[Tuple[str, int, str]] = []

    for r in base_rows + extra_rows:
        key = (str(r["company_id"]), int(r["year"]), str(r["metric"]))
        if key not in indexed:
            order.append(key)
        indexed[key] = r

    return [indexed[k] for k in order]
