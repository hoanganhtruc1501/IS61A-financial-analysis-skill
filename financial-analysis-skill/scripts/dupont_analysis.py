"""
scripts/dupont_analysis.py

Phân tích DuPont 3 nhân tố (Nhóm 8 theo financial_formulas.md):
  - EM = avg_assets / avg_equity
  - ROE_DUPONT = ROS * ATO * EM
Tái sử dụng ROS, ATO, ROE trực tiếp từ financial_ratios.py (không tính trùng công thức),
không làm tròn trung gian và đối chiếu ROE_DUPONT với ROE trong ngưỡng 1e-10.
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
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        calculate_financial_ratios,
        derive_intermediate_fields,
        get_num,
        get_scope_key,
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
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        calculate_financial_ratios,
        derive_intermediate_fields,
        get_num,
        get_scope_key,
        get_str,
        is_valid_number,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        safe_divide,
    )

DUPONT_RECON_ABS_TOL: float = 1e-10


def _lookup_metric(
    ratios_df: pd.DataFrame,
    company_id: Optional[str],
    year: int,
    metric: str,
) -> tuple[Optional[float], str, Optional[str]]:
    """Tra cứu kết quả ROS/ATO/ROE từ bảng Ratio_Results do financial_ratios.py tạo ra."""
    sub = ratios_df[
        (ratios_df["company_id"] == company_id)
        & (ratios_df["year"] == year)
        & (ratios_df["metric"] == metric)
    ]
    if sub.empty:
        return None, STATUS_MISSING, f"Không tìm thấy {metric} trong Ratio_Results"
    rec = sub.iloc[0]
    status = str(rec["status"])
    val = float(rec["value"]) if (status == STATUS_OK and is_valid_number(rec["value"])) else None
    warn = get_str(rec, "warning")
    return val, status, warn


def analyze_dupont(
    financials_df: pd.DataFrame,
    *,
    ratios_df: Optional[pd.DataFrame] = None,
    apply_unit_multiplier: bool = False,
    target_years: Optional[Iterable[int]] = None,
    recon_abs_tol: float = DUPONT_RECON_ABS_TOL,
) -> dict[str, pd.DataFrame]:
    """
    Trả về dict gồm:
      - "ratios": DataFrame 15 cột chuẩn Ratio_Results cho 2 mã EM và ROE_DUPONT.
      - "summary": DataFrame tổng hợp ROS, ATO, EM, ROE_DUPONT, ROE trực tiếp,
        sai số đối chiếu và phân rã biến động YoY (phương pháp thay thế liên hoàn).
    """
    if financials_df is None or financials_df.empty:
        return {
            "ratios": pd.DataFrame(columns=RATIO_RESULTS_COLUMNS),
            "summary": pd.DataFrame(),
        }

    df = normalize_monetary_units(financials_df, FINANCIAL_MONETARY_COLUMNS) if apply_unit_multiplier else financials_df.copy()

    # Tái sử dụng bảng Ratio_Results có sẵn; nếu chưa truyền vào thì gọi trực tiếp financial_ratios.py
    base_ratios = ratios_df if (ratios_df is not None and not ratios_df.empty) else calculate_financial_ratios(
        df, apply_unit_multiplier=False, target_years=target_years
    )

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
        scope = get_scope_key(row)

        derived = derive_intermediate_fields(row)
        avg_a, avg_eq = derived["avg_assets"], derived["avg_equity"]
        eq_b, eq_e = get_num(row, "equity_begin"), get_num(row, "equity_end")

        # 1. EM = avg_assets / avg_equity (cùng phạm vi VCSH toàn DN như ROE)
        em_v, em_s, em_w = safe_divide(
            avg_a, avg_eq, require_positive_num=True, denom_label="avg_equity", num_label="avg_assets"
        )
        if em_s == STATUS_OK and eq_b is not None and eq_e is not None and (eq_b <= 0 or eq_e <= 0):
            em_w = join_warnings(
                em_w,
                f"VCSH đầu/cuối kỳ âm hoặc đổi dấu (begin={eq_b}, end={eq_e}) "
                f"(EM số học={em_v:.6f}); đánh dấu not_comparable",
            )
            em_v, em_s = None, STATUS_NOT_COMPARABLE

        ratio_rows.append(
            make_result_row(cid, yr_int, "EM", em_v, "times", em_s, industry_icb_l3=icb, source=src, warning=em_w)
        )

        # 2. Lấy ROS, ATO, ROE trực tiếp từ financial_ratios.py (không tính trùng)
        ros_v, ros_s, ros_w = _lookup_metric(base_ratios, cid, yr_int, "ROS")
        ato_v, ato_s, ato_w = _lookup_metric(base_ratios, cid, yr_int, "ATO")
        roe_v, roe_s, roe_w = _lookup_metric(base_ratios, cid, yr_int, "ROE")

        # 3. ROE_DUPONT = ROS * ATO * EM (không làm tròn trung gian)
        if ros_s == STATUS_OK and ato_s == STATUS_OK and em_s == STATUS_OK:
            roe_dp_v: Optional[float] = ros_v * ato_v * em_v  # type: ignore[operator]
            roe_dp_s = STATUS_OK
            roe_dp_w = None
        else:
            roe_dp_v = None
            if STATUS_NOT_COMPARABLE in (ros_s, ato_s, em_s):
                roe_dp_s = STATUS_NOT_COMPARABLE
            elif any(st in ("zero_denominator", "invalid_denominator") for st in (ros_s, ato_s, em_s)):
                roe_dp_s = next(st for st in (em_s, ato_s, ros_s) if st in ("zero_denominator", "invalid_denominator"))
            else:
                roe_dp_s = STATUS_MISSING
            roe_dp_w = join_warnings(
                f"Không đủ 3 nhân tố DuPont hợp lệ (ROS={ros_s}, ATO={ato_s}, EM={em_s})",
                ros_w, ato_w, em_w,
            )

        # 4. Đối chiếu ROE_DUPONT với ROE trực tiếp (sai số tuyệt đối 1e-10)
        recon_diff: Optional[float] = None
        recon_ok: Optional[bool] = None
        if roe_dp_s == STATUS_OK and roe_s == STATUS_OK and roe_dp_v is not None and roe_v is not None:
            recon_diff = roe_dp_v - roe_v
            recon_ok = abs(recon_diff) <= recon_abs_tol
            if not recon_ok:
                roe_dp_w = join_warnings(
                    roe_dp_w,
                    f"ROE_DUPONT ({roe_dp_v:.12f}) lệch ROE trực tiếp ({roe_v:.12f}) vượt ngưỡng {recon_abs_tol}",
                )

        ratio_rows.append(
            make_result_row(
                cid, yr_int, "ROE_DUPONT", roe_dp_v, "ratio", roe_dp_s,
                industry_icb_l3=icb, source=src, warning=roe_dp_w,
            )
        )

        summary_rows.append({
            "company_id": cid,
            "year": yr_int,
            "statement_scope": scope,
            "ROS": ros_v if ros_v is not None else np.nan,
            "ATO": ato_v if ato_v is not None else np.nan,
            "EM": em_v if em_v is not None else np.nan,
            "ROE_DUPONT": roe_dp_v if roe_dp_v is not None else np.nan,
            "ROE_direct": roe_v if roe_v is not None else np.nan,
            "recon_diff": recon_diff if recon_diff is not None else np.nan,
            "recon_ok": recon_ok,
            "status": roe_dp_s,
            "source": src,
            "warning": roe_dp_w,
        })

    summary_df = pd.DataFrame(summary_rows)

    # 5. Phân rã biến động ROE YoY bằng phương pháp thay thế liên hoàn (ROS -> ATO -> EM)
    # Tổng 3 tác động luôn khớp chính xác với delta_ROE = ROE_t - ROE_{t-1}, xử lý được cả ROS âm
    if not summary_df.empty:
        summary_df = summary_df.sort_values(["company_id", "year"]).reset_index(drop=True)
        for col in ("delta_ROE", "effect_ROS", "effect_ATO", "effect_EM", "decomposition_method"):
            summary_df[col] = np.nan if col != "decomposition_method" else None

        for cid, grp in summary_df.groupby("company_id", sort=False):
            by_yr = {int(r["year"]): idx for idx, r in grp.iterrows()}
            for yr_int, idx in by_yr.items():
                prev_idx = by_yr.get(yr_int - 1)
                if prev_idx is None:
                    continue
                curr_r, prev_r = summary_df.loc[idx], summary_df.loc[prev_idx]
                if curr_r["status"] != STATUS_OK or prev_r["status"] != STATUS_OK:
                    continue
                if (
                    curr_r["statement_scope"] != "unspecified"
                    and prev_r["statement_scope"] != "unspecified"
                    and curr_r["statement_scope"] != prev_r["statement_scope"]
                ):
                    continue

                ros0, ato0, em0, roe0 = prev_r["ROS"], prev_r["ATO"], prev_r["EM"], prev_r["ROE_DUPONT"]
                ros1, ato1, em1, roe1 = curr_r["ROS"], curr_r["ATO"], curr_r["EM"], curr_r["ROE_DUPONT"]
                summary_df.at[idx, "delta_ROE"] = roe1 - roe0
                summary_df.at[idx, "effect_ROS"] = (ros1 - ros0) * ato0 * em0
                summary_df.at[idx, "effect_ATO"] = ros1 * (ato1 - ato0) * em0
                summary_df.at[idx, "effect_EM"] = ros1 * ato1 * (em1 - em0)
                summary_df.at[idx, "decomposition_method"] = "sequential_substitution (ROS->ATO->EM)"

    return {
        "ratios": pd.DataFrame(ratio_rows, columns=RATIO_RESULTS_COLUMNS),
        "summary": summary_df,
    }


def calculate_dupont_ratios(
    financials_df: pd.DataFrame,
    *,
    ratios_df: Optional[pd.DataFrame] = None,
    apply_unit_multiplier: bool = False,
    target_years: Optional[Iterable[int]] = None,
) -> pd.DataFrame:
    """Wrapper tiện ích trả trực tiếp DataFrame 15 cột Ratio_Results (EM và ROE_DUPONT)."""
    return analyze_dupont(
        financials_df,
        ratios_df=ratios_df,
        apply_unit_multiplier=apply_unit_multiplier,
        target_years=target_years,
    )["ratios"]
