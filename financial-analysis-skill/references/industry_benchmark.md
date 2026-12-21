"""
So sánh trung vị ngành / mẫu so sánh (Industry Benchmarking — IS61A).
Tuân thủ references/industry_benchmark.md (v1.2), references/financial_formulas.md (mục C)
và schema chuẩn trong references/data_dictionary.md:
- Đầu ra 1: `Ratio_Results` (15 cột) đã điền industry_median, industry_q1, industry_q3,
  peer_count, peer_set_id, gap (không ghi đè status gốc của chỉ tiêu doanh nghiệp).
- Đầu ra 2: `Industry_Benchmark` (12 cột) tổng hợp theo khóa
  `(year, industry_icb_l3, metric, peer_set_id)`.

Quy tắc cốt lõi (v1.2):
1. Tuyệt đối KHÔNG gộp dữ liệu giả định/mô phỏng (`SIM_*` hoặc `is_simulated=True`) vào tập benchmark.
2. Chỉ lọc giá trị hữu hạn có `status == "ok"`, không bị gắn cờ loại khỏi benchmark
   (`not_comparable` trong `warning`), chống đếm trùng theo `(company_id, year, metric)`.
3. Trung vị và tứ phân vị tính trên số chưa làm tròn bằng nội suy tuyến tính
   (khớp tuyệt đối Excel `MEDIAN` / `QUARTILE.INC` và Pandas `median()` / `quantile(..., interpolation="linear")`).
4. 4 ngưỡng `peer_count`:
   - 0     : để trống median, Q1, Q3, gap; ghi `peer_count = 0`; giữ nguyên `value` và `status = ok` của DN.
   - 1 - 2 : chỉ tính median và gap; để trống Q1, Q3 (nếu inclusive & peer_count == 1, cảnh báo gap=0 vô nghĩa).
   - 3 - 4 : tính đủ median, Q1, Q3, gap + cảnh báo cỡ mẫu nhỏ (`peer_count < 5`).
   - >= 5  : tính đủ median, Q1, Q3, gap.
5. Mẫu cố định 5 doanh nghiệp (`GROUP_5_LOGISTICS`) luôn gắn nhãn "trung vị mẫu so sánh",
   không gọi là "trung vị toàn ngành".
"""

from __future__ import annotations

import copy
import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

