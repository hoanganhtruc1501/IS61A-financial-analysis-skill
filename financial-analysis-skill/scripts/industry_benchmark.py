"""So sánh trung vị mẫu / cùng ngành (Industry Benchmarking — IS61A).

Triển khai đúng đặc tả tại:
- references/industry_benchmark.md (v1.2)
- references/financial_formulas.md (Mục C)
- references/data_dictionary.md (Mục 9.2 & 12.1)
- QUY TRÌNH PHÂN CÔNG VÀ TRIỂN KHAI FINANCIAL ANALYSIS SKILL

Đầu ra:
1. `Ratio_Results` (15 cột) đã điền industry_median, industry_q1, industry_q3,
   peer_count, peer_set_id, gap; bảo đảm khóa duy nhất `(company_id, year, metric)`
   và giữ nguyên status gốc của các chỉ tiêu hợp lệ không xung đột.
2. `Industry_Benchmark` (12 cột) tổng hợp theo khóa duy nhất
   `(year, industry_icb_l3, metric, peer_set_id)`.

Cập nhật theo review kỹ thuật:
1. Giữ cố định tập 4 doanh nghiệp (`GROUP_4_LOGISTICS_EX_TMS`: GMD, VSC, PVT, HAH) cho tất cả
   kết quả so sánh (`peer_count = 4` cho cả TMS, GMD, VSC, PVT, HAH). Chế độ leave-one-out
   (`inclusive=False`) tự gán mã `peer_set_id` riêng (`<base>__LOO_EX_<company_id>`) kèm giải thích.
2. Bảo đảm khóa `(year, industry_icb_l3, metric, peer_set_id)` trong `Industry_Benchmark`
   luôn duy nhất khi có nhiều phạm vi BCTC (`__CONSOLIDATED` / `__SEPARATE`), phương pháp hoặc đơn vị,
   giữ nguyên schema 12 cột.
3. Không tính benchmark khi doanh nghiệp thiếu hoặc sai phạm vi BCTC (`statement_scope` khác
   `consolidated`/`separate`): loại khỏi tập tính trung vị; nếu toàn bộ DN thiếu phạm vi thì trả
   `peer_count = 0`, `status = not_comparable` ở `Industry_Benchmark` và giữ `status` gốc ở `Ratio_Results`.
4. Khóa chặt danh sách 5 DN (`GMD, VSC, TMS, PVT, HAH`) cho `GROUP_5_LOGISTICS` (và 4 DN loại TMS
   cho `GROUP_4_LOGISTICS_EX_TMS`); tự đổi sang `CUSTOM_PEER_SET` khi truyền danh sách tùy chỉnh khác.
5. Bảo đảm khóa duy nhất `(company_id, year, metric)` ở `Ratio_Results`:
   - Bản ghi trùng hoàn toàn: loại trùng còn 1 dòng duy nhất và ghi nhận cảnh báo loại trùng.
   - Bản ghi trùng khóa nhưng giá trị/thuộc tính khác nhau: gộp còn 1 dòng bị chặn (`value = NaN`,
     `status = invalid_input`, `gap = NaN`), loại khỏi tập tính trung vị và ghi rõ cảnh báo xung đột.
6. Chuẩn hóa chặt chẽ cờ boolean `is_simulated` và `exclude_from_benchmark` (không dùng `bool(...)`
   trực tiếp để tránh hiểu nhầm chuỗi `"false"`, `"0"`, `"no"` hoặc `NaN` thành `True`).
"""

from __future__ import annotations

import copy
import math
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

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

INDUSTRY_BENCHMARK_COLUMNS: List[str] = [
    "year",
    "industry_icb_l3",
    "metric",
    "peer_set_id",
    "unit",
    "industry_median",
    "industry_q1",
    "industry_q3",
    "peer_count",
    "status",
    "warning",
    "source",
]

DEFAULT_PEER_SET_ID = "GROUP_5_LOGISTICS"
EXCLUSIVE_PEER_SET_ID = "GROUP_4_LOGISTICS_EX_TMS"
CUSTOM_PEER_SET_ID = "CUSTOM_PEER_SET"

DEFAULT_GROUP_5_TICKERS: Tuple[str, ...] = ("GMD", "VSC", "TMS", "PVT", "HAH")
DEFAULT_GROUP_4_EX_TMS_TICKERS: Tuple[str, ...] = ("GMD", "VSC", "PVT", "HAH")

VALID_SCOPES = {"consolidated", "separate"}
ICB_LEGACY_CODE = "2770"
ICB_CURRENT_CODE = "502060"

_TRUE_STRINGS = {"true", "1", "yes", "y", "t"}
_FALSE_STRINGS = {"false", "0", "no", "n", "f", "", "nan", "none", "null", "na"}

_SCOPE_RE = re.compile(r"\bscope\s*=\s*([a-zA-Z0-9_\-]+)", re.IGNORECASE)
_BASE_YEAR_RE = re.compile(r"\bbase_year\s*=\s*(\d{4})\b", re.IGNORECASE)
_METHOD_RE = re.compile(r"(?:method|phương pháp)\s*[:=]\s*([a-zA-Z0-9_\-]+)", re.IGNORECASE)
_TIMING_RE = re.compile(r"\b(retrospective|point_in_time)\b", re.IGNORECASE)


def _is_missing(val: Any) -> bool:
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


def _to_finite_float(val: Any) -> Optional[float]:
    if _is_missing(val) or isinstance(val, (bool, np.bool_)):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _parse_bool_flag(val: Any) -> Tuple[bool, bool]:
    """Chuẩn hóa cờ boolean (`is_simulated`, `exclude_from_benchmark`).

    Trả về `(flag_bool, is_invalid)`:
    - `None`, `NaN`, `pd.NA`, `""`, `"false"`, `"0"`, `"no"`, `0`, `False` -> `(False, False)`.
    - `"true"`, `"1"`, `"yes"`, `1`, `True` -> `(True, False)`.
    - Giá trị không hợp lệ khác (ví dụ `"maybe"`, `2`, `inf`) -> `(False, True)` để gắn cảnh báo
      mà không loại nhầm doanh nghiệp hợp lệ.
    """
    if _is_missing(val):
        return False, False
    if isinstance(val, (bool, np.bool_)):
        return bool(val), False
    if isinstance(val, (int, float, np.number)):
        fval = float(val)
        if not math.isfinite(fval):
            return False, True
        if fval == 1.0:
            return True, False
        if fval == 0.0:
            return False, False
        return False, True
    if isinstance(val, str):
        s = val.strip().lower()
        if s in _TRUE_STRINGS:
            return True, False
        if s in _FALSE_STRINGS:
            return False, False
        return False, True
    return False, True


