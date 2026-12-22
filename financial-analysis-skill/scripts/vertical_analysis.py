"""Phân tích báo cáo tài chính theo chiều dọc / Common-size (Vertical Analysis — IS61A).

Triển khai đúng đặc tả tại:
- references/vertical_analysis.md
- references/financial_formulas.md (Mục B.10)
- references/data_dictionary.md (schema 15 cột Ratio_Results; period_start, period_end, statement_scope)

Công thức chuẩn:
1. vertical_is_{X_is} = X_is / revenue    (unit = "ratio", thập phân)
2. vertical_bs_{X_bs} = X_bs / assets_end (unit = "ratio", thập phân)

Giao diện chuẩn (DataFrame-first, đồng bộ với scripts/validate_data.py và scripts/horizontal_analysis.py):
- Đầu vào: `financials_df` (pandas.DataFrame từ ValidationResult.sheets["Financials"] hoặc tương đương).
- Đầu ra: `pandas.DataFrame` đúng 15 cột `Ratio_Results`, giữ giá trị âm / >1 hợp lệ, không ghi đè gốc.

Cập nhật theo review kỹ thuật:
1. Đồng bộ kiểm tra độ dài kỳ báo cáo từ `period_start` và `period_end` theo đúng schema Excel
   (ngăn phân tích kỳ không đủ 12 tháng, ví dụ 6 tháng -> `not_comparable`).
2. Chặn tính toán đối với bản ghi trùng khóa `(company_id, year)` chưa được giải quyết
   (trả `NaN` với `status = invalid_input`, không tự chọn bản ghi đầu tiên).
3. Không mặc định dữ liệu thiếu `statement_scope` là phù hợp để phân tích, so sánh
   (thiếu phạm vi -> `not_comparable`; phạm vi ngoài `consolidated`/`separate` -> `invalid_input`).
4. Mặc định xuất kết quả cho giai đoạn `2021–2025`; năm `2020` chỉ là dữ liệu hỗ trợ.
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

# Phạm vi nghiên cứu mặc định của nhóm IS61A (năm 2020 chỉ hỗ trợ số đầu kỳ/tăng trưởng)
DEFAULT_ANALYSIS_YEARS: Tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)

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
VALID_SCOPES = {"consolidated", "separate"}
FULL_YEAR_MIN_DAYS = 360  # Kỳ tài chính đủ 12 tháng (365–366 ngày, dung sai 360–366 ngày)
FULL_YEAR_MAX_DAYS = 366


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


def _parse_date(val: Any) -> Tuple[Optional[pd.Timestamp], str]:
    """Phân tích ngày từ chuỗi YYYY-MM-DD / datetime / Timestamp."""
    if _is_blank(val):
        return None, "missing_input"
    if isinstance(val, bool):
        return None, "invalid_input"
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return None, "invalid_input"
    return ts.normalize(), "ok"


def _is_truthy_flag(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if _is_blank(val):
        return False
    return str(val).strip().lower() in {"true", "1", "yes"}


def _resolve_unit_multiplier(row: pd.Series) -> Tuple[Optional[float], str, str]:
    """Xác định hệ số nhân đơn vị đúng một lần (tránh nhân lặp với validate_data.py)."""
    if _is_truthy_flag(row.get("_unit_normalized", False)):
        return 1.0, "ok", ""

    raw_u = row.get("unit", 1)
    if _is_blank(raw_u):
        return None, "not_comparable", "Thiếu hệ số đơn vị (unit) chưa chuẩn hóa"
    u_val, u_st = _parse_finite_float(raw_u)
    if u_st != "ok" or u_val is None or not float(u_val).is_integer() or int(u_val) not in VALID_UNITS:
        return None, "invalid_input", f"Hệ số đơn vị (unit={raw_u!r}) không hợp lệ"
    return float(int(u_val)), "ok", ""


def _inspect_scope_info(row: pd.Series) -> Tuple[str, str, str]:
    """Kiểm tra trường bắt buộc `statement_scope` (consolidated / separate).

    Không mặc định dữ liệu thiếu phạm vi báo cáo là phù hợp để phân tích, so sánh.
    Trả về `(scope_norm, status, message)`.
    """
    raw_scope = row.get("statement_scope") if "statement_scope" in row.index else None
    if _is_blank(raw_scope):
        return (
            "",
            "not_comparable",
            "Thiếu thông tin phạm vi báo cáo (statement_scope); không mặc định dữ liệu thiếu phạm vi là phù hợp để phân tích, so sánh",
        )
    scope_norm = str(raw_scope).strip().lower()
    if scope_norm not in VALID_SCOPES:
        return (
            scope_norm,
            "invalid_input",
            f"Phạm vi báo cáo không hợp lệ (statement_scope={raw_scope!r}; chỉ chấp nhận consolidated hoặc separate)",
        )
    return scope_norm, "ok", ""


def _inspect_period_info(row: pd.Series) -> Dict[str, Any]:
    """Đồng bộ kiểm tra độ dài kỳ báo cáo từ `period_start` và `period_end` theo schema Excel.

    Hỗ trợ fallback `period_months` nếu hai trường ngày đều trống.
    Trả về dict gồm `status` ('ok' | 'not_comparable' | 'invalid_input'), `days`, `start`, `end`, `message`.
    """
    has_start_col = "period_start" in row.index
    has_end_col = "period_end" in row.index
    raw_start = row.get("period_start") if has_start_col else None
    raw_end = row.get("period_end") if has_end_col else None

    dt_start, st_start = _parse_date(raw_start)
    dt_end, st_end = _parse_date(raw_end)

    if st_start == "invalid_input":
        return {
            "status": "invalid_input",
            "days": None,
            "start": None,
            "end": dt_end,
            "message": f"period_start không hợp lệ: {raw_start!r}",
        }
    if st_end == "invalid_input":
        return {
            "status": "invalid_input",
            "days": None,
            "start": dt_start,
            "end": None,
            "message": f"period_end không hợp lệ: {raw_end!r}",
        }

    # Đủ cả period_start và period_end theo đúng Data Dictionary
    if dt_start is not None and dt_end is not None:
        days = int((dt_end - dt_start).days) + 1
        if days <= 0:
            return {
                "status": "invalid_input",
                "days": days,
                "start": dt_start,
                "end": dt_end,
                "message": f"Khoảng thời gian không hợp lệ: period_end ({dt_end.date()}) nhỏ hơn period_start ({dt_start.date()})",
            }
        if not (FULL_YEAR_MIN_DAYS <= days <= FULL_YEAR_MAX_DAYS):
            approx_months = days / 30.4375
            return {
                "status": "not_comparable",
                "days": days,
                "start": dt_start,
                "end": dt_end,
                "message": (
                    f"Độ dài kỳ báo cáo không phải 12 tháng "
                    f"({dt_start.date()} đến {dt_end.date()} = {days} ngày, ~{approx_months:.1f} tháng)"
                ),
            }
        return {
            "status": "ok",
            "days": days,
            "start": dt_start,
            "end": dt_end,
            "message": "",
        }

    # Có period_start nhưng thiếu period_end -> không xác định được độ dài kỳ
    if dt_start is not None and dt_end is None:
        return {
            "status": "not_comparable",
            "days": None,
            "start": dt_start,
            "end": None,
            "message": f"Có period_start ({dt_start.date()}) nhưng thiếu period_end; không xác định được độ dài kỳ báo cáo",
        }

    # Fallback period_months nếu hai trường ngày trống
    if "period_months" in row.index and not _is_blank(row.get("period_months")):
        pm, st_pm = _parse_finite_float(row.get("period_months"))
        if st_pm != "ok" or pm is None:
            return {
                "status": "invalid_input",
                "days": None,
                "start": dt_start,
                "end": dt_end,
                "message": f"period_months không hợp lệ: {row.get('period_months')!r}",
            }
        if pm != 12:
            return {
                "status": "not_comparable",
                "days": None,
                "start": dt_start,
                "end": dt_end,
                "message": f"Kỳ báo cáo không đủ 12 tháng (period_months={pm:g})",
            }

    return {
        "status": "ok",
        "days": None,
        "start": dt_start,
        "end": dt_end,
        "message": "",
    }


def _format_single_source(
    row: Optional[pd.Series],
    dup_df: Optional[pd.DataFrame] = None,
) -> str:
    """Trích xuất chuỗi nguồn của một bản ghi (bao gồm đánh dấu restated hoặc nguồn xung đột khi trùng khóa)."""
    if dup_df is not None:
        raw_srcs: List[str] = []
        for _, r in dup_df.iterrows():
            s = "" if _is_blank(r.get("source")) else str(r.get("source")).strip()
            if s and s not in raw_srcs:
                raw_srcs.append(s)
        joined = " | ".join(raw_srcs) if raw_srcs else "N/A"
        return f"DUPLICATE({len(dup_df)} rows: {joined})"
    if row is None:
        return "missing"
    src = "" if _is_blank(row.get("source")) else str(row.get("source")).strip()
    label = src if src else "N/A"
    if _is_truthy_flag(row.get("restated", False)):
        label = f"{label} [restated]"
    return label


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
    - analysis_years: danh sách năm xuất kết quả (mặc định `2021–2025`; năm `2020` chỉ là dữ liệu hỗ trợ).

    Trả về:
    - DataFrame đúng 15 cột `Ratio_Results` (khóa duy nhất `company_id + year + metric`).
    """
    if financials_df is None or financials_df.empty:
        return pd.DataFrame(columns=RATIO_RESULT_COLUMNS)

    df = financials_df.copy()
    target_is = list(is_items) if is_items is not None else list(DEFAULT_VERTICAL_IS_ITEMS)
    target_bs = list(bs_items) if bs_items is not None else list(DEFAULT_VERTICAL_BS_ITEMS)
    target_years = set(int(y) for y in (DEFAULT_ANALYSIS_YEARS if analysis_years is None else analysis_years))

    df["_cid"] = df["company_id"].apply(lambda x: "" if _is_blank(x) else str(x).strip().upper())
    df["_yr"] = df["year"].apply(lambda x: int(float(x)) if _parse_finite_float(x)[0] is not None else None)
    df = df[(df["_cid"] != "") & (df["_yr"].notna())].copy()
    if df.empty:
        return pd.DataFrame(columns=RATIO_RESULT_COLUMNS)
    df["_yr"] = df["_yr"].astype(int)

    # Mặc định lọc giai đoạn phân tích 2021–2025 (năm 2020 chỉ là dữ liệu hỗ trợ)
    df = df[df["_yr"].isin(target_years)].copy()
    if df.empty:
        return pd.DataFrame(columns=RATIO_RESULT_COLUMNS)

    results: List[Dict[str, Any]] = []

    # Gom theo khóa (company_id, year): CHẶN tính toán nếu trùng khóa (không tự chọn bản ghi đầu tiên)
    for (cid, yr), grp in df.groupby(["_cid", "_yr"], sort=True):
        cid_s = str(cid)
        yr_i = int(yr)

        if len(grp) > 1:
            icb_vals = {
                str(v).strip()
                for v in grp["industry_icb_l3"].tolist()
                if not _is_blank(v)
            } if "industry_icb_l3" in grp.columns else set()
            icb = next(iter(icb_vals)) if len(icb_vals) == 1 else ""
            dup_src = _format_single_source(None, grp)
            dup_warn = (
                f"Trùng khóa chưa được giải quyết tại ({cid_s}, {yr_i}) ({len(grp)} bản ghi); "
                "chặn tính toán thay vì tự chọn bản ghi đầu tiên"
            )
            for item in target_is:
                src_str = f"{dup_src}; base=revenue; sign=cost_positive_income_signed"
                results.append(_make_result_row(cid_s, yr_i, icb, f"vertical_is_{item}", None, "invalid_input", dup_warn, src_str))
            for item in target_bs:
                src_str = f"{dup_src}; base=assets_end; sign=bs_signed_equity"
                results.append(_make_result_row(cid_s, yr_i, icb, f"vertical_bs_{item}", None, "invalid_input", dup_warn, src_str))
            continue

        row = grp.iloc[0]
        icb = "" if _is_blank(row.get("industry_icb_l3")) else str(row.get("industry_icb_l3")).strip()
        src_base = _format_single_source(row, None)

        scope, scope_st, scope_msg = _inspect_scope_info(row)
        period_info = _inspect_period_info(row)
        mult, u_st, u_msg = _resolve_unit_multiplier(row)
        not_comp_flag = _is_truthy_flag(row.get("not_comparable_flag", False)) if "not_comparable_flag" in row.index else False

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
                        src_base,
                        f"scope={scope}" if scope_st == "ok" else "",
                        f"base={den_col}",
                        "sign=cost_positive_income_signed" if is_income_stmt else "sign=bs_signed_equity",
                    ] if p
                ]
                src_str = "; ".join(src_parts)

                num_raw = row.get(item) if item in row.index else None
                num_val, num_st = _parse_finite_float(num_raw)

                # Thứ tự ưu tiên đồng bộ với horizontal_analysis.py:
                # 1. missing_input (thiếu biến số liệu đầu vào)
                if num_st == "missing_input" or den_st == "missing_input":
                    miss_cols = [c for c, s in [(item, num_st), (den_col, den_st)] if s == "missing_input"]
                    results.append(
                        _make_result_row(cid_s, yr_i, icb, metric, None, "missing_input", f"Thiếu đầu vào: {', '.join(miss_cols)}", src_str)
                    )
                    continue

                # 2. not_comparable (thiếu phạm vi BCTC, kỳ báo cáo không đủ 12 tháng, thiếu unit hoặc cờ không so sánh)
                not_comp_reasons: List[str] = []
                if scope_st == "not_comparable":
                    not_comp_reasons.append(scope_msg)
                if period_info["status"] == "not_comparable":
                    not_comp_reasons.append(period_info["message"])
                if u_st == "not_comparable":
                    not_comp_reasons.append(u_msg)
                if not_comp_flag:
                    not_comp_reasons.append("Đánh dấu khác phạm vi BCTC hoặc không so sánh được")

                if not_comp_reasons:
                    results.append(
                        _make_result_row(cid_s, yr_i, icb, metric, None, "not_comparable", "; ".join(not_comp_reasons), src_str)
                    )
                    continue

                # 3. invalid_input (ngày không hợp lệ, phạm vi sai giá trị, unit sai, số không hữu hạn/sai kiểu)
                inv_reasons: List[str] = []
                if scope_st == "invalid_input":
                    inv_reasons.append(scope_msg)
                if period_info["status"] == "invalid_input":
                    inv_reasons.append(period_info["message"])
                if u_st == "invalid_input":
                    inv_reasons.append(u_msg)
                if num_st == "invalid_input":
                    inv_reasons.append(f"{item}={num_raw!r}")
                if den_st == "invalid_input":
                    inv_reasons.append(f"{den_col}={den_raw!r}")

                if inv_reasons or num_val is None or den_val is None or mult is None:
                    results.append(
                        _make_result_row(cid_s, yr_i, icb, metric, None, "invalid_input", f"Dữ liệu không hợp lệ: {'; '.join(inv_reasons)}", src_str)
                    )
                    continue

                # 4. Kiểm tra mẫu số (0 hoặc âm)
                num_scaled = num_val * mult
                den_scaled = den_val * mult

                if den_scaled == 0:
                    results.append(
                        _make_result_row(cid_s, yr_i, icb, metric, None, "zero_denominator", f"Mẫu số {den_col} bằng 0", src_str)
                    )
                    continue

                if den_scaled < 0:
                    results.append(
                        _make_result_row(cid_s, yr_i, icb, metric, None, "invalid_denominator", f"Mẫu số {den_col} âm ({den_scaled:,.2f})", src_str)
                    )
                    continue

                # 5. Tính tỷ trọng hợp lệ (giữ dấu âm và giá trị > 1 hợp lệ)
                ratio_val = num_scaled / den_scaled
                warns: List[str] = []
                if not is_income_stmt and bs_tieout_warn and item in ("total_liabilities", "equity_end", "current_assets", "non_current_assets"):
                    warns.append(bs_tieout_warn)
                if not is_income_stmt and item == "total_liabilities" and ratio_val > 1.0:
                    warns.append("Tỷ trọng tổng nợ > 100% tổng tài sản (kiểm tra VCSH âm; dùng bảng/cột riêng thay vì 100% stacked bar)")
                if not is_income_stmt and item == "equity_end" and ratio_val < 0:
                    warns.append("VCSH âm (tỷ trọng âm hợp lệ; dùng bảng/cột riêng thay vì 100% stacked bar)")

                results.append(_make_result_row(cid_s, yr_i, icb, metric, ratio_val, "ok", "; ".join(warns), src_str))

        _process_group("vertical_is", target_is, "revenue", is_income_stmt=True)
        _process_group("vertical_bs", target_bs, "assets_end", is_income_stmt=False)

    return pd.DataFrame(results, columns=RATIO_RESULT_COLUMNS)


