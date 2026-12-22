"""Phân tích báo cáo tài chính theo chiều ngang (Horizontal Analysis — IS61A).

Triển khai đúng đặc tả tại:
- references/horizontal_analysis.md
- references/financial_formulas.md (Mục B.10)
- references/data_dictionary.md (schema 15 cột Ratio_Results; period_start, period_end, statement_scope, currency)

Công thức chuẩn cho mỗi khoản mục tiền tệ X hợp lệ:
1. horizontal_change_{X} = X_t - X_prev            (unit = "money", chuẩn VND)
2. horizontal_growth_{X} = (X_t - X_prev) / X_prev (unit = "ratio", thập phân)
3. trend_index_{X}       = X_t / X_base * 100      (unit = "index", gốc = 100)

Giao diện chuẩn (DataFrame-first, đồng bộ với scripts/validate_data.py và scripts/vertical_analysis.py):
- Đầu vào: `financials_df` (pandas.DataFrame từ ValidationResult.sheets["Financials"] hoặc tương đương).
- Đầu ra: `pandas.DataFrame` đúng 15 cột `Ratio_Results`, không ghi đè dữ liệu gốc.

Cập nhật theo review kỹ thuật:
1. Kiểm tra độ dài kỳ báo cáo từ `period_start` và `period_end` theo đúng schema Excel
   (ngăn so sánh kỳ không tương đương, ví dụ 12 tháng với 6 tháng -> `not_comparable`).
2. Chặn tính toán đối với mọi bản ghi trùng khóa `(company_id, year)` chưa được giải quyết
   (trả `NaN` với `status = invalid_input`, không tự chọn bản ghi đầu tiên).
3. Truy vết đầy đủ nguồn dữ liệu (`source`) của kỳ hiện tại, kỳ trước (`t-1`) và năm gốc (`base_year`).
4. Kiểm tra chặt chẽ `statement_scope` (`consolidated`/`separate`) và `currency` (mã ISO 3 ký tự)
   cho cả hai kỳ trước khi so sánh: thiếu thông tin ở một hoặc cả hai kỳ -> `not_comparable`;
   phạm vi BCTC hoặc đồng tiền sai quy định -> `invalid_input`.
5. Giới hạn mặc định giai đoạn xuất kết quả `2021–2025` (thống nhất với `vertical_analysis.py`);
   năm `2020` chỉ dùng làm dữ liệu hỗ trợ; cho phép mở rộng giai đoạn khi truyền `analysis_years` rõ ràng.
"""

from __future__ import annotations

import math
import re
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

# Phạm vi nghiên cứu mặc định của nhóm IS61A (năm 2020 chỉ hỗ trợ kỳ trước/tăng trưởng)
DEFAULT_ANALYSIS_YEARS: Tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)

VALID_UNITS = {1, 1000, 1_000_000, 1_000_000_000}
VALID_SCOPES = {"consolidated", "separate"}
CURRENCY_ISO_RE = re.compile(r"^[A-Z]{3}$")

VND_PER_DISPLAY_UNIT = 1_000_000  # 1 triệu VND = 1.000.000 VND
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
    """Kiểm tra bắt buộc `statement_scope` (`consolidated` / `separate`).

    Trả về `(scope_norm, status, message)` với `status` thuộc `{'ok', 'not_comparable', 'invalid_input'}`.
    """
    raw_scope = row.get("statement_scope") if "statement_scope" in row.index else None
    if _is_blank(raw_scope):
        return (
            "",
            "not_comparable",
            "Thiếu thông tin phạm vi BCTC (statement_scope)",
        )
    if isinstance(raw_scope, (bool, int, float, np.number)):
        return (
            str(raw_scope).strip(),
            "invalid_input",
            f"Phạm vi BCTC sai quy định (statement_scope={raw_scope!r}; chỉ chấp nhận consolidated hoặc separate)",
        )
    scope_norm = str(raw_scope).strip().lower()
    if scope_norm not in VALID_SCOPES:
        return (
            scope_norm,
            "invalid_input",
            f"Phạm vi BCTC sai quy định (statement_scope={raw_scope!r}; chỉ chấp nhận consolidated hoặc separate)",
        )
    return scope_norm, "ok", ""


