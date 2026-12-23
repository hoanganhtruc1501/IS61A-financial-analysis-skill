"""
financial-analysis-skill/scripts/cash_flow_analysis.py

Tính 5 mã chỉ tiêu Nhóm 6 (ocf_margin, ocf_to_net_income, ocf_to_debt, FCF,
capex_to_revenue) + đối chiếu CFO/CFI/CFF và biến động số dư tiền.
Đồng bộ giai đoạn mặc định 2021–2025 và metadata truy vết benchmark (15 cột).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

try:
    from scripts.financial_ratios import (
        ANNUAL_FLOW_METRICS,
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_INPUT,
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        build_traceable_source,
        extract_validation_inputs,
        get_row_money_scale_to_vnd,
        is_benchmark_eligible,
        is_blank,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        parse_numeric_strict,
        read_field,
        resolve_fx_rate_to_vnd,
        resolve_target_years,
        safe_divide,
    )
except ImportError:
    from financial_ratios import (  # type: ignore[no-redef]
        ANNUAL_FLOW_METRICS,
        FINANCIAL_MONETARY_COLUMNS,
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_INPUT,
        STATUS_MISSING,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        build_traceable_source,
        extract_validation_inputs,
        get_row_money_scale_to_vnd,
        is_benchmark_eligible,
        is_blank,
        join_warnings,
        make_result_row,
        normalize_monetary_units,
        parse_numeric_strict,
        read_field,
        resolve_fx_rate_to_vnd,
        resolve_target_years,
        safe_divide,
    )


def analyze_cash_flow(
    financials_df: Optional[pd.DataFrame] = None,
    *,
    validation_result: Optional[Any] = None,
    validation_issues: Optional[Any] = None,
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    target_years: Optional[Sequence[int]] = None,
    include_all_years: bool = False,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
    recon_rel_tol: float = 1e-4,
    recon_abs_tol: float = 1e-6,
) -> Dict[str, pd.DataFrame]:
    fin_df, _, vctx = extract_validation_inputs(
        financials_df, None, validation_result, validation_issues
    )

    if fin_df.empty:
        return {
            "ratios": pd.DataFrame(columns=RATIO_RESULTS_COLUMNS),
            "summary": pd.DataFrame(),
        }

    fin_df, unit_errs = normalize_monetary_units(
        fin_df, FINANCIAL_MONETARY_COLUMNS, apply_unit_multiplier=apply_unit_multiplier
    )

    target_year_set = resolve_target_years(target_years, include_all_years=include_all_years)
    ratio_rows: List[Dict[str, Any]] = []
    summary_rows: List[Dict[str, Any]] = []
    seen_keys = set()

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
        if (cid, year) in seen_keys:
            raise ValueError(f"Trùng khóa (company_id, year) trong Financials: ({cid}, {year})")
        seen_keys.add((cid, year))

        if target_year_set is not None and year not in target_year_set:
            continue

        row_key = f"{cid}-{year}"
        icb = row.get("industry_icb_l3")
        src = row.get("source")
        scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
        currency = "" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()
        period_issue_msg = vctx.has_non_annual_period_issue("Financials", row_key, row, year=year)
        row_codes = vctx.get_row_issue_codes("Financials", row_key, cid)

        unit_block_status = unit_errs.get(idx)
        if unit_block_status is None:
            if "INVALID_UNIT" in row_codes:
                unit_block_status = STATUS_INVALID_INPUT
            elif "MISSING_UNIT" in row_codes:
                unit_block_status = STATUS_MISSING

        def rf(col: str):
            return read_field(row, col, vctx, "Financials", row_key)

        rev, rev_err = rf("revenue")
        ni, ni_err = rf("net_income")
        ocf, ocf_err = rf("operating_cash_flow")
        icf, icf_err = rf("investing_cash_flow")
        fcf_fin, fcf_fin_err = rf("financing_cash_flow")
        capex, capex_err = rf("capex")
        ncf, ncf_err = rf("net_cash_flow")
        cash_begin, cb_err = rf("cash_begin")
        cash_end, ce_err = rf("cash_end")
        cash_bs, cash_bs_err = rf("cash")
        fx_cash, fx_cash_err = rf("fx_effect_on_cash")
        total_debt, td_err = rf("total_debt")

        td_derived = False
        if total_debt is None and td_err != STATUS_INVALID_INPUT:
            st_d, st_err = rf("short_term_debt")
            lt_d, lt_err = rf("long_term_debt")
            if st_err == STATUS_INVALID_INPUT or lt_err == STATUS_INVALID_INPUT:
                td_err = STATUS_INVALID_INPUT
            elif st_d is not None and lt_d is not None:
                if st_d < 0 or lt_d < 0:
                    td_err = STATUS_INVALID_INPUT
                else:
                    total_debt = st_d + lt_d
                    td_err = None
                    td_derived = True

        def emit(
            metric: str,
            val: Optional[float],
            unit: str,
            status: str,
            warn: Optional[str] = None,
            *,
            method: str = "cash_flow",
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

        # 1. ocf_margin
        if ocf_err == STATUS_INVALID_INPUT or rev_err == STATUS_INVALID_INPUT:
            emit("ocf_margin", None, "ratio", STATUS_INVALID_INPUT, "operating_cash_flow hoặc revenue không hợp lệ")
        elif rev is not None and rev < 0:
            emit("ocf_margin", None, "ratio", STATUS_INVALID_INPUT, f"revenue âm bất thường ({rev:g})")
        else:
            v, st, w = safe_divide(
                ocf,
                rev,
                require_positive_denom=True,
                allow_negative_num=True,
                num_name="operating_cash_flow",
                denom_name="revenue",
            )
            emit("ocf_margin", v, "ratio", st, w)

        # 2. ocf_to_net_income
        if ocf_err == STATUS_INVALID_INPUT or ni_err == STATUS_INVALID_INPUT:
            emit("ocf_to_net_income", None, "times", STATUS_INVALID_INPUT, "operating_cash_flow hoặc net_income không hợp lệ")
        else:
            v, st, w = safe_divide(
                ocf,
                ni,
                require_positive_denom=True,
                allow_negative_num=True,
                num_name="operating_cash_flow",
                denom_name="net_income",
            )
            emit("ocf_to_net_income", v, "times", st, w)

        # 3. ocf_to_debt
        otd_method = "cash_flow_derived_debt" if td_derived else "cash_flow"
        if ocf_err == STATUS_INVALID_INPUT or td_err == STATUS_INVALID_INPUT:
            emit("ocf_to_debt", None, "ratio", STATUS_INVALID_INPUT, "operating_cash_flow hoặc total_debt không hợp lệ", method=otd_method)
        elif total_debt is not None and total_debt < 0:
            emit("ocf_to_debt", None, "ratio", STATUS_INVALID_INPUT, f"total_debt âm bất thường ({total_debt:g})", method=otd_method)
        else:
            v, st, w = safe_divide(
                ocf,
                total_debt,
                require_positive_denom=True,
                allow_negative_num=True,
                num_name="operating_cash_flow",
                denom_name="total_debt",
            )
            emit("ocf_to_debt", v, "ratio", st, w, method=otd_method)

        # 4. FCF
        fcf_original: Optional[float] = None
        fcf_ratio_val: Optional[float] = None
        fcf_st = STATUS_OK
        fcf_w: Optional[str] = None
        fcf_method = "cash_flow"

        if ocf_err == STATUS_INVALID_INPUT or capex_err == STATUS_INVALID_INPUT:
            fcf_st, fcf_w = STATUS_INVALID_INPUT, "operating_cash_flow hoặc capex không hợp lệ"
        elif capex is not None and capex < 0:
            fcf_st, fcf_w = (
                STATUS_INVALID_INPUT,
                f"capex âm ({capex:g}) vi phạm quy ước dấu dương trong Data Dictionary (status: invalid_input); không tự đảo dấu",
            )
        elif ocf is None or capex is None:
            fcf_st, fcf_w = STATUS_MISSING, "Thiếu operating_cash_flow hoặc capex (không tự gán capex = 0)"
        elif unit_block_status is not None:
            fcf_st, fcf_w = unit_block_status, "Thiếu hoặc sai đơn vị (unit) cho FCF"
        elif not currency:
            fcf_original = float(ocf) - float(capex)
            fcf_st, fcf_w = STATUS_MISSING, "Thiếu currency để xác minh đơn vị FCF"
        else:
            fcf_original = float(ocf) - float(capex)
            money_scale, scale_err = get_row_money_scale_to_vnd(row, money_unit_to_vnd)
            if scale_err is not None or money_scale is None:
                fcf_st, fcf_w = scale_err or STATUS_MISSING, "Thiếu/sai đơn vị (unit) cho FCF"
            elif currency == "VND":
                fcf_ratio_val = fcf_original * money_scale
                fcf_st = STATUS_OK
            else:
                fx_rate, fx_err = resolve_fx_rate_to_vnd(row, currency, year, fx_rates_to_vnd)
                if fx_err == "invalid":
                    fcf_st, fcf_w = STATUS_INVALID_INPUT, f"Tỷ giá quy đổi {currency}->VND không hợp lệ"
                elif fx_rate is None:
                    fcf_st = STATUS_NOT_COMPARABLE
                    fcf_w = (
                        f"FCF gốc = {fcf_original:g} {currency} nhưng chưa có tỷ giá xác minh quy đổi sang VND; "
                        f"đặt N/A (not_comparable) trong Ratio_Results để không trộn đơn vị benchmark"
                    )
                else:
                    fcf_ratio_val = fcf_original * money_scale * fx_rate
                    fcf_st = STATUS_OK
                    fcf_method = "cash_flow_fx_converted"
                    fcf_w = f"Đã quy đổi FCF từ {fcf_original:g} {currency} sang VND theo tỷ giá xác minh {fx_rate:g}"

        emit("FCF", fcf_ratio_val, "VND", fcf_st, fcf_w, method=fcf_method)

        # 5. capex_to_revenue
        if capex_err == STATUS_INVALID_INPUT or rev_err == STATUS_INVALID_INPUT:
            emit("capex_to_revenue", None, "ratio", STATUS_INVALID_INPUT, "capex hoặc revenue không hợp lệ")
        elif capex is not None and capex < 0:
            emit(
                "capex_to_revenue",
                None,
                "ratio",
                STATUS_INVALID_INPUT,
                f"capex âm ({capex:g}) vi phạm quy ước dấu dương trong Data Dictionary (status: invalid_input)",
            )
        elif rev is not None and rev < 0:
            emit("capex_to_revenue", None, "ratio", STATUS_INVALID_INPUT, f"revenue âm bất thường ({rev:g})")
        else:
            v, st, w = safe_divide(
                capex,
                rev,
                require_positive_denom=True,
                allow_negative_num=False,
                num_name="capex",
                denom_name="revenue",
            )
            emit("capex_to_revenue", v, "ratio", st, w)

        # Đối chiếu NCF và số dư tiền
        ncf_reconciled: Optional[bool] = None
        ncf_diff: Optional[float] = None
        if ncf is not None and ocf is not None and icf is not None and fcf_fin is not None:
            expected_ncf = ocf + icf + fcf_fin
            ncf_diff = ncf - expected_ncf
            tol = max(recon_abs_tol, recon_rel_tol * max(abs(ncf), abs(expected_ncf), abs(ocf)))
            ncf_reconciled = abs(ncf_diff) <= tol

        fx_verified = fx_cash_err is None and fx_cash is not None
        cash_reconciled: Optional[bool] = None
        cash_diff: Optional[float] = None
        cash_recon_status = "insufficient_data"
        cash_recon_warning: Optional[str] = None

        if cash_end is not None and cash_begin is not None and ncf is not None:
            if fx_cash_err == STATUS_INVALID_INPUT:
                cash_reconciled = False
                cash_recon_status = "invalid_fx_input"
                cash_recon_warning = "fx_effect_on_cash không hợp lệ; không thể đối chiếu số dư tiền"
            elif not fx_verified:
                provisional_diff = cash_end - (cash_begin + ncf)
                cash_diff = provisional_diff
                cash_reconciled = False
                cash_recon_status = "unverified_missing_fx"
                cash_recon_warning = (
                    f"Thiếu fx_effect_on_cash (chưa xác minh trong BCTC); không kết luận đối chiếu đầy đủ cash_end "
                    f"(chênh lệch tạm tính nếu giả định fx=0 là {provisional_diff:g})"
                )
            else:
                expected_ce = cash_begin + ncf + float(fx_cash)
                cash_diff = cash_end - expected_ce
                tol = max(recon_abs_tol, recon_rel_tol * max(abs(cash_end), abs(expected_ce)))
                cash_reconciled = abs(cash_diff) <= tol
                cash_recon_status = "reconciled" if cash_reconciled else "mismatch"
                if not cash_reconciled:
                    cash_recon_warning = f"Lệch đối chiếu số dư tiền: cash_end - (cash_begin + NCF + fx) = {cash_diff:g}"

        bs_cash_diff = (cash_bs - cash_end) if (cash_bs is not None and cash_end is not None) else np.nan

        summary_rows.append(
            {
                "company_id": cid,
                "year": year,
                "currency": currency or None,
                "operating_cash_flow": ocf,
                "investing_cash_flow": icf,
                "financing_cash_flow": fcf_fin,
                "capex": capex,
                "fcf_original": fcf_original,
                "fcf_vnd": fcf_ratio_val,
                "fcf_status": fcf_st,
                "net_cash_flow": ncf,
                "ncf_diff": ncf_diff,
                "ncf_reconciled": ncf_reconciled,
                "cash_begin": cash_begin,
                "cash_end": cash_end,
                "fx_effect_on_cash": fx_cash,
                "fx_verified": fx_verified,
                "cash_diff": cash_diff,
                "cash_reconciled": cash_reconciled,
                "cash_reconciliation_status": cash_recon_status,
                "cash_reconciliation_warning": cash_recon_warning,
                "bs_cash_diff": bs_cash_diff,
            }
        )

    return {
        "ratios": pd.DataFrame(ratio_rows, columns=RATIO_RESULTS_COLUMNS),
        "summary": pd.DataFrame(summary_rows),
    }
