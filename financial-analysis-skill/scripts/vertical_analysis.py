"""Phân tích báo cáo tài chính theo chiều dọc / Common-size (Vertical Analysis — IS61A).

Triển khai đúng đặc tả tại:
- references/vertical_analysis.md
- references/financial_formulas.md (Mục B.10)
- references/data_dictionary.md (schema 15 cột Ratio_Results)

Công thức chuẩn:
1. vertical_is_{X_is} = X_is / revenue    (unit = "ratio", thập phân)
2. vertical_bs_{X_bs} = X_bs / assets_end (unit = "ratio", thập phân)

Giao diện chuẩn (DataFrame-first, đồng bộ với scripts/validate_data.py):
- Đầu vào: `financials_df` (pandas.DataFrame từ ValidationResult.sheets["Financials"] hoặc tương đương).
- Đầu ra: `pandas.DataFrame` đúng 15 cột `Ratio_Results`, giữ giá trị âm / >1 hợp lệ, không ghi đè gốc.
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

DEFAULT_VERTICAL_IS_ITEMS: List[str] = [
    "revenue",
    "cogs",
    "gross_profit",
    "ebit",
    "interest_expense",
    "net_income",
]

DEFAULT_VERTICAL_BS_ITEMS: List[str] = [
    "current_assets",
    "non_current_assets",
    "net_ppe_end",
    "cash",
    "inventory_end",
    "total_liabilities",
    "current_liabilities",
    "non_current_liabilities",
    "equity_end",
]

# Định nghĩa quan hệ cha-con để chặn lỗi cộng trùng nhóm lồng nhau khi vẽ biểu đồ 100%
OVERLAPPING_PAIRS: List[Tuple[str, str, str]] = [
    ("current_assets", "cash", "cash nằm trong current_assets"),
    ("current_assets", "inventory_end", "inventory_end nằm trong current_assets"),
    ("non_current_assets", "net_ppe_end", "net_ppe_end nằm trong non_current_assets"),
    ("total_liabilities", "current_liabilities", "current_liabilities nằm trong total_liabilities"),
    ("total_liabilities", "non_current_liabilities", "non_current_liabilities nằm trong total_liabilities"),
    ("total_liabilities", "total_debt", "total_debt nằm trong total_liabilities"),
    ("revenue", "cogs", "cogs là thành phần của revenue"),
    ("revenue", "gross_profit", "gross_profit là thành phần của revenue"),
]

VALID_UNITS = {1, 1000, 1_000_000, 1_000_000_000}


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


def _make_result_row(
    company_id: str,
    year: int,
    industry_icb_l3: str,
    metric: str,
    value: Optional[float],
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
        "unit": "ratio",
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


def validate_non_overlapping_group(items: Sequence[str]) -> Tuple[bool, List[str]]:
    """Kiểm tra danh sách khoản mục có bị chồng lấn tổng và thành phần con không
    trước khi vẽ biểu đồ 100% stacked bar (vertical_analysis.md Mục 3 & 7).
    """
    item_set = set(items)
    conflicts: List[str] = []
    for parent, child, desc in OVERLAPPING_PAIRS:
        if parent in item_set and child in item_set:
            conflicts.append(f"Trùng lặp nhóm lồng nhau ({parent} & {child}): {desc}")
    return len(conflicts) == 0, conflicts


def run_vertical_analysis(
    financials_df: pd.DataFrame,
    is_items: Optional[Sequence[str]] = None,
    bs_items: Optional[Sequence[str]] = None,
    *,
    analysis_years: Optional[Sequence[int]] = None,
) -> pd.DataFrame:
    """Chạy phân tích báo cáo tài chính theo chiều dọc (Common-size) cho `financials_df`.

    Tham số:
    - financials_df: DataFrame chuẩn hóa từ `validate_data.py` (hoặc tương đương).
    - is_items: các khoản mục KQKD chia cho `revenue` (mặc định 6 khoản mục chuẩn).
    - bs_items: các khoản mục BCĐKT chia cho `assets_end` (mặc định 9 khoản mục chuẩn).
    - analysis_years: lọc danh sách năm xuất kết quả (mặc định toàn bộ năm có trong DataFrame).

    Trả về:
    - DataFrame đúng 15 cột `Ratio_Results` (khóa duy nhất `company_id + year + metric`).
    """
    if financials_df is None or financials_df.empty:
        return pd.DataFrame(columns=RATIO_RESULT_COLUMNS)

    df = financials_df.copy()
    target_is = list(is_items) if is_items is not None else list(DEFAULT_VERTICAL_IS_ITEMS)
    target_bs = list(bs_items) if bs_items is not None else list(DEFAULT_VERTICAL_BS_ITEMS)

    df["_cid"] = df["company_id"].apply(lambda x: "" if _is_blank(x) else str(x).strip().upper())
    df["_yr"] = df["year"].apply(lambda x: int(float(x)) if _parse_finite_float(x)[0] is not None else None)
    df = df[(df["_cid"] != "") & (df["_yr"].notna())].copy()
    df["_yr"] = df["_yr"].astype(int)

    if analysis_years is not None:
        yr_set = set(int(y) for y in analysis_years)
        df = df[df["_yr"].isin(yr_set)].copy()

    dup_keys = set(
        df[df.duplicated(subset=["_cid", "_yr"], keep=False)][["_cid", "_yr"]].itertuples(index=False, name=None)
    )
    df_dedup = df.drop_duplicates(subset=["_cid", "_yr"], keep="first").sort_values(["_cid", "_yr"])

    results: List[Dict[str, Any]] = []

    for _, row in df_dedup.iterrows():
        cid = str(row["_cid"])
        yr = int(row["_yr"])
        icb = "" if _is_blank(row.get("industry_icb_l3")) else str(row.get("industry_icb_l3")).strip()
        src_raw = "" if _is_blank(row.get("source")) else str(row.get("source")).strip()
        scope = "" if _is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
        dup_warn = f"Phát hiện trùng khóa ({cid}, {yr}); chỉ dùng bản ghi đầu tiên" if (cid, yr) in dup_keys else ""

        mult, u_st, u_msg = _resolve_unit_multiplier(row)
        not_comp_flag = bool(row.get("not_comparable_flag", False)) if "not_comparable_flag" in row.index else False
        period_months = row.get("period_months", 12) if "period_months" in row.index else 12
        non_std_period = (not _is_blank(period_months)) and (_parse_finite_float(period_months)[0] != 12)

        # Kiểm tra lệch cân đối BCĐKT (không tự sửa số gốc, gắn cảnh báo khi lệch)
        bs_tieout_warn = ""
        if mult is not None and u_st == "ok":
            ae, ae_s = _parse_finite_float(row.get("assets_end")) if "assets_end" in row.index else (None, "missing_input")
            tl, tl_s = _parse_finite_float(row.get("total_liabilities")) if "total_liabilities" in row.index else (None, "missing_input")
            eq, eq_s = _parse_finite_float(row.get("equity_end")) if "equity_end" in row.index else (None, "missing_input")
            if ae_s == "ok" and tl_s == "ok" and eq_s == "ok" and ae is not None and tl is not None and eq is not None:
                diff = (ae - (tl + eq)) * mult
                tol = max(1_000_000.0, 1e-4 * abs(ae * mult))
                if abs(diff) > tol:
                    bs_tieout_warn = f"Lệch cân đối BCĐKT (assets_end - (total_liabilities + equity_end) = {diff:,.0f}); hoãn biểu đồ 100%"

        def _process_group(prefix: str, items_list: List[str], den_col: str, is_income_stmt: bool) -> None:
            den_raw = row.get(den_col) if den_col in row.index else None
            den_val, den_st = _parse_finite_float(den_raw)

            for item in items_list:
                metric = f"{prefix}_{item}"
                src_parts = [
                    p for p in [
                        src_raw,
                        f"scope={scope}" if scope else "",
                        f"base={den_col}",
                        "sign=cost_positive_income_signed" if is_income_stmt else "sign=bs_signed_equity",
                    ] if p
                ]
                src_str = "; ".join(src_parts)

                num_raw = row.get(item) if item in row.index else None
                num_val, num_st = _parse_finite_float(num_raw)

                # Thứ tự ưu tiên: missing_input -> not_comparable -> invalid_input -> denominator -> ok
                if num_st == "missing_input" or den_st == "missing_input":
                    miss_cols = [c for c, s in [(item, num_st), (den_col, den_st)] if s == "missing_input"]
                    w = "; ".join(p for p in [dup_warn, f"Thiếu đầu vào: {', '.join(miss_cols)}"] if p)
                    results.append(_make_result_row(cid, yr, icb, metric, None, "missing_input", w, src_str))
                    continue

                if not_comp_flag or u_st == "not_comparable" or (is_income_stmt and non_std_period):
                    reason = (
                        f"Kỳ báo cáo không đủ 12 tháng (period_months={period_months})"
                        if (is_income_stmt and non_std_period)
                        else (u_msg if u_st == "not_comparable" else "Khác phạm vi BCTC hoặc không so sánh được")
                    )
                    w = "; ".join(p for p in [dup_warn, reason] if p)
                    results.append(_make_result_row(cid, yr, icb, metric, None, "not_comparable", w, src_str))
                    continue

                if u_st == "invalid_input" or num_st == "invalid_input" or den_st == "invalid_input" or num_val is None or den_val is None or mult is None:
                    bad = []
                    if u_st == "invalid_input":
                        bad.append(u_msg)
                    if num_st == "invalid_input":
                        bad.append(f"{item}={num_raw!r}")
                    if den_st == "invalid_input":
                        bad.append(f"{den_col}={den_raw!r}")
                    w = "; ".join(p for p in [dup_warn, f"Dữ liệu không hợp lệ: {', '.join(bad)}"] if p)
                    results.append(_make_result_row(cid, yr, icb, metric, None, "invalid_input", w, src_str))
                    continue

                num_scaled = num_val * mult
                den_scaled = den_val * mult

                if den_scaled == 0:
                    w = "; ".join(p for p in [dup_warn, f"Mẫu số {den_col} bằng 0"] if p)
                    results.append(_make_result_row(cid, yr, icb, metric, None, "zero_denominator", w, src_str))
                    continue

                if den_scaled < 0:
                    w = "; ".join(p for p in [dup_warn, f"Mẫu số {den_col} âm ({den_scaled:,.2f})"] if p)
                    results.append(_make_result_row(cid, yr, icb, metric, None, "invalid_denominator", w, src_str))
                    continue

                ratio_val = num_scaled / den_scaled
                warns = [p for p in [dup_warn] if p]
                if not is_income_stmt and bs_tieout_warn and item in ("total_liabilities", "equity_end", "current_assets", "non_current_assets"):
                    warns.append(bs_tieout_warn)
                if not is_income_stmt and item == "total_liabilities" and ratio_val > 1.0:
                    warns.append("Tỷ trọng tổng nợ > 100% tổng tài sản (kiểm tra VCSH âm; dùng bảng/cột riêng thay vì 100% stacked bar)")
                if not is_income_stmt and item == "equity_end" and ratio_val < 0:
                    warns.append("VCSH âm (tỷ trọng âm hợp lệ; dùng bảng/cột riêng thay vì 100% stacked bar)")

                results.append(_make_result_row(cid, yr, icb, metric, ratio_val, "ok", "; ".join(warns), src_str))

        _process_group("vertical_is", target_is, "revenue", is_income_stmt=True)
        _process_group("vertical_bs", target_bs, "assets_end", is_income_stmt=False)

    return pd.DataFrame(results, columns=RATIO_RESULT_COLUMNS)


def check_common_size_composition(
    financials_df: pd.DataFrame,
    rel_tol: float = 1e-4,
    abs_tol: float = 1_000_000.0,
) -> pd.DataFrame:
    """Kiểm tra tổng cơ cấu 100% và điều kiện vẽ biểu đồ 100% stacked bar cho từng doanh nghiệp-năm.

    Kiểm tra 3 nhóm cấu phần không chồng lấn:
    - BS_CAPITAL_STRUCTURE: total_liabilities + equity_end == assets_end
    - BS_ASSETS_STRUCTURE:  current_assets + non_current_assets == assets_end
    - IS_COGS_GP_STRUCTURE: cogs + gross_profit == revenue
    """
    if financials_df is None or financials_df.empty:
        return pd.DataFrame(columns=[
            "company_id", "year", "group", "components", "sum_ratio",
            "discrepancy_money", "has_negative_component", "stacked_bar_100_eligible", "warning",
        ])

    groups = [
        ("BS_CAPITAL_STRUCTURE", ["total_liabilities", "equity_end"], "assets_end"),
        ("BS_ASSETS_STRUCTURE", ["current_assets", "non_current_assets"], "assets_end"),
        ("IS_COGS_GP_STRUCTURE", ["cogs", "gross_profit"], "revenue"),
    ]
    rows: List[Dict[str, Any]] = []

    for _, row in financials_df.iterrows():
        cid = "" if _is_blank(row.get("company_id")) else str(row.get("company_id")).strip().upper()
        yr_f, yr_s = _parse_finite_float(row.get("year"))
        if not cid or yr_s != "ok" or yr_f is None:
            continue
        yr = int(yr_f)
        mult, u_st, _ = _resolve_unit_multiplier(row)
        if u_st != "ok" or mult is None:
            continue

        for gname, comps, den_col in groups:
            den_raw = row.get(den_col) if den_col in row.index else None
            den_v, den_s = _parse_finite_float(den_raw)
            comp_vals = []
            missing = []
            for c in comps:
                cv, cs = _parse_finite_float(row.get(c)) if c in row.index else (None, "missing_input")
                if cs != "ok" or cv is None:
                    missing.append(c)
                else:
                    comp_vals.append(cv * mult)

            if den_s != "ok" or den_v is None or den_v <= 0 or missing:
                rows.append({
                    "company_id": cid,
                    "year": yr,
                    "group": gname,
                    "components": "+".join(comps),
                    "sum_ratio": np.nan,
                    "discrepancy_money": np.nan,
                    "has_negative_component": False,
                    "stacked_bar_100_eligible": False,
                    "warning": f"Thiếu cấu phần hoặc mẫu số không hợp lệ ({', '.join(missing) or den_col}); hoãn biểu đồ 100%",
                })
                continue

            den_scaled = den_v * mult
            total_comp = sum(comp_vals)
            diff = den_scaled - total_comp
            sum_ratio = total_comp / den_scaled
            has_neg = any(v < 0 for v in comp_vals)
            tol = max(abs_tol, rel_tol * abs(den_scaled))
            balanced = abs(diff) <= tol
            eligible = balanced and (not has_neg)

            warns = []
            if not balanced:
                warns.append(f"Tổng cấu phần lệch {diff:,.0f} (sum_ratio={sum_ratio:.6%}); hoãn biểu đồ 100%")
            if has_neg:
                warns.append("Có cấu phần âm; dùng bảng hoặc biểu đồ cột riêng thay vì 100% stacked bar")

            rows.append({
                "company_id": cid,
                "year": yr,
                "group": gname,
                "components": "+".join(comps),
                "sum_ratio": sum_ratio,
                "discrepancy_money": diff,
                "has_negative_component": has_neg,
                "stacked_bar_100_eligible": eligible,
                "warning": "; ".join(warns),
            })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    sim_df = pd.DataFrame([{
        "company_id": "SIM_VERT_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "currency": "VND",
        "unit": 1_000_000_000,
        "statement_scope": "consolidated",
        "source": "SIM",
        "revenue": 1200,
        "cogs": 720,
        "gross_profit": 480,
        "ebit": 175,
        "interest_expense": 25,
        "net_income": 120,
        "assets_end": 1600,
        "current_assets": 550,
        "non_current_assets": 1050,
        "net_ppe_end": 1000,
        "cash": 150,
        "inventory_end": 110,
        "total_liabilities": 950,
        "current_liabilities": 400,
        "non_current_liabilities": 550,
        "equity_end": 650,
    }])
    out = run_vertical_analysis(sim_df)
    print(out[["company_id", "year", "metric", "value", "unit", "status"]].to_string(index=False))
