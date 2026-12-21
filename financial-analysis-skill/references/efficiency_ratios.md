"""
Phân tích hiệu quả hoạt động (Efficiency Ratios — IS61A).
Tuân thủ references/efficiency_ratios.md (v1.1), references/financial_formulas.md (mục B.3, D.4)
và schema 15 cột Ratio_Results trong references/data_dictionary.md.

5 mã chỉ tiêu chuẩn (phân biệt chữ hoa/chữ thường):
- ATO                     : revenue / avg_assets                (times)
- fixed_asset_turnover    : revenue / avg_net_ppe               (times)
- inventory_turnover      : cogs / avg_inventory                (times)
- receivables_turnover    : revenue / avg_receivables           (times)
- payables_turnover       : cogs / avg_payables                 (times)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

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

EFFICIENCY_METRICS: List[Tuple[str, str]] = [
    ("ATO", "times"),
    ("fixed_asset_turnover", "times"),
    ("inventory_turnover", "times"),
    ("receivables_turnover", "times"),
    ("payables_turnover", "times"),
]

# Thứ tự ưu tiên lỗi nhất quán toàn Skill
ERROR_PRIORITY = {
    "not_applicable": 1,
    "missing_input": 2,
    "not_comparable": 3,
    "invalid_input": 4,
    "zero_denominator": 5,
    "invalid_denominator": 6,
    "ok": 99,
}


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return False


def _parse_number(val: Any) -> Tuple[Optional[float], str]:
    """Chuyển đổi giá trị sang float hữu hạn; tách biệt missing_input và invalid_input."""
    if _is_missing(val):
        return None, "missing_input"
    if isinstance(val, bool):
        return None, "invalid_input"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None, "invalid_input"
    if not math.isfinite(num):
        return None, "invalid_input"
    return num, "ok"


def _make_row(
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
        "year": year,
        "industry_icb_l3": industry_icb_l3,
        "metric": metric,
        "value": "" if value is None else value,
        "unit": unit,
        "industry_median": "",
        "industry_q1": "",
        "industry_q3": "",
        "peer_count": "",
        "peer_set_id": "",
        "gap": "",
        "status": status,
        "warning": warning,
        "source": source,
    }


def _compute_turnover(
    num_raw: Any,
    begin_raw: Any,
    end_raw: Any,
    *,
    num_label: str,
    den_label: str,
    not_applicable: bool = False,
    not_applicable_reason: str = "",
    scale: float = 1.0,
) -> Tuple[Optional[float], str, str]:
    """
    Tính chỉ tiêu vòng quay = num / ((begin + end) / 2) theo đúng thứ tự ưu tiên lỗi:
    1. not_applicable (ví dụ DN xác nhận không phát sinh hàng tồn kho theo mô hình hoạt động)
    2. missing_input (thiếu tử số, số dư đầu kỳ hoặc số dư cuối kỳ — không thay bằng cuối kỳ/0)
    3. invalid_input (sai kiểu, inf/-inf)
    4. Mẫu số bình quân:
       - avg < 0 -> invalid_denominator
       - begin < 0 hoặc end < 0 (kể cả khi avg >= 0) -> invalid_input
       - avg == 0 (begin == 0 và end == 0) -> zero_denominator
    5. Tử số:
       - num < 0 -> invalid_input
       - num == 0 -> 0.0 (status = ok, kèm cảnh báo xác minh số 0)
    """
    if not_applicable:
        return (
            None,
            "not_applicable",
            not_applicable_reason or f"Không áp dụng chỉ tiêu {den_label} theo mô hình hoạt động",
        )

    num, n_st = _parse_number(num_raw)
    b_val, b_st = _parse_number(begin_raw)
    e_val, e_st = _parse_number(end_raw)

    # Bước 2 & 3: ưu tiên missing_input trước invalid_input
    states = [n_st, b_st, e_st]
    if any(s != "ok" for s in states):
        if "missing_input" in states:
            missing_parts = []
            if n_st == "missing_input":
                missing_parts.append(num_label)
            if b_st == "missing_input":
                missing_parts.append(f"{den_label}_begin")
            if e_st == "missing_input":
                missing_parts.append(f"{den_label}_end")
            return None, "missing_input", f"Thiếu đầu vào bắt buộc: {', '.join(missing_parts)}"
        return None, "invalid_input", f"Sai định dạng hoặc không hữu hạn ở {num_label}/{den_label}"

    num_norm = num * scale
    b_norm = b_val * scale
    e_norm = e_val * scale
    avg_den = (b_norm + e_norm) / 2.0

    # Bước 4: kiểm tra mẫu số bình quân và số dư thành phần (đồng bộ dupont_analysis.md & working_capital.md)
    if avg_den < 0:
        return None, "invalid_denominator", f"Số dư bình quân {den_label} âm ({avg_den})"
    if b_norm < 0 or e_norm < 0:
        return (
            None,
            "invalid_input",
            f"Số dư đầu/cuối kỳ {den_label} âm bất thường dù bình quân không âm "
            f"(begin={b_norm}, end={e_norm})",
        )
    if avg_den == 0:
        return None, "zero_denominator", f"Số dư bình quân {den_label} bằng 0"

    # Bước 5: kiểm tra tử số
    if num_norm < 0:
        return None, "invalid_input", f"{num_label} âm ({num_norm}) không hợp lệ cho chỉ tiêu vòng quay"

    warn = ""
    if num_norm == 0:
        warn = f"{num_label} bằng 0; xác minh lại nguồn BCTC"

    return num_norm / avg_den, "ok", warn


def compute_efficiency_for_row(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Tính 5 chỉ tiêu hiệu quả hoạt động cho 1 doanh nghiệp - 1 năm.

    Đầu vào chuẩn theo sheet `Financials` (data_dictionary.md):
    - company_id, year, industry_icb_l3, source
    - revenue, cogs
    - assets_begin, assets_end
    - net_ppe_begin, net_ppe_end
    - inventory_begin, inventory_end
    - receivables_begin, receivables_end
    - payables_begin, payables_end

    Tùy chọn kiểm soát chất lượng:
    - unit_multiplier (float, mặc định 1.0): hệ số chuẩn hóa đơn vị (áp dụng đúng 1 lần nếu dữ liệu chưa chuẩn hóa)
    - period_months (int, mặc định 12): nếu != 12 -> đánh dấu not_comparable
    - not_comparable_flag (bool): True nếu trộn phạm vi BCTC hoặc khác đồng tiền chưa có tỷ giá xác minh
    - inventory_not_applicable (bool): True chỉ khi đã xác minh BCTC/thuyết minh không phát sinh hàng tồn kho
    """
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(record.get("industry_icb_l3", ""))
    source = str(record.get("source", ""))

    # Kiểm tra hệ số chuẩn hóa đơn vị nếu có
    scale_raw = record.get("unit_multiplier", 1.0)
    scale, scale_st = _parse_number(scale_raw)
    if scale_st != "ok" or scale is None or scale <= 0:
        return [
            _make_row(
                company_id,
                year,
                industry,
                m,
                None,
                u,
                "invalid_input",
                "unit_multiplier không hợp lệ (phải là số thực dương)",
                source,
            )
            for m, u in EFFICIENCY_METRICS
        ]

    # Kiểm tra khả năng so sánh (kỳ không đủ 12 tháng, khác phạm vi BCTC hoặc thiếu tỷ giá)
    period_months = record.get("period_months", 12)
    non_standard_period = period_months is not None and period_months != 12
    if record.get("not_comparable_flag", False) or non_standard_period:
        reason = str(record.get("warning", "")).strip()
        if not reason:
            if non_standard_period:
                reason = f"Kỳ báo cáo không đủ 12 tháng (period_months={period_months})"
            else:
                reason = "Khác phạm vi BCTC, kỳ kế toán hoặc đồng tiền chưa có tỷ giá xác minh"
        return [
            _make_row(company_id, year, industry, m, None, u, "not_comparable", reason, source)
            for m, u in EFFICIENCY_METRICS
        ]

    inv_na = bool(record.get("inventory_not_applicable", False))
    inv_na_reason = str(
        record.get(
            "inventory_not_applicable_reason",
            "Đã xác minh từ BCTC và thuyết minh: doanh nghiệp không phát sinh hàng tồn kho",
        )
    )

    specs = [
        (
            "ATO",
            "times",
            record.get("revenue"),
            record.get("assets_begin"),
            record.get("assets_end"),
            "revenue",
            "assets",
            False,
            "",
        ),
        (
            "fixed_asset_turnover",
            "times",
            record.get("revenue"),
            record.get("net_ppe_begin"),
            record.get("net_ppe_end"),
            "revenue",
            "net_ppe",
            False,
            "",
        ),
        (
            "inventory_turnover",
            "times",
            record.get("cogs"),
            record.get("inventory_begin"),
            record.get("inventory_end"),
            "cogs",
            "inventory",
            inv_na,
            inv_na_reason,
        ),
        (
            "receivables_turnover",
            "times",
            record.get("revenue"),
            record.get("receivables_begin"),
            record.get("receivables_end"),
            "revenue",
            "receivables",
            False,
            "",
        ),
        (
            "payables_turnover",
            "times",
            record.get("cogs"),
            record.get("payables_begin"),
            record.get("payables_end"),
            "cogs",
            "payables",
            False,
            "",
        ),
    ]

    rows: List[Dict[str, Any]] = []
    for metric, unit, num_v, b_v, e_v, num_lbl, den_lbl, is_na, na_reason in specs:
        val, status, warn = _compute_turnover(
            num_v,
            b_v,
            e_v,
            num_label=num_lbl,
            den_label=den_lbl,
            not_applicable=is_na,
            not_applicable_reason=na_reason,
            scale=scale,
        )
        rows.append(_make_row(company_id, year, industry, metric, val, unit, status, warn, source))

    return rows


