"""
Phân tích dòng tiền (IS61A).
Hỗ trợ tính CFO, CFI, CFF, FCF, OCF_TO_NET_INCOME (nếu có net_income)
và xuất theo schema 15 cột Ratio_Results (để trống cột benchmark).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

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


def _parse_field(val: Any) -> tuple[Optional[float], str]:
    if _is_missing(val):
        return None, "missing_input"
    num = _to_finite_float(val)
    if num is None:
        return None, "invalid_input"
    return num, "ok"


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


def compute_cash_flow_for_row(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Tính các chỉ tiêu dòng tiền cơ bản cho 1 doanh nghiệp - 1 năm.
    Đầu vào kỳ vọng (đã quy đổi cùng đơn vị tiền tệ chuẩn, ví dụ VND hoặc tỷ VND):
      - cfo, cfi, cff
      - capex (mặc định kỳ vọng là giá trị chi tiêu dương >= 0; nếu truyền số âm,
        có thể đặt capex_signed=True để tự lấy abs(capex) kèm cảnh báo)
      - net_income (tùy chọn, dùng cho ocf_to_net_income)
      - cash_begin, cash_end, fx_effect (tùy chọn, dùng đối chiếu biến động tiền)
    """
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(record.get("industry_icb_l3", ""))
    source = str(record.get("source", ""))
    unit = str(record.get("currency_unit", "VND"))

    if record.get("not_comparable_flag", False):
        reason = str(record.get("warning", "Khác phạm vi BCTC, kỳ hoặc đơn vị chưa chuẩn hóa"))
        return [
            _make_row(company_id, year, industry, m, None, u, "not_comparable", reason, source)
            for m, u in [
                ("CFO", unit),
                ("CFI", unit),
                ("CFF", unit),
                ("FCF", unit),
                ("OCF_TO_NET_INCOME", "ratio"),
            ]
        ]

    cfo, cfo_st = _parse_field(record.get("cfo"))
    cfi, cfi_st = _parse_field(record.get("cfi"))
    cff, cff_st = _parse_field(record.get("cff"))
    capex_raw, capex_st = _parse_field(record.get("capex"))
    net_income, ni_st = _parse_field(record.get("net_income"))

    rows: List[Dict[str, Any]] = []

    # CFO, CFI, CFF
    rows.append(
        _make_row(
            company_id,
            year,
            industry,
            "CFO",
            cfo,
            unit,
            cfo_st,
            "" if cfo_st == "ok" else f"CFO {cfo_st}",
            source,
        )
    )
    rows.append(
        _make_row(
            company_id,
            year,
            industry,
            "CFI",
            cfi,
            unit,
            cfi_st,
            "" if cfi_st == "ok" else f"CFI {cfi_st}",
            source,
        )
    )
    rows.append(
        _make_row(
            company_id,
            year,
            industry,
            "CFF",
            cff,
            unit,
            cff_st,
            "" if cff_st == "ok" else f"CFF {cff_st}",
            source,
        )
    )

    # Đối chiếu biến động tiền nếu đủ cash_begin, cash_end, CFO, CFI, CFF
    cash_begin, cb_st = _parse_field(record.get("cash_begin"))
    cash_end, ce_st = _parse_field(record.get("cash_end"))
    fx_effect, _ = _parse_field(record.get("fx_effect"))
    recon_warning = ""
    if (
        cb_st == "ok"
        and ce_st == "ok"
        and cfo_st == "ok"
        and cfi_st == "ok"
        and cff_st == "ok"
    ):
        delta_cash = cash_end - cash_begin
        fx = fx_effect if fx_effect is not None else 0.0
        implied_delta = cfo + cfi + cff + fx
        if not math.isclose(delta_cash, implied_delta, rel_tol=1e-6, abs_tol=1e-6):
            recon_warning = (
                f"Lệch đối chiếu biến động tiền: delta_cash={delta_cash} vs "
                f"CFO+CFI+CFF(+FX)={implied_delta}"
            )
            for r in rows:
                if r["metric"] in ("CFO", "CFI", "CFF"):
                    r["warning"] = (r["warning"] + "; " if r["warning"] else "") + recon_warning

    # FCF = CFO - CAPEX (chuẩn hóa dấu CAPEX)
    fcf_val: Optional[float] = None
    fcf_status = "ok"
    fcf_warn = ""
    if cfo_st != "ok":
        fcf_status = cfo_st
        fcf_warn = f"Thiếu/lỗi CFO ({cfo_st})"
    elif capex_st != "ok":
        fcf_status = capex_st
        fcf_warn = f"Thiếu/lỗi CAPEX ({capex_st})"
    else:
        capex_spend = capex_raw
        if capex_spend < 0:
            if record.get("capex_signed", False):
                capex_spend = abs(capex_spend)
                fcf_warn = "CAPEX đầu vào âm đã chuẩn hóa thành chi tiêu dương (abs)"
            else:
                fcf_status = "invalid_input"
                fcf_warn = "CAPEX âm bất thường; kiểm tra quy ước dấu trước khi tính FCF"
        if fcf_status == "ok":
            fcf_val = cfo - capex_spend

    rows.append(
        _make_row(company_id, year, industry, "FCF", fcf_val, unit, fcf_status, fcf_warn, source)
    )

    # OCF_TO_NET_INCOME = CFO / net_income
    ocf_ni_val: Optional[float] = None
    ocf_ni_status = "ok"
    ocf_ni_warn = ""
    if cfo_st != "ok":
        ocf_ni_status = cfo_st
        ocf_ni_warn = f"Thiếu/lỗi CFO ({cfo_st})"
    elif ni_st != "ok":
        ocf_ni_status = ni_st
        ocf_ni_warn = f"Thiếu/lỗi net_income ({ni_st})"
    elif net_income == 0:
        ocf_ni_status = "zero_denominator"
        ocf_ni_warn = "net_income bằng 0"
    else:
        ocf_ni_val = cfo / net_income
        if net_income < 0:
            ocf_ni_warn = "net_income âm; diễn giải thận trọng OCF_TO_NET_INCOME"

    rows.append(
        _make_row(
            company_id,
            year,
            industry,
            "OCF_TO_NET_INCOME",
            ocf_ni_val,
            "ratio",
            ocf_ni_status,
            ocf_ni_warn,
            source,
        )
    )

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
        "currency_unit": "VND",
        "cfo": 300_000_000_000,
        "cfi": -150_000_000_000,
        "cff": -80_000_000_000,
        "capex": 120_000_000_000,
        "net_income": 200_000_000_000,
        "cash_begin": 100_000_000_000,
        "cash_end": 170_000_000_000,
        "source": "SIM_CF_FULL",
    }
    for r in compute_cash_flow_for_row(sample):
        print(f"{r['metric']:18s} | value={str(r['value']):16s} | status={r['status']}")