def _inspect_currency_info(row: pd.Series) -> Tuple[str, str, str]:
    """Kiểm tra bắt buộc `currency` (mã ISO 3 ký tự như VND, USD).

    Trả về `(curr_norm, status, message)` với `status` thuộc `{'ok', 'not_comparable', 'invalid_input'}`.
    """
    raw_curr = row.get("currency") if "currency" in row.index else None
    if _is_blank(raw_curr):
        return (
            "",
            "not_comparable",
            "Thiếu thông tin đồng tiền (currency)",
        )
    if isinstance(raw_curr, (bool, int, float, np.number)):
        return (
            str(raw_curr).strip(),
            "invalid_input",
            f"Mã đồng tiền sai quy định (currency={raw_curr!r}; kỳ vọng mã ISO 3 ký tự như VND, USD)",
        )
    curr_norm = str(raw_curr).strip().upper()
    if not CURRENCY_ISO_RE.match(curr_norm):
        return (
            curr_norm,
            "invalid_input",
            f"Mã đồng tiền sai quy định (currency={raw_curr!r}; kỳ vọng mã ISO 3 ký tự như VND, USD)",
        )
    return curr_norm, "ok", ""


def _inspect_period_info(row: pd.Series) -> Dict[str, Any]:
    """Đánh giá độ dài kỳ báo cáo theo đúng schema Excel (`period_start`, `period_end`).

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

    # Trường hợp đầy đủ cả period_start và period_end (chuẩn Data Dictionary)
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

    # Trường hợp chỉ có period_start mà thiếu period_end -> không xác định được độ dài kỳ
    if dt_start is not None and dt_end is None:
        return {
            "status": "not_comparable",
            "days": None,
            "start": dt_start,
            "end": None,
            "message": f"Có period_start ({dt_start.date()}) nhưng thiếu period_end; không xác định được độ dài kỳ báo cáo",
        }

    # Fallback kiểm tra period_months nếu được truyền trong dữ liệu mở rộng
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


def _same_fiscal_month_day(dt1: pd.Timestamp, dt2: pd.Timestamp) -> bool:
    """So sánh tháng-ngày kết thúc năm tài chính (cho phép 28/02 khớp 29/02 năm nhuận)."""
    if (dt1.month, dt1.day) == (dt2.month, dt2.day):
        return True
    if dt1.month == 2 and dt2.month == 2 and {dt1.day, dt2.day} == {28, 29}:
        return True
    return False


def _check_pair_comparability(
    row_t: pd.Series,
    row_ref: pd.Series,
    curr_year: int,
    ref_label: str,
) -> Tuple[str, str]:
    """Kiểm tra tính so sánh được giữa kỳ hiện tại và kỳ đối chiếu (độ dài kỳ, phạm vi BCTC, đồng tiền).

    Bắt buộc xác minh cả `statement_scope` và `currency` ở cả hai kỳ:
    - Hai kỳ cùng thiếu `statement_scope` hoặc cùng thiếu `currency` -> `not_comparable`.
    - Một hoặc cả hai kỳ có `statement_scope` / `currency` / ngày kỳ báo cáo sai quy định -> `invalid_input`.
    - Hai kỳ khác độ dài, khác ngày kết thúc năm tài chính, khác phạm vi hoặc khác đồng tiền -> `not_comparable`.

    Trả về `(status, message)` với status thuộc `{'ok', 'not_comparable', 'invalid_input'}`.
    """
    p_t = _inspect_period_info(row_t)
    p_r = _inspect_period_info(row_ref)

    sc_t, sc_st_t, sc_msg_t = _inspect_scope_info(row_t)
    sc_r, sc_st_r, sc_msg_r = _inspect_scope_info(row_ref)

    cu_t, cu_st_t, cu_msg_t = _inspect_currency_info(row_t)
    cu_r, cu_st_r, cu_msg_r = _inspect_currency_info(row_ref)

    # 1. Thu thập lỗi sai quy định (invalid_input)
    inv_msgs: List[str] = []
    if p_t["status"] == "invalid_input":
        inv_msgs.append(f"Kỳ {curr_year}: {p_t['message']}")
    if p_r["status"] == "invalid_input":
        inv_msgs.append(f"Kỳ {ref_label}: {p_r['message']}")
    if sc_st_t == "invalid_input":
        inv_msgs.append(f"Kỳ {curr_year}: {sc_msg_t}")
    if sc_st_r == "invalid_input":
        inv_msgs.append(f"Kỳ {ref_label}: {sc_msg_r}")
    if cu_st_t == "invalid_input":
        inv_msgs.append(f"Kỳ {curr_year}: {cu_msg_t}")
    if cu_st_r == "invalid_input":
        inv_msgs.append(f"Kỳ {ref_label}: {cu_msg_r}")

    # 2. Thu thập lỗi không thể so sánh (not_comparable)
    nc_msgs: List[str] = []

    if p_t["status"] == "not_comparable" or p_r["status"] == "not_comparable":
        p_parts = []
        if p_t["status"] == "not_comparable":
            p_parts.append(f"Kỳ {curr_year}: {p_t['message']}")
        if p_r["status"] == "not_comparable":
            p_parts.append(f"Kỳ {ref_label}: {p_r['message']}")
        nc_msgs.append("Không thể so sánh các kỳ có độ dài không tương đương (" + "; ".join(p_parts) + ")")
    elif p_t["end"] is not None and p_r["end"] is not None and not _same_fiscal_month_day(p_t["end"], p_r["end"]):
        nc_msgs.append(
            f"Khác ngày kết thúc kỳ tài chính giữa kỳ {curr_year} ({p_t['end'].date()}) "
            f"và kỳ {ref_label} ({p_r['end'].date()})"
        )

    if sc_st_t == "not_comparable" and sc_st_r == "not_comparable":
        nc_msgs.append(
            f"Cả kỳ {curr_year} và kỳ {ref_label} đều thiếu phạm vi BCTC (statement_scope); "
            "cần xác minh consolidated/separate trước khi so sánh"
        )
    elif sc_st_t == "not_comparable" or sc_st_r == "not_comparable":
        nc_msgs.append(
            f"Thiếu xác nhận phạm vi BCTC ở một trong hai kỳ "
            f"(kỳ {curr_year}: {sc_t or 'blank'} vs kỳ {ref_label}: {sc_r or 'blank'})"
        )
    elif sc_st_t == "ok" and sc_st_r == "ok" and sc_t != sc_r:
        nc_msgs.append(f"Khác phạm vi BCTC giữa kỳ {curr_year} ({sc_t}) và kỳ {ref_label} ({sc_r})")

    if cu_st_t == "not_comparable" and cu_st_r == "not_comparable":
        nc_msgs.append(
            f"Cả kỳ {curr_year} và kỳ {ref_label} đều thiếu đồng tiền (currency); "
            "cần xác minh đơn vị tiền tệ trước khi so sánh"
        )
    elif cu_st_t == "not_comparable" or cu_st_r == "not_comparable":
        nc_msgs.append(
            f"Thiếu thông tin đồng tiền ở một trong hai kỳ "
            f"(kỳ {curr_year}: {cu_t or 'blank'} vs kỳ {ref_label}: {cu_r or 'blank'})"
        )
    elif cu_st_t == "ok" and cu_st_r == "ok" and cu_t != cu_r:
        nc_msgs.append(f"Khác đồng tiền giữa kỳ {curr_year} ({cu_t}) và kỳ {ref_label} ({cu_r})")

    # Ưu tiên: nếu có không tương thích / thiếu thông tin so sánh -> not_comparable;
    # nếu chỉ vi phạm định dạng/giá trị hợp lệ -> invalid_input (đồng bộ vertical_analysis.py)
    if nc_msgs:
        return "not_comparable", "; ".join(nc_msgs + inv_msgs)
    if inv_msgs:
        return "invalid_input", "; ".join(inv_msgs)

    return "ok", ""


def _convert_to_vnd_if_possible(
    val_base_curr: float,
    currency: str,
    company_id: str,
    year: int,
    fx_rates: Optional[Dict[Tuple[str, int], float]],
) -> Tuple[Optional[float], bool, str]:
    """Quy đổi giá trị từ đồng tiền gốc sang VND nếu có tỷ giá xác minh.
    Không mặc định đồng tiền trống là VND.
    """
    if currency == "VND":
        return val_base_curr, True, ""
    if not currency:
        return None, False, "Thiếu thông tin đồng tiền (currency); không mặc định là VND"
    if fx_rates:
        rate = fx_rates.get((company_id, year))
        if rate is None:
            rate = fx_rates.get((currency, year))
        if rate is not None:
            r_val, r_st = _parse_finite_float(rate)
            if r_st == "ok" and r_val is not None and r_val > 0:
                return val_base_curr * r_val, True, f"fx_rate({currency}->VND)={r_val}"
    return None, False, f"Dữ liệu bằng {currency} thiếu tỷ giá xác minh để quy đổi sang VND"


def _format_single_source(
    row: Optional[pd.Series],
    dup_df: Optional[pd.DataFrame] = None,
) -> str:
    """Trích xuất chuỗi nguồn của một kỳ (bao gồm đánh dấu restated hoặc nguồn xung đột khi trùng khóa)."""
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


def _build_traceable_source(
    *,
    curr_year: int,
    row_t: Optional[pd.Series],
    dup_t: Optional[pd.DataFrame],
    prev_year: int,
    row_prev: Optional[pd.Series],
    dup_prev: Optional[pd.DataFrame],
    base_year: int,
    row_base: Optional[pd.Series],
    dup_base: Optional[pd.DataFrame],
    metric_kind: str,
) -> str:
    """Xây dựng chuỗi `source` truy vết đầy đủ nguồn dữ liệu của kỳ hiện tại, kỳ trước và năm gốc.

    Chỉ gắn thẻ `scope=<consolidated|separate>` khi phạm vi đã được xác minh hợp lệ để
    tương thích an toàn với `industry_benchmark.py` và `generate_report.py`.
    """
    src_t = _format_single_source(row_t, dup_t)
    src_prev = _format_single_source(row_prev, dup_prev)
    src_base = _format_single_source(row_base, dup_base)

    parts: List[str] = [
        f"current({curr_year})={src_t}",
        f"prev({prev_year})={src_prev}",
        f"base({base_year})={src_base}",
    ]

    ref_row = row_base if metric_kind == "trend" else row_prev
    sc_t, sc_st_t, _ = _inspect_scope_info(row_t) if row_t is not None else ("", "not_comparable", "")
    sc_ref, sc_st_ref, _ = _inspect_scope_info(ref_row) if ref_row is not None else ("", "not_comparable", "")

    if sc_st_t == "ok" and sc_st_ref == "ok":
        if sc_t == sc_ref:
            parts.append(f"scope={sc_t}")
        else:
            ref_yr = base_year if metric_kind == "trend" else prev_year
            parts.append(f"scope_{curr_year}={sc_t}")
            parts.append(f"scope_{ref_yr}={sc_ref}")
    elif sc_st_t == "ok" and ref_row is None:
        parts.append(f"scope={sc_t}")

    if metric_kind == "change":
        parts.append(f"prev_year={prev_year}")
        parts.append(f"vnd_per_display_unit={VND_PER_DISPLAY_UNIT}")
    elif metric_kind == "growth":
        parts.append(f"prev_year={prev_year}")
    elif metric_kind == "trend":
        parts.append(f"base_year={base_year}")

    return "; ".join(parts)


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
    - analysis_years: danh sách năm xuất kết quả (mặc định `2021–2025`, thống nhất với `vertical_analysis.py`;
      năm `2020` chỉ dùng làm dữ liệu hỗ trợ kỳ trước; truyền rõ `analysis_years` để mở rộng giai đoạn).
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
    if df.empty:
        return pd.DataFrame(columns=RATIO_RESULT_COLUMNS)
    df["_yr"] = df["_yr"].astype(int)

    # Giữ toàn bộ năm (kể cả năm 2020 hỗ trợ) trong chỉ mục trước khi lọc năm xuất kết quả
    row_index: Dict[Tuple[str, int], pd.Series] = {}
    dup_groups: Dict[Tuple[str, int], pd.DataFrame] = {}
    years_by_company: Dict[str, List[int]] = {}

    for (cid, yr), grp in df.groupby(["_cid", "_yr"], sort=True):
        cid_s = str(cid)
        yr_i = int(yr)
        years_by_company.setdefault(cid_s, []).append(yr_i)
        if len(grp) > 1:
            dup_groups[(cid_s, yr_i)] = grp.copy()
        else:
            row_index[(cid_s, yr_i)] = grp.iloc[0]

    # Xác định tập năm xuất kết quả: mặc định 2021–2025; mở rộng khi người dùng truyền analysis_years rõ ràng
    if analysis_years is not None:
        target_year_set = {int(y) for y in analysis_years}
    else:
        target_year_set = set(DEFAULT_ANALYSIS_YEARS)
        if not include_base_year_row:
            target_year_set.discard(int(base_year))

    results: List[Dict[str, Any]] = []

    for cid in sorted(years_by_company.keys()):
        avail_years = sorted(years_by_company[cid])
        eval_years = [y for y in avail_years if y in target_year_set]

        row_base = row_index.get((cid, base_year))
        dup_base = dup_groups.get((cid, base_year))

        for yr in eval_years:
            row_t = row_index.get((cid, yr))
            dup_t = dup_groups.get((cid, yr))
            row_prev = row_index.get((cid, yr - 1))
            dup_prev = dup_groups.get((cid, yr - 1))

            if row_t is not None:
                icb = "" if _is_blank(row_t.get("industry_icb_l3")) else str(row_t.get("industry_icb_l3")).strip()
                curr_t, _, _ = _inspect_currency_info(row_t)
            else:
                icb_vals = {
                    str(v).strip()
                    for v in dup_t["industry_icb_l3"].tolist()
                    if not _is_blank(v)
                } if (dup_t is not None and "industry_icb_l3" in dup_t.columns) else set()
                icb = next(iter(icb_vals)) if len(icb_vals) == 1 else ""
                curr_t = ""

            src_yoy_change = _build_traceable_source(
                curr_year=yr, row_t=row_t, dup_t=dup_t,
                prev_year=yr - 1, row_prev=row_prev, dup_prev=dup_prev,
                base_year=base_year, row_base=row_base, dup_base=dup_base,
                metric_kind="change",
            )
            src_yoy_growth = _build_traceable_source(
                curr_year=yr, row_t=row_t, dup_t=dup_t,
                prev_year=yr - 1, row_prev=row_prev, dup_prev=dup_prev,
                base_year=base_year, row_base=row_base, dup_base=dup_base,
                metric_kind="growth",
            )
            src_trend = _build_traceable_source(
                curr_year=yr, row_t=row_t, dup_t=dup_t,
                prev_year=yr - 1, row_prev=row_prev, dup_prev=dup_prev,
                base_year=base_year, row_base=row_base, dup_base=dup_base,
                metric_kind="trend",
            )

            for item in target_items:
                m_change = f"horizontal_change_{item}"
                m_growth = f"horizontal_growth_{item}"
                m_trend = f"trend_index_{item}"

                # ==============================================================
                # 1 & 2. horizontal_change_{item} và horizontal_growth_{item}
                # ==============================================================
                if dup_t is not None or dup_prev is not None:
                    dup_msgs = []
                    if dup_t is not None:
                        dup_msgs.append(f"Trùng khóa chưa được giải quyết tại ({cid}, {yr}) ({len(dup_t)} bản ghi)")
                    if dup_prev is not None:
                        dup_msgs.append(f"Trùng khóa chưa được giải quyết tại kỳ trước ({cid}, {yr - 1}) ({len(dup_prev)} bản ghi)")
                    w_dup = "; ".join(dup_msgs) + "; chặn tính toán thay vì tự chọn bản ghi"
                    results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "invalid_input", w_dup, src_yoy_change))
                    results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "invalid_input", w_dup, src_yoy_growth))
                elif row_prev is None:
                    miss_msg = f"Thiếu dữ liệu năm liền trước ({yr - 1}) cho {cid}"
                    results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "missing_input", miss_msg, src_yoy_change))
                    results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "missing_input", miss_msg, src_yoy_growth))
                else:
                    assert row_t is not None
                    val_t, st_t, msg_t = _extract_scaled_value(row_t, item)
                    val_p, st_p, msg_p = _extract_scaled_value(row_prev, item)

                    if st_t == "missing_input" or st_p == "missing_input":
                        w = "; ".join(
                            p for p in [
                                msg_t if st_t == "missing_input" else "",
                                f"Kỳ {yr - 1}: {msg_p}" if st_p == "missing_input" else "",
                            ] if p
                        )
                        results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "missing_input", w, src_yoy_change))
                        results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "missing_input", w, src_yoy_growth))
                    else:
                        comp_st, comp_msg = _check_pair_comparability(row_t, row_prev, yr, str(yr - 1))
                        if comp_st == "not_comparable" or st_t == "not_comparable" or st_p == "not_comparable":
                            w = "; ".join(
                                p for p in [
                                    comp_msg if comp_st == "not_comparable" else "",
                                    msg_t if st_t == "not_comparable" else "",
                                    msg_p if st_p == "not_comparable" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "not_comparable", w, src_yoy_change))
                            results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "not_comparable", w, src_yoy_growth))
                        elif (
                            comp_st == "invalid_input"
                            or st_t == "invalid_input"
                            or st_p == "invalid_input"
                            or val_t is None
                            or val_p is None
                        ):
                            w = "; ".join(
                                p for p in [
                                    comp_msg if comp_st == "invalid_input" else "",
                                    msg_t if st_t == "invalid_input" else "",
                                    f"Kỳ {yr - 1}: {msg_p}" if st_p == "invalid_input" else "",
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
                                    w_c = "; ".join(p for p in [note_t, note_p] if p)
                                    results.append(_make_result_row(cid, yr, icb, m_change, v_t_vnd - v_p_vnd, "money", "ok", w_c, src_yoy_change))
                                else:
                                    w_c = (
                                        f"Chưa quy đổi sang VND ({curr_t} thiếu tỷ giá xác minh); "
                                        f"chênh lệch theo đồng tiền gốc = {diff_native:,.2f} {curr_t}"
                                    )
                                    results.append(_make_result_row(cid, yr, icb, m_change, None, "money", "not_comparable", w_c, src_yoy_change))
                            else:
                                results.append(_make_result_row(cid, yr, icb, m_change, diff_native, "money", "ok", "", src_yoy_change))

                            if val_p == 0:
                                w_g = f"Giá trị kỳ trước ({yr - 1}) của {item} bằng 0; xem chênh lệch tuyệt đối"
                                results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "zero_denominator", w_g, src_yoy_growth))
                            elif val_p < 0:
                                w_g = f"Giá trị kỳ trước ({yr - 1}) của {item} âm ({val_p:,.2f}); không tính tỷ lệ %, xem chênh lệch tuyệt đối"
                                results.append(_make_result_row(cid, yr, icb, m_growth, None, "ratio", "invalid_denominator", w_g, src_yoy_growth))
                            else:
                                g_val = diff_native / val_p
                                results.append(_make_result_row(cid, yr, icb, m_growth, g_val, "ratio", "ok", "", src_yoy_growth))

                # ==============================================================
                # 3. trend_index_{item} (so với năm gốc base_year cố định)
                # ==============================================================
                if dup_t is not None or dup_base is not None:
                    dup_msgs = []
                    if dup_t is not None:
                        dup_msgs.append(f"Trùng khóa chưa được giải quyết tại ({cid}, {yr}) ({len(dup_t)} bản ghi)")
                    if dup_base is not None and yr != base_year:
                        dup_msgs.append(f"Trùng khóa chưa được giải quyết tại năm gốc ({cid}, {base_year}) ({len(dup_base)} bản ghi)")
                    w_dup = "; ".join(dup_msgs) + "; chặn tính toán thay vì tự chọn bản ghi"
                    results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "invalid_input", w_dup, src_trend))
                elif row_base is None:
                    w_b = f"Thiếu dữ liệu năm gốc ({base_year}) cho {cid}"
                    results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "missing_input", w_b, src_trend))
                else:
                    assert row_t is not None
                    val_t, st_t, msg_t = _extract_scaled_value(row_t, item)
                    val_b, st_b, msg_b = _extract_scaled_value(row_base, item)

                    if st_t == "missing_input" or st_b == "missing_input":
                        w = "; ".join(
                            p for p in [
                                msg_t if st_t == "missing_input" else "",
                                f"Năm gốc {base_year}: {msg_b}" if st_b == "missing_input" else "",
                            ] if p
                        )
                        results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "missing_input", w, src_trend))
                    else:
                        comp_st, comp_msg = _check_pair_comparability(row_t, row_base, yr, f"gốc {base_year}")
                        if comp_st == "not_comparable" or st_t == "not_comparable" or st_b == "not_comparable":
                            w = "; ".join(
                                p for p in [
                                    comp_msg if comp_st == "not_comparable" else "",
                                    msg_t if st_t == "not_comparable" else "",
                                    msg_b if st_b == "not_comparable" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "not_comparable", w, src_trend))
                        elif (
                            comp_st == "invalid_input"
                            or st_t == "invalid_input"
                            or st_b == "invalid_input"
                            or val_t is None
                            or val_b is None
                        ):
                            w = "; ".join(
                                p for p in [
                                    comp_msg if comp_st == "invalid_input" else "",
                                    msg_t if st_t == "invalid_input" else "",
                                    f"Năm gốc {base_year}: {msg_b}" if st_b == "invalid_input" else "",
                                ] if p
                            )
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "invalid_input", w, src_trend))
                        elif val_b == 0:
                            w = f"Giá trị năm gốc ({base_year}) của {item} bằng 0"
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "zero_denominator", w, src_trend))
                        elif val_b < 0:
                            w = f"Giá trị năm gốc ({base_year}) của {item} âm ({val_b:,.2f})"
                            results.append(_make_result_row(cid, yr, icb, m_trend, None, "index", "invalid_denominator", w, src_trend))
                        else:
                            idx_val = (val_t / val_b) * 100.0
                            results.append(_make_result_row(cid, yr, icb, m_trend, idx_val, "index", "ok", "", src_trend))

    return pd.DataFrame(results, columns=RATIO_RESULT_COLUMNS)


def build_horizontal_summary_table(
    horizontal_results_df: pd.DataFrame,
    financials_df: pd.DataFrame,
    company_id: str,
    items: Optional[Sequence[str]] = None,
    years: Sequence[int] = DEFAULT_ANALYSIS_YEARS,
    display_divisor: float = 1_000_000_000.0,
) -> pd.DataFrame:
    """Tạo bảng tổng hợp khoản mục × năm (giá trị gốc, chênh lệch, YoY %, chỉ số xu hướng)
    phục vụ báo cáo và biểu đồ đường (giữ NaN tại năm thiếu hoặc năm trùng khóa, không nối giả bằng 0).
    """
    cid = str(company_id).strip().upper()
    target_items = list(items) if items is not None else list(DEFAULT_HORIZONTAL_ITEMS)

    fin_c = financials_df.copy()
    fin_c["_cid"] = fin_c["company_id"].astype(str).str.strip().str.upper()
    fin_c = fin_c[fin_c["_cid"] == cid]

    res_c = horizontal_results_df[
        horizontal_results_df["company_id"].astype(str).str.strip().str.upper() == cid
    ]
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
            # Chặn hiển thị giá trị gốc nếu năm bị trùng khóa (len(sub) != 1)
            if len(sub) == 1:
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
        {
            "company_id": "SIM_HOR_FULL", "year": 2021, "industry_icb_l3": "DEMO",
            "period_start": "2021-01-01", "period_end": "2021-12-31",
            "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated",
            "source": "BCTC_2021_SIM", "revenue": 800,
        },
        {
            "company_id": "SIM_HOR_FULL", "year": 2024, "industry_icb_l3": "DEMO",
            "period_start": "2024-01-01", "period_end": "2024-12-31",
            "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated",
            "source": "BCTC_2024_SIM", "revenue": 1000, "assets_end": 1400, "operating_cash_flow": 150,
        },
        {
            "company_id": "SIM_HOR_FULL", "year": 2025, "industry_icb_l3": "DEMO",
            "period_start": "2025-01-01", "period_end": "2025-12-31",
            "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated",
            "source": "BCTC_2025_SIM", "revenue": 1200, "assets_end": 1600, "operating_cash_flow": 180,
        },
    ])
    out = run_horizontal_analysis(sim_df, items=["revenue", "assets_end", "operating_cash_flow"], base_year=2021)
    print(out[out["year"] == 2025][["company_id", "year", "metric", "value", "unit", "status", "source"]].to_string(index=False))
