"""So sánh trung vị mẫu / cùng ngành (Industry Benchmarking — IS61A).

Triển khai đúng đặc tả tại:
- references/industry_benchmark.md (v1.2)
- references/financial_formulas.md (Mục C)
- references/data_dictionary.md (Mục 9.2 & 12.1)
- QUY TRÌNH PHÂN CÔNG VÀ TRIỂN KHAI FINANCIAL ANALYSIS SKILL

Đầu ra:
1. `Ratio_Results` (15 cột) đã điền industry_median, industry_q1, industry_q3,
   peer_count, peer_set_id, gap (giữ nguyên status gốc của chỉ tiêu DN).
2. `Industry_Benchmark` (12 cột) tổng hợp theo khóa
   `(year, industry_icb_l3, metric, peer_set_id)`.

Quy tắc cốt lõi:
- Hỗ trợ giao diện chuẩn `pandas.DataFrame` (đồng bộ với validate_data.py) và tương thích ngược `Iterable[Dict]`.
- Tách bạch tuyệt đối dữ liệu mô phỏng (`SIM_*`, `is_simulated=True`) khỏi tập benchmark thật.
- Lọc theo cùng `year`, `metric`, `unit`, phạm vi BCTC (`statement_scope`), và phương pháp/năm gốc
  (`proxy` vs `credit`, `retrospective` vs `point_in_time`, `base_year`) — không trộn lẫn.
- Chống đếm trùng theo khóa `(company_id, year, metric)`.
- Phân biệt rõ mẫu 5 DN gồm TMS (`GROUP_5_LOGISTICS`, inclusive=True) với mẫu 4 DN không gồm TMS
  (`GROUP_4_LOGISTICS_EX_TMS`, inclusive=False); không gọi mẫu 5 DN là "trung vị toàn ngành".
- 4 ngưỡng `peer_count`:
  * 0     : để trống median, Q1, Q3, gap; ghi `peer_count = 0` vào chính cột `peer_count`; giữ nguyên `status = ok`.
  * 1–2   : chỉ tính median và gap; để trống Q1, Q3 (cảnh báo cỡ mẫu rất nhỏ; nếu inclusive & n=1 cảnh báo gap=0).
  * 3–4   : tính đủ median, Q1, Q3, gap + cảnh báo cỡ mẫu nhỏ (`peer_count < 5`).
  * >= 5  : tính đủ median, Q1, Q3, gap.
- Nội suy tuyến tính khớp tuyệt đối Excel `MEDIAN` / `QUARTILE.INC` và Pandas `median()` / `quantile(..., interpolation="linear")`.
- Không tự gán mã `industry_icb_l3`; cảnh báo nếu phát hiện trộn mã 502060 và 2770.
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
DEFAULT_GROUP_5_TICKERS: Tuple[str, ...] = ("GMD", "VSC", "TMS", "PVT", "HAH")
ICB_LEGACY_CODE = "2770"
ICB_CURRENT_CODE = "502060"

_SCOPE_RE = re.compile(r"scope\s*=\s*(consolidated|separate)", re.IGNORECASE)
_BASE_YEAR_RE = re.compile(r"base_year\s*=\s*(\d{4})", re.IGNORECASE)
_METHOD_RE = re.compile(r"(?:method|phương pháp)\s*[:=]\s*([a-zA-Z0-9_\-]+)", re.IGNORECASE)
_TIMING_RE = re.compile(r" (retrospective|point_in_time) ", re.IGNORECASE)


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
    if _is_missing(val) or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _is_simulated_company(company_id: str, row: Optional[Dict[str, Any]] = None) -> bool:
    if row and bool(row.get("is_simulated", False)):
        return True
    cid = str(company_id).strip().upper()
    return cid.startswith("SIM_") or cid == "SIM"


def _is_excluded_from_benchmark(row: Dict[str, Any]) -> bool:
    if _is_simulated_company(str(row.get("company_id", "")), row):
        return True
    if str(row.get("status", "")).strip() != "ok":
        return True
    if _to_finite_float(row.get("value")) is None:
        return True
    if bool(row.get("exclude_from_benchmark", False)):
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


def _extract_scope(row: Dict[str, Any], scope_lookup: Dict[Tuple[str, int], str]) -> str:
    if not _is_missing(row.get("statement_scope")):
        return str(row["statement_scope"]).strip().lower()
    cid = str(row.get("company_id", "")).strip().upper()
    yr_f = _to_finite_float(row.get("year"))
    if yr_f is not None and (cid, int(yr_f)) in scope_lookup:
        return scope_lookup[(cid, int(yr_f))]
    src = "" if _is_missing(row.get("source")) else str(row["source"])
    m = _SCOPE_RE.search(src)
    return m.group(1).lower() if m else ""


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
    if m_meth and not parts:
        parts.append(f"method={m_meth.group(1).lower()}")

    m_time = _TIMING_RE.search(combined)
    if m_time:
        parts.append(f"timing={m_time.group(1).lower()}")

    return "|".join(parts)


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

    is_fixed_sample = peer_set_id in (DEFAULT_PEER_SET_ID, EXCLUSIVE_PEER_SET_ID)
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


def apply_industry_benchmark(
    ratio_rows: Iterable[Dict[str, Any]],
    *,
    peer_set_id: str = DEFAULT_PEER_SET_ID,
    peer_companies: Optional[Sequence[str]] = None,
    inclusive: bool = True,
    group_by_icb: bool = False,
    group_by_statement_scope: bool = True,
    group_by_method: bool = True,
    scope_lookup: Optional[Dict[Tuple[str, int], str]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Lõi tính benchmark dạng danh sách dict (tương thích ngược và gọi nội bộ bởi `run_industry_benchmark`)."""
    allowed_peers = (
        {str(c).strip().upper() for c in peer_companies} if peer_companies is not None else None
    )
    sc_map = scope_lookup or {}

    raw_rows = [copy.deepcopy(r) for r in ratio_rows]

    # Bước 1: Thu thập tập quan sát hợp lệ (chống đếm trùng theo company_id trong cùng khóa nhóm)
    # Khóa nhóm: (year, icb_key, metric, unit, scope_key, method_key)
    pool: Dict[Tuple[int, str, str, str, str, str], Dict[str, Tuple[float, str]]] = {}
    icb_codes_seen: Dict[Tuple[int, str, str, str, str, str], set] = {}

    for row in raw_rows:
        cid = "" if _is_missing(row.get("company_id")) else str(row["company_id"]).strip()
        cid_upper = cid.upper()
        if not cid_upper:
            continue
        if allowed_peers is not None and cid_upper not in allowed_peers:
            continue
        if _is_excluded_from_benchmark(row):
            continue

        yr_f = _to_finite_float(row.get("year"))
        if yr_f is None:
            continue
        yr = int(yr_f)
        metric = str(row.get("metric", "")).strip()
        unit = "" if _is_missing(row.get("unit")) else str(row.get("unit")).strip()
        icb = "" if _is_missing(row.get("industry_icb_l3")) else str(row.get("industry_icb_l3")).strip()
        icb_key = icb if group_by_icb else ""
        scope_key = _extract_scope(row, sc_map) if group_by_statement_scope else ""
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

    # Bước 3: Tổng hợp bảng Industry_Benchmark (12 cột)
    benchmark_rows: List[Dict[str, Any]] = []
    all_groups: List[Tuple[int, str, str, str, str, str]] = []
    seen_groups: set = set()

    for row in raw_rows:
        cid = "" if _is_missing(row.get("company_id")) else str(row["company_id"]).strip()
        if not cid or _is_simulated_company(cid, row):
            continue
        yr_f = _to_finite_float(row.get("year"))
        if yr_f is None:
            continue
        yr = int(yr_f)
        metric = str(row.get("metric", "")).strip()
        unit = "" if _is_missing(row.get("unit")) else str(row.get("unit")).strip()
        icb = "" if _is_missing(row.get("industry_icb_l3")) else str(row.get("industry_icb_l3")).strip()
        icb_key = icb if group_by_icb else ""
        scope_key = _extract_scope(row, sc_map) if group_by_statement_scope else ""
        method_key = _extract_method_signature(row) if group_by_method else ""
        gkey = (yr, icb_key, metric, unit, scope_key, method_key)
        if gkey not in seen_groups:
            seen_groups.add(gkey)
            all_groups.append(gkey)

    for gkey in all_groups:
        yr, icb_key, metric, unit, scope_key, method_key = gkey
        members = pool.get(gkey, {})
        vals = [v for v, _ in members.values()]
        tickers = sorted(orig_cid for _, orig_cid in members.values())

        stats = compute_peer_stats(
            vals,
            inclusive_of_target=inclusive,
            peer_set_id=peer_set_id,
        )
        warn = stats["warning"]
        if gkey in icb_warnings:
            warn = _append_warning(warn, icb_warnings[gkey])

        codes = icb_codes_seen.get(gkey, set())
        icb_out = icb_key if group_by_icb else (next(iter(codes)) if len(codes) == 1 else "")
        mode_str = "inclusive" if inclusive else "exclusive"
        src_parts = [f"peer_set={peer_set_id}", f"mode={mode_str}", f"peers={','.join(tickers)}"]
        if scope_key:
            src_parts.append(f"scope={scope_key}")
        if method_key:
            src_parts.append(method_key)

        benchmark_rows.append(
            {
                "year": yr,
                "industry_icb_l3": icb_out,
                "metric": metric,
                "peer_set_id": peer_set_id,
                "unit": unit,
                "industry_median": stats["industry_median"],
                "industry_q1": stats["industry_q1"],
                "industry_q3": stats["industry_q3"],
                "peer_count": int(stats["peer_count"]),
                "status": stats["status"],
                "warning": warn,
                "source": "; ".join(src_parts),
            }
        )

    # Bước 4: Điền cột benchmark vào từng dòng Ratio_Results (15 cột)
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

        # Dữ liệu mô phỏng SIM_* không bao giờ so sánh với tập ngành thật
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
        scope_key = _extract_scope(row, sc_map) if group_by_statement_scope else ""
        method_key = _extract_method_signature(row) if group_by_method else ""
        gkey = (yr, icb_key, metric, unit, scope_key, method_key)

        members = pool.get(gkey, {})
        if inclusive:
            peer_vals = [v for v, _ in members.values()]
        else:
            peer_vals = [v for k, (v, _) in members.items() if k != cid_upper]

        stats = compute_peer_stats(
            peer_vals,
            inclusive_of_target=inclusive,
            peer_set_id=peer_set_id,
        )

        out["industry_median"] = stats["industry_median"]
        out["industry_q1"] = stats["industry_q1"]
        out["industry_q3"] = stats["industry_q3"]
        out["peer_count"] = int(stats["peer_count"])
        out["peer_set_id"] = peer_set_id if stats["peer_count"] > 0 else ""

        med_num = _to_finite_float(stats["industry_median"])
        if str(out["status"]).strip() == "ok" and val_num is not None and med_num is not None:
            out["gap"] = val_num - med_num
        else:
            out["gap"] = np.nan

        # Giữ nguyên status gốc của chỉ tiêu DN; chỉ nối thêm cảnh báo benchmark
        if stats["warning"]:
            out["warning"] = _append_warning(out["warning"], stats["warning"])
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
    financials_df: Optional[pd.DataFrame] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Giao diện DataFrame chuẩn để so sánh trung vị mẫu / cùng ngành.

    Tham số:
    - ratio_results_df: DataFrame (15 cột `Ratio_Results`) hoặc danh sách dict kết quả từ các script chỉ tiêu.
    - peer_set_id: mã tập so sánh (`GROUP_5_LOGISTICS` cho mẫu 5 DN gồm TMS; `GROUP_4_LOGISTICS_EX_TMS` cho mẫu 4 DN loại TMS).
    - peer_companies: danh sách mã DN trong mẫu so sánh (mặc định dùng toàn bộ mã thật hợp lệ trong dữ liệu).
    - inclusive: True để gồm cả DN mục tiêu trong tập tính; False để loại DN mục tiêu khỏi mẫu của chính nó.
    - group_by_icb: False (mặc định cho mẫu cố định 5 DN khi ICB có thể tạm trống); True nếu tách theo mã ICB đã xác minh.
    - group_by_statement_scope: True để chỉ so các dòng cùng phạm vi BCTC (`consolidated` vs `separate`).
    - group_by_method: True để tách theo `base_year`, `method` (`proxy`/`credit`), `timing` (`retrospective`/`point_in_time`).
    - financials_df: DataFrame `Financials` (tùy chọn) để tra cứu `statement_scope` theo `(company_id, year)`.

    Trả về:
    - Tuple `(enriched_ratio_results_df, industry_benchmark_df)` với đúng thứ tự 15 cột và 12 cột chuẩn.
    """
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
    """Chạy song song hai tập so sánh chuẩn của dự án IS61A để phân biệt rõ:
    - `GROUP_5_LOGISTICS`: mẫu 5 DN (gồm cả `target_company`, mặc định TMS).
    - `GROUP_4_LOGISTICS_EX_TMS`: mẫu 4 DN đối chiếu (loại `target_company`).
    """
    target_upper = str(target_company).strip().upper()
    tickers_5 = [str(t).strip().upper() for t in peer_tickers]
    tickers_4 = [t for t in tickers_5 if t != target_upper]

    excl_id = EXCLUSIVE_PEER_SET_ID if target_upper == "TMS" else f"GROUP_4_LOGISTICS_EX_{target_upper}"

    res_5, bench_5 = run_industry_benchmark(
        ratio_results_df,
        peer_set_id=DEFAULT_PEER_SET_ID,
        peer_companies=tickers_5,
        inclusive=True,
        financials_df=financials_df,
    )
    res_4, bench_4 = run_industry_benchmark(
        ratio_results_df,
        peer_set_id=excl_id,
        peer_companies=tickers_4,
        inclusive=False,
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
    print("=== Combined Benchmark (5 DN vs 4 DN ex-TMS) ===")
    print(bundle["benchmark_combined"][["peer_set_id", "peer_count", "industry_q1", "industry_median", "industry_q3", "status"]].to_string(index=False))