def _is_simulated_company(company_id: str, row: Optional[Dict[str, Any]] = None) -> bool:
    if row is not None:
        sim_flag, _ = _parse_bool_flag(row.get("is_simulated"))
        if sim_flag:
            return True
    cid = str(company_id).strip().upper()
    return cid.startswith("SIM_") or cid == "SIM"


def _is_excluded_from_benchmark(row: Dict[str, Any]) -> bool:
    if _is_simulated_company(str(row.get("company_id", "")), row):
        return True
    if row.get("_is_conflicting_duplicate", False):
        return True
    if str(row.get("status", "")).strip() != "ok":
        return True
    if _to_finite_float(row.get("value")) is None:
        return True
    excl_flag, _ = _parse_bool_flag(row.get("exclude_from_benchmark"))
    if excl_flag:
        return True
    warn = str(row.get("warning", "")).lower()
    if "not_comparable" in warn and ("benchmark" in warn or "loại khỏi" in warn or "tách khỏi" in warn):
        return True
    return False


def _append_warning(existing: Any, note: str) -> str:
    ex_str = "" if _is_missing(existing) else str(existing).strip()
    note_clean = note.strip()
    if not note_clean:
        return ex_str
    if not ex_str:
        return note_clean
    if note_clean in ex_str:
        return ex_str
    return f"{ex_str}; {note_clean}"


def _extract_scope_info(
    row: Dict[str, Any],
    scope_lookup: Dict[Tuple[str, int], str],
) -> Tuple[str, str]:
    """Trích xuất phạm vi BCTC và kiểm tra hợp lệ (`consolidated` / `separate`).

    Trả về `(scope_norm, scope_status)` với `scope_status` thuộc `{'ok', 'missing', 'invalid'}`.
    """
    raw_scope: Optional[str] = None
    if not _is_missing(row.get("statement_scope")):
        raw_scope = str(row["statement_scope"]).strip().lower()
    else:
        cid = "" if _is_missing(row.get("company_id")) else str(row["company_id"]).strip().upper()
        yr_f = _to_finite_float(row.get("year"))
        if cid and yr_f is not None and (cid, int(yr_f)) in scope_lookup:
            raw_scope = scope_lookup[(cid, int(yr_f))].strip().lower()
        else:
            src = "" if _is_missing(row.get("source")) else str(row["source"])
            m = _SCOPE_RE.search(src)
            if m:
                raw_scope = m.group(1).strip().lower()

    if not raw_scope:
        return "", "missing"
    if raw_scope not in VALID_SCOPES:
        return raw_scope, "invalid"
    return raw_scope, "ok"


def _extract_method_signature(row: Dict[str, Any]) -> str:
    """Tạo khóa phương pháp để tránh trộn proxy vs credit, năm gốc trend_index khác nhau,
    hoặc phương pháp hồi cứu vs point-in-time.
    """
    parts: List[str] = []
    if not _is_missing(row.get("method")):
        parts.append(f"method={str(row['method']).strip().lower()}")
    src = "" if _is_missing(row.get("source")) else str(row["source"])
    warn = "" if _is_missing(row.get("warning")) else str(row["warning"])
    combined = f"{src}; {warn}"

    m_base = _BASE_YEAR_RE.search(combined)
    if m_base:
        parts.append(f"base_year={m_base.group(1)}")

    m_meth = _METHOD_RE.search(combined)
    if m_meth and not any(p.startswith("method=") for p in parts):
        parts.append(f"method={m_meth.group(1).lower()}")

    m_time = _TIMING_RE.search(combined)
    if m_time:
        parts.append(f"timing={m_time.group(1).lower()}")

    return "|".join(parts)


