"""
Chỉ tiêu đặc thù ngành vận tải, cảng biển và logistics (Industry-Specific Ratios — IS61A).
Tuân thủ references/industry_specific_ratios.md (v1.2), references/financial_formulas.md (mục B.11)
và schema 15 cột Ratio_Results trong references/data_dictionary.md.

9 mã chỉ tiêu chuẩn (phân biệt chữ hoa/chữ thường):
1. port_utilization          : port_throughput_teu / port_design_capacity_teu   (ratio)
2. port_revenue_per_teu      : port_revenue / port_throughput_teu               (money_per_teu)
3. shipping_revenue_per_teu  : shipping_revenue / shipping_volume_teu           (money_per_teu)
4. revenue_per_ton           : shipping_revenue / cargo_volume_ton              (money_per_ton)
5. fuel_cost_ratio           : fuel_cost / revenue (hoặc segment_revenue)       (ratio)
6. segment_margin            : segment_gross_profit / segment_revenue           (ratio)
7. fixed_asset_intensity     : net_ppe_end / assets_end                         (ratio)
8. fleet_dwt_per_vessel      : fleet_total_dwt / vessel_count                   (dwt_per_vessel)
9. fleet_teu_per_vessel      : fleet_total_teu / vessel_count                   (teu_per_vessel)

Quy ước mã theo phân khúc:
- Nếu đầu vào thuộc sheet `Transport_Operations` có `segment_id` cụ thể (khác rỗng / "ALL" / "TOTAL"),
  các chỉ tiêu cấp phân khúc xuất mã `metric_code__segment_id` (ví dụ `segment_margin__PORT`)
  để bảo toàn khóa duy nhất `(company_id, year, metric)` trong `Ratio_Results`.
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

SEGMENT_WIDE_IDS = {"", "ALL", "TOTAL", "CONSOLIDATED", "COMPANY"}


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return False


def _parse_number(val: Any) -> Tuple[Optional[float], str]:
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


def _metric_name(base_code: str, segment_id: str, append_segment_suffix: bool) -> str:
    seg = segment_id.strip()
    if append_segment_suffix and seg.upper() not in SEGMENT_WIDE_IDS:
        return f"{base_code}__{seg}"
    return base_code


def _safe_ratio(
    num_raw: Any,
    den_raw: Any,
    *,
    num_label: str,
    den_label: str,
    allow_neg_num: bool = False,
    require_int_den: bool = False,
    not_applicable: bool = False,
    na_reason: str = "",
    num_scale: float = 1.0,
    den_scale: float = 1.0,
    missing_fx: bool = False,
) -> Tuple[Optional[float], str, str]:
    """
    Tính tỷ số đặc thù ngành theo đúng thứ tự ưu tiên trạng thái:
    1. not_applicable (không hoạt động mảng cảng / đội tàu theo mô hình kinh doanh)
    2. missing_input (thiếu đầu vào bắt buộc)
    3. not_comparable (khác đồng tiền chưa có tỷ giá xác minh)
    4. invalid_input (sai kiểu, inf/-inf, vessel_count không nguyên, tử số âm bất thường)
    5. zero_denominator / invalid_denominator
    """
    if not_applicable:
        return None, "not_applicable", na_reason or f"Không áp dụng cho phân khúc/mô hình này"

    num, n_st = _parse_number(num_raw)
    den, d_st = _parse_number(den_raw)

    if n_st != "ok" or d_st != "ok":
        if "missing_input" in (n_st, d_st):
            missing = []
            if n_st == "missing_input":
                missing.append(num_label)
            if d_st == "missing_input":
                missing.append(den_label)
            return None, "missing_input", f"Thiếu đầu vào bắt buộc: {', '.join(missing)}"
        return None, "invalid_input", f"Sai định dạng hoặc không hữu hạn ở {num_label}/{den_label}"

    if missing_fx:
        return (
            None,
            "not_comparable",
            "Đầu vào tiền tệ khác đồng tiền chuẩn và chưa có tỷ giá xác minh",
        )

    if require_int_den and not float(den).is_integer():
        return None, "invalid_input", f"{den_label} phải là số nguyên dương (nhận {den})"

    num_norm = num * num_scale
    den_norm = den * den_scale

    if den_norm == 0:
        return None, "zero_denominator", f"{den_label} bằng 0"
    if den_norm < 0:
        return None, "invalid_denominator", f"{den_label} âm ({den_norm})"

    if not allow_neg_num and num_norm < 0:
        return None, "invalid_input", f"{num_label} âm ({num_norm}) không hợp lệ"

    return num_norm / den_norm, "ok", ""


def _resolve_currency_scale(record: Dict[str, Any]) -> Tuple[float, bool, str]:
    """
    Xác định hệ số quy đổi tiền tệ về đơn vị chuẩn (VND).
    - unit_multiplier: hệ số độ lớn (ví dụ 1e9 nếu nhập theo tỷ VND, mặc định 1.0).
    - Nếu currency khác VND và không có fx_rate dương hợp lệ -> missing_fx = True (not_comparable).
    """
    unit_mult, um_st = _parse_number(record.get("unit_multiplier", 1.0))
    if um_st != "ok" or unit_mult is None or unit_mult <= 0:
        return 1.0, False, "invalid_unit_multiplier"

    currency = str(record.get("currency", "VND")).strip().upper()
    if currency in ("", "VND"):
        return unit_mult, False, ""

    fx_raw = record.get("fx_rate")
    fx_val, fx_st = _parse_number(fx_raw)
    if fx_st != "ok" or fx_val is None or fx_val <= 0:
        return unit_mult, True, f"Thiếu tỷ giá xác minh để quy đổi {currency} sang VND"

    return unit_mult * fx_val, False, ""


def compute_industry_specific_for_row(
    record: Dict[str, Any],
    financials_record: Optional[Dict[str, Any]] = None,
    *,
    append_segment_suffix: bool = True,
    include_company_fixed_asset_intensity: bool = True,
) -> List[Dict[str, Any]]:
    """
    Tính tối đa 9 chỉ tiêu đặc thù ngành vận tải, cảng biển và logistics cho 1 dòng
    `Transport_Operations` (có thể ghép thêm dòng `Financials` cùng `company_id + year`).

    Các trường đầu vào kỳ vọng (tuân thủ data_dictionary.md):
    - Định danh: company_id, year, industry_icb_l3, segment_id (tùy chọn), source
    - Cảng biển: port_throughput_teu, port_design_capacity_teu, port_revenue (hoặc segment_revenue)
    - Vận tải biển & đội tàu: shipping_revenue (hoặc segment_revenue), shipping_volume_teu,
      cargo_volume_ton, fleet_total_dwt, fleet_total_teu, vessel_count
    - Chi phí & biên phân khúc: fuel_cost, revenue (từ record hoặc financials_record),
      segment_revenue, segment_gross_profit (hoặc segment_cogs để dẫn xuất), segment_ebit
    - Cường độ TSCĐ: net_ppe_end, assets_end (từ record hoặc financials_record)

    Cờ nghiệp vụ tùy chọn:
    - has_port_ops (bool, mặc định True): False -> 2 chỉ tiêu cảng trả not_applicable
    - has_shipping_ops (bool, mặc định True): False -> 4 chỉ tiêu vận tải biển & đội tàu trả not_applicable
    - segment_margin_basis ("gross_profit" | "ebit", mặc định "gross_profit")
    - currency (mặc định "VND"), fx_rate (tùy chọn), unit_multiplier (mặc định 1.0)
    - not_comparable_flag (bool), period_months (mặc định 12)
    """
    company_id = str(record.get("company_id", ""))
    year = int(record.get("year", 0))
    industry = str(
        record.get("industry_icb_l3")
        or (financials_record.get("industry_icb_l3") if financials_record else "")
        or ""
    )
    segment_id = str(record.get("segment_id", "")).strip()
    source = str(record.get("source", ""))

    def get_val(key: str, fallback_fin: bool = False) -> Any:
        val = record.get(key)
        if not _is_missing(val):
            return val
        if fallback_fin and financials_record is not None:
            return financials_record.get(key)
        return None

    money_scale, missing_fx, scale_err = _resolve_currency_scale(record)
    if scale_err == "invalid_unit_multiplier":
        base_codes = [
            ("port_utilization", "ratio", True),
            ("port_revenue_per_teu", "money_per_teu", True),
            ("shipping_revenue_per_teu", "money_per_teu", True),
            ("revenue_per_ton", "money_per_ton", True),
            ("fuel_cost_ratio", "ratio", True),
            ("segment_margin", "ratio", True),
            ("fleet_dwt_per_vessel", "dwt_per_vessel", True),
            ("fleet_teu_per_vessel", "teu_per_vessel", True),
        ]
        if include_company_fixed_asset_intensity:
            base_codes.append(("fixed_asset_intensity", "ratio", False))
        return [
            _make_row(
                company_id,
                year,
                industry,
                _metric_name(code, segment_id, is_seg and append_segment_suffix),
                None,
                unit,
                "invalid_input",
                "unit_multiplier không hợp lệ (phải là số thực dương)",
                source,
            )
            for code, unit, is_seg in base_codes
        ]

    period_months = record.get("period_months", 12)
    non_standard_period = period_months is not None and period_months != 12
    if record.get("not_comparable_flag", False) or non_standard_period:
        reason = str(record.get("warning", "")).strip() or (
            f"Kỳ báo cáo không đủ 12 tháng (period_months={period_months})"
            if non_standard_period
            else "Khác phạm vi BCTC, phân khúc hoặc đơn vị chưa chuẩn hóa"
        )
        base_codes = [
            ("port_utilization", "ratio", True),
            ("port_revenue_per_teu", "money_per_teu", True),
            ("shipping_revenue_per_teu", "money_per_teu", True),
            ("revenue_per_ton", "money_per_ton", True),
            ("fuel_cost_ratio", "ratio", True),
            ("segment_margin", "ratio", True),
            ("fleet_dwt_per_vessel", "dwt_per_vessel", True),
            ("fleet_teu_per_vessel", "teu_per_vessel", True),
        ]
        if include_company_fixed_asset_intensity:
            base_codes.append(("fixed_asset_intensity", "ratio", False))
        return [
            _make_row(
                company_id,
                year,
                industry,
                _metric_name(code, segment_id, is_seg and append_segment_suffix),
                None,
                unit,
                "not_comparable",
                reason,
                source,
            )
            for code, unit, is_seg in base_codes
        ]

    has_port = bool(record.get("has_port_ops", True))
    has_shipping = bool(record.get("has_shipping_ops", True))

    rows: List[Dict[str, Any]] = []

    def add_row(
        base_code: str,
        unit: str,
        res: Tuple[Optional[float], str, str],
        *,
        is_segment_metric: bool = True,
        extra_note: str = "",
    ) -> None:
        val, st, warn = res
        m_name = _metric_name(base_code, segment_id, is_segment_metric and append_segment_suffix)
        src_text = f"{source}; {extra_note}".strip("; ") if extra_note else source
        rows.append(_make_row(company_id, year, industry, m_name, val, unit, st, warn, src_text))

    # 1. port_utilization = port_throughput_teu / port_design_capacity_teu
    pu_res = _safe_ratio(
        get_val("port_throughput_teu"),
        get_val("port_design_capacity_teu"),
        num_label="port_throughput_teu",
        den_label="port_design_capacity_teu",
        not_applicable=not has_port,
        na_reason="Doanh nghiệp/phân khúc không vận hành khai thác cảng",
    )
    if pu_res[1] == "ok" and pu_res[0] is not None and pu_res[0] > 1.0:
        pu_res = (
            pu_res[0],
            "ok",
            "Công suất khai thác vượt 100% thiết kế (> 1.0); kiểm tra thuyết minh mở rộng/quá tải cảng",
        )
    add_row("port_utilization", "ratio", pu_res)

    # 2. port_revenue_per_teu = port_revenue / port_throughput_teu
    port_rev = get_val("port_revenue")
    if _is_missing(port_rev) and segment_id.upper() in ("PORT", "CANG", "PORT_OPS"):
        port_rev = get_val("segment_revenue")
    add_row(
        "port_revenue_per_teu",
        "money_per_teu",
        _safe_ratio(
            port_rev,
            get_val("port_throughput_teu"),
            num_label="port_revenue",
            den_label="port_throughput_teu",
            not_applicable=not has_port,
            na_reason="Doanh nghiệp/phân khúc không vận hành khai thác cảng",
            num_scale=money_scale,
            missing_fx=missing_fx,
        ),
    )

    # 3. shipping_revenue_per_teu = shipping_revenue / shipping_volume_teu
    ship_rev = get_val("shipping_revenue")
    if _is_missing(ship_rev) and segment_id.upper() in ("SHIPPING", "VANTAI", "SHIPPING_OPS"):
        ship_rev = get_val("segment_revenue")
    add_row(
        "shipping_revenue_per_teu",
        "money_per_teu",
        _safe_ratio(
            ship_rev,
            get_val("shipping_volume_teu"),
            num_label="shipping_revenue",
            den_label="shipping_volume_teu",
            not_applicable=not has_shipping,
            na_reason="Doanh nghiệp/phân khúc không vận hành vận tải biển container",
            num_scale=money_scale,
            missing_fx=missing_fx,
        ),
    )

    # 4. revenue_per_ton = shipping_revenue / cargo_volume_ton
    rev_for_ton = ship_rev if not _is_missing(ship_rev) else get_val("segment_revenue")
    add_row(
        "revenue_per_ton",
        "money_per_ton",
        _safe_ratio(
            rev_for_ton,
            get_val("cargo_volume_ton"),
            num_label="shipping_revenue",
            den_label="cargo_volume_ton",
            not_applicable=not has_shipping,
            na_reason="Doanh nghiệp/phân khúc không vận hành vận tải hàng rời/lỏng theo tấn",
            num_scale=money_scale,
            missing_fx=missing_fx,
        ),
    )

    # 5. fuel_cost_ratio = fuel_cost / revenue (ưu tiên segment_revenue nếu có, fallback revenue công ty)
    fuel_den = get_val("segment_revenue")
    fuel_den_label = "segment_revenue"
    if _is_missing(fuel_den):
        fuel_den = get_val("revenue", fallback_fin=True)
        fuel_den_label = "revenue"
    add_row(
        "fuel_cost_ratio",
        "ratio",
        _safe_ratio(
            get_val("fuel_cost"),
            fuel_den,
            num_label="fuel_cost",
            den_label=fuel_den_label,
            num_scale=money_scale,
            den_scale=money_scale,
            missing_fx=missing_fx,
        ),
        extra_note=f"den={fuel_den_label}",
    )

    # 6. segment_margin = segment_gross_profit / segment_revenue (hoặc ebit nếu chỉ định)
    margin_basis = str(record.get("segment_margin_basis", "gross_profit")).strip().lower()
    seg_rev = get_val("segment_revenue")
    if margin_basis == "ebit":
        seg_profit = get_val("segment_ebit")
        profit_label = "segment_ebit"
    else:
        seg_profit = get_val("segment_gross_profit")
        profit_label = "segment_gross_profit"
        if _is_missing(seg_profit):
            sr_val, sr_st = _parse_number(seg_rev)
            sc_val, sc_st = _parse_number(get_val("segment_cogs"))
            if sr_st == "ok" and sc_st == "ok" and sr_val is not None and sc_val is not None:
                seg_profit = sr_val - sc_val
                profit_label = "segment_revenue - segment_cogs"

    add_row(
        "segment_margin",
        "ratio",
        _safe_ratio(
            seg_profit,
            seg_rev,
            num_label=profit_label,
            den_label="segment_revenue",
            allow_neg_num=True,  # phân khúc có thể lỗ gộp/lỗ hoạt động hợp lệ
            num_scale=money_scale,
            den_scale=money_scale,
            missing_fx=missing_fx,
        ),
        extra_note=f"basis={margin_basis}",
    )

    # 7. fixed_asset_intensity = net_ppe_end / assets_end (cấp doanh nghiệp)
    if include_company_fixed_asset_intensity:
        add_row(
            "fixed_asset_intensity",
            "ratio",
            _safe_ratio(
                get_val("net_ppe_end", fallback_fin=True),
                get_val("assets_end", fallback_fin=True),
                num_label="net_ppe_end",
                den_label="assets_end",
                num_scale=money_scale,
                den_scale=money_scale,
                missing_fx=missing_fx,
            ),
            is_segment_metric=False,
        )

    # 8. fleet_dwt_per_vessel = fleet_total_dwt / vessel_count
    add_row(
        "fleet_dwt_per_vessel",
        "dwt_per_vessel",
        _safe_ratio(
            get_val("fleet_total_dwt"),
            get_val("vessel_count"),
            num_label="fleet_total_dwt",
            den_label="vessel_count",
            require_int_den=True,
            not_applicable=not has_shipping,
            na_reason="Doanh nghiệp/phân khúc không sở hữu/khai thác đội tàu",
        ),
    )

    # 9. fleet_teu_per_vessel = fleet_total_teu / vessel_count
    add_row(
        "fleet_teu_per_vessel",
        "teu_per_vessel",
        _safe_ratio(
            get_val("fleet_total_teu"),
            get_val("vessel_count"),
            num_label="fleet_total_teu",
            den_label="vessel_count",
            require_int_den=True,
            not_applicable=not has_shipping,
            na_reason="Doanh nghiệp/phân khúc không sở hữu/khai thác đội tàu container",
        ),
    )

    return rows


def run_industry_specific_batch(
    ops_records: List[Dict[str, Any]],
    financials_records: Optional[List[Dict[str, Any]]] = None,
    *,
    append_segment_suffix: bool = True,
) -> List[Dict[str, Any]]:
    """
    Chạy tính chỉ tiêu đặc thù ngành cho nhiều dòng `Transport_Operations`.
    Tự động ghép dòng `Financials` tương ứng theo khóa `(company_id, year)` và đảm bảo
    `fixed_asset_intensity` cấp doanh nghiệp chỉ xuất đúng 1 lần cho mỗi `(company_id, year)`.
    """
    fin_index: Dict[Tuple[str, int], Dict[str, Any]] = {}
    if financials_records:
        for fr in financials_records:
            fin_index[(str(fr.get("company_id", "")), int(fr.get("year", 0)))] = fr

    results: List[Dict[str, Any]] = []
    emitted_fai: set[Tuple[str, int]] = set()

    for rec in ops_records:
        key = (str(rec.get("company_id", "")), int(rec.get("year", 0)))
        fin_rec = fin_index.get(key)
        include_fai = key not in emitted_fai
        if include_fai:
            emitted_fai.add(key)
        results.extend(
            compute_industry_specific_for_row(
                rec,
                fin_rec,
                append_segment_suffix=append_segment_suffix,
                include_company_fixed_asset_intensity=include_fai,
            )
        )

    return results


if __name__ == "__main__":
    # Tự kiểm thử nhanh với dữ liệu mô phỏng SIM_IND_FULL (đơn vị tiền đã quy đổi VND)
    sim_ops = {
        "company_id": "SIM_IND_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "segment_id": "ALL",
        "port_throughput_teu": 1_200_000,
        "port_design_capacity_teu": 1_500_000,
        "port_revenue": 1_800_000_000_000,
        "shipping_revenue": 2_400_000_000_000,
        "shipping_volume_teu": 400_000,
        "cargo_volume_ton": 6_000_000,
        "fuel_cost": 600_000_000_000,
        "revenue": 4_200_000_000_000,
        "segment_revenue": 1_800_000_000_000,
        "segment_gross_profit": 630_000_000_000,
        "net_ppe_end": 1_000_000_000_000,
        "assets_end": 1_600_000_000_000,
        "fleet_total_dwt": 180_000,
        "fleet_total_teu": 12_000,
        "vessel_count": 10,
        "source": "SIM_IND_FULL",
    }
    for r in compute_industry_specific_for_row(sim_ops):
        print(f"{r['metric']:26s} | value={str(r['value']):18s} | unit={r['unit']:14s} | status={r['status']}")