def check_common_size_composition(
    financials_df: pd.DataFrame,
    *,
    analysis_years: Optional[Sequence[int]] = None,
    rel_tol: float = 1e-4,
    abs_tol: float = 1_000_000.0,
) -> pd.DataFrame:
    """Kiểm tra tổng cơ cấu 100% và điều kiện vẽ biểu đồ 100% stacked bar cho từng doanh nghiệp-năm.

    Mặc định kiểm tra giai đoạn 2021–2025; chặn bản ghi trùng khóa, thiếu phạm vi BCTC hoặc kỳ không đủ 12 tháng.
    Kiểm tra 3 nhóm cấu phần không chồng lấn:
    - BS_CAPITAL_STRUCTURE: total_liabilities + equity_end == assets_end
    - BS_ASSETS_STRUCTURE:  current_assets + non_current_assets == assets_end
    - IS_COGS_GP_STRUCTURE: cogs + gross_profit == revenue
    """
    out_cols = [
        "company_id", "year", "group", "components", "sum_ratio",
        "discrepancy_money", "has_negative_component", "stacked_bar_100_eligible", "warning",
    ]
    if financials_df is None or financials_df.empty:
        return pd.DataFrame(columns=out_cols)

    df = financials_df.copy()
    target_years = set(int(y) for y in (DEFAULT_ANALYSIS_YEARS if analysis_years is None else analysis_years))

    df["_cid"] = df["company_id"].apply(lambda x: "" if _is_blank(x) else str(x).strip().upper())
    df["_yr"] = df["year"].apply(lambda x: int(float(x)) if _parse_finite_float(x)[0] is not None else None)
    df = df[(df["_cid"] != "") & (df["_yr"].notna())].copy()
    if df.empty:
        return pd.DataFrame(columns=out_cols)
    df["_yr"] = df["_yr"].astype(int)
    df = df[df["_yr"].isin(target_years)].copy()
    if df.empty:
        return pd.DataFrame(columns=out_cols)

    groups = [
        ("BS_CAPITAL_STRUCTURE", ["total_liabilities", "equity_end"], "assets_end"),
        ("BS_ASSETS_STRUCTURE", ["current_assets", "non_current_assets"], "assets_end"),
        ("IS_COGS_GP_STRUCTURE", ["cogs", "gross_profit"], "revenue"),
    ]
    rows: List[Dict[str, Any]] = []

    for (cid, yr), grp in df.groupby(["_cid", "_yr"], sort=True):
        cid_s = str(cid)
        yr_i = int(yr)

        if len(grp) > 1:
            for gname, comps, _ in groups:
                rows.append({
                    "company_id": cid_s,
                    "year": yr_i,
                    "group": gname,
                    "components": "+".join(comps),
                    "sum_ratio": np.nan,
                    "discrepancy_money": np.nan,
                    "has_negative_component": False,
                    "stacked_bar_100_eligible": False,
                    "warning": f"Trùng khóa ({cid_s}, {yr_i}) ({len(grp)} bản ghi); chặn vẽ biểu đồ 100%",
                })
            continue

        row = grp.iloc[0]
        _, scope_st, scope_msg = _inspect_scope_info(row)
        period_info = _inspect_period_info(row)
        mult, u_st, u_msg = _resolve_unit_multiplier(row)

        block_reasons = [
            msg for st, msg in [
                (scope_st, scope_msg),
                (period_info["status"], period_info["message"]),
                (u_st, u_msg),
            ]
            if st != "ok" and msg
        ]
        if block_reasons or mult is None:
            for gname, comps, _ in groups:
                rows.append({
                    "company_id": cid_s,
                    "year": yr_i,
                    "group": gname,
                    "components": "+".join(comps),
                    "sum_ratio": np.nan,
                    "discrepancy_money": np.nan,
                    "has_negative_component": False,
                    "stacked_bar_100_eligible": False,
                    "warning": "; ".join(block_reasons) + "; hoãn biểu đồ 100%",
                })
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
                    "company_id": cid_s,
                    "year": yr_i,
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
                "company_id": cid_s,
                "year": yr_i,
                "group": gname,
                "components": "+".join(comps),
                "sum_ratio": sum_ratio,
                "discrepancy_money": diff,
                "has_negative_component": has_neg,
                "stacked_bar_100_eligible": eligible,
                "warning": "; ".join(warns),
            })

    return pd.DataFrame(rows, columns=out_cols)


if __name__ == "__main__":
    sim_df = pd.DataFrame([{
        "company_id": "SIM_VERT_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "currency": "VND",
        "unit": 1_000_000_000,
        "statement_scope": "consolidated",
        "source": "SIM_2025",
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