RATIO_RESULT_COLUMNS = [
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

INDUSTRY_BENCHMARK_COLUMNS = [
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
DEFAULT_GROUP_5_TICKERS = ("GMD", "VSC", "TMS", "PVT", "HAH")
ICB_LEGACY_CODE = "2770"
ICB_CURRENT_CODE = "502060"


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    if isinstance(val, float) and math.isnan(val):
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
    if row and row.get("is_simulated", False):
        return True
    cid = str(company_id).strip().upper()
    return cid.startswith("SIM_") or cid == "SIM"


def _is_excluded_from_benchmark(row: Dict[str, Any]) -> bool:
    """
    Loại dòng khỏi tập tính trung vị nếu:
    - Là dữ liệu mô phỏng (SIM_*)
    - status != "ok"
    - value không hữu hạn
    - Cờ `exclude_from_benchmark=True` hoặc `warning` có ghi chú loại khỏi benchmark (`not_comparable`)
    """
    if _is_simulated_company(str(row.get("company_id", "")), row):
        return True
    if str(row.get("status", "")).strip() != "ok":
        return True
    if _to_finite_float(row.get("value")) is None:
        return True
    if row.get("exclude_from_benchmark", False):
        return True
    warn = str(row.get("warning", "")).lower()
    if "not_comparable" in warn and ("benchmark" in warn or "loại khỏi" in warn):
        return True
    return False


def _append_warning(existing: str, note: str) -> str:
    note_clean = note.strip()
    if not note_clean:
        return existing
    if not existing:
        return note_clean
    if note_clean in existing:
        return existing
    return f"{existing}; {note_clean}"


def quantile_linear(values: Sequence[float], q: float) -> float:
    """
    Tính phân vị theo nội suy tuyến tính trên dãy số thực hữu hạn không rỗng.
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
    """
    Tính median, Q1, Q3, peer_count, status và warning theo 4 ngưỡng cỡ mẫu của
    references/industry_benchmark.md (v1.2).
    """
    clean = [float(v) for v in peer_values if _to_finite_float(v) is not None]
    n = len(clean)

    sample_label = (
        "trung vị mẫu so sánh (không phải toàn ngành)"
        if peer_set_id == DEFAULT_PEER_SET_ID
        else f"trung vị nhóm {peer_set_id}"
    )

    if n == 0:
        return {
            "industry_median": "",
            "industry_q1": "",
            "industry_q3": "",
            "peer_count": 0,
            "status": "missing_input",
            "warning": "Không có quan sát peer hợp lệ (peer_count=0)",
        }

    med = quantile_linear(clean, 0.5)

    if n in (1, 2):
        warn = (
            f"Cỡ mẫu rất nhỏ (peer_count={n}, {sample_label}); chỉ tính trung vị, để trống Q1/Q3"
        )
        if n == 1 and inclusive_of_target:
            warn = _append_warning(
                warn,
                "peer_count=1 ở chế độ inclusive (median=value, gap=0 không có ý nghĩa so sánh peer)",
            )
        return {
            "industry_median": med,
            "industry_q1": "",
            "industry_q3": "",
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

    warn = ""
    if peer_set_id == DEFAULT_PEER_SET_ID:
        warn = f"Sử dụng {sample_label}"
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
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Tính bảng `Industry_Benchmark` (12 cột) và điền các cột benchmark vào `Ratio_Results` (15 cột).

    Tham số:
    - ratio_rows: danh sách dòng kết quả từ các script tính chỉ tiêu.
    - peer_set_id: mã tập so sánh (mặc định `"GROUP_5_LOGISTICS"`).
    - peer_companies: danh sách mã công ty thuộc tập so sánh (nếu None: dùng mọi mã thật hợp lệ trong nhóm).
    - inclusive: True (mặc định) bao gồm cả DN mục tiêu trong mẫu; False loại DN mục tiêu khỏi mẫu của chính nó.
    - group_by_icb: False (mặc định cho mẫu cố định GROUP_5_LOGISTICS — cho phép khóa ICB trống tạm thời);
      True nếu tách benchmark theo từng mã `industry_icb_l3` đã xác minh.
    - group_by_statement_scope: True (mặc định) — chỉ gộp các dòng cùng `statement_scope` (nếu có trường này).

    Trả về:
    - (enriched_ratio_rows, industry_benchmark_rows)
    """
    allowed_peers = (
        {str(c).strip().upper() for c in peer_companies} if peer_companies is not None else None
    )

    # Sao chép đầu vào để không biến đổi list gốc
    raw_rows = [copy.deepcopy(r) for r in ratio_rows]

    # Bước 1: Thu thập tập quan sát hợp lệ (chống đếm trùng theo company_id + year + metric)
    # Key gom nhóm: (year, icb_key, metric, unit, scope_key)
    pool: Dict[Tuple[int, str, str, str, str], Dict[str, Tuple[float, str]]] = {}
    icb_codes_seen: Dict[Tuple[int, str, str, str, str], set[str]] = {}

    for row in raw_rows:
        cid = str(row.get("company_id", "")).strip()
        cid_upper = cid.upper()
        if allowed_peers is not None and cid_upper not in allowed_peers:
            continue
        if _is_excluded_from_benchmark(row):
            continue

        yr = int(row.get("year", 0))
        metric = str(row.get("metric", ""))
        unit = str(row.get("unit", ""))
        icb = str(row.get("industry_icb_l3", "")).strip()
        icb_key = icb if group_by_icb else ""
        scope_key = str(row.get("statement_scope", "")).strip().lower() if group_by_statement_scope else ""

        gkey = (yr, icb_key, metric, unit, scope_key)
        val = _to_finite_float(row.get("value"))
        if val is None:
            continue

        pool.setdefault(gkey, {})
        icb_codes_seen.setdefault(gkey, set())
        if icb:
            icb_codes_seen[gkey].add(icb)

        # Chống đếm trùng: mỗi company_id trong cùng (year, metric) chỉ lấy 1 quan sát
        if cid_upper not in pool[gkey]:
            pool[gkey][cid_upper] = (val, cid)

    # Bước 2: Kiểm tra cảnh báo trộn mã ICB L3 (502060 vs 2770) hoặc ICB trống
    icb_warnings: Dict[Tuple[int, str, str, str, str], str] = {}
    for gkey, codes in icb_codes_seen.items():
        if ICB_LEGACY_CODE in codes and ICB_CURRENT_CODE in codes:
            icb_warnings[gkey] = (
                "Phát hiện trộn mã phân ngành ICB L3 (502060 và 2770); cần chuẩn hóa cùng một phiên bản"
            )
        elif not codes:
            icb_warnings[gkey] = "Chưa xác minh mã industry_icb_l3; giữ khóa ICB tạm trống cho mẫu so sánh"

    # Bước 3: Xây dựng bảng Industry_Benchmark (12 cột) cho tập mẫu tổng hợp
    benchmark_rows: List[Dict[str, Any]] = []
    # Bao gồm cả các (year, icb_key, metric, unit, scope_key) xuất hiện trong raw_rows dù peer_count == 0
    all_groups: List[Tuple[int, str, str, str, str]] = []
    seen_groups: set[Tuple[int, str, str, str, str]] = set()
    for row in raw_rows:
        if _is_simulated_company(str(row.get("company_id", "")), row):
            continue
        yr = int(row.get("year", 0))
        metric = str(row.get("metric", ""))
        unit = str(row.get("unit", ""))
        icb = str(row.get("industry_icb_l3", "")).strip()
        icb_key = icb if group_by_icb else ""
        scope_key = str(row.get("statement_scope", "")).strip().lower() if group_by_statement_scope else ""
        gkey = (yr, icb_key, metric, unit, scope_key)
        if gkey not in seen_groups:
            seen_groups.add(gkey)
            all_groups.append(gkey)

    for gkey in all_groups:
        yr, icb_key, metric, unit, scope_key = gkey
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
                "peer_count": stats["peer_count"],
                "status": stats["status"],
                "warning": warn,
                "source": "; ".join(src_parts),
            }
        )

    # Bước 4: Điền cột benchmark vào từng dòng Ratio_Results (15 cột)
    enriched_rows: List[Dict[str, Any]] = []
    for row in raw_rows:
        out = {col: row.get(col, "") for col in RATIO_RESULT_COLUMNS}
        cid = str(out["company_id"]).strip()
        cid_upper = cid.upper()

        # Dữ liệu mô phỏng SIM_* không bao giờ so sánh với tập thật
        if _is_simulated_company(cid, row):
            out["industry_median"] = ""
            out["industry_q1"] = ""
            out["industry_q3"] = ""
            out["peer_count"] = 0
            out["peer_set_id"] = ""
            out["gap"] = ""
            out["warning"] = _append_warning(
                str(out["warning"]),
                "Dữ liệu mô phỏng (SIM_*); tách riêng khỏi tập benchmark ngành thật",
            )
            enriched_rows.append(out)
            continue

        yr = int(out["year"])
        metric = str(out["metric"])
        unit = str(out["unit"])
        icb = str(out["industry_icb_l3"]).strip()
        icb_key = icb if group_by_icb else ""
        scope_key = str(row.get("statement_scope", "")).strip().lower() if group_by_statement_scope else ""
        gkey = (yr, icb_key, metric, unit, scope_key)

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
        out["peer_count"] = stats["peer_count"]
        out["peer_set_id"] = peer_set_id if stats["peer_count"] > 0 else ""

        # Chỉ tính gap khi cả value của DN (status == ok) và industry_median đều hợp lệ
        val_num = _to_finite_float(out["value"])
        med_num = _to_finite_float(stats["industry_median"])
        if str(out["status"]).strip() == "ok" and val_num is not None and med_num is not None:
            out["gap"] = val_num - med_num
        else:
            out["gap"] = ""

        # Giữ nguyên status gốc của chỉ tiêu DN; chỉ nối thêm cảnh báo benchmark nếu cần
        if stats["warning"]:
            out["warning"] = _append_warning(str(out["warning"]), stats["warning"])
        if gkey in icb_warnings:
            out["warning"] = _append_warning(str(out["warning"]), icb_warnings[gkey])

        enriched_rows.append(out)

    return enriched_rows, benchmark_rows


