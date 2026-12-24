"""
financial-analysis-skill/scripts/dupont_analysis.py

Phân tích DuPont 3 yếu tố (Nhóm 8 — 2 chỉ tiêu chuẩn trong Formula_Index):
- EM = avg_assets / avg_equity (times)
- ROE_DUPONT = ROS * ATO * EM (ratio)

Đồng bộ hoàn toàn với financial_ratios.py:
- Schema đầu ra 15 cột Ratio_Results.
- 7 trạng thái chuẩn (ok, missing_input, zero_denominator, invalid_denominator,
  invalid_input, not_comparable, not_applicable).
- Kiểm tra chéo ROE_DUPONT với ROE trực tiếp (net_income / avg_equity).
- Xử lý ngoại lệ VCSH âm, VCSH = 0, VCSH đổi dấu đầu kỳ/cuối kỳ, doanh thu âm,
  kỳ báo cáo không chuẩn 12 tháng và tích hợp cảnh báo từ validate_data.py.
- Chuẩn hóa metadata cột `source` phục vụ lọc benchmark:
  source=<nguồn> | scope=<phạm_vi> | method=<phương_pháp> | proxy=none | benchmark_eligible=<true|false>
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

try:
    from .financial_ratios import (
        ANNUAL_FLOW_METRICS,
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_DENOM,
        STATUS_INVALID_INPUT,
        STATUS_MISSING,
        STATUS_NOT_APPLICABLE,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        build_traceable_source,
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
    from financial_ratios import (
        ANNUAL_FLOW_METRICS,
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_DENOM,
        STATUS_INVALID_INPUT,
        STATUS_MISSING,
        STATUS_NOT_APPLICABLE,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        build_traceable_source,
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


DUPONT_METRICS: Tuple[str, ...] = ("EM", "ROE_DUPONT")


def _first_component_error(
    items: Sequence[Tuple[str, str, Optional[str]]],
) -> Tuple[str, Optional[str]]:
    """Chọn trạng thái lỗi theo thứ tự ưu tiên chuẩn khi ghép 3 thành phần DuPont."""
    priority = (
        STATUS_INVALID_INPUT,
        STATUS_NOT_COMPARABLE,
        STATUS_INVALID_DENOM,
        STATUS_ZERO_DENOM,
        STATUS_MISSING,
        STATUS_NOT_APPLICABLE,
    )
    for target_st in priority:
        hits = [(name, w) for name, st, w in items if st == target_st]
        if hits:
            msg = join_warnings(
                *(f"{name}: {w}" if w else f"{name} ({target_st})" for name, w in hits)
            )
            return target_st, msg
    return STATUS_MISSING, None


def analyze_dupont(
    financials_df: Optional[pd.DataFrame] = None,
    *,
    validation_result: Optional[Any] = None,
    validation_issues: Optional[Any] = None,
    apply_unit_multiplier: bool = False,
    target_years: Optional[Sequence[int]] = None,
    include_all_years: bool = False,
    reconcile_tol: float = 1e-6,
) -> pd.DataFrame:
    """
    Tính 2 chỉ tiêu DuPont (EM, ROE_DUPONT) theo mô hình 3 yếu tố:
        ROS = net_income / revenue
        ATO = revenue / avg_assets
        EM = avg_assets / avg_equity
        ROE_DUPONT = ROS * ATO * EM

    Đồng thời kiểm tra chéo ROE_DUPONT với ROE trực tiếp = net_income / avg_equity
    và xuất DataFrame đúng chuẩn 15 cột `RATIO_RESULTS_COLUMNS`.
    """
    fin_df, _, vctx = extract_validation_inputs(
        financials_df, None, validation_result, validation_issues
    )
    if fin_df.empty:
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    fin_df, _ = normalize_monetary_units(
        fin_df, FINANCIAL_MONETARY_COLUMNS, apply_unit_multiplier=apply_unit_multiplier
    )

    target_year_set = resolve_target_years(target_years, include_all_years=include_all_years)
    ratio_rows: List[Dict[str, Any]] = []

    # Lập chỉ mục theo (company_id, year) và chặn khóa trùng lặp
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

    for cid, year_map in company_year_rows.items():
        for year in sorted(year_map.keys()):
            if target_year_set is not None and year not in target_year_set:
                continue

            row = year_map[year]
            row_key = f"{cid}-{year}"
            icb = row.get("industry_icb_l3")
            src = row.get("source")
            scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
            currency = "" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()
            period_issue_msg = vctx.has_non_annual_period_issue("Financials", row_key, row, year=year)

            def rf(col: str) -> Tuple[Optional[float], Optional[str]]:
                return read_field(row, col, vctx, "Financials", row_key)

            def emit(
                metric: str,
                val: Optional[float],
                unit: str,
                status: str,
                warn: Optional[str] = None,
                *,
                method: str = "direct",
            ) -> None:
                final_val = val
                final_status = status
                final_warn = join_warnings(warn, vctx.metric_warnings("Financials", row_key, metric, cid))

                if period_issue_msg:
                    if metric in ANNUAL_FLOW_METRICS and final_status == STATUS_OK:
                        final_val = None
                        final_status = STATUS_NOT_COMPARABLE
                        final_warn = join_warnings(final_warn, period_issue_msg)
                    elif final_status == STATUS_OK:
                        final_warn = join_warnings(final_warn, period_issue_msg)

                elig = is_benchmark_eligible(
                    status=final_status,
                    scope=scope,
                    metric=metric,
                    unit=unit,
                    currency=currency,
                    has_period_issue=bool(period_issue_msg),
                    company_id=cid,
                    method=method,
                )
                trace_src = build_traceable_source(
                    src,
                    scope=scope,
                    method=method,
                    proxy="none",
                    benchmark_eligible=elig,
                    metric=metric,
                )
                ratio_rows.append(
                    make_result_row(
                        company_id=cid,
                        year=year,
                        industry_icb_l3=icb,
                        metric=metric,
                        value=final_val,
                        unit=unit,
                        status=final_status,
                        warning=final_warn,
                        source=trace_src,
                    )
                )

            # Đọc dữ liệu đầu vào
            rev, rev_err = rf("revenue")
            ni, ni_err = rf("net_income")
            a_beg, a_beg_err = rf("assets_begin")
            a_end, a_end_err = rf("assets_end")
            e_beg, e_beg_err = rf("equity_begin")
            e_end, e_end_err = rf("equity_end")

            # Số dư bình quân tài sản và VCSH
            if a_beg_err == STATUS_INVALID_INPUT or a_end_err == STATUS_INVALID_INPUT:
                avg_assets, aa_st, aa_w = None, STATUS_INVALID_INPUT, "assets_begin hoặc assets_end không hợp lệ"
            else:
                avg_assets, aa_st, aa_w = compute_average(
                    a_beg,
                    a_end,
                    field_label="tài sản",
                    allow_negative_components=False,
                )

            if e_beg_err == STATUS_INVALID_INPUT or e_end_err == STATUS_INVALID_INPUT:
                avg_equity, ae_st, ae_w = None, STATUS_INVALID_INPUT, "equity_begin hoặc equity_end không hợp lệ"
            else:
                avg_equity, ae_st, ae_w = compute_average(
                    e_beg,
                    e_end,
                    field_label="VCSH",
                    allow_negative_components=True,
                    check_sign_flip=True,
                )

            # 1. ROS = net_income / revenue
            if ni_err == STATUS_INVALID_INPUT or rev_err == STATUS_INVALID_INPUT:
                ros_val, ros_st, ros_w = None, STATUS_INVALID_INPUT, "net_income hoặc revenue không hợp lệ"
            elif rev is not None and rev < 0:
                ros_val, ros_st, ros_w = None, STATUS_INVALID_INPUT, f"revenue âm bất thường ({rev:g})"
            else:
                ros_val, ros_st, ros_w = safe_divide(
                    ni,
                    rev,
                    require_positive_denom=True,
                    allow_negative_num=True,
                    num_name="net_income",
                    denom_name="revenue",
                )

            # 2. ATO = revenue / avg_assets
            if rev_err == STATUS_INVALID_INPUT or aa_st == STATUS_INVALID_INPUT:
                ato_val, ato_st, ato_w = None, STATUS_INVALID_INPUT, aa_w or "revenue hoặc tài sản không hợp lệ"
            elif rev is not None and rev < 0:
                ato_val, ato_st, ato_w = None, STATUS_INVALID_INPUT, f"revenue âm bất thường ({rev:g})"
            elif aa_st != STATUS_OK:
                ato_val, ato_st, ato_w = None, aa_st, aa_w
            else:
                ato_val, ato_st, ato_w = safe_divide(
                    rev,
                    avg_assets,
                    require_positive_denom=True,
                    allow_negative_num=False,
                    num_name="revenue",
                    denom_name="avg_assets",
                )

            # 3. EM = avg_assets / avg_equity
            if aa_st == STATUS_INVALID_INPUT or ae_st == STATUS_INVALID_INPUT:
                em_val, em_st, em_w = None, STATUS_INVALID_INPUT, join_warnings(aa_w, ae_w)
            elif aa_st != STATUS_OK:
                em_val, em_st, em_w = None, aa_st, aa_w
            elif ae_st != STATUS_OK:
                em_val, em_st, em_w = None, ae_st, ae_w
            else:
                em_val, em_st, em_w = safe_divide(
                    avg_assets,
                    avg_equity,
                    require_positive_denom=True,
                    allow_negative_num=False,
                    num_name="avg_assets",
                    denom_name="avg_equity",
                )

            emit("EM", em_val, "times", em_st, em_w, method="direct")

            # Tính ROE trực tiếp để kiểm tra chéo với ROE_DUPONT
            if ni_err == STATUS_INVALID_INPUT or ae_st == STATUS_INVALID_INPUT:
                roe_direct_val, roe_direct_st = None, STATUS_INVALID_INPUT
            elif ae_st != STATUS_OK:
                roe_direct_val, roe_direct_st = None, ae_st
            else:
                roe_direct_val, roe_direct_st, _ = safe_divide(
                    ni,
                    avg_equity,
                    require_positive_denom=True,
                    allow_negative_num=True,
                    num_name="net_income",
                    denom_name="avg_equity",
                )

            # 4. ROE_DUPONT = ROS * ATO * EM
            if ros_st == STATUS_OK and ato_st == STATUS_OK and em_st == STATUS_OK:
                roe_dupont = float(ros_val) * float(ato_val) * float(em_val)
                reconcile_warn: Optional[str] = None
                if roe_direct_st == STATUS_OK and roe_direct_val is not None:
                    diff = abs(roe_dupont - float(roe_direct_val))
                    if diff > float(reconcile_tol):
                        reconcile_warn = (
                            f"Chênh lệch kiểm tra chéo ROE_DUPONT ({roe_dupont:.6f}) "
                            f"và ROE trực tiếp ({roe_direct_val:.6f}): |delta|={diff:.2e}"
                        )
                emit("ROE_DUPONT", roe_dupont, "ratio", STATUS_OK, reconcile_warn, method="dupont_3_factor")
            else:
                err_st, err_w = _first_component_error(
                    [("ROS", ros_st, ros_w), ("ATO", ato_st, ato_w), ("EM", em_st, em_w)]
                )
                emit("ROE_DUPONT", None, "ratio", err_st, err_w, method="dupont_3_factor")

    return pd.DataFrame(ratio_rows, columns=RATIO_RESULTS_COLUMNS)
