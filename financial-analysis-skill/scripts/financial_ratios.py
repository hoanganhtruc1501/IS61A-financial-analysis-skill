"""
Tính toán các nhóm chỉ tiêu tài chính chuẩn (IS61A):
- Liquidity (thanh khoản)
- Profitability (sinh lời)
- Efficiency (hiệu quả hoạt động)
- Solvency (cơ cấu vốn & khả năng trả nợ)
- Growth (tăng trưởng liền kỳ)
- Market (chỉ tiêu thị trường)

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
    require_pos_den: bool = False,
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
    if require_pos_den and den <= 0:
        return None, "invalid_denominator", "Mẫu số phải dương"

    return num / den, "ok", ""


def compute_ratios_for_row(
    record: Dict[str, Any],
    prev_record: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Tính các chỉ tiêu chuẩn cho 1 doanh nghiệp - 1 năm."""
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(record.get("industry_icb_l3", ""))
    source = str(record.get("source", ""))

    if record.get("not_comparable_flag", False):
        reason = str(record.get("warning", "Không cùng phạm vi BCTC, kỳ hoặc đơn vị"))
        metrics = [
            ("current_ratio", "times"),
            ("quick_ratio", "times"),
            ("cash_ratio", "times"),
            ("gross_margin", "ratio"),
            ("operating_margin", "ratio"),
            ("ROS", "ratio"),
            ("ROA", "ratio"),
            ("ROE", "ratio"),
            ("ATO", "times"),
            ("fixed_asset_turnover", "times"),
            ("inventory_turnover", "times"),
            ("receivables_turnover", "times"),
            ("payables_turnover", "times"),
            ("liabilities_to_assets", "ratio"),
            ("liabilities_to_equity", "times"),
            ("debt_to_assets", "ratio"),
            ("debt_to_equity", "times"),
            ("interest_coverage", "times"),
            ("net_debt", "VND"),
            ("net_debt_to_ebitda", "times"),
            ("revenue_growth", "ratio"),
            ("net_income_growth", "ratio"),
            ("assets_growth", "ratio"),
            ("equity_growth", "ratio"),
            ("EPS", "VND/share"),
            ("market_cap", "VND"),
            ("PE", "times"),
            ("PB", "times"),
        ]
        return [
            _make_row(company_id, year, industry, m, None, u, "not_comparable", reason, source)
            for m, u in metrics
        ]

    rows: List[Dict[str, Any]] = []

    def add(metric: str, unit: str, res: Tuple[Optional[float], str, str]) -> None:
        val, st, warn = res
        rows.append(_make_row(company_id, year, industry, metric, val, unit, st, warn, source))

    # 1. Liquidity
    add("current_ratio", "times", _safe_div(record.get("current_assets"), record.get("current_liabilities")))
    ca, ca_st = _parse_number(record.get("current_assets"))
    inv_end, inv_st = _parse_number(record.get("inventory_end"))
    if ca_st != "ok" or inv_st != "ok":
        q_res = (None, "missing_input" if "missing_input" in (ca_st, inv_st) else "invalid_input", "Thiếu/lỗi tài sản ngắn hạn hoặc tồn kho")
    else:
        q_res = _safe_div(ca - inv_end, record.get("current_liabilities"))
    add("quick_ratio", "times", q_res)
    add("cash_ratio", "times", _safe_div(record.get("cash"), record.get("current_liabilities")))

    # 2. Profitability
    gross_profit, gp_st = _parse_number(record.get("gross_profit"))
    if gp_st == "missing_input":
        rev, r_st = _parse_number(record.get("revenue"))
        cogs, c_st = _parse_number(record.get("cogs"))
        gp_raw = (rev - cogs) if (r_st == "ok" and c_st == "ok") else None
    else:
        gp_raw = gross_profit

    add("gross_margin", "ratio", _safe_div(gp_raw, record.get("revenue"), allow_zero_num=False))
    add("operating_margin", "ratio", _safe_div(record.get("ebit"), record.get("revenue"), allow_zero_num=False))
    add("ROS", "ratio", _safe_div(record.get("net_income"), record.get("revenue"), allow_zero_num=False))

    avg_assets, aa_st, aa_warn = _avg(record.get("assets_begin"), record.get("assets_end"))
    avg_equity, ae_st, ae_warn = _avg(record.get("equity_begin"), record.get("equity_end"))

    add("ROA", "ratio", _safe_div(record.get("net_income"), avg_assets if aa_st == "ok" else None))
    add("ROE", "ratio", _safe_div(record.get("net_income"), avg_equity if ae_st == "ok" else None))

    # 3. Efficiency
    add("ATO", "times", _safe_div(record.get("revenue"), avg_assets if aa_st == "ok" else None, allow_neg_num=False))
    avg_ppe, _, _ = _avg(record.get("net_ppe_begin"), record.get("net_ppe_end"))
    add("fixed_asset_turnover", "times", _safe_div(record.get("revenue"), avg_ppe, allow_neg_num=False))

    avg_inv, _, _ = _avg(record.get("inventory_begin"), record.get("inventory_end"))
    add("inventory_turnover", "times", _safe_div(record.get("cogs"), avg_inv, allow_zero_num=False, allow_neg_num=False))

    avg_rec, _, _ = _avg(record.get("receivables_begin"), record.get("receivables_end"))
    add("receivables_turnover", "times", _safe_div(record.get("revenue"), avg_rec, allow_zero_num=False, allow_neg_num=False))

    avg_pay, _, _ = _avg(record.get("payables_begin"), record.get("payables_end"))
    add("payables_turnover", "times", _safe_div(record.get("cogs"), avg_pay, allow_zero_num=False, allow_neg_num=False))

    # 4. Solvency
    assets_end = record.get("assets_end")
    equity_end = record.get("equity_end")
    add("liabilities_to_assets", "ratio", _safe_div(record.get("total_liabilities"), assets_end))
    add("liabilities_to_equity", "times", _safe_div(record.get("total_liabilities"), equity_end))

    total_debt, td_st = _parse_number(record.get("total_debt"))
    if td_st == "missing_input":
        st_debt, sd_st = _parse_number(record.get("short_term_debt"))
        lt_debt, ld_st = _parse_number(record.get("long_term_debt"))
        total_debt = (st_debt + lt_debt) if (sd_st == "ok" and ld_st == "ok") else None

    add("debt_to_assets", "ratio", _safe_div(total_debt, assets_end))
    add("debt_to_equity", "times", _safe_div(total_debt, equity_end))
    add("interest_coverage", "times", _safe_div(record.get("ebit"), record.get("interest_expense")))

    cash, c_st = _parse_number(record.get("cash"))
    if td_st != "ok" or c_st != "ok":
        net_debt_res = (None, "missing_input" if "missing_input" in (td_st, c_st) else "invalid_input", "Thiếu/lỗi total_debt hoặc cash")
    else:
        net_debt_res = (total_debt - cash, "ok", "")
    add("net_debt", "VND", net_debt_res)

    ebitda, eb_st = _parse_number(record.get("ebitda"))
    if eb_st == "missing_input":
        ebit, e_st = _parse_number(record.get("ebit"))
        da, da_st = _parse_number(record.get("depreciation_amortization"))
        ebitda = (ebit + da) if (e_st == "ok" and da_st == "ok") else None
    add("net_debt_to_ebitda", "times", _safe_div(net_debt_res[0], ebitda))

    # 5. Growth (liền kỳ)
    growth_map = [
        ("revenue_growth", "revenue"),
        ("net_income_growth", "net_income"),
        ("assets_growth", "assets_end"),
        ("equity_growth", "equity_end"),
    ]
    for metric_name, field in growth_map:
        if prev_record is None:
            add(metric_name, "ratio", (None, "missing_input", "Thiếu dữ liệu năm trước (prev_record)"))
        else:
            cur_v, cur_st = _parse_number(record.get(field))
            prv_v, prv_st = _parse_number(prev_record.get(field))
            if cur_st != "ok" or prv_st != "ok":
                st = "missing_input" if "missing_input" in (cur_st, prv_st) else "invalid_input"
                add(metric_name, "ratio", (None, st, f"Thiếu/lỗi {field} kỳ hiện tại hoặc kỳ trước"))
            elif prv_v == 0:
                add(metric_name, "ratio", (None, "zero_denominator", f"{field} kỳ trước bằng 0"))
            else:
                add(metric_name, "ratio", ((cur_v - prv_v) / abs(prv_v), "ok", ""))

    # 6. Market
    price, p_st = _parse_number(record.get("stock_price"))
    shares_raw = record.get("shares_outstanding")
    shares, s_st = _parse_number(shares_raw)
    price_date = record.get("price_date")
    shares_date = record.get("shares_date", price_date)

    if _is_missing(price_date):
        add("market_cap", "VND", (None, "missing_input", "Thiếu price_date"))
    elif price_date != shares_date:
        add("market_cap", "VND", (None, "not_comparable", "price_date không khớp shares_date"))
    elif p_st != "ok" or s_st != "ok":
        st = "missing_input" if "missing_input" in (p_st, s_st) else "invalid_input"
        add("market_cap", "VND", (None, st, "Thiếu/lỗi stock_price hoặc shares_outstanding"))
    elif not float(shares).is_integer():
        add("market_cap", "VND", (None, "invalid_input", "shares_outstanding phải là số nguyên"))
    elif price <= 0 or shares <= 0:
        add("market_cap", "VND", (None, "invalid_input", "stock_price hoặc shares_outstanding <= 0"))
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