def _sanitize_id_token(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", text.strip().upper()).strip("_")
    return cleaned or "NA"


def _resolve_peer_set_policy(
    peer_set_id: str,
    peer_companies: Optional[Sequence[str]],
) -> Tuple[str, Optional[set], str]:
    """Cố định danh sách doanh nghiệp cho các mã tập chuẩn và ngăn gán nhầm mã `GROUP_5_LOGISTICS`."""
    pid = str(peer_set_id).strip() or DEFAULT_PEER_SET_ID

    if peer_companies is None:
        if pid == DEFAULT_PEER_SET_ID:
            return pid, set(DEFAULT_GROUP_5_TICKERS), ""
        if pid == EXCLUSIVE_PEER_SET_ID:
            return pid, set(DEFAULT_GROUP_4_EX_TMS_TICKERS), ""
        return pid, None, ""

    explicit_set = {str(c).strip().upper() for c in peer_companies if not _is_missing(c)}

    if pid == DEFAULT_PEER_SET_ID and explicit_set != set(DEFAULT_GROUP_5_TICKERS):
        warn = (
            f"Danh sách peer_companies ({','.join(sorted(explicit_set))}) khác tập cố định 5 DN "
            f"({','.join(DEFAULT_GROUP_5_TICKERS)}); đổi peer_set_id thành {CUSTOM_PEER_SET_ID}"
        )
        return CUSTOM_PEER_SET_ID, explicit_set, warn

    if pid == EXCLUSIVE_PEER_SET_ID and explicit_set != set(DEFAULT_GROUP_4_EX_TMS_TICKERS):
        warn = (
            f"Danh sách peer_companies ({','.join(sorted(explicit_set))}) khác tập cố định 4 DN loại TMS "
            f"({','.join(DEFAULT_GROUP_4_EX_TMS_TICKERS)}); đổi peer_set_id thành {CUSTOM_PEER_SET_ID}"
        )
        return CUSTOM_PEER_SET_ID, explicit_set, warn

    return pid, explicit_set, ""


def _values_equal(v1: Optional[float], raw1: Any, v2: Optional[float], raw2: Any) -> bool:
    if v1 is not None and v2 is not None:
        return abs(v1 - v2) <= 1e-12
    if v1 is None and v2 is None:
        m1 = _is_missing(raw1)
        m2 = _is_missing(raw2)
        if m1 and m2:
            return True
        if m1 != m2:
            return False
        return str(raw1).strip() == str(raw2).strip()
    return False


def _rows_are_exact_duplicates(
    r1: Dict[str, Any],
    r2: Dict[str, Any],
    sc_map: Dict[Tuple[str, int], str],
) -> bool:
    """Xác định hai bản ghi cùng khóa `(company_id, year, metric)` có trùng hoàn toàn hay không."""
    v1 = _to_finite_float(r1.get("value"))
    v2 = _to_finite_float(r2.get("value"))
    if not _values_equal(v1, r1.get("value"), v2, r2.get("value")):
        return False

    for field in ("unit", "status", "industry_icb_l3"):
        s1 = "" if _is_missing(r1.get(field)) else str(r1.get(field)).strip()
        s2 = "" if _is_missing(r2.get(field)) else str(r2.get(field)).strip()
        if s1 != s2:
            return False

    if _extract_scope_info(r1, sc_map) != _extract_scope_info(r2, sc_map):
        return False
    if _extract_method_signature(r1) != _extract_method_signature(r2):
        return False
    if _parse_bool_flag(r1.get("is_simulated"))[0] != _parse_bool_flag(r2.get("is_simulated"))[0]:
        return False
    if _parse_bool_flag(r1.get("exclude_from_benchmark"))[0] != _parse_bool_flag(r2.get("exclude_from_benchmark"))[0]:
        return False

    return True


def _deduplicate_and_resolve_ratio_rows(
    raw_rows: List[Dict[str, Any]],
    sc_map: Dict[Tuple[str, int], str],
) -> List[Dict[str, Any]]:
    """Chuẩn hóa cờ boolean và bảo đảm khóa duy nhất `(company_id, year, metric)` cho đầu ra `Ratio_Results`.

    - Bản ghi trùng hoàn toàn: giữ 1 bản ghi duy nhất, loại trùng có ghi nhận tại `warning`.
    - Bản ghi trùng khóa nhưng giá trị/thuộc tính khác nhau: gộp còn 1 dòng duy nhất bị chặn
      (`value = NaN`, `status = invalid_input`, `gap = NaN`, gắn cờ `_is_conflicting_duplicate = True`)
      để loại khỏi tập tính trung vị và không tính `gap` cho đến khi xác minh.
    """
    normalized_rows: List[Dict[str, Any]] = []
    for row in raw_rows:
        r = copy.deepcopy(row)
        for flag_col in ("is_simulated", "exclude_from_benchmark"):
            if flag_col in r:
                raw_flag = r.get(flag_col)
                parsed_flag, flag_invalid = _parse_bool_flag(raw_flag)
                r[flag_col] = parsed_flag
                if flag_invalid:
                    r["warning"] = _append_warning(
                        r.get("warning", ""),
                        f"Giá trị cờ {flag_col}={raw_flag!r} không hợp lệ; chuẩn hóa thành False để tránh loại nhầm dữ liệu",
                    )
        normalized_rows.append(r)

    key_order: List[Tuple[str, int, str]] = []
    grouped: Dict[Tuple[str, int, str], List[Dict[str, Any]]] = {}
    passthrough_rows: List[Dict[str, Any]] = []

    for r in normalized_rows:
        cid = "" if _is_missing(r.get("company_id")) else str(r["company_id"]).strip().upper()
        yr_f = _to_finite_float(r.get("year"))
        metric = "" if _is_missing(r.get("metric")) else str(r["metric"]).strip()
        if not cid or yr_f is None or not metric:
            passthrough_rows.append(r)
            continue
        key = (cid, int(yr_f), metric)
        if key not in grouped:
            grouped[key] = []
            key_order.append(key)
        grouped[key].append(r)

    resolved: List[Dict[str, Any]] = []

    for key in key_order:
        cid, yr, metric = key
        grp = grouped[key]
        if len(grp) == 1:
            resolved.append(grp[0])
            continue

        first = grp[0]
        all_exact = all(_rows_are_exact_duplicates(first, other, sc_map) for other in grp[1:])

        distinct_sources: List[str] = []
        for g in grp:
            s = "" if _is_missing(g.get("source")) else str(g["source"]).strip()
            if s and s not in distinct_sources:
                distinct_sources.append(s)

        if all_exact:
            kept = copy.deepcopy(first)
            if distinct_sources:
                kept["source"] = " | ".join(distinct_sources) if len(distinct_sources) > 1 else distinct_sources[0]
            kept["warning"] = _append_warning(
                kept.get("warning", ""),
                f"Phát hiện {len(grp)} bản ghi trùng hoàn toàn cho khóa ({cid}, {yr}, {metric}); "
                f"đã loại bỏ {len(grp) - 1} bản ghi trùng và giữ 1 bản ghi duy nhất",
            )
            resolved.append(kept)
        else:
            val_desc: List[str] = []
            units_seen: set = set()
            icbs_seen: set = set()
            scopes_seen: set = set()
            methods_seen: set = set()
            valid_scopes_only = True
            all_sim = True

            for g in grp:
                v_num = _to_finite_float(g.get("value"))
                st_g = "" if _is_missing(g.get("status")) else str(g["status"]).strip()
                val_desc.append(f"{v_num:g} ({st_g})" if v_num is not None else f"N/A ({st_g})")

                u_g = "" if _is_missing(g.get("unit")) else str(g["unit"]).strip()
                if u_g:
                    units_seen.add(u_g)
                icb_g = "" if _is_missing(g.get("industry_icb_l3")) else str(g["industry_icb_l3"]).strip()
                if icb_g:
                    icbs_seen.add(icb_g)
                sc_val, sc_st = _extract_scope_info(g, sc_map)
                if sc_st == "ok":
                    scopes_seen.add(sc_val)
                else:
                    valid_scopes_only = False
                methods_seen.add(_extract_method_signature(g))
                if not _is_simulated_company(cid, g):
                    all_sim = False

            unit_out = next(iter(units_seen)) if len(units_seen) == 1 else ""
            icb_out = next(iter(icbs_seen)) if len(icbs_seen) == 1 else ""
            scope_out = next(iter(scopes_seen)) if (valid_scopes_only and len(scopes_seen) == 1) else ""
            method_out = next(iter(methods_seen)) if len(methods_seen) == 1 else ""

            src_merged = " | ".join(distinct_sources) if distinct_sources else "N/A"
            src_out = f"DUPLICATE_CONFLICT({len(grp)} rows: {src_merged})"

            conflict_warn = (
                f"Xung đột trùng khóa ({cid}, {yr}, {metric}) ({len(grp)} bản ghi khác nhau: "
                f"{'; '.join(val_desc)}); chặn sử dụng trong tập trung vị và không tính gap cho đến khi xác minh"
            )

            blocked_row: Dict[str, Any] = {
                "company_id": cid,
                "year": yr,
                "industry_icb_l3": icb_out,
                "metric": metric,
                "value": np.nan,
                "unit": unit_out,
                "industry_median": np.nan,
                "industry_q1": np.nan,
                "industry_q3": np.nan,
                "peer_count": 0,
                "peer_set_id": "",
                "gap": np.nan,
                "status": "invalid_input",
                "warning": conflict_warn,
                "source": src_out,
                "is_simulated": all_sim,
                "exclude_from_benchmark": True,
                "_is_conflicting_duplicate": True,
                "_resolved_scope": scope_out,
                "_resolved_method": method_out,
            }
            resolved.append(blocked_row)

    resolved.extend(passthrough_rows)
    return resolved


def quantile_linear(values: Sequence[float], q: float) -> float:
    """Tính phân vị theo nội suy tuyến tính trên dãy số thực hữu hạn không rỗng.
    Khớp tuyệt đối Excel `QUARTILE.INC` / `MEDIAN` và Pandas `Series.quantile(q, interpolation="linear")`.
    """
    if not values:
        raise ValueError("values không được rỗng")
    if not (0.0 <= q <= 1.0):
        raise ValueError("q phải nằm trong [0, 1]")
    s = sorted(float(v) for v in values)
    n = len(s)
    if n == 1:
        return s[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    frac = pos - lo
    return s[lo] + frac * (s[hi] - s[lo])


def compute_peer_stats(
    peer_values: Sequence[float],
    *,
    inclusive_of_target: bool = True,
    peer_set_id: str = DEFAULT_PEER_SET_ID,
) -> Dict[str, Any]:
    """Tính median, Q1, Q3, peer_count, status và warning theo 4 ngưỡng cỡ mẫu."""
    clean = [float(v) for v in peer_values if _to_finite_float(v) is not None]
    n = len(clean)

    base_pid = peer_set_id.split("__")[0]
    is_fixed_sample = base_pid in (DEFAULT_PEER_SET_ID, EXCLUSIVE_PEER_SET_ID)
    sample_label = (
        "trung vị mẫu so sánh (không phải trung vị toàn ngành)"
        if is_fixed_sample
        else f"trung vị nhóm {peer_set_id}"
    )

    if n == 0:
        return {
            "industry_median": np.nan,
            "industry_q1": np.nan,
            "industry_q3": np.nan,
            "peer_count": 0,
            "status": "missing_input",
            "warning": "Không có quan sát peer hợp lệ (peer_count=0)",
        }

    med = quantile_linear(clean, 0.5)

    if n in (1, 2):
        warn = f"Cỡ mẫu rất nhỏ (peer_count={n}, {sample_label}); chỉ tính trung vị, để trống Q1/Q3"
        if n == 1 and inclusive_of_target:
            warn = _append_warning(
                warn,
                "peer_count=1 ở chế độ inclusive (median=value, gap=0 không có ý nghĩa so sánh peer)",
            )
        return {
            "industry_median": med,
            "industry_q1": np.nan,
            "industry_q3": np.nan,
            "peer_count": n,
            "status": "ok",
            "warning": warn,
        }

    q1 = quantile_linear(clean, 0.25)
    q3 = quantile_linear(clean, 0.75)

    if n in (3, 4):
        warn = f"Cỡ mẫu nhỏ (peer_count={n} < 5, {sample_label}); diễn giải tứ phân vị thận trọng"
        return {
            "industry_median": med,
            "industry_q1": q1,
            "industry_q3": q3,
            "peer_count": n,
            "status": "ok",
            "warning": warn,
        }

    warn = f"Sử dụng {sample_label}" if is_fixed_sample else ""
    return {
        "industry_median": med,
        "industry_q1": q1,
        "industry_q3": q3,
        "peer_count": n,
        "status": "ok",
        "warning": warn,
    }


def _assign_unique_group_peer_set_ids(
    all_groups: List[Tuple[int, str, str, str, str, str]],
    icb_codes_seen: Dict[Tuple[int, str, str, str, str, str], set],
    *,
    base_peer_set_id: str,
    group_by_icb: bool,
) -> Dict[Tuple[int, str, str, str, str, str], str]:
    """Tạo `peer_set_id` duy nhất cho từng nhóm so sánh để đảm bảo bảng `Industry_Benchmark`
    KHÔNG BAO GIỜ trùng khóa `(year, industry_icb_l3, metric, peer_set_id)`.
    """
    buckets: Dict[Tuple[int, str, str], List[Tuple[int, str, str, str, str, str]]] = {}

    for gkey in all_groups:
        yr, icb_key, metric, unit, scope_key, method_key = gkey
        codes = icb_codes_seen.get(gkey, set())
        icb_out = icb_key if group_by_icb else (next(iter(codes)) if len(codes) == 1 else "")
        buckets.setdefault((yr, icb_out, metric), []).append(gkey)

    pid_map: Dict[Tuple[int, str, str, str, str, str], str] = {}
    used_schema_keys: set = set()

    for (yr, icb_out, metric), gkeys in buckets.items():
        distinct_scopes = {gk[4] for gk in gkeys}
        distinct_methods = {gk[5] for gk in gkeys}
        distinct_units = {gk[3] for gk in gkeys}
        has_multi_groups = len(gkeys) > 1

        for gk in gkeys:
            _, _, _, unit, scope_key, method_key = gk
            suffixes: List[str] = []

            if len(distinct_scopes) > 1 or (scope_key and scope_key != "consolidated"):
                if scope_key:
                    suffixes.append(_sanitize_id_token(scope_key))
            elif has_multi_groups and scope_key:
                suffixes.append(_sanitize_id_token(scope_key))

            if len(distinct_methods) > 1 and method_key:
                suffixes.append(_sanitize_id_token(method_key))

            if len(distinct_units) > 1 and unit:
                suffixes.append(f"UNIT_{_sanitize_id_token(unit)}")

            candidate = base_peer_set_id if not suffixes else f"{base_peer_set_id}__{'__'.join(suffixes)}"

            final_pid = candidate
            seq = 2
            while (yr, icb_out, metric, final_pid) in used_schema_keys:
                final_pid = f"{candidate}__G{seq}"
                seq += 1

            used_schema_keys.add((yr, icb_out, metric, final_pid))
            pid_map[gk] = final_pid

    return pid_map


def apply_industry_benchmark(
    ratio_rows: Iterable[Dict[str, Any]],
    *,
    peer_set_id: str = DEFAULT_PEER_SET_ID,
    peer_companies: Optional[Sequence[str]] = None,
    inclusive: bool = True,
    group_by_icb: bool = False,
    group_by_statement_scope: bool = True,
    group_by_method: bool = True,
    require_statement_scope: bool = True,
    scope_lookup: Optional[Dict[Tuple[str, int], str]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Lõi tính benchmark dạng danh sách dict (tương thích ngược và gọi nội bộ bởi `run_industry_benchmark`)."""
    effective_base_pid, allowed_peers, policy_warn = _resolve_peer_set_policy(peer_set_id, peer_companies)
    sc_map = scope_lookup or {}

    # Bước 0: Chuẩn hóa cờ boolean (Lỗi 4) & xử lý triệt để trùng khóa (company_id, year, metric) (Lỗi 3)
    raw_rows = _deduplicate_and_resolve_ratio_rows([copy.deepcopy(r) for r in ratio_rows], sc_map)

    # Bước 1: Thu thập tập quan sát hợp lệ vào pool
    pool: Dict[Tuple[int, str, str, str, str, str], Dict[str, Tuple[float, str]]] = {}
    icb_codes_seen: Dict[Tuple[int, str, str, str, str, str], set] = {}
    missing_scope_groups: Dict[Tuple[int, str, str, str], str] = {}

    for row in raw_rows:
        cid = "" if _is_missing(row.get("company_id")) else str(row["company_id"]).strip()
        cid_upper = cid.upper()
        if not cid_upper or _is_simulated_company(cid_upper, row):
            continue

        yr_f = _to_finite_float(row.get("year"))
        if yr_f is None:
            continue
        yr = int(yr_f)
        metric = str(row.get("metric", "")).strip()
        unit = "" if _is_missing(row.get("unit")) else str(row["unit"]).strip()
        icb = "" if _is_missing(row.get("industry_icb_l3")) else str(row["industry_icb_l3"]).strip()
        icb_key = icb if group_by_icb else ""

        if row.get("_is_conflicting_duplicate", False):
            continue

        scope_val, scope_st = _extract_scope_info(row, sc_map)
        if group_by_statement_scope and require_statement_scope and scope_st != "ok":
            reason = (
                "Thiếu thông tin phạm vi BCTC (statement_scope); không tính benchmark khi chưa xác định consolidated hay separate"
                if scope_st == "missing"
                else f"Phạm vi BCTC không hợp lệ (statement_scope={scope_val!r}); không đưa vào tập benchmark"
            )
            missing_scope_groups[(yr, icb_key, metric, unit)] = reason
            continue

        if allowed_peers is not None and cid_upper not in allowed_peers:
            continue
        if _is_excluded_from_benchmark(row):
            continue

        scope_key = scope_val if group_by_statement_scope else ""
        method_key = _extract_method_signature(row) if group_by_method else ""
        gkey = (yr, icb_key, metric, unit, scope_key, method_key)
        val = _to_finite_float(row.get("value"))
        if val is None:
            continue

        pool.setdefault(gkey, {})
        icb_codes_seen.setdefault(gkey, set())
        if icb:
            icb_codes_seen[gkey].add(icb)

        if cid_upper not in pool[gkey]:
            pool[gkey][cid_upper] = (val, cid_upper)

    # Bước 2: Kiểm tra cảnh báo trộn mã ICB L3 (502060 vs 2770) hoặc ICB trống
    icb_warnings: Dict[Tuple[int, str, str, str, str, str], str] = {}
    for gkey, codes in icb_codes_seen.items():
        if ICB_LEGACY_CODE in codes and ICB_CURRENT_CODE in codes:
            icb_warnings[gkey] = (
                "Phát hiện trộn mã phân ngành ICB L3 (502060 và 2770); cần chuẩn hóa cùng một phiên bản"
            )
        elif not codes:
            icb_warnings[gkey] = "Chưa xác minh mã industry_icb_l3; giữ khóa ICB tạm trống cho mẫu so sánh"

    # Bước 3: Xác định danh sách nhóm hợp lệ (đã xác định scope nếu yêu cầu) và gắn peer_set_id duy nhất
    all_groups: List[Tuple[int, str, str, str, str, str]] = []
    seen_groups: set = set()
    rows_by_gkey: Dict[Tuple[int, str, str, str, str, str], List[str]] = {}

    for row in raw_rows:
        cid = "" if _is_missing(row.get("company_id")) else str(row["company_id"]).strip()
        cid_upper = cid.upper()
        if not cid_upper or _is_simulated_company(cid_upper, row):
            continue
        if row.get("_is_conflicting_duplicate", False):
            continue
        yr_f = _to_finite_float(row.get("year"))
        if yr_f is None:
            continue
        yr = int(yr_f)
        metric = str(row.get("metric", "")).strip()
        unit = "" if _is_missing(row.get("unit")) else str(row["unit"]).strip()
        icb = "" if _is_missing(row.get("industry_icb_l3")) else str(row["industry_icb_l3"]).strip()
        icb_key = icb if group_by_icb else ""

        scope_val, scope_st = _extract_scope_info(row, sc_map)
        if group_by_statement_scope and require_statement_scope and scope_st != "ok":
            continue

        scope_key = scope_val if group_by_statement_scope else ""
        method_key = _extract_method_signature(row) if group_by_method else ""
        gkey = (yr, icb_key, metric, unit, scope_key, method_key)
        if gkey not in seen_groups:
            seen_groups.add(gkey)
            all_groups.append(gkey)
        rows_by_gkey.setdefault(gkey, [])
        if cid_upper not in rows_by_gkey[gkey]:
            rows_by_gkey[gkey].append(cid_upper)

    group_pid_map = _assign_unique_group_peer_set_ids(
        all_groups,
        icb_codes_seen,
        base_peer_set_id=effective_base_pid,
        group_by_icb=group_by_icb,
    )

    # Bước 4: Xây dựng bảng Industry_Benchmark (12 cột, cam kết khóa duy nhất)
    benchmark_rows: List[Dict[str, Any]] = []
    emitted_bench_keys: set = set()
    valid_group_triples = {(g[0], g[1], g[2]) for g in all_groups}

    def _emit_benchmark_row(
        *,
        yr: int,
        icb_out: str,
        metric: str,
        pid_out: str,
        unit: str,
        stats: Dict[str, Any],
        warn: str,
        src: str,
    ) -> None:
        key4 = (yr, icb_out, metric, pid_out)
        if key4 in emitted_bench_keys:
            return
        emitted_bench_keys.add(key4)
        benchmark_rows.append(
            {
                "year": yr,
                "industry_icb_l3": icb_out,
                "metric": metric,
                "peer_set_id": pid_out,
                "unit": unit,
                "industry_median": stats["industry_median"],
                "industry_q1": stats["industry_q1"],
                "industry_q3": stats["industry_q3"],
                "peer_count": int(stats["peer_count"]),
                "status": stats["status"],
                "warning": warn,
                "source": src,
            }
        )

    for gkey in all_groups:
        yr, icb_key, metric, unit, scope_key, method_key = gkey
        members = pool.get(gkey, {})
        codes = icb_codes_seen.get(gkey, set())
        icb_out = icb_key if group_by_icb else (next(iter(codes)) if len(codes) == 1 else "")
        grp_pid = group_pid_map[gkey]

        if inclusive:
            vals = [v for v, _ in members.values()]
            tickers = sorted(orig_cid for _, orig_cid in members.values())
            stats = compute_peer_stats(
                vals,
                inclusive_of_target=True,
                peer_set_id=grp_pid,
            )
            warn = stats["warning"]
            if policy_warn:
                warn = _append_warning(warn, policy_warn)
            if gkey in icb_warnings:
                warn = _append_warning(warn, icb_warnings[gkey])

            src_parts = [f"peer_set={grp_pid}", "mode=fixed_peer_set", f"peers={','.join(tickers)}"]
            if scope_key:
                src_parts.append(f"scope={scope_key}")
            if method_key:
                src_parts.append(method_key)

            _emit_benchmark_row(
                yr=yr,
                icb_out=icb_out,
                metric=metric,
                pid_out=grp_pid,
                unit=unit,
                stats=stats,
                warn=warn,
                src="; ".join(src_parts),
            )
        else:
            for target_cid in sorted(rows_by_gkey.get(gkey, [])):
                loo_pid = f"{grp_pid}__LOO_EX_{target_cid}"
                sub_members = {k: v for k, v in members.items() if k != target_cid}
                vals = [v for v, _ in sub_members.values()]
                tickers = sorted(orig_cid for _, orig_cid in sub_members.values())
                stats = compute_peer_stats(
                    vals,
                    inclusive_of_target=False,
                    peer_set_id=loo_pid,
                )
                warn = _append_warning(
                    stats["warning"],
                    f"Phương pháp leave-one-out: loại chính doanh nghiệp {target_cid} khỏi tập so sánh",
                )
                if policy_warn:
                    warn = _append_warning(warn, policy_warn)
                if gkey in icb_warnings:
                    warn = _append_warning(warn, icb_warnings[gkey])

                src_parts = [
                    f"peer_set={loo_pid}",
                    f"mode=leave_one_out(ex={target_cid})",
                    f"peers={','.join(tickers)}",
                ]
                if scope_key:
                    src_parts.append(f"scope={scope_key}")
                if method_key:
                    src_parts.append(method_key)

                _emit_benchmark_row(
                    yr=yr,
                    icb_out=icb_out,
                    metric=metric,
                    pid_out=loo_pid,
                    unit=unit,
                    stats=stats,
                    warn=warn,
                    src="; ".join(src_parts),
                )

    for (yr, icb_key, metric, unit), miss_reason in sorted(missing_scope_groups.items()):
        if (yr, icb_key, metric) not in valid_group_triples:
            pid_miss = f"{effective_base_pid}__UNSPECIFIED_SCOPE"
            warn_m = _append_warning(miss_reason, policy_warn) if policy_warn else miss_reason
            _emit_benchmark_row(
                yr=yr,
                icb_out=icb_key,
                metric=metric,
                pid_out=pid_miss,
                unit=unit,
                stats={
                    "industry_median": np.nan,
                    "industry_q1": np.nan,
                    "industry_q3": np.nan,
                    "peer_count": 0,
                    "status": "not_comparable",
                    "warning": warn_m,
                },
                warn=warn_m,
                src=f"peer_set={pid_miss}; mode=blocked_missing_scope; peers=",
            )

    # Bước 5: Điền cột benchmark vào từng dòng Ratio_Results (15 cột, khóa duy nhất)
    enriched_rows: List[Dict[str, Any]] = []
    for row in raw_rows:
        out = {col: row.get(col, "") for col in RATIO_RESULT_COLUMNS}
        cid = "" if _is_missing(out["company_id"]) else str(out["company_id"]).strip()
        cid_upper = cid.upper()
        out["company_id"] = cid_upper
        out["industry_icb_l3"] = "" if _is_missing(out["industry_icb_l3"]) else str(out["industry_icb_l3"]).strip()
        out["warning"] = "" if _is_missing(out["warning"]) else str(out["warning"]).strip()
        out["source"] = "" if _is_missing(out["source"]) else str(out["source"]).strip()

        val_num = _to_finite_float(out["value"])
        out["value"] = np.nan if val_num is None else val_num

        # 5a. Dữ liệu mô phỏng SIM_* luôn tách khỏi benchmark thật
        if _is_simulated_company(cid_upper, row):
            out["industry_median"] = np.nan
            out["industry_q1"] = np.nan
            out["industry_q3"] = np.nan
            out["peer_count"] = 0
            out["peer_set_id"] = ""
            out["gap"] = np.nan
            out["warning"] = _append_warning(
                out["warning"],
                "Dữ liệu mô phỏng (SIM_*); tách riêng khỏi tập benchmark ngành thật",
            )
            enriched_rows.append(out)
            continue

        yr_f = _to_finite_float(out["year"])
        yr = int(yr_f) if yr_f is not None else 0
        out["year"] = yr
        metric = str(out["metric"]).strip()
        unit = "" if _is_missing(out["unit"]) else str(out["unit"]).strip()
        icb = out["industry_icb_l3"]
        icb_key = icb if group_by_icb else ""

        # 5b. Bản ghi trùng khóa có xung đột -> chặn sử dụng hoàn toàn, tuyệt đối không tính gap
        if row.get("_is_conflicting_duplicate", False):
            out["value"] = np.nan
            out["status"] = "invalid_input"
            out["gap"] = np.nan

            resolved_scope = str(row.get("_resolved_scope", "")).strip().lower()
            resolved_method = str(row.get("_resolved_method", "")).strip()
            has_valid_scope = resolved_scope in VALID_SCOPES

            if not (group_by_statement_scope and require_statement_scope and not has_valid_scope):
                scope_key = resolved_scope if group_by_statement_scope else ""
                method_key = resolved_method if group_by_method else ""
                gkey = (yr, icb_key, metric, unit, scope_key, method_key)
                if gkey in pool:
                    grp_pid = group_pid_map.get(gkey, effective_base_pid)
                    members = pool.get(gkey, {})
                    row_pid = grp_pid if inclusive else f"{grp_pid}__LOO_EX_{cid_upper}"
                    peer_vals = (
                        [v for k, (v, _) in members.items() if k != cid_upper]
                        if not inclusive
                        else [v for v, _ in members.values()]
                    )
                    stats = compute_peer_stats(peer_vals, inclusive_of_target=inclusive, peer_set_id=row_pid)
                    out["industry_median"] = stats["industry_median"]
                    out["industry_q1"] = stats["industry_q1"]
                    out["industry_q3"] = stats["industry_q3"]
                    out["peer_count"] = int(stats["peer_count"])
                    out["peer_set_id"] = row_pid if stats["peer_count"] > 0 else ""
                else:
                    out["industry_median"] = np.nan
                    out["industry_q1"] = np.nan
                    out["industry_q3"] = np.nan
                    out["peer_count"] = 0
                    out["peer_set_id"] = ""
            else:
                out["industry_median"] = np.nan
                out["industry_q1"] = np.nan
                out["industry_q3"] = np.nan
                out["peer_count"] = 0
                out["peer_set_id"] = ""

            enriched_rows.append(out)
            continue

        # 5c. Chặn benchmark nếu bản ghi thiếu hoặc sai phạm vi BCTC (giữ nguyên status gốc của DN)
        scope_val, scope_st = _extract_scope_info(row, sc_map)
        if group_by_statement_scope and require_statement_scope and scope_st != "ok":
            out["industry_median"] = np.nan
            out["industry_q1"] = np.nan
            out["industry_q3"] = np.nan
            out["peer_count"] = 0
            out["peer_set_id"] = ""
            out["gap"] = np.nan
            scope_note = (
                "Thiếu thông tin phạm vi BCTC (statement_scope); không tính benchmark khi chưa xác định consolidated hay separate"
                if scope_st == "missing"
                else f"Phạm vi BCTC không hợp lệ (statement_scope={scope_val!r}); tách khỏi tập benchmark"
            )
            out["warning"] = _append_warning(out["warning"], scope_note)
            enriched_rows.append(out)
            continue

        scope_key = scope_val if group_by_statement_scope else ""
        method_key = _extract_method_signature(row) if group_by_method else ""
        gkey = (yr, icb_key, metric, unit, scope_key, method_key)

        grp_pid = group_pid_map.get(gkey, effective_base_pid)
        members = pool.get(gkey, {})

        if inclusive:
            row_pid = grp_pid
            peer_vals = [v for v, _ in members.values()]
        else:
            row_pid = f"{grp_pid}__LOO_EX_{cid_upper}"
            peer_vals = [v for k, (v, _) in members.items() if k != cid_upper]

        stats = compute_peer_stats(
            peer_vals,
            inclusive_of_target=inclusive,
            peer_set_id=row_pid,
        )

        out["industry_median"] = stats["industry_median"]
        out["industry_q1"] = stats["industry_q1"]
        out["industry_q3"] = stats["industry_q3"]
        out["peer_count"] = int(stats["peer_count"])
        out["peer_set_id"] = row_pid if stats["peer_count"] > 0 else ""

        med_num = _to_finite_float(stats["industry_median"])
        if str(out["status"]).strip() == "ok" and val_num is not None and med_num is not None:
            out["gap"] = val_num - med_num
        else:
            out["gap"] = np.nan

        if stats["warning"]:
            out["warning"] = _append_warning(out["warning"], stats["warning"])
        if not inclusive:
            out["warning"] = _append_warning(
                out["warning"],
                f"Phương pháp leave-one-out: loại chính doanh nghiệp {cid_upper} khỏi tập so sánh ({row_pid})",
            )
        if policy_warn:
            out["warning"] = _append_warning(out["warning"], policy_warn)
        if allowed_peers is not None and cid_upper not in allowed_peers:
            out["warning"] = _append_warning(
                out["warning"],
                f"Doanh nghiệp {cid_upper} không thuộc danh sách mẫu cố định {row_pid} (không được đưa vào tính trung vị mẫu)",
            )
        if gkey in icb_warnings:
            out["warning"] = _append_warning(out["warning"], icb_warnings[gkey])

        enriched_rows.append(out)

    return enriched_rows, benchmark_rows


def run_industry_benchmark(
    ratio_results_df: Union[pd.DataFrame, Iterable[Dict[str, Any]]],
    *,
    peer_set_id: str = DEFAULT_PEER_SET_ID,
    peer_companies: Optional[Sequence[str]] = None,
    inclusive: bool = True,
    group_by_icb: bool = False,
    group_by_statement_scope: bool = True,
    group_by_method: bool = True,
    require_statement_scope: bool = True,
    financials_df: Optional[pd.DataFrame] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Giao diện DataFrame chuẩn để so sánh trung vị mẫu / cùng ngành."""
    if isinstance(ratio_results_df, pd.DataFrame):
        if ratio_results_df.empty:
            return pd.DataFrame(columns=RATIO_RESULT_COLUMNS), pd.DataFrame(columns=INDUSTRY_BENCHMARK_COLUMNS)
        rows = ratio_results_df.to_dict(orient="records")
    else:
        rows = list(ratio_results_df)
        if not rows:
            return pd.DataFrame(columns=RATIO_RESULT_COLUMNS), pd.DataFrame(columns=INDUSTRY_BENCHMARK_COLUMNS)

    scope_lookup: Dict[Tuple[str, int], str] = {}
    if financials_df is not None and not financials_df.empty and "statement_scope" in financials_df.columns:
        for _, r in financials_df.iterrows():
            cid = "" if _is_missing(r.get("company_id")) else str(r["company_id"]).strip().upper()
            yr_f = _to_finite_float(r.get("year"))
            sc = "" if _is_missing(r.get("statement_scope")) else str(r["statement_scope"]).strip().lower()
            if cid and yr_f is not None and sc:
                scope_lookup[(cid, int(yr_f))] = sc

    enriched, bench = apply_industry_benchmark(
        rows,
        peer_set_id=peer_set_id,
        peer_companies=peer_companies,
        inclusive=inclusive,
        group_by_icb=group_by_icb,
        group_by_statement_scope=group_by_statement_scope,
        group_by_method=group_by_method,
        require_statement_scope=require_statement_scope,
        scope_lookup=scope_lookup,
    )

    df_enriched = pd.DataFrame(enriched, columns=RATIO_RESULT_COLUMNS)
    df_bench = pd.DataFrame(bench, columns=INDUSTRY_BENCHMARK_COLUMNS)
    return df_enriched, df_bench


def run_group5_vs_group4_benchmark(
    ratio_results_df: pd.DataFrame,
    *,
    target_company: str = "TMS",
    peer_tickers: Sequence[str] = DEFAULT_GROUP_5_TICKERS,
    financials_df: Optional[pd.DataFrame] = None,
) -> Dict[str, pd.DataFrame]:
    """Chạy song song hai tập so sánh CỐ ĐỊNH chuẩn của dự án IS61A:
    - `GROUP_5_LOGISTICS`: mẫu cố định 5 DN (gồm cả `target_company`, mặc định TMS; `peer_count = 5`).
    - `GROUP_4_LOGISTICS_EX_TMS`: mẫu cố định 4 DN đối chiếu (loại `target_company`, mặc định gồm
      GMD, VSC, PVT, HAH; giữ cố định tập 4 DN cho mọi kết quả với `peer_count = 4`).
    """
    target_upper = str(target_company).strip().upper()
    tickers_5 = tuple(str(t).strip().upper() for t in peer_tickers)
    tickers_4 = tuple(t for t in tickers_5 if t != target_upper)

    pid_5 = DEFAULT_PEER_SET_ID if set(tickers_5) == set(DEFAULT_GROUP_5_TICKERS) else CUSTOM_PEER_SET_ID
    pid_4 = (
        EXCLUSIVE_PEER_SET_ID
        if (target_upper == "TMS" and set(tickers_4) == set(DEFAULT_GROUP_4_EX_TMS_TICKERS))
        else f"GROUP_{len(tickers_4)}_LOGISTICS_EX_{target_upper}"
    )

    res_5, bench_5 = run_industry_benchmark(
        ratio_results_df,
        peer_set_id=pid_5,
        peer_companies=tickers_5,
        inclusive=True,
        financials_df=financials_df,
    )
    res_4, bench_4 = run_industry_benchmark(
        ratio_results_df,
        peer_set_id=pid_4,
        peer_companies=tickers_4,
        inclusive=True,
        financials_df=financials_df,
    )
    return {
        "ratio_results_5dn": res_5,
        "benchmark_5dn": bench_5,
        "ratio_results_4dn_ex_target": res_4,
        "benchmark_4dn_ex_target": bench_4,
        "benchmark_combined": pd.concat([bench_5, bench_4], ignore_index=True),
    }


if __name__ == "__main__":
    demo_df = pd.DataFrame([
        {"company_id": "GMD", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.08, "unit": "ratio", "status": "ok", "warning": "", "source": "SIM_BENCH; scope=consolidated"},
        {"company_id": "VSC", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.10, "unit": "ratio", "status": "ok", "warning": "", "source": "SIM_BENCH; scope=consolidated"},
        {"company_id": "TMS", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.12, "unit": "ratio", "status": "ok", "warning": "", "source": "SIM_BENCH; scope=consolidated"},
        {"company_id": "PVT", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.15, "unit": "ratio", "status": "ok", "warning": "", "source": "SIM_BENCH; scope=consolidated"},
        {"company_id": "HAH", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.20, "unit": "ratio", "status": "ok", "warning": "", "source": "SIM_BENCH; scope=consolidated"},
    ])
    bundle = run_group5_vs_group4_benchmark(demo_df, target_company="TMS")
    print("=== Combined Benchmark (5 DN vs 4 DN fixed ex-TMS) ===")
    print(bundle["benchmark_combined"][["peer_set_id", "peer_count", "industry_q1", "industry_median", "industry_q3", "status"]].to_string(index=False))
    print("\n=== Ratio_Results (4 DN fixed ex-TMS: ALL 5 companies have peer_count=4) ===")
    print(bundle["ratio_results_4dn_ex_target"][["company_id", "value", "industry_median", "peer_count", "peer_set_id", "gap"]].to_string(index=False))
