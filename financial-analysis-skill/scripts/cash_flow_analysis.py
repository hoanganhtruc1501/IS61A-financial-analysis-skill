"""
Phân tích dòng tiền (IS61A).
Khớp schema input_template_hoan_thien.xlsx (operating_cash_flow, investing_cash_flow,
financing_cash_flow, fx_effect_on_cash, capex) và hỗ trợ alias cũ (cfo, cfi, cff, fx_effect).
Đủ 5 mã nhóm 6 Formula_Index: ocf_margin, ocf_to_net_income, ocf_to_debt, FCF, capex_to_revenue
kèm CFO, CFI, CFF để đối chiếu biến động tiền.
Xuất theo schema 15 cột Ratio_Results (để trống cột benchmark).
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


def _to_finite_float(val: Any) -> Optional[float]:
    if _is_missing(val) or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _parse_field(val: Any) -> Tuple[Optional[float], str]:
    if _is_missing(val):
        return None, "missing_input"
    num = _to_finite_float(val)
    if num is None:
        return None, "invalid_input"
    return num, "ok"


def _get_alias(record: Dict[str, Any], primary: str, fallback: str) -> Any:
    if primary in record and not _is_missing(record.get(primary)):
        return record.get(primary)
    return record.get(fallback)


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


def _safe_ratio(
    num: Optional[float],
    num_st: str,
    den: Optional[float],
    den_st: str,
    *,
    num_name: str,
    den_name: str,
    require_pos_den: bool = True,
) -> Tuple[Optional[float], str, str]:
    if num_st != "ok":
        return None, num_st, f"Thiếu/lỗi {num_name} ({num_st})"
    if den_st != "ok":
        return None, den_st, f"Thiếu/lỗi {den_name} ({den_st})"
    if den == 0:
        return None, "zero_denominator", f"{den_name} bằng 0"
    if require_pos_den and den < 0:
        return None, "invalid_denominator", f"{den_name} âm"
    return num / den, "ok", ""


def compute_cash_flow_for_row(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(record.get("industry_icb_l3", ""))
    source = str(record.get("source", ""))
    money_unit = str(record.get("money_unit", record.get("currency_unit", "money")))

    if record.get("not_comparable_flag", False):
        reason = str(record.get("warning", "Khác phạm vi BCTC, kỳ hoặc đơn vị chưa chuẩn hóa"))
        return [
            _make_row(company_id, year, industry, m, None, u, "not_comparable", reason, source)
            for m, u in [
                ("CFO", money_unit),
                ("CFI", money_unit),
                ("CFF", money_unit),
                ("ocf_margin", "ratio"),
                ("ocf_to_net_income", "times"),
                ("ocf_to_debt", "ratio"),
                ("FCF", money_unit),
                ("capex_to_revenue", "ratio"),
            ]
        ]

    cfo, cfo_st = _parse_field(_get_alias(record, "operating_cash_flow", "cfo"))
    cfi, cfi_st = _parse_field(_get_alias(record, "investing_cash_flow", "cfi"))
    cff, cff_st = _parse_field(_get_alias(record, "financing_cash_flow", "cff"))
    capex_raw, capex_st = _parse_field(record.get("capex"))
    net_income, ni_st = _parse_field(record.get("net_income"))
    revenue, rev_st = _parse_field(record.get("revenue"))

    total_debt_raw = record.get("total_debt")
    total_debt, td_st = _parse_field(total_debt_raw)
    if td_st == "missing_input":
        sd, sd_st = _parse_field(record.get("short_term_debt"))
        ld, ld_st = _parse_field(record.get("long_term_debt"))
        if sd_st == "ok" and ld_st == "ok":
            total_debt, td_st = sd + ld, "ok"

    rows: List[Dict[str, Any]] = [
        _make_row(company_id, year, industry, "CFO", cfo, money_unit, cfo_st, "" if cfo_st == "ok" else f"CFO {cfo_st}", source),
        _make_row(company_id, year, industry, "CFI", cfi, money_unit, cfi_st, "" if cfi_st == "ok" else f"CFI {cfi_st}", source),
        _make_row(company_id, year, industry, "CFF", cff, money_unit, cff_st, "" if cff_st == "ok" else f"CFF {cff_st}", source),
    ]

    # Đối chiếu biến động tiền nếu đủ cash_begin, cash_end, CFO, CFI, CFF
    cash_begin, cb_st = _parse_field(record.get("cash_begin"))
    cash_end, ce_st = _parse_field(record.get("cash_end"))
    fx_effect, _ = _parse_field(_get_alias(record, "fx_effect_on_cash", "fx_effect"))
    if cb_st == "ok" and ce_st == "ok" and cfo_st == "ok" and cfi_st == "ok" and cff_st == "ok":
        delta_cash = cash_end - cash_begin
        fx = fx_effect if fx_effect is not None else 0.0
        implied_delta = cfo + cfi + cff + fx
        if not math.isclose(delta_cash, implied_delta, rel_tol=1e-6, abs_tol=1e-6):
            recon_warning = (
                f"Lệch đối chiếu biến động tiền: delta_cash={delta_cash} vs CFO+CFI+CFF(+FX)={implied_delta}"
            )
            for r in rows:
                if r["metric"] in ("CFO", "CFI", "CFF"):
                    r["warning"] = (r["warning"] + "; " if r["warning"] else "") + recon_warning

    # 1. ocf_margin = operating_cash_flow / revenue
    val, st, warn = _safe_ratio(cfo, cfo_st, revenue, rev_st, num_name="operating_cash_flow", den_name="revenue")
    rows.append(_make_row(company_id, year, industry, "ocf_margin", val, "ratio", st, warn, source))

    # 2. ocf_to_net_income = operating_cash_flow / net_income (LNST <= 0 -> N/A theo financial_formulas.md)
    val, st, warn = _safe_ratio(cfo, cfo_st, net_income, ni_st, num_name="operating_cash_flow", den_name="net_income", require_pos_den=True)
    rows.append(_make_row(company_id, year, industry, "ocf_to_net_income", val, "times", st, warn, source))

    # 3. ocf_to_debt = operating_cash_flow / total_debt
    val, st, warn = _safe_ratio(cfo, cfo_st, total_debt, td_st, num_name="operating_cash_flow", den_name="total_debt", require_pos_den=True)
    rows.append(_make_row(company_id, year, industry, "ocf_to_debt", val, "ratio", st, warn, source))

    # 4. FCF = operating_cash_flow - capex
    capex_spend: Optional[float] = None
    capex_eff_st = capex_st
    fcf_warn = ""
    if capex_st == "ok":
        if capex_raw < 0:
            if record.get("capex_signed", False):
                capex_spend = abs(capex_raw)
                fcf_warn = "CAPEX đầu vào âm đã chuẩn hóa thành chi tiêu dương (abs)"
            else:
                capex_eff_st = "invalid_input"
                fcf_warn = "CAPEX âm bất thường; kiểm tra quy ước dấu trước khi tính FCF"
        else:
            capex_spend = capex_raw

    if cfo_st != "ok":
        fcf_val, fcf_status, fcf_warn = None, cfo_st, f"Thiếu/lỗi operating_cash_flow ({cfo_st})"
    elif capex_eff_st != "ok":
        fcf_val, fcf_status = None, capex_eff_st
        if not fcf_warn:
            fcf_warn = f"Thiếu/lỗi capex ({capex_eff_st})"
    else:
        fcf_val, fcf_status = cfo - capex_spend, "ok"

    rows.append(_make_row(company_id, year, industry, "FCF", fcf_val, money_unit, fcf_status, fcf_warn, source))

    # 5. capex_to_revenue = capex / revenue
    val, st, warn = _safe_ratio(capex_spend, capex_eff_st, revenue, rev_st, num_name="capex", den_name="revenue", require_pos_den=True)
    if st == "ok" and fcf_warn:
        warn = fcf_warn
    rows.append(_make_row(company_id, year, industry, "capex_to_revenue", val, "ratio", st, warn, source))

    return rows


def run_cash_flow_batch(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for rec in records:
        results.extend(compute_cash_flow_for_row(rec))
    return results


if __name__ == "__main__":
    sample = {
        "company_id": "SIM_CF_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "money_unit": "money",
        "revenue": 1200,
        "net_income": 120,
        "total_debt": 500,
        "operating_cash_flow": 180,
        "investing_cash_flow": -250,
        "financing_cash_flow": 100,
        "capex": 240,
        "cash_begin": 120,
        "cash_end": 150,
        "fx_effect_on_cash": 0,
        "source": "SIM_CF_FULL",
    }
    for r in compute_cash_flow_for_row(sample):
        print(f"{r['metric']:18s} | value={str(r['value']):12s} | unit={r['unit']:6s} | status={r['status']}")
