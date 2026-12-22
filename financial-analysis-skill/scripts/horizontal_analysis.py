"""Phân tích báo cáo tài chính theo chiều ngang (Horizontal Analysis — IS61A).

Triển khai đúng đặc tả tại:
- references/horizontal_analysis.md
- references/financial_formulas.md (Mục B.10)
- references/data_dictionary.md (schema 15 cột Ratio_Results)

Công thức chuẩn cho mỗi khoản mục tiền tệ X hợp lệ:
1. horizontal_change_{X} = X_t - X_prev            (unit = "money", chuẩn VND)
2. horizontal_growth_{X} = (X_t - X_prev) / X_prev (unit = "ratio", thập phân)
3. trend_index_{X}       = X_t / X_base * 100      (unit = "index", gốc = 100)

Giao diện chuẩn (DataFrame-first, đồng bộ với scripts/validate_data.py):
- Đầu vào: `financials_df` (pandas.DataFrame từ ValidationResult.sheets["Financials"] hoặc tương đương).
- Đầu ra: `pandas.DataFrame` đúng 15 cột `Ratio_Results`, không ghi đè dữ liệu gốc.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

RATIO_RESULT_COLUMNS: List[str] = [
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

DEFAULT_HORIZONTAL_ITEMS: List[str] = [
    # Báo cáo kết quả kinh doanh
    "revenue",
    "cogs",
    "gross_profit",
    "ebit",
    "net_income",
    # Bảng cân đối kế toán
    "assets_end",
    "current_assets",
    "net_ppe_end",
    "total_liabilities",
    "total_debt",
    "equity_end",
    # Báo cáo lưu chuyển tiền tệ & thuyết minh
    "operating_cash_flow",
    "investing_cash_flow",
    "financing_cash_flow",
    "capex",
]

VALID_UNITS = {1, 1000, 1_000_000, 1_000_000_000}
VND_PER_DISPLAY_UNIT = 1_000_000  # 1 triệu VND = 1.000.000 VND


def _is_blank(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    try:
        if pd.isna(val):
            return True
    except (TypeError, ValueError):
        pass
    if isinstance(val, str) and val.strip() == "":
        return True
    return False


def _parse_finite_float(val: Any) -> Tuple[Optional[float], str]:
    """Trả về (giá trị thực hữu hạn hoặc None, trạng thái 'ok' | 'missing_input' | 'invalid_input')."""
    if _is_blank(val):
        return None, "missing_input"
    if isinstance(val, bool):
        return None, "invalid_input"
    if isinstance(val, (int, float, np.number)):
        fval = float(val)
        return (fval, "ok") if math.isfinite(fval) else (None, "invalid_input")
    if isinstance(val, str):
        cleaned = val.strip().replace(",", "")
        try:
            fval = float(cleaned)
        except ValueError:
            return None, "invalid_input"
        return (fval, "ok") if math.isfinite(fval) else (None, "invalid_input")
    return None, "invalid_input"


def _resolve_unit_multiplier(row: pd.Series) -> Tuple[Optional[float], str, str]:
    """Xác định hệ số nhân đơn vị đúng một lần (tránh nhân lặp với validate_data.py)."""
    already_norm = row.get("_unit_normalized", False)
    if isinstance(already_norm, bool) and already_norm:
        return 1.0, "ok", ""
    if str(already_norm).strip().lower() == "true":
        return 1.0, "ok", ""

    raw_u = row.get("unit", 1)
    if _is_blank(raw_u):
        return None, "not_comparable", "Thiếu hệ số đơn vị (unit) chưa chuẩn hóa"
    u_val, u_st = _parse_finite_float(raw_u)
    if u_st != "ok" or u_val is None or not float(u_val).is_integer() or int(u_val) not in VALID_UNITS:
        return None, "invalid_input", f"Hệ số đơn vị (unit={raw_u!r}) không hợp lệ"
    return float(int(u_val)), "ok", ""


def _get_norm_currency(row: pd.Series) -> str:
    raw = row.get("currency", "")
    return "" if _is_blank(raw) else str(raw).strip().upper()


def _get_norm_scope(row: pd.Series) -> str:
    raw = row.get("statement_scope", "")
    return "" if _is_blank(raw) else str(raw).strip().lower()


def _check_period_is_full_year(row: pd.Series) -> Tuple[bool, str]:
    if "period_months" in row.index and not _is_blank(row.get("period_months")):
        pm, st = _parse_finite_float(row.get("period_months"))
        if st != "ok" or pm is None or pm != 12:
            return False, f"Kỳ báo cáo không đủ 12 tháng (period_months={row.get('period_months')!r})"
    return True, ""


def _convert_to_vnd_if_possible(
    val_base_curr: float,
    currency: str,
    company_id: str,
    year: int,
    fx_rates: Optional[Dict[Tuple[str, int], float]],
) -> Tuple[Optional[float], bool, str]:
    """Quy đổi giá trị từ đồng tiền gốc sang VND nếu có tỷ giá xác minh."""
    if currency in ("", "VND"):
        return val_base_curr, True, ""
    if fx_rates:
        rate = fx_rates.get((company_id, year))
        if rate is None:
            rate = fx_rates.get((currency, year))
        if rate is not None:
            r_val, r_st = _parse_finite_float(rate)
            if r_st == "ok" and r_val is not None and r_val > 0:
                return val_base_curr * r_val, True, f"fx_rate({currency}->VND)={r_val}"
    return None, False, f"Dữ liệu bằng {currency} thiếu tỷ giá xác minh để quy đổi sang VND"


def _make_result_row(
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
        "year": int(year),
        "industry_icb_l3": industry_icb_l3,
        "metric": metric,
        "value": np.nan if value is None else float(value),
        "unit": unit,
        "industry_median": np.nan,
        "industry_q1": np.nan,
        "industry_q3": np.nan,
        "peer_count": pd.NA,
        "peer_set_id": "",
        "gap": np.nan,
        "status": status,
        "warning": warning,
        "source": source,
    }


def _check_pair_comparability(
    row_t: pd.Series,
    row_ref: pd.Series,
    ref_label: str,
) -> Tuple[bool, str]:
    """Kiểm tra cùng phạm vi BCTC, kỳ đủ 12 tháng và đồng tiền giữa hai kỳ."""
    ok_t, msg_t = _check_period_is_full_year(row_t)
    if not ok_t:
        return False, msg_t
    ok_r, msg_r = _check_period_is_full_year(row_ref)
    if not ok_r:
        return False, f"Kỳ {ref_label}: {msg_r}"

    scope_t = _get_norm_scope(row_t)
    scope_r = _get_norm_scope(row_ref)
    if scope_t and scope_r and scope_t != scope_r:
        return False, f"Khác phạm vi BCTC giữa năm hiện tại ({scope_t}) và kỳ {ref_label} ({scope_r})"
    if bool(scope_t) != bool(scope_r):
        return False, f"Thiếu xác nhận phạm vi BCTC ở một trong hai kỳ ({scope_t or 'blank'} vs {scope_r or 'blank'})"

    curr_t = _get_norm_currency(row_t)
    curr_r = _get_norm_currency(row_ref)
    if curr_t and curr_r and curr_t != curr_r:
        return False, f"Khác đồng tiền giữa năm hiện tại ({curr_t}) và kỳ {ref_label} ({curr_r})"
    if bool(curr_t) != bool(curr_r):
        return False, f"Thiếu đồng tiền ở một trong hai kỳ ({curr_t or 'blank'} vs {curr_r or 'blank'})"

    return True, ""


def _extract_scaled_value(row: pd.Series, item: str) -> Tuple[Optional[float], str, str]:
    """Đọc giá trị khoản mục X và chuẩn hóa theo unit đúng một lần."""
    if item not in row.index:
        return None, "missing_input", f"Thiếu cột {item} trong Financials"
    raw_val = row.get(item)
    val, st = _parse_finite_float(raw_val)
    if st == "missing_input":
        return None, "missing_input", f"Thiếu dữ liệu {item}"
    if st == "invalid_input" or val is None:
        return None, "invalid_input", f"Giá trị không hợp lệ ở {item}: {raw_val!r}"

    mult, u_st, u_msg = _resolve_unit_multiplier(row)
    if u_st != "ok" or mult is None:
        return None, u_st, u_msg

    return val * mult, "ok", ""


def run_horizontal_analysis(
    financials_df: pd.DataFrame,
    items: Optional[Sequence[str]] = None,
    *,
    base_year: int = 2021,
    analysis_years: Optional[Sequence[int]] = None,
    include_base_year_row: bool = True,
    fx_rates: Optional[Dict[Tuple[str, int], float]] = None,
    require_vnd_for_money: bool = True,
) -> pd.DataFrame:
    """Chạy phân tích báo cáo tài chính theo chiều ngang cho toàn bộ doanh nghiệp trong `financials_df`.

    Tham số:
    - financials_df: DataFrame chuẩn hóa từ `validate_data.py` (hoặc tương đương).
    - items: danh sách khoản mục tiền tệ cần phân tích (mặc định 15 khoản mục chuẩn).
    - base_year: năm gốc cố định cho `trend_index` (mặc định `2021`).
    - analysis_years: danh sách năm xuất kết quả (mặc định mọi năm >= `base_year` có trong dữ liệu).
    - include_base_year_row: True để xuất cả năm gốc (`trend_index = 100` nếu X_base > 0).
    - fx_rates: từ điển tỷ giá có nguồn xác minh `{(company_id_or_currency, year): rate_to_vnd}`.
    - require_vnd_for_money: True (mặc định theo Mục 8) — `horizontal_change` lưu theo VND; nếu ngoại tệ
      chưa có tỷ giá xác minh thì trả `not_comparable` kèm cảnh báo giá trị theo đồng tiền gốc.

    Trả về:
    - DataFrame kết quả đúng 15 cột `Ratio_Results` (khóa duy nhất `company_id + year + metric`).
    """
    if financials_df is None or financials_df.empty:
        return pd.DataFrame(columns=RATIO_RESULT_COLUMNS)

    df = financials_df.copy()
    target_items = list(items) if items is not None else list(DEFAULT_HORIZONTAL_ITEMS)

    df["_cid"] = df["company_id"].apply(lambda x: "" if _is_blank(x) else str(x).strip().upper())
    df["_yr"] = df["year"].apply(lambda x: int(float(x)) if _parse_finite_float(x)[0] is not None else None)
    df = df[(df["_cid"] != "") & (df["_yr"].notna())].copy()
    df["_yr"] = df["_yr"].astype(int)

    dup_keys = set(
        df[df.duplicated(subset=["_cid", "_yr"], keep=False)][["_cid", "_yr"]].itertuples(index=False, name=None)
    )
    df_dedup = df.drop_duplicates(subset=["_cid", "_yr"], keep="first").sort_values(["_cid", "_yr"])

    row_index: Dict[Tuple[str, int], pd.Series] = {}
    years_by_company: Dict[str, List[int]] = {}
    for _, row in df_dedup.iterrows():
        cid = str(row["_cid"])
        yr = int(row["_yr"])
        row_index[(cid, yr)] = row
        years_by_company.setdefault(cid, []).append(yr)

    results: List[Dict[str, Any]] = []

    for cid in sorted(years_by_company.keys()):
        avail_years = sorted(years_by_company[cid])
        if analysis_years is not None:
            eval_years = sorted(y for y in analysis_years if (cid, y) in row_index)
        else:
            eval_years = [y for y in avail_years if y > base_year or (include_base_year_row and y == base_year)]

        row_base = row_index.get((cid, base_year))

        for yr in eval_years:
            row_t = row_index[(cid, yr)]
            row_prev = row_index.get((cid, yr - 1))

            icb = "" if _is_blank(row_t.get("industry_icb_l3")) else str(row_t.get("industry_icb_l3")).strip()
            src_raw = "" if _is_blank(row_t.get("source")) else str(row_t.get("source")).strip()
            scope_t = _get_norm_scope(row_t)
            curr_t = _get_norm_currency(row_t)
            dup_warn = f"Phát hiện trùng khóa ({cid}, {yr}); chỉ dùng bản ghi đầu tiên" if (cid, yr) in dup_keys else ""

            def _build_source(extra: str) -> str:
                parts = [p for p in [src_raw, f"scope={scope_t}" if scope_t else "", extra] if p]
                return "; ".join(parts)

            for item in target_items:
                val_t, st_t, msg_t = _extract_scaled_value(row_t, item)

                # --- 1 & 2. horizontal_change_{item} và horizontal_growth_{item} (so với yr - 1) ---
                m_change = f"horizontal_change_{item}"
                m_growth = f"horizontal_growth_{item}"
                src_yoy_change = _build_source(
                    f"prev_year={yr - 1}; vnd_per_display_unit={VND_PER_DISPLAY_UNIT}"
                )
                src_yoy_growth = _build_source(f"prev_year={yr - 1}")

                if row_prev is None:
                    miss_msg = f"Thiếu dữ liệu năm liền trước ({yr - 1}) cho {cid}"
                    if dup_warn:
                        miss_msg = f"{dup_warn}; {miss_msg}"
                    results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "missing_input", miss_msg, src_yoy_change))
                    results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "missing_input", miss_msg, src_yoy_growth))
                else:
                    val_p, st_p, msg_p = _extract_scaled_value(row_prev, item)

                    if st_t == "missing_input" or st_p == "missing_input":
                        w = "; ".join(
                            p for p in [
                                dup_warn,
                                msg_t if st_t == "missing_input" else "",
                                f"Kỳ {yr-1}: {msg_p}" if st_p == "missing_input" else "",
                            ] if p
                        )
                        results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "missing_input", w, src_yoy_change))
                        results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "missing_input", w, src_yoy_growth))
                    else:
                        comp_ok, comp_msg = _check_pair_comparability(row_t, row_prev, str(yr - 1))
                        if not comp_ok or st_t == "not_comparable" or st_p == "not_comparable":
                            w = "; ".join(
                                p for p in [
                                    dup_warn,
                                    comp_msg,
                                    msg_t if st_t == "not_comparable" else "",
                                    msg_p if st_p == "not_comparable" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "not_comparable", w, src_yoy_change))
                            results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "not_comparable", w, src_yoy_growth))
                        elif st_t == "invalid_input" or st_p == "invalid_input" or val_t is None or val_p is None:
                            w = "; ".join(
                                p for p in [
                                    dup_warn,
                                    msg_t if st_t == "invalid_input" else "",
                                    f"Kỳ {yr-1}: {msg_p}" if st_p == "invalid_input" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "invalid_input", w, src_yoy_change))
                            results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "invalid_input", w, src_yoy_growth))
                        else:
                            diff_native = val_t - val_p
                            if require_vnd_for_money:
                                v_t_vnd, ok_t_vnd, note_t = _convert_to_vnd_if_possible(val_t, curr_t, cid, yr, fx_rates)
                                v_p_vnd, ok_p_vnd, note_p = _convert_to_vnd_if_possible(val_p, curr_t, cid, yr - 1, fx_rates)
                                if ok_t_vnd and ok_p_vnd and v_t_vnd is not None and v_p_vnd is not None:
                                    w_c = "; ".join(p for p in [dup_warn, note_t, note_p] if p)
                                    results.append(_make_result_row(cid, yr, icb, m_change, v_t_vnd - v_p_vnd, "money", "ok", w_c, src_yoy_change))
                                else:
                                    w_c = "; ".join(
                                        p for p in [
                                            dup_warn,
                                            f"Chưa quy đổi sang VND ({curr_t} thiếu tỷ giá xác minh); chênh lệch theo đồng tiền gốc = {diff_native:,.2f} {curr_t}",
                                        ] if p
                                    )
                                    results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "not_comparable", w_c, src_yoy_change))
                            else:
                                results.append(_make_result_row(cid, yr, icb, m_change, diff_native, "money", "ok", dup_warn, src_yoy_change))

                            if val_p == 0:
                                w_g = "; ".join(
                                    p for p in [dup_warn, f"Giá trị kỳ trước ({yr - 1}) của {item} bằng 0; xem chênh lệch tuyệt đối"] if p
                                )
                                results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "zero_denominator", w_g, src_yoy_growth))
                            elif val_p < 0:
                                w_g = "; ".join(
                                    p for p in [dup_warn, f"Giá trị kỳ trước ({yr - 1}) của {item} âm ({val_p:,.2f}); không tính tỷ lệ %, xem chênh lệch tuyệt đối"] if p
                                )
                                results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "invalid_denominator", w_g, src_yoy_growth))
                            else:
                                g_val = diff_native / val_p
                                results.append(_make_result_row(cid, yr, icb, m_growth, g_val, "ratio", "ok", dup_warn, src_yoy_growth))

                # --- 3. trend_index_{item} (so với base_year cố định) ---
                m_trend = f"trend_index_{item}"
                src_trend = _build_source(f"base_year={base_year}")

                if row_base is None:
                    w_b = "; ".join(p for p in [dup_warn, f"Thiếu dữ liệu năm gốc ({base_year}) cho {cid}"] if p)
                    results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "missing_input", w_b, src_trend))
                else:
                    val_b, st_b, msg_b = _extract_scaled_value(row_base, item)
                    if st_t == "missing_input" or st_b == "missing_input":
                        w = "; ".join(
                            p for p in [
                                dup_warn,
                                msg_t if st_t == "missing_input" else "",
                                f"Năm gốc {base_year}: {msg_b}" if st_b == "missing_input" else "",
                            ] if p
                        )
                        results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "missing_input", w, src_trend))
                    else:
                        comp_ok, comp_msg = _check_pair_comparability(row_t, row_base, f"gốc {base_year}")
                        if not comp_ok or st_t == "not_comparable" or st_b == "not_comparable":
                            w = "; ".join(
                                p for p in [
                                    dup_warn,
                                    comp_msg,
                                    msg_t if st_t == "not_comparable" else "",
                                    msg_b if st_b == "not_comparable" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "not_comparable", w, src_trend))
                        elif st_t == "invalid_input" or st_b == "invalid_input" or val_t is None or val_b is None:
                            w = "; ".join(
                                p for p in [
                                    dup_warn,
                                    msg_t if st_t == "invalid_input" else "",
                                    f"Năm gốc {base_year}: {msg_b}" if st_b == "invalid_input" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "invalid_input", w, src_trend))
                        elif val_b == 0:
                            w = "; ".join(p for p in [dup_warn, f"Giá trị năm gốc ({base_year}) của {item} bằng 0"] if p)
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "zero_denominator", w, src_trend))
                        elif val_b < 0:
                            w = "; ".join(p for p in [dup_warn, f"Giá trị năm gốc ({base_year}) của {item} âm ({val_b:,.2f})"] if p)
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "invalid_denominator", w, src_trend))
                        else:
                            idx_val = (val_t / val_b) * 100.0
                            results.append(_make_result_row(cid, yr, icb, m_trend, idx_val, "index", "ok", dup_warn, src_trend))

    return pd.DataFrame(results, columns=RATIO_RESULT_COLUMNS)


def build_horizontal_summary_table(
    horizontal_results_df: pd.DataFrame,
    financials_df: pd.DataFrame,
    company_id: str,
    items: Optional[Sequence[str]] = None,
    years: Sequence[int] = (2021, 2022, 2023, 2024, 2025),
    display_divisor: float = 1_000_000_000.0,
) -> pd.DataFrame:
    """Tạo bảng tổng hợp khoản mục × năm (giá trị gốc, chênh lệch, YoY %, chỉ số xu hướng)
    phục vụ báo cáo và biểu đồ đường (giữ NaN tại năm thiếu, không nối giả bằng 0).
    """
    cid = str(company_id).strip().upper()
    target_items = list(items) if items is not None else list(DEFAULT_HORIZONTAL_ITEMS)

    fin_c = financials_df.copy()
    fin_c["_cid"] = fin_c["company_id"].astype(str).str.strip().str.upper()
    fin_c = fin_c[fin_c["_cid"] == cid]

    res_c = horizontal_results_df[horizontal_results_df["company_id"].astype(str).str.strip().str.upper() == cid]
    res_lookup = {
        (int(r["year"]), str(r["metric"])): (r["value"], r["status"])
        for _, r in res_c.iterrows()
    }

    rows: List[Dict[str, Any]] = []
    for item in target_items:
        raw_row: Dict[str, Any] = {"item": item, "measure": "raw_display"}
        chg_row: Dict[str, Any] = {"item": item, "measure": "horizontal_change_display"}
        grw_row: Dict[str, Any] = {"item": item, "measure": "horizontal_growth_ratio"}
        idx_row: Dict[str, Any] = {"item": item, "measure": "trend_index"}

        for yr in years:
            sub = fin_c[fin_c["year"] == yr]
            if not sub.empty:
                v, st, _ = _extract_scaled_value(sub.iloc[0], item)
                raw_row[str(yr)] = (v / display_divisor) if (st == "ok" and v is not None) else np.nan
            else:
                raw_row[str(yr)] = np.nan

            cv, cst = res_lookup.get((yr, f"horizontal_change_{item}"), (np.nan, "missing_input"))
            chg_row[str(yr)] = (float(cv) / display_divisor) if (cst == "ok" and pd.notna(cv)) else np.nan

            gv, gst = res_lookup.get((yr, f"horizontal_growth_{item}"), (np.nan, "missing_input"))
            grw_row[str(yr)] = float(gv) if (gst == "ok" and pd.notna(gv)) else np.nan

            iv, ist = res_lookup.get((yr, f"trend_index_{item}"), (np.nan, "missing_input"))
            idx_row[str(yr)] = float(iv) if (ist == "ok" and pd.notna(iv)) else np.nan

        rows.extend([raw_row, chg_row, grw_row, idx_row])

    return pd.DataFrame(rows)


if __name__ == "__main__":
    sim_df = pd.DataFrame([
        {"company_id": "SIM_HOR_FULL", "year": 2021, "industry_icb_l3": "DEMO", "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "SIM", "revenue": 800},
        {"company_id": "SIM_HOR_FULL", "year": 2024, "industry_icb_l3": "DEMO", "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "SIM", "revenue": 1000, "assets_end": 1400, "operating_cash_flow": 150},
        {"company_id": "SIM_HOR_FULL", "year": 2025, "industry_icb_l3": "DEMO", "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "SIM", "revenue": 1200, "assets_end": 1600, "operating_cash_flow": 180},
    ])
    out = run_horizontal_analysis(sim_df, items=["revenue", "assets_end", "operating_cash_flow"], base_year=2021)
    print(out[out["year"] == 2025][["company_id", "year", "metric", "value", "unit", "status"]].to_string(index=False))