def run_efficiency_batch(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Chạy tính 5 chỉ tiêu hiệu quả hoạt động cho danh sách nhiều doanh nghiệp/năm."""
    results: List[Dict[str, Any]] = []
    for rec in records:
        results.extend(compute_efficiency_for_row(rec))
    return results


def verify_efficiency_working_capital_links(
    efficiency_rows: List[Dict[str, Any]],
    wc_rows: List[Dict[str, Any]],
    *,
    days: float = 365.0,
    rel_tol: float = 1e-10,
    abs_tol: float = 1e-10,
) -> List[Dict[str, Any]]:
    """
    Đối chiếu chéo liên kết nghịch đảo giữa nhóm Efficiency và nhóm Working Capital (proxy):
    - DSO == days / receivables_turnover
    - DIO == days / inventory_turnover
    - DPO == days / payables_turnover
    Trả về danh sách các cặp bị lệch (rỗng nếu toàn bộ khớp trong dung sai).
    """
    pairs = [
        ("receivables_turnover", "DSO"),
        ("inventory_turnover", "DIO"),
        ("payables_turnover", "DPO"),
    ]
    eff_idx = {(str(r["company_id"]), int(r["year"]), str(r["metric"])): r for r in efficiency_rows}
    wc_idx = {(str(r["company_id"]), int(r["year"]), str(r["metric"])): r for r in wc_rows}

    mismatches: List[Dict[str, Any]] = []
    keys = {(str(r["company_id"]), int(r["year"])) for r in efficiency_rows}
    for cid, yr in sorted(keys):
        for eff_m, wc_m in pairs:
            er = eff_idx.get((cid, yr, eff_m))
            wr = wc_idx.get((cid, yr, wc_m))
            if not er or not wr:
                continue
            if er.get("status") != "ok" or wr.get("status") != "ok":
                continue
            ev, ev_st = _parse_number(er.get("value"))
            wv, wv_st = _parse_number(wr.get("value"))
            if ev_st != "ok" or wv_st != "ok" or ev is None or wv is None or ev <= 0:
                continue
            expected_days = days / ev
            if not math.isclose(wv, expected_days, rel_tol=rel_tol, abs_tol=abs_tol):
                mismatches.append(
                    {
                        "company_id": cid,
                        "year": yr,
                        "efficiency_metric": eff_m,
                        "wc_metric": wc_m,
                        "turnover_value": ev,
                        "expected_days": expected_days,
                        "actual_days": wv,
                    }
                )
    return mismatches


if __name__ == "__main__":
    # Tự kiểm thử nhanh với bộ số mô phỏng chuẩn (financial_formulas.md mục A.2)
    sim_eff = {
        "company_id": "SIM_EFF_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": 1200,
        "cogs": 720,
        "assets_begin": 1400,
        "assets_end": 1600,
        "net_ppe_begin": 800,
        "net_ppe_end": 1000,
        "inventory_begin": 90,
        "inventory_end": 110,
        "receivables_begin": 160,
        "receivables_end": 200,
        "payables_begin": 70,
        "payables_end": 90,
        "source": "SIM_EFF_FULL",
    }
    for row in compute_efficiency_for_row(sim_eff):
        print(f"{row['metric']:22s} | value={str(row['value']):18s} | unit={row['unit']:5s} | status={row['status']}")