if __name__ == "__main__":
    # Tự kiểm thử nhanh với ví dụ debt_to_equity (5 doanh nghiệp giả định) + 1 dòng SIM_*
    demo_rows = [
        {"company_id": "GMD", "year": 2025, "industry_icb_l3": "502060", "metric": "debt_to_equity", "value": 0.60, "unit": "times", "status": "ok", "warning": "", "source": "DEMO"},
        {"company_id": "VSC", "year": 2025, "industry_icb_l3": "502060", "metric": "debt_to_equity", "value": 0.85, "unit": "times", "status": "ok", "warning": "", "source": "DEMO"},
        {"company_id": "TMS", "year": 2025, "industry_icb_l3": "502060", "metric": "debt_to_equity", "value": 0.70, "unit": "times", "status": "ok", "warning": "", "source": "DEMO"},
        {"company_id": "PVT", "year": 2025, "industry_icb_l3": "502060", "metric": "debt_to_equity", "value": 1.10, "unit": "times", "status": "ok", "warning": "", "source": "DEMO"},
        {"company_id": "HAH", "year": 2025, "industry_icb_l3": "502060", "metric": "debt_to_equity", "value": 1.25, "unit": "times", "status": "ok", "warning": "", "source": "DEMO"},
        {"company_id": "SIM_SOLV_FULL", "year": 2025, "industry_icb_l3": "DEMO", "metric": "debt_to_equity", "value": 9.99, "unit": "times", "status": "ok", "warning": "", "source": "SIM"},
    ]
    enriched, bench = apply_industry_benchmark(demo_rows)
    print("=== Industry_Benchmark ===")
    for b in bench:
        print(b)
    print("\n=== Ratio_Results (TMS & SIM) ===")
    for r in enriched:
        if r["company_id"] in ("TMS", "SIM_SOLV_FULL"):
            print(
                f"{r['company_id']:14s} | val={r['value']} | med={r['industry_median']} "
                f"| Q1={r['industry_q1']} | Q3={r['industry_q3']} | n={r['peer_count']} | gap={r['gap']}"
            )
