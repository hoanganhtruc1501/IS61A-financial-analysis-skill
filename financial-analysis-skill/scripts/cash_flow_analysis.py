"""
scripts/cash_flow_analysis.py

Tính 5 mã chỉ tiêu Nhóm 6 (Dòng tiền) theo financial_formulas.md:
  - ocf_margin, ocf_to_net_income, ocf_to_debt, FCF, capex_to_revenue
Đồng thời kiểm tra cấu trúc CFO/CFI/CFF, dấu CAPEX và đối chiếu biến động tiền.
Không đồng nhất EBITDA với CFO; không tự gán CAPEX thiếu bằng 0.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Optional

import numpy as np
import pandas as pd

try:
    from scripts.financial_ratios import (
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        RECON_ABS_TOL,
        RECON_REL_TOL,
        STATUS_INVALID_DENOM,
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        derive_intermediate_fields,
        get_money_unit_label,
        get_num,
        get_str,
        is_valid_number,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        safe_divide,
    )
except ImportError:
    from financial_ratios import (  # type: ignore[no-redef]
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        RECON_ABS_TOL,
        RECON_REL_TOL,
        STATUS_INVALID_DENOM,
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        derive_intermediate_fields,
        get_money_unit_label,
        get_num,
        get_str,
        is_valid_number,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        safe_divide,
    )


def _classify_cf_pattern(cfo: Optional[float], cfi: Optional[float], cff: Optional[float]) -> Optional[str]:
    if cfo is None or cfi is None or cff is None:
        return None
    s = lambda x: "+" if x > 0 else ("-" if x < 0 else "0")
    return f"CFO({s(cfo)}) / CFI({s(cfi)}) / CFF({s(cff)})"


def analyze_cash_flow(
    financials_df: pd.DataFrame,
    *,
    apply_unit_multiplier: bool = False,
    target_years: Optional[Iterable[int]] = None,
) -> dict[str, pd.DataFrame]:
    """
    Trả về dict gồm:
      - "ratios": DataFrame 15 cột chuẩn Ratio_Results (5 mã Nhóm 6).
      - "summary": DataFrame tổng hợp CFO/CFI/CFF/FCF, kiểm tra dấu CAPEX và đối chiếu tiền.
    """
    if financials_df is None or financials_df.empty:
        return {
            "ratios": pd.DataFrame(columns=RATIO_RESULTS_COLUMNS),
            "summary": pd.DataFrame(),
        }

    df = normalize_monetary_units(financials_df, FINANCIAL_MONETARY_COLUMNS) if apply_unit_multiplier else financials_df.copy()
    target_set = {int(y) for y in target_years} if target_years is not None else None

    ratio_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []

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
        money_u = get_money_unit_label(row)

        derived = derive_intermediate_fields(row)
        notes = derived["_notes"]

        rev = get_num(row, "revenue")
        ni = get_num(row, "net_income")
        ebitda = derived["ebitda"]
        total_debt = derived["total_debt"]

        cfo = get_num(row, "operating_cash_flow")
        cfi = get_num(row, "investing_cash_flow")
        cff = get_num(row, "financing_cash_flow")
        capex = get_num(row, "capex")
        dividends = get_num(row, "dividends_paid")
        ncf_rep = get_num(row, "net_cash_flow")
        cash_b = get_num(row, "cash_begin")
        cash_e = get_num(row, "cash_end")
        fx_cash = get_num(row, "fx_effect_on_cash")
        bs_cash = get_num(row, "cash")

        def add(metric: str, val: Optional[float], unit: str, status: str, warn: Optional[str] = None) -> None:
            ratio_rows.append(
                make_result_row(cid, yr_int, metric, val, unit, status, industry_icb_l3=icb, source=src, warning=warn)
            )

        # 1. ocf_margin = operating_cash_flow / revenue (giữ dấu OCF âm)
        v, s, w = safe_divide(cfo, rev, denom_label="revenue", num_label="operating_cash_flow")
        add("ocf_margin", v, "ratio", s, w)

        # 2. ocf_to_net_income = operating_cash_flow / net_income (LNST <= 0 -> N/A, ghi so sánh tuyệt đối)
        v, s, w = safe_divide(cfo, ni, denom_label="net_income", num_label="operating_cash_flow")
        if s in (STATUS_ZERO_DENOM, STATUS_INVALID_DENOM) and cfo is not None and ni is not None:
            w = join_warnings(w, f"LNST không dương ({ni}); đối chiếu số tuyệt đối OCF = {cfo}")
        add("ocf_to_net_income", v, "times", s, w)

        # 3. ocf_to_debt = operating_cash_flow / total_debt
        v, s, w = safe_divide(cfo, total_debt, denom_label="total_debt", num_label="operating_cash_flow")
        add("ocf_to_debt", v, "ratio", s, join_warnings(notes.get("total_debt"), w))

        # Kiểm tra quy ước dấu CAPEX (Data Dictionary mục 6: dòng chi lưu dương; không tự đảo dấu)
        capex_sign_invalid = capex is not None and capex < 0
        capex_warn = (
            f"capex âm ({capex}): vi phạm quy ước lưu độ lớn dương trong Data Dictionary; "
            "cần xác minh báo cáo nguồn trước khi tính FCF/capex_to_revenue"
            if capex_sign_invalid else None
        )

        # 4. FCF = operating_cash_flow - capex (thiếu capex không coi bằng 0)
        if cfo is None or capex is None:
            fcf_val: Optional[float] = None
            add("FCF", None, money_u, STATUS_MISSING, "Thiếu operating_cash_flow hoặc capex (không gán capex = 0)")
        elif capex_sign_invalid:
            fcf_val = None
            add("FCF", None, money_u, STATUS_NOT_COMPARABLE, capex_warn)
        else:
            fcf_val = cfo - capex
            fcf_note = "FCF âm: cần xem xét bối cảnh đầu tư và nguồn tài trợ, không mặc định là xấu" if fcf_val < 0 else None
            add("FCF", fcf_val, money_u, STATUS_OK, fcf_note)

        # 5. capex_to_revenue = capex / revenue
        if capex_sign_invalid:
            add("capex_to_revenue", None, "ratio", STATUS_NOT_COMPARABLE, capex_warn)
        else:
            v, s, w = safe_divide(capex, rev, denom_label="revenue", num_label="capex")
            add("capex_to_revenue", v, "ratio", s, w)

        # --- Đối chiếu biến động tiền & kiểm tra chất lượng ---
        recon_warnings: list[Optional[str]] = [capex_warn]
        ncf_calc = (cfo + cfi + cff) if (cfo is not None and cfi is not None and cff is not None) else None
        ncf_diff: Optional[float] = None
        ncf_ok: Optional[bool] = None
        if ncf_rep is not None and ncf_calc is not None:
            ncf_diff = ncf_rep - ncf_calc
            ncf_ok = math.isclose(ncf_rep, ncf_calc, rel_tol=RECON_REL_TOL, abs_tol=RECON_ABS_TOL)
            if not ncf_ok:
                recon_warnings.append(f"net_cash_flow ({ncf_rep}) lệch CFO+CFI+CFF ({ncf_calc})")

        ncf_for_cash = ncf_rep if ncf_rep is not None else ncf_calc
        cash_end_calc: Optional[float] = None
        cash_recon_diff: Optional[float] = None
        cash_recon_ok: Optional[bool] = None
        if cash_b is not None and ncf_for_cash is not None:
            fx_term = fx_cash if fx_cash is not None else 0.0
            cash_end_calc = cash_b + ncf_for_cash + fx_term
            if cash_e is not None:
                cash_recon_diff = cash_e - cash_end_calc
                cash_recon_ok = math.isclose(cash_e, cash_end_calc, rel_tol=RECON_REL_TOL, abs_tol=RECON_ABS_TOL)
                if not cash_recon_ok:
                    recon_warnings.append(f"cash_end ({cash_e}) lệch cash_begin+NCF+FX ({cash_end_calc})")

        bs_cash_diff: Optional[float] = None
        if cash_e is not None and bs_cash is not None:
            bs_cash_diff = cash_e - bs_cash
            if not math.isclose(cash_e, bs_cash, rel_tol=RECON_REL_TOL, abs_tol=RECON_ABS_TOL):
                recon_warnings.append(f"cash_end LCTT ({cash_e}) lệch cash BCĐKT ({bs_cash})")

        if dividends is not None and dividends < 0:
            recon_warnings.append(f"dividends_paid âm ({dividends}); quy ước lưu độ lớn dương")

        summary_rows.append({
            "company_id": cid,
            "year": yr_int,
            "unit": money_u,
            "CFO": cfo if cfo is not None else np.nan,
            "CFI": cfi if cfi is not None else np.nan,
            "CFF": cff if cff is not None else np.nan,
            "capex": capex if capex is not None else np.nan,
            "FCF": fcf_val if fcf_val is not None else np.nan,
            "EBITDA_reference_only": ebitda if ebitda is not None else np.nan,
            "CFO_minus_EBITDA": (cfo - ebitda) if (cfo is not None and ebitda is not None) else np.nan,
            "net_cash_flow_reported": ncf_rep if ncf_rep is not None else np.nan,
            "net_cash_flow_calc": ncf_calc if ncf_calc is not None else np.nan,
            "ncf_reconciled": ncf_ok,
            "ncf_diff": ncf_diff if ncf_diff is not None else np.nan,
            "cash_begin": cash_b if cash_b is not None else np.nan,
            "cash_end_reported": cash_e if cash_e is not None else np.nan,
            "cash_end_calc": cash_end_calc if cash_end_calc is not None else np.nan,
            "cash_reconciled": cash_recon_ok,
            "cash_recon_diff": cash_recon_diff if cash_recon_diff is not None else np.nan,
            "bs_cash_diff": bs_cash_diff if bs_cash_diff is not None else np.nan,
            "cf_pattern": _classify_cf_pattern(cfo, cfi, cff),
            "source": src,
            "warning": join_warnings(*recon_warnings),
        })

    return {
        "ratios": pd.DataFrame(ratio_rows, columns=RATIO_RESULTS_COLUMNS),
        "summary": pd.DataFrame(summary_rows),
    }


def calculate_cash_flow_ratios(
    financials_df: pd.DataFrame,
    *,
    apply_unit_multiplier: bool = False,
    target_years: Optional[Iterable[int]] = None,
) -> pd.DataFrame:
    """Wrapper tiện ích trả trực tiếp DataFrame 15 cột Ratio_Results (5 mã Nhóm 6)."""
    return analyze_cash_flow(
        financials_df,
        apply_unit_multiplier=apply_unit_multiplier,
        target_years=target_years,
    )["ratios"]
