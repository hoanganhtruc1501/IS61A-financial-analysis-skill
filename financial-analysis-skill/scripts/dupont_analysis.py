"""
Phân tích DuPont 3 yếu tố toàn doanh nghiệp (IS61A).
Tuân thủ references/dupont_analysis.md, references/financial_formulas.md (mục B.8, D.4)
và schema 15 cột Ratio_Results trong references/data_dictionary.md.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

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

# Thứ tự ưu tiên trạng thái lỗi khi ROE_DUPONT kế thừa từ thành phần
ERROR_PRIORITY = {
    "missing_input": 1,
    "not_comparable": 2,
    "invalid_input": 3,
    "invalid_denominator": 4,
    "zero_denominator": 5,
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


def _to_finite_float(val: Any) -> Optional[float]:
    if _is_missing(val):
        return None
    if isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return num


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


def _pick_priority_status(statuses: List[str]) -> str:
    non_ok = [s for s in statuses if s != "ok"]
    if not non_ok:
        return "ok"
    return min(non_ok, key=lambda s: ERROR_PRIORITY.get(s, 50))


def compute_dupont_for_row(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Tính bộ chỉ tiêu DuPont 3 yếu tố cho 1 doanh nghiệp - 1 năm:
    Tái sử dụng/tính đối chiếu: ROS, ATO, ROA, ROE
    Mã mới (mục B.8): EM, ROE_DUPONT
    """
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(record.get("industry_icb_l3", ""))
    source = str(record.get("source", ""))

    # Nếu các đầu vào không cùng phạm vi BCTC / đơn vị chưa chuẩn hóa
    if record.get("not_comparable_flag", False):
        reason = str(record.get("warning", "Khác phạm vi BCTC, kỳ hoặc đơn vị chưa chuẩn hóa"))
        return [
            _make_row(company_id, year, industry, m, None, u, "not_comparable", reason, source)
            for m, u in [
                ("ROS", "ratio"),
                ("ATO", "times"),
                ("EM", "times"),
                ("ROA", "ratio"),
                ("ROE_DUPONT", "ratio"),
                ("ROE", "ratio"),
            ]
        ]

    # Đọc thô và kiểm tra kiểu / hữu hạn
    raw_fields = {
        "revenue": record.get("revenue"),
        "net_income": record.get("net_income"),
        "assets_begin": record.get("assets_begin"),
        "assets_end": record.get("assets_end"),
        "equity_begin": record.get("equity_begin"),
        "equity_end": record.get("equity_end"),
    }

    parsed: Dict[str, Optional[float]] = {}
    field_state: Dict[str, str] = {}
    for k, v in raw_fields.items():
        if _is_missing(v):
            parsed[k] = None
            field_state[k] = "missing_input"
        else:
            num = _to_finite_float(v)
            if num is None:
                parsed[k] = None
                field_state[k] = "invalid_input"
            else:
                parsed[k] = num
                field_state[k] = "ok"

    # Tính biến dẫn xuất bình quân
    avg_assets: Optional[float] = None
    avg_assets_state = "ok"
    if field_state["assets_begin"] != "ok" or field_state["assets_end"] != "ok":
        avg_assets_state = _pick_priority_status([field_state["assets_begin"], field_state["assets_end"]])
    else:
        avg_assets = (parsed["assets_begin"] + parsed["assets_end"]) / 2.0

    avg_equity: Optional[float] = None
    avg_equity_state = "ok"
    equity_sign_changed = False
    if field_state["equity_begin"] != "ok" or field_state["equity_end"] != "ok":
        avg_equity_state = _pick_priority_status([field_state["equity_begin"], field_state["equity_end"]])
    else:
        avg_equity = (parsed["equity_begin"] + parsed["equity_end"]) / 2.0
        if (parsed["equity_begin"] < 0 < parsed["equity_end"]) or (
            parsed["equity_end"] < 0 < parsed["equity_begin"]
        ):
            equity_sign_changed = True

    abnormal_assets = (
        field_state["assets_begin"] == "ok"
        and field_state["assets_end"] == "ok"
        and avg_assets is not None
        and avg_assets > 0
        and (parsed["assets_begin"] < 0 or parsed["assets_end"] < 0)
    )

    # 1. ROS = net_income / revenue
    ros_val, ros_status, ros_warn = None, "ok", ""
    if field_state["net_income"] != "ok" or field_state["revenue"] != "ok":
        ros_status = _pick_priority_status([field_state["net_income"], field_state["revenue"]])
        ros_warn = "Thiếu hoặc sai định dạng net_income/revenue"
    elif parsed["revenue"] < 0:
        ros_status = "invalid_denominator"
        ros_warn = "Doanh thu (revenue) âm"
    elif parsed["revenue"] == 0:
        ros_status = "zero_denominator"
        ros_warn = "Doanh thu (revenue) bằng 0"
    else:
        ros_val = parsed["net_income"] / parsed["revenue"]

    # 2. ATO = revenue / avg_assets
    ato_val, ato_status, ato_warn = None, "ok", ""
    if field_state["revenue"] != "ok" or avg_assets_state != "ok":
        ato_status = _pick_priority_status([field_state["revenue"], avg_assets_state])
        ato_warn = "Thiếu hoặc sai định dạng revenue/assets"
    elif parsed["revenue"] < 0:
        ato_status = "invalid_input"
        ato_warn = "Doanh thu (revenue) âm"
    elif avg_assets < 0:
        ato_status = "invalid_denominator"
        ato_warn = "avg_assets âm"
    elif avg_assets == 0:
        ato_status = "zero_denominator"
        ato_warn = "avg_assets bằng 0"
    elif abnormal_assets:
        ato_status = "invalid_input"
        ato_warn = "Số dư tài sản đầu/cuối kỳ âm bất thường dù avg_assets > 0"
    else:
        ato_val = parsed["revenue"] / avg_assets

    # 3. EM = avg_assets / avg_equity
    em_val, em_status, em_warn = None, "ok", ""
    if avg_assets_state != "ok" or avg_equity_state != "ok":
        em_status = _pick_priority_status([avg_assets_state, avg_equity_state])
        em_warn = "Thiếu hoặc sai định dạng assets/equity"
    elif avg_assets <= 0:
        em_status = "invalid_input"
        em_warn = "avg_assets <= 0 không hợp lệ khi tính EM"
    elif avg_equity == 0:
        em_status = "zero_denominator"
        em_warn = "avg_equity bằng 0"
    elif avg_equity < 0:
        em_status = "invalid_denominator"
        em_warn = "avg_equity âm"
    else:
        em_val = avg_assets / avg_equity
        if equity_sign_changed:
            em_warn = "VCSH đầu/cuối kỳ đổi dấu; loại khỏi benchmark (not_comparable)"

    # 4. ROA trực tiếp = net_income / avg_assets (độc lập với lỗi của ROS/DuPont)
    roa_val, roa_status, roa_warn = None, "ok", ""
    if field_state["net_income"] != "ok" or avg_assets_state != "ok":
        roa_status = _pick_priority_status([field_state["net_income"], avg_assets_state])
        roa_warn = "Thiếu hoặc sai định dạng net_income/assets"
    elif avg_assets < 0:
        roa_status = "invalid_denominator"
        roa_warn = "avg_assets âm"
    elif avg_assets == 0:
        roa_status = "zero_denominator"
        roa_warn = "avg_assets bằng 0"
    else:
        # net_income hữu hạn (có thể âm) và avg_assets > 0 -> vẫn tính ROA
        roa_val = parsed["net_income"] / avg_assets

    # 5. ROE trực tiếp = net_income / avg_equity
    roe_val, roe_status, roe_warn = None, "ok", ""
    if field_state["net_income"] != "ok" or avg_equity_state != "ok":
        roe_status = _pick_priority_status([field_state["net_income"], avg_equity_state])
        roe_warn = "Thiếu hoặc sai định dạng net_income/equity"
    elif avg_equity == 0:
        roe_status = "zero_denominator"
        roe_warn = "avg_equity bằng 0"
    elif avg_equity < 0:
        roe_status = "invalid_denominator"
        roe_warn = "avg_equity âm"
    else:
        roe_val = parsed["net_income"] / avg_equity
        if equity_sign_changed:
            roe_warn = "VCSH đầu/cuối kỳ đổi dấu; loại khỏi benchmark (not_comparable)"

    # 6. ROE_DUPONT = ROS * ATO * EM
    roe_dp_val, roe_dp_status, roe_dp_warn = None, "ok", ""
    component_statuses = [ros_status, ato_status, em_status]
    if any(s != "ok" for s in component_statuses):
        roe_dp_status = _pick_priority_status(component_statuses)
        roe_dp_warn = f"Thành phần không hợp lệ (ROS={ros_status}, ATO={ato_status}, EM={em_status})"
    else:
        roe_dp_val = ros_val * ato_val * em_val
        if equity_sign_changed:
            roe_dp_warn = "VCSH đầu/cuối kỳ đổi dấu; loại khỏi benchmark (not_comparable)"
        elif roe_val is not None and not math.isclose(roe_val, roe_dp_val, rel_tol=1e-10, abs_tol=1e-10):
            roe_dp_warn = f"Cảnh báo lệch kiểm tra chéo: ROE={roe_val} vs ROE_DUPONT={roe_dp_val}"

    # Kiểm tra chéo ROA vs ROS * ATO khi cả ba hợp lệ
    if roa_status == "ok" and ros_status == "ok" and ato_status == "ok":
        if not math.isclose(roa_val, ros_val * ato_val, rel_tol=1e-10, abs_tol=1e-10):
            roa_warn = f"Cảnh báo lệch kiểm tra chéo: ROA={roa_val} vs ROS*ATO={ros_val * ato_val}"

    return [
        _make_row(company_id, year, industry, "ROS", ros_val, "ratio", ros_status, ros_warn, source),
        _make_row(company_id, year, industry, "ATO", ato_val, "times", ato_status, ato_warn, source),
        _make_row(company_id, year, industry, "EM", em_val, "times", em_status, em_warn, source),
        _make_row(company_id, year, industry, "ROA", roa_val, "ratio", roa_status, roa_warn, source),
        _make_row(company_id, year, industry, "ROE_DUPONT", roe_dp_val, "ratio", roe_dp_status, roe_dp_warn, source),
        _make_row(company_id, year, industry, "ROE", roe_val, "ratio", roe_status, roe_warn, source),
    ]


def run_dupont_batch(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Chạy phân tích DuPont cho danh sách nhiều doanh nghiệp/năm."""
    results: List[Dict[str, Any]] = []
    for rec in records:
        results.extend(compute_dupont_for_row(rec))
    return results


if __name__ == "__main__":
    # Tự kiểm thử nhanh với bộ số mô phỏng SIM_DUPONT_FULL
    sim_full = {
        "company_id": "SIM_DUPONT_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": 1200,
        "net_income": 120,
        "assets_begin": 1400,
        "assets_end": 1600,
        "equity_begin": 550,
        "equity_end": 650,
        "source": "SIM_DUPONT_FULL",
    }
    rows = compute_dupont_for_row(sim_full)
    for r in rows:
        print(f"{r['metric']:10s} | value={str(r['value']):8s} | unit={r['unit']:5s} | status={r['status']}")