if __name__ == "__main__":
    sample_2025 = {
        "company_id": "SIM_MARKET_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": 1200,
        "cogs": 720,
        "net_income": 120,
        "ebit": 175,
        "interest_expense": 25,
        "ebitda": 225,
        "assets_begin": 1400,
        "assets_end": 1600,
        "equity_begin": 550,
        "equity_end": 650,
        "current_assets": 500,
        "current_liabilities": 250,
        "cash": 150,
        "total_debt": 500,
        "total_liabilities": 950,
        "inventory_begin": 90,
        "inventory_end": 110,
        "receivables_begin": 160,
        "receivables_end": 200,
        "payables_begin": 70,
        "payables_end": 90,
        "net_ppe_begin": 800,
        "net_ppe_end": 1000,
        "stock_price": 24000,
        "shares_outstanding": 50_000_000,
        "price_date": "2025-12-31",
        "eps": 2000,
        "bv_equity": 600_000_000_000,
        "source": "SIM_MARKET_FULL",
    }
    output = compute_ratios_for_row(sample_2025)
    for row in output:
        if row["metric"] in ("current_ratio", "ROS", "ROA", "ROE", "ATO", "debt_to_equity", "EPS", "market_cap", "PE", "PB"):
            print(f"{row['metric']:16s} | value={str(row['value']):15s} | status={row['status']}")
