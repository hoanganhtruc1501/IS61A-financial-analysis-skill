"""
financial-analysis-skill/scripts/dupont_analysis.py

Phân tích DuPont 3 nhân tố (EM, ROE_DUPONT = ROS × ATO × EM), tái sử dụng trực tiếp
ROS, ATO, ROE từ scripts/financial_ratios.py, đối chiếu ROE trực tiếp trong ngưỡng
<= 1e-10, đồng bộ giai đoạn mặc định 2021–2025 và metadata truy vết benchmark.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

try:
    from scripts.financial_ratios import (
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_DENOM,
        STATUS_INVALID_INPUT,
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        build_traceable_source,
        calculate_financial_ratios,
        compute_average,
        extract_validation_inputs,
        is_benchmark_eligible,
        is_blank,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        parse_numeric_strict,
        read_field,
        resolve_target_years,
        safe_divide,
    )
except ImportError:
    from financial_ratios import (  # type: ignore[no-redef]
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_DENOM,
        STATUS_INVALID_INPUT,
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        build_traceable_source,
        calculate_financial_ratios,
        compute_average,
        extract_validation_inputs,
        is_benchmark_eligible,
        is_blank,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        parse_numeric_strict,
        read_field,
        resolve_target_years,
        safe_divide,
    )

DUPONT_RECON_ABS_TOL: float = 1e-10


def _lookup_metric(
    ratios_df: pd.DataFrame,
    company_id: str,
    year: int,
    metric: str,
) -> Tuple[Optional[float], str, Optional[str]]:
    if ratios_df is None or ratios_df.empty:
        return None, STATUS_MISSING, f"Thiếu kết quả {metric}"
    sub = ratios_df[
        (ratios_df["company_id"].astype(str).str.strip().str.upper() == company_id)
        & (pd.to_numeric(ratios_df["year"], errors="coerce") == int(year))
        & (ratios_df["metric"] == metric)
    ]
    if sub.empty:
        return None, STATUS_MISSING, f"Không tìm thấy {metric} trong ratios_df"
    if len(sub) > 1:
        return None, STATUS_NOT_COMPARABLE, f"Trùng nhiều bản ghi cho ({company_id}, {year}, {metric})"
    rec = sub.iloc[0]
    st = str(rec.get("status", STATUS_MISSING)).strip()
    warn = None if is_blank(rec.get("warning")) else str(rec.get("warning"))
    if st != STATUS_OK:
        return None, st, warn
    val, err = parse_numeric_strict(rec.get("value"))
    if err is not None or val is None:
        return None, STATUS_INVALID_INPUT, join_warnings(warn, f"Giá trị {metric} không hợp lệ trong ratios_df")
    return val, STATUS_OK, warn


def analyze_dupont(
    financials_df: Optional[pd.DataFrame] = None,
    *,
    ratios_df: Optional[pd.DataFrame] = None,
    validation_result: Optional[Any] = None,
    validation_issues: Optional[Any] = None,
    apply_unit_multiplier: bool = False,
    target_years: Optional[Sequence[int]] = None,
    include_all_years: bool = False,
) -> Dict[str, pd.DataFrame]:
    fin_df, _, vctx = extract_validation_inputs(
        financials_df, None, validation_result, validation_issues
    )

    if fin_df.empty:
        return {
            "ratios": pd.DataFrame(columns=RATIO_RESULTS_COLUMNS),
            "summary": pd.DataFrame(),
            "decomposition": pd.DataFrame(),
        }

    fin_df, _ = normalize_monetary_units(
        fin_df, FINANCIAL_MONETARY_COLUMNS, apply_unit_multiplier=apply_unit_multiplier
    )

    if ratios_df is None:
        ratios_df = calculate_financial_ratios(
            fin_df,
            validation_issues=(
                validation_issues
                if validation_issues is not None
                else (
                    validation_result.issues
                    if (validation_result is not None and hasattr(validation_result, "issues"))
                    else None
                )
            ),
            apply_unit_multiplier=False,
            target_years=target_years,
            include_all_years=include_all_years,
        )

    company_year_rows: Dict[str, Dict[int, pd.Series]] = {}
    for idx, row in fin_df.iterrows():
        cid_raw = row.get("company_id")
        yr_raw = row.get("year")
        if is_blank(cid_raw) or is_blank(yr_raw):
            raise ValueError(f"Dòng {idx} trong Financials thiếu khóa company_id hoặc year.")
        yr_f, yr_err = parse_numeric_strict(yr_raw)
        if yr_err is not None or yr_f is None or not float(yr_f).is_integer():
            raise ValueError(f"Dòng {idx} có year không hợp lệ: {yr_raw!r}")
        cid = str(cid_raw).strip().upper()
        year = int(yr_f)
        if year in company_year_rows.setdefault(cid, {}):
            raise ValueError(f"Trùng khóa (company_id, year) trong Financials: ({cid}, {year})")
        company_year_rows[cid][year] = row

    target_year_set = resolve_target_years(target_years, include_all_years=include_all_years)
    ratio_rows: List[Dict[str, Any]] = []
    summary_rows: List[Dict[str, Any]] = []
    decomp_rows: List[Dict[str, Any]] = []

    for cid, year_map in company_year_rows.items():
        years = [y for y in sorted(year_map.keys()) if (target_year_set is None or y in target_year_set)]
        prev_verified: Optional[Dict[str, Any]] = None

        for year in years:
            row = year_map[year]
            row_key = f"{cid}-{year}"
            icb = row.get("industry_icb_l3")
            src = row.get("source")
            scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
            currency = "" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()
            period_issue_msg = vctx.has_non_annual_period_issue("Financials", row_key, row, year=year)

            a_beg, a_beg_err = read_field(row, "assets_begin", vctx, "Financials", row_key)
            a_end, a_end_err = read_field(row, "assets_end", vctx, "Financials", row_key)
            e_beg, e_beg_err = read_field(row, "equity_begin", vctx, "Financials", row_key)
            e_end, e_end_err = read_field(row, "equity_end", vctx, "Financials", row_key)

            # EM = avg_assets / avg_equity
            em_val: Optional[float] = None
            em_st = STATUS_OK
            em_w: Optional[str] = None

            if a_beg_err == STATUS_INVALID_INPUT or a_end_err == STATUS_INVALID_INPUT:
                em_st, em_w = STATUS_INVALID_INPUT, "assets_begin hoặc assets_end không hợp lệ"
            elif e_beg_err == STATUS_INVALID_INPUT or e_end_err == STATUS_INVALID_INPUT:
                em_st, em_w = STATUS_INVALID_INPUT, "equity_begin hoặc equity_end không hợp lệ"
            else:
                avg_assets, aa_st, aa_w = compute_average(
                    a_beg, a_end, field_label="tài sản", allow_negative_components=False
                )
                avg_equity, ae_st, ae_w = compute_average(
                    e_beg, e_end, field_label="VCSH", allow_negative_components=True, check_sign_flip=True
                )

                if aa_st != STATUS_OK:
                    em_st, em_w = aa_st, aa_w
                elif avg_assets is not None and avg_assets <= 0:
                    em_st, em_w = STATUS_INVALID_INPUT, f"Tài sản bình quân <= 0 bất thường ({avg_assets:g})"
                elif ae_st != STATUS_OK:
                    em_st, em_w = ae_st, ae_w
                else:
                    em_val, em_st, em_w = safe_divide(
                        avg_assets,
                        avg_equity,
                        require_positive_denom=True,
                        allow_negative_num=False,
                        num_name="avg_assets",
                        denom_name="avg_equity",
                    )

            if period_issue_msg and em_st == STATUS_OK:
                em_val = None
                em_st = STATUS_NOT_COMPARABLE
                em_w = join_warnings(em_w, period_issue_msg)

            em_elig = is_benchmark_eligible(
                status=em_st,
                scope=scope,
                metric="EM",
                unit="times",
                currency=currency,
                has_period_issue=bool(period_issue_msg),
                company_id=cid,
                method="dupont_avg_balance",
            )
            ratio_rows.append(
                make_result_row(
                    company_id=cid,
                    year=year,
                    industry_icb_l3=icb,
                    metric="EM",
                    value=em_val,
                    unit="times",
                    status=em_st,
                    warning=join_warnings(em_w, vctx.metric_warnings("Financials", row_key, "EM", cid)),
                    source=build_traceable_source(
                        src,
                        scope=scope,
                        method="dupont_avg_balance",
                        proxy="none",
                        benchmark_eligible=em_elig,
                        metric="EM",
                    ),
                )
            )

            ros_val, ros_st, ros_w = _lookup_metric(ratios_df, cid, year, "ROS")
            ato_val, ato_st, ato_w = _lookup_metric(ratios_df, cid, year, "ATO")
            roe_direct_val, roe_direct_st, roe_direct_w = _lookup_metric(ratios_df, cid, year, "ROE")

            roe_dp_raw: Optional[float] = None
            roe_dp_val: Optional[float] = None
            roe_dp_st = STATUS_OK
            roe_dp_w: Optional[str] = None
            recon_diff: Optional[float] = None
            recon_ok: Optional[bool] = None

            comp_statuses = [
                ("ROS", ros_st, ros_w),
                ("ATO", ato_st, ato_w),
                ("EM", em_st, em_w),
            ]

            if all(st == STATUS_OK for _, st, _ in comp_statuses):
                roe_dp_raw = float(ros_val) * float(ato_val) * float(em_val)
                if not math.isfinite(roe_dp_raw):
                    roe_dp_st = STATUS_INVALID_INPUT
                    roe_dp_w = "ROE_DUPONT tính toán không hữu hạn"
                    recon_ok = False
                elif roe_direct_st == STATUS_OK and roe_direct_val is not None:
                    recon_diff = abs(roe_dp_raw - float(roe_direct_val))
                    recon_ok = recon_diff <= DUPONT_RECON_ABS_TOL
                    if recon_ok:
                        roe_dp_val = roe_dp_raw
                        roe_dp_st = STATUS_OK
                    else:
                        roe_dp_val = None
                        roe_dp_st = STATUS_NOT_COMPARABLE
                        roe_dp_w = (
                            f"ROE_DUPONT ({roe_dp_raw:.10f}) không khớp ROE trực tiếp ({float(roe_direct_val):.10f}), "
                            f"sai lệch={recon_diff:.3e} > {DUPONT_RECON_ABS_TOL:.0e}; đã chặn khỏi benchmark (not_comparable)"
                        )
                else:
                    recon_ok = False
                    roe_dp_val = None
                    roe_dp_st = STATUS_INVALID_INPUT if roe_direct_st == STATUS_INVALID_INPUT else STATUS_NOT_COMPARABLE
                    roe_dp_w = join_warnings(
                        f"Không thể đối chiếu ROE_DUPONT vì ROE trực tiếp có trạng thái {roe_direct_st}",
                        roe_direct_w,
                    )
            else:
                priority = [
                    STATUS_INVALID_INPUT,
                    STATUS_NOT_COMPARABLE,
                    STATUS_INVALID_DENOM,
                    STATUS_ZERO_DENOM,
                    STATUS_MISSING,
                ]
                for p_st in priority:
                    hits = [(name, w) for name, st, w in comp_statuses if st == p_st]
                    if hits:
                        roe_dp_st = p_st
                        roe_dp_w = join_warnings(*(f"{name}: {w}" if w else f"{name} ({p_st})" for name, w in hits))
                        break

            dp_elig = is_benchmark_eligible(
                status=roe_dp_st,
                scope=scope,
                metric="ROE_DUPONT",
                unit="ratio",
                currency=currency,
                has_period_issue=bool(period_issue_msg),
                company_id=cid,
                method="dupont_3f",
            ) and (recon_ok is True)
            ratio_rows.append(
                make_result_row(
                    company_id=cid,
                    year=year,
                    industry_icb_l3=icb,
                    metric="ROE_DUPONT",
                    value=roe_dp_val,
                    unit="ratio",
                    status=roe_dp_st,
                    warning=join_warnings(roe_dp_w, vctx.metric_warnings("Financials", row_key, "ROE_DUPONT", cid)),
                    source=build_traceable_source(
                        src,
                        scope=scope,
                        method="dupont_3f",
                        proxy="none",
                        benchmark_eligible=dp_elig,
                        metric="ROE_DUPONT",
                    ),
                )
            )

            summary_rows.append(
                {
                    "company_id": cid,
                    "year": year,
                    "statement_scope": scope or None,
                    "ROS": ros_val,
                    "ATO": ato_val,
                    "EM": em_val,
                    "ROE_DUPONT_raw": roe_dp_raw,
                    "ROE_DUPONT": roe_dp_val,
                    "ROE_direct": roe_direct_val,
                    "recon_diff": recon_diff,
                    "recon_ok": recon_ok,
                    "status": roe_dp_st,
                    "warning": roe_dp_w,
                }
            )

            if (
                prev_verified is not None
                and prev_verified["year"] == year - 1
                and roe_dp_st == STATUS_OK
                and recon_ok is True
                and prev_verified["scope"] == scope
            ):
                ros0, ato0, em0, roe0 = (
                    prev_verified["ROS"],
                    prev_verified["ATO"],
                    prev_verified["EM"],
                    prev_verified["ROE_DUPONT"],
                )
                ros1, ato1, em1, roe1 = float(ros_val), float(ato_val), float(em_val), float(roe_dp_val)
                delta_ros = (ros1 - ros0) * ato0 * em0
                delta_ato = ros1 * (ato1 - ato0) * em0
                delta_em = ros1 * ato1 * (em1 - em0)
                total_delta = roe1 - roe0
                decomp_rows.append(
                    {
                        "company_id": cid,
                        "year_from": year - 1,
                        "year_to": year,
                        "roe_from": roe0,
                        "roe_to": roe1,
                        "delta_roe": total_delta,
                        "effect_ros": delta_ros,
                        "effect_ato": delta_ato,
                        "effect_em": delta_em,
                        "check_diff": abs((delta_ros + delta_ato + delta_em) - total_delta),
                    }
                )

            if roe_dp_st == STATUS_OK and recon_ok is True:
                prev_verified = {
                    "year": year,
                    "scope": scope,
                    "ROS": float(ros_val),
                    "ATO": float(ato_val),
                    "EM": float(em_val),
                    "ROE_DUPONT": float(roe_dp_val),
                }
            else:
                prev_verified = None

    return {
        "ratios": pd.DataFrame(ratio_rows, columns=RATIO_RESULTS_COLUMNS),
        "summary": pd.DataFrame(summary_rows),
        "decomposition": pd.DataFrame(decomp_rows),
    }
