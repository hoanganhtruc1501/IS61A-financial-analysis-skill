"""Markdown report generator for IS61A Financial Analysis Skill.

Preserves backwards compatibility with the original `generate_report(rows, output)`
helper and adds `generate_full_report(...)` to render the full standardized
template `assets/report_template.md` using verified pipeline outputs.

Design rules:
- Never recompute financial formulas here; read values straight from `Ratio_Results`,
  `Industry_Benchmark`, `Cash_Flow_Summary`, `DuPont_Summary`, `DuPont_Decomposition`,
  and `CAPMResult`.
- Missing or non-`ok` metrics are shown as `N/A` with their `status` and `warning`.
- Do NOT replace missing data with `0`.
- When benchmarking with the 5-company group, always label it "trung vị mẫu so sánh"
  (never "trung vị toàn ngành").
- Ensure zero unresolved `{{...}}` placeholders remain in the rendered report.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import pandas as pd

_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_DIR = _SCRIPT_DIR.parent
DEFAULT_TEMPLATE_PATH = _SKILL_DIR / "assets" / "report_template.md"

COLUMNS = ("year", "metric", "value", "unit", "industry_median", "peer_count", "gap", "source", "status", "warning")
_PLACEHOLDER_RE = re.compile(r"\{\{([a-zA-Z0-9_]+)\}\}")

_DISPLAY_DIVISORS = {
    "VND": 1.0,
    "triệu VND": 1_000_000.0,
    "tỷ VND": 1_000_000_000.0,
}

_GROUP_LABELS = {
    "prof": ("gross_margin", "ebit_margin", "ebitda_margin", "ROS", "ROA", "ROE", "ROE_PARENT"),
    "liq": ("current_ratio", "quick_ratio", "cash_ratio", "working_capital"),
    "eff": ("ATO", "fixed_asset_turnover", "inventory_turnover", "receivables_turnover", "payables_turnover"),
    "sol": (
        "liabilities_to_assets", "liabilities_to_equity", "debt_to_assets", "debt_to_equity",
        "interest_coverage", "net_debt", "net_debt_to_ebitda",
    ),
    "gr": ("revenue_growth", "net_income_growth", "asset_growth", "equity_growth", "ocf_growth", "revenue_cagr"),
    "cf": ("ocf_margin", "ocf_to_net_income", "ocf_to_debt", "FCF", "capex_to_revenue"),
    "wc": ("DSO", "DIO", "DPO", "CCC", "DSO_CREDIT", "DPO_CREDIT", "CCC_CREDIT"),
    "mkt": ("EPS", "market_cap", "PE", "PB"),
    "ops": (
        "port_utilization", "port_revenue_per_teu", "shipping_revenue_per_teu", "revenue_per_ton",
        "fuel_cost_ratio", "segment_margin", "fixed_asset_intensity", "fleet_dwt_per_vessel",
        "fleet_teu_per_vessel",
    ),
}


def generate_report(rows: Iterable[Mapping], output: str | Path) -> Path:
    """Ghi bảng kết quả đã kiểm chứng; không tự tính hay suy đoán số liệu."""
    def cell(value: Any) -> str:
        return _sanitize_md(value)

    lines = [
        "# Kết quả phân tích tài chính",
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "| " + " | ".join(["---"] * len(COLUMNS)) + " |",
    ]
    for row in rows:
        status = row.get("status")
        blocked = not _is_blank(status) and status != "ok"
        cells = [cell(None if blocked and key == "value" else row.get(key)) for key in COLUMNS]
        lines.append("| " + " | ".join(cells) + " |")
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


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


def _to_float(val: Any) -> Optional[float]:
    if _is_blank(val) or isinstance(val, bool):
        return None
    try:
        f = float(val)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _fmt_num(val: Any, decimals: int = 2) -> str:
    f = _to_float(val)
    if f is None:
        return "N/A"
    return f"{f:,.{decimals}f}"


def _fmt_pct(val: Any, decimals: int = 2) -> str:
    f = _to_float(val)
    if f is None:
        return "N/A"
    return f"{f * 100:,.{decimals}f}%"


def _fmt_pp(val: Any, decimals: int = 2) -> str:
    f = _to_float(val)
    if f is None:
        return "N/A"
    return f"{f * 100:+,.{decimals}f} đpt"


def _fmt_money(val: Any, display_unit: str = "triệu VND", decimals: int = 2) -> str:
    f = _to_float(val)
    if f is None:
        return "N/A"
    div = _DISPLAY_DIVISORS.get(display_unit, 1_000_000.0)
    return f"{f / div:,.{decimals}f}"


def _fmt_value_by_unit(val: Any, unit: Any, display_unit: str = "triệu VND") -> str:
    f = _to_float(val)
    if f is None:
        return "N/A"
    u = "" if _is_blank(unit) else str(unit).strip().lower()
    if u == "ratio":
        return f"{f * 100:,.2f}%"
    if u in ("money", "vnd"):
        return _fmt_money(f, display_unit=display_unit, decimals=2)
    if u == "times":
        return f"{f:,.2f} lần"
    if u == "days":
        return f"{f:,.1f} ngày"
    if u == "index":
        return f"{f:,.2f}"
    if u in ("vnd/share", "vnd/teu", "vnd/ton"):
        return f"{f:,.0f}"
    return f"{f:,.2f}"


def _fmt_str(val: Any, fallback: str = "N/A") -> str:
    if _is_blank(val):
        return fallback
    return str(val).strip()


def _sanitize_md(val: Any) -> str:
    s = str(val) if not _is_blank(val) else "N/A"
    return s.replace("|", r"\|").replace("\n", " ")


def _get_ratio_row(
    ratio_df: pd.DataFrame,
    company_id: str,
    year: int,
    metric: str,
) -> Optional[pd.Series]:
    if ratio_df is None or ratio_df.empty:
        return None
    sub = ratio_df[
        (ratio_df["company_id"].astype(str).str.strip().str.upper() == company_id.upper())
        & (pd.to_numeric(ratio_df["year"], errors="coerce") == int(year))
        & (ratio_df["metric"].astype(str) == metric)
    ]
    if sub.empty:
        return None
    return sub.iloc[0]


def _get_fin_row(
    fin_df: pd.DataFrame,
    company_id: str,
    year: int,
) -> Optional[pd.Series]:
    if fin_df is None or fin_df.empty:
        return None
    sub = fin_df[
        (fin_df["company_id"].astype(str).str.strip().str.upper() == company_id.upper())
        & (pd.to_numeric(fin_df["year"], errors="coerce") == int(year))
    ]
    if sub.empty:
        return None
    return sub.iloc[0]


def _quartile_position(val: Any, q1: Any, med: Any, q3: Any, peer_count: Any) -> str:
    v = _to_float(val)
    n = _to_float(peer_count)
    if v is None or n is None or n < 1:
        return "N/A (thiếu dữ liệu so sánh)"
    if n < 3:
        return f"Cỡ mẫu rất nhỏ (n={int(n)}, không đủ tính Q1/Q3)"
    q1_f, m_f, q3_f = _to_float(q1), _to_float(med), _to_float(q3)
    if q1_f is None or m_f is None or q3_f is None:
        return f"n={int(n)} (thiếu phân vị)"
    if v > q3_f:
        return "Trên Q3"
    if v >= m_f:
        return "Bằng hoặc trên trung vị (Q2–Q3)"
    if v >= q1_f:
        return "Dưới trung vị (Q1–Q2)"
    return "Dưới Q1"


def _matching_metrics_for_group(
    ratio_df: pd.DataFrame,
    company_id: str,
    year: int,
    base_metrics: Sequence[str],
) -> List[pd.Series]:
    """Match exact metric names and transport segment-suffixed `<metric>__<segment_id>` rows."""
    if ratio_df is None or ratio_df.empty:
        return []
    sub = ratio_df[
        (ratio_df["company_id"].astype(str).str.strip().str.upper() == company_id.upper())
        & (pd.to_numeric(ratio_df["year"], errors="coerce") == int(year))
    ]
    if sub.empty:
        return []
    matched: List[pd.Series] = []
    seen_metrics = set()
    for base in base_metrics:
        base_str = str(base)
        prefix = f"{base_str}__"
        m_sub = sub[
            (sub["metric"].astype(str) == base_str)
            | (sub["metric"].astype(str).str.startswith(prefix))
        ]
        for _, row in m_sub.sort_values(by=["metric"], kind="mergesort").iterrows():
            m_key = str(row.get("metric", ""))
            if m_key not in seen_metrics:
                seen_metrics.add(m_key)
                matched.append(row)
    return matched


def _build_group_cell(
    ratio_df: pd.DataFrame,
    company_id: str,
    year: int,
    metrics: Sequence[str],
    display_unit: str,
) -> str:
    ok_parts: List[str] = []
    for rec in _matching_metrics_for_group(ratio_df, company_id, year, metrics):
        if str(rec.get("status", "")) == "ok":
            m_name = str(rec.get("metric", ""))
            ok_parts.append(f"{m_name}={_fmt_value_by_unit(rec.get('value'), rec.get('unit'), display_unit)}")
    if not ok_parts:
        return "N/A"
    return "; ".join(ok_parts[:4]) + (f" (+{len(ok_parts) - 4})" if len(ok_parts) > 4 else "")


def _build_group_status_warning(
    ratio_df: pd.DataFrame,
    company_id: str,
    year: int,
    metrics: Sequence[str],
) -> Tuple[str, str]:
    statuses: Dict[str, int] = {}
    warnings: List[str] = []
    for rec in _matching_metrics_for_group(ratio_df, company_id, year, metrics):
        st = _fmt_str(rec.get("status"), "missing_input")
        statuses[st] = statuses.get(st, 0) + 1
        w = rec.get("warning")
        if not _is_blank(w):
            ws = str(w).strip()
            if ws not in warnings:
                warnings.append(ws)
    if not statuses:
        return "missing_input", "Chưa có dữ liệu nhóm chỉ tiêu"
    st_summary = ", ".join(f"{k}:{v}" for k, v in sorted(statuses.items()))
    warn_summary = "; ".join(warnings[:2]) if warnings else "Không có cảnh báo"
    return st_summary, warn_summary


def _build_findings(
    ratio_df: pd.DataFrame,
    company_id: str,
    year: int,
    display_unit: str,
) -> List[Dict[str, str]]:
    """Build 3 structured WHAT-WHY-SO WHAT-WHAT NEXT findings from verified status=='ok' rows."""
    priority_metrics = [
        ("ROE", "hiệu quả sinh lời trên vốn chủ sở hữu"),
        ("ROS", "biên lợi nhuận ròng"),
        ("ocf_margin", "biên dòng tiền HĐKD"),
        ("ocf_to_net_income", "chất lượng lợi nhuận quy đổi ra tiền"),
        ("revenue_growth", "tốc độ tăng trưởng doanh thu"),
        ("debt_to_equity", "mức độ đòn bẩy nợ vay trên vốn chủ"),
        ("CCC", "chu kỳ chuyển đổi tiền mặt"),
        ("current_ratio", "khả năng thanh toán ngắn hạn"),
    ]
    findings: List[Dict[str, str]] = []
    for metric, label in priority_metrics:
        if len(findings) >= 3:
            break
        rec = _get_ratio_row(ratio_df, company_id, year, metric)
        if rec is None or str(rec.get("status", "")) != "ok":
            continue
        val_txt = _fmt_value_by_unit(rec.get("value"), rec.get("unit"), display_unit)
        med = rec.get("industry_median")
        gap = rec.get("gap")
        unit = str(rec.get("unit", ""))
        peer_count = _to_float(rec.get("peer_count"))

        if _to_float(med) is not None and _to_float(gap) is not None and peer_count is not None and peer_count >= 1:
            if unit == "ratio":
                gap_txt = _fmt_pp(gap)
            else:
                gap_txt = _fmt_value_by_unit(gap, unit, display_unit)
            bench_clause = (
                f", so với trung vị mẫu so sánh {_fmt_value_by_unit(med, unit, display_unit)} "
                f"(chênh lệch {gap_txt}, n={int(peer_count)})"
            )
        else:
            bench_clause = " (chưa đủ dữ liệu mẫu so sánh để tính chênh lệch)"

        what = f"Năm {year}, {metric} ({label}) của {company_id} đạt {val_txt}{bench_clause}."
        why = (
            f"Giá trị phản ánh trực tiếp từ bảng Ratio_Results đã kiểm chứng; cần đối chiếu thêm "
            f"thuyết minh BCTC và phân tích DuPont/dòng tiền trước khi kết luận nguyên nhân cụ thể."
        )
        so_what = (
            f"Cần theo dõi biến động {metric} qua nhiều năm liên tiếp và đặt cạnh các chỉ tiêu "
            f"liên quan để đánh giá tính bền vững, không kết luận tốt/xấu chỉ từ một kỳ."
        )
        what_next = (
            f"Kiểm tra chi tiết tử số/mẫu số của {metric} trong BCTC kiểm toán và đối chiếu "
            f"cấu trúc chi phí/vốn lưu động kỳ kế tiếp."
        )
        findings.append({
            "metric": metric,
            "what": what,
            "why": why,
            "so_what": so_what,
            "what_next": what_next,
            "status": "ok",
            "source": _fmt_str(rec.get("source"), "Ratio_Results"),
        })

    while len(findings) < 3:
        findings.append({
            "metric": "N/A",
            "what": f"N/A — Không đủ chỉ tiêu status='ok' bổ sung cho {company_id} năm {year}.",
            "why": "Thiếu dữ liệu đầu vào hoặc chỉ tiêu không đạt điều kiện tính toán hợp lệ.",
            "so_what": "Không đưa ra nhận định định lượng khi chưa có dữ liệu xác minh.",
            "what_next": "Bổ sung số liệu BCTC/thuyết minh có nguồn và chạy lại pipeline.",
            "status": "missing_input",
            "source": "N/A",
        })
    return findings


def _build_metric_appendix(
    ratio_df: pd.DataFrame,
    company_id: str,
    years: Sequence[int],
    display_unit: str,
) -> str:
    """Append a complete reconciliation table of every computed metric for the target company."""
    lines = [
        "",
        "---",
        "",
        f"## Phụ lục: Đối chiếu đầy đủ bảng `Ratio_Results` cho `{company_id}`",
        "",
        "| Mã chỉ tiêu (`metric`) | " + " | ".join(str(y) for y in years) + " | Đơn vị | Trạng thái gần nhất |",
        "| :--- | " + " | ".join(":---:" for _ in years) + " | :---: | :---: |",
    ]
    if ratio_df is None or ratio_df.empty:
        lines.append("| N/A | " + " | ".join("N/A" for _ in years) + " | N/A | missing_input |")
        return "\n".join(lines) + "\n"

    sub = ratio_df[ratio_df["company_id"].astype(str).str.strip().str.upper() == company_id.upper()]
    if sub.empty:
        lines.append("| N/A | " + " | ".join("N/A" for _ in years) + " | N/A | missing_input |")
        return "\n".join(lines) + "\n"

    metrics = sorted(sub["metric"].astype(str).unique())
    for m in metrics:
        m_sub = sub[sub["metric"].astype(str) == m]
        unit_val = _fmt_str(m_sub["unit"].dropna().iloc[0] if not m_sub["unit"].dropna().empty else None, "—")
        row_cells: List[str] = []
        last_status = "missing_input"
        for y in years:
            y_sub = m_sub[pd.to_numeric(m_sub["year"], errors="coerce") == int(y)]
            if y_sub.empty:
                row_cells.append("N/A")
            else:
                rec = y_sub.iloc[0]
                st = _fmt_str(rec.get("status"), "missing_input")
                last_status = st
                if st == "ok":
                    row_cells.append(_fmt_value_by_unit(rec.get("value"), rec.get("unit"), display_unit))
                else:
                    row_cells.append(f"N/A (`{st}`)")
        lines.append(
            f"| `{m}` | " + " | ".join(row_cells) + f" | `{unit_val}` | `{last_status}` |"
        )
    return "\n".join(lines) + "\n"


def _previous_month(period_month: str) -> str:
    """Return YYYY-MM immediately before period_month, or 'N/A' if invalid."""
    m = re.match(r"^(\d{4})-(0[1-9]|1[0-2])$", str(period_month or "").strip())
    if not m:
        return "N/A"
    y, mo = int(m.group(1)), int(m.group(2))
    if mo == 1:
        return f"{y - 1}-12"
    return f"{y}-{mo - 1:02d}"


def _adapt_template_years(
    template_text: str,
    years: Sequence[int],
    base_year: int,
    latest_year: int,
) -> str:
    """Adapt default period labels and rebuild dynamic year columns/rows for any analysis window."""
    years_sorted = sorted({int(y) for y in years})
    if not years_sorted:
        return template_text
    start_year = years_sorted[0]
    period_label = f"{start_year}–{latest_year}" if start_year != latest_year else str(latest_year)

    text = template_text
    # Backwards compatibility for custom templates containing legacy hardcoded years
    text = text.replace("giai đoạn 2021–2025", f"giai đoạn {period_label}")
    text = text.replace("`2021–2025`", f"`{period_label}`")
    text = text.replace("(2021–2025)", f"({period_label})")
    text = text.replace("Chỉ tiêu tóm tắt (2025)", f"Chỉ tiêu tóm tắt ({latest_year})")
    text = text.replace("`value` (2025)", f"`value` ({latest_year})")
    text = text.replace("năm gốc `2021 = 100` điểm", f"năm gốc `{base_year} = 100` điểm")
    text = text.replace("năm gốc `2021 = 100`", f"năm gốc `{base_year} = 100`")

    # Dynamically rebuild Section 3 year columns if different from default (2021..2025)
    if tuple(years_sorted) != (2021, 2022, 2023, 2024, 2025):
        sec3_hdr_old = "| Nhóm chỉ tiêu | Mã chỉ tiêu (`metric`) | 2021 | 2022 | 2023 | 2024 | 2025 | Đơn vị | `status` | `warning` |"
        sec3_sep_old = "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |"
        sec3_hdr_new = (
            "| Nhóm chỉ tiêu | Mã chỉ tiêu (`metric`) | "
            + " | ".join(str(y) for y in years_sorted)
            + " | Đơn vị | `status` | `warning` |"
        )
        sec3_sep_new = (
            "| :--- | :--- | "
            + " | ".join(":---:" for _ in years_sorted)
            + " | :---: | :---: | :--- |"
        )
        text = text.replace(sec3_hdr_old, sec3_hdr_new).replace(sec3_sep_old, sec3_sep_new)
        for prefix in _GROUP_LABELS:
            old_cells = " | ".join(f"`{{{{{prefix}_{str(y)[-2:]}}}}}`" for y in (2021, 2022, 2023, 2024, 2025))
            new_cells = " | ".join(f"`{{{{{prefix}_{str(y)[-2:]}}}}}`" for y in years_sorted)
            text = text.replace(old_cells, new_cells)

        # Dynamically rebuild Section 5 DuPont table rows for actual years
        old_dup_rows = "\n".join(
            f"| {y} | `{{{{ros_{str(y)[-2:]}}}}}` | `{{{{ato_{str(y)[-2:]}}}}}` | `{{{{em_{str(y)[-2:]}}}}}` | "
            f"`{{{{roa_{str(y)[-2:]}}}}}` | `{{{{roe_dp_{str(y)[-2:]}}}}}` | `{{{{roe_{str(y)[-2:]}}}}}` | "
            f"`{{{{dupont_diff_{str(y)[-2:]}}}}}` | `{{{{dupont_warn_{str(y)[-2:]}}}}}` |"
            for y in (2021, 2022, 2023, 2024, 2025)
        )
        new_dup_rows = "\n".join(
            f"| {y} | `{{{{ros_{str(y)[-2:]}}}}}` | `{{{{ato_{str(y)[-2:]}}}}}` | `{{{{em_{str(y)[-2:]}}}}}` | "
            f"`{{{{roa_{str(y)[-2:]}}}}}` | `{{{{roe_dp_{str(y)[-2:]}}}}}` | `{{{{roe_{str(y)[-2:]}}}}}` | "
            f"`{{{{dupont_diff_{str(y)[-2:]}}}}}` | `{{{{dupont_warn_{str(y)[-2:]}}}}}` |"
            for y in years_sorted
        )
        if old_dup_rows in text:
            text = text.replace(old_dup_rows, new_dup_rows)
        else:
            # Fallback for CRLF-normalized templates
            old_dup_crlf = old_dup_rows.replace("\n", "\r\n")
            if old_dup_crlf in text:
                text = text.replace(old_dup_crlf, new_dup_rows)

    return text


def generate_full_report(
    *,
    ratio_results_df: pd.DataFrame,
    benchmark_df: Optional[pd.DataFrame] = None,
    financials_df: Optional[pd.DataFrame] = None,
    market_monthly_df: Optional[pd.DataFrame] = None,
    cash_flow_summary_df: Optional[pd.DataFrame] = None,
    dupont_summary_df: Optional[pd.DataFrame] = None,
    dupont_decomp_df: Optional[pd.DataFrame] = None,
    vertical_comp_df: Optional[pd.DataFrame] = None,
    validation_result: Optional[Any] = None,
    capm_result: Optional[Any] = None,
    metadata: Optional[Mapping[str, Any]] = None,
    output_path: str | Path,
    template_path: Optional[str | Path] = None,
) -> Path:
    """Render `assets/report_template.md` using verified pipeline outputs without recomputing formulas."""
    meta = dict(metadata or {})
    company_id = str(meta.get("target_company", "TMS")).strip().upper()
    display_unit = str(meta.get("display_unit", "triệu VND"))
    raw_years = meta.get("analysis_years", [2021, 2022, 2023, 2024, 2025])
    years = sorted({int(y) for y in raw_years}) if raw_years else [2021, 2022, 2023, 2024, 2025]
    latest_year = years[-1]
    base_year = int(meta.get("base_year", years[0]))

    tpl_file = Path(template_path) if template_path else DEFAULT_TEMPLATE_PATH
    if not tpl_file.is_file():
        raise FileNotFoundError(f"Report template not found: {tpl_file}")
    template_text = _adapt_template_years(
        tpl_file.read_text(encoding="utf-8"),
        years=years,
        base_year=base_year,
        latest_year=latest_year,
    )

    ratio_df = ratio_results_df if ratio_results_df is not None else pd.DataFrame()
    fin_df = financials_df if financials_df is not None else pd.DataFrame()
    mkt_df = market_monthly_df if market_monthly_df is not None else pd.DataFrame()
    dup_df = dupont_summary_df if dupont_summary_df is not None else pd.DataFrame()
    dup_dec_df = dupont_decomp_df if dupont_decomp_df is not None else pd.DataFrame()
    cf_sum_df = cash_flow_summary_df if cash_flow_summary_df is not None else pd.DataFrame()

    fin_latest = _get_fin_row(fin_df, company_id, latest_year)
    if fin_latest is None and not fin_df.empty:
        c_sub = fin_df[fin_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        if not c_sub.empty:
            fin_latest = c_sub.iloc[-1]

    def g(col: str, fallback: str = "N/A") -> str:
        return _fmt_str(fin_latest.get(col) if fin_latest is not None else None, fallback)

    peer_companies = meta.get("peer_companies", [])
    peer_set_id = _fmt_str(meta.get("peer_set_id"), "GROUP_5_LOGISTICS")
    is_simulated = (
        bool(meta.get("is_simulated_dataset", False))
        or bool(meta.get("allow_simulated", False))
        or company_id == "SIM"
        or company_id.startswith("SIM_")
    )
    sim_banner = _fmt_str(
        meta.get("data_label"),
        "DỮ LIỆU MÔ PHỎNG / KIỂM THỬ (KHÔNG PHẢI BCTC THỰC TẾ)"
        if is_simulated
        else "Dữ liệu thực tế (đã lọc tách SIM_*)",
    )
    sim_reasons = meta.get("simulated_detection_reasons", [])
    if isinstance(sim_reasons, str):
        sim_reasons = [sim_reasons] if sim_reasons else []

    def r_val(metric: str, year: int = latest_year) -> Tuple[Optional[pd.Series], str, str, str]:
        rec = _get_ratio_row(ratio_df, company_id, year, metric)
        if rec is None:
            return None, "N/A", "missing_input", "Thiếu bản ghi trong Ratio_Results"
        st = _fmt_str(rec.get("status"), "missing_input")
        warn = _fmt_str(rec.get("warning"), "Không có")
        if st != "ok":
            return rec, "N/A", st, warn
        return rec, _fmt_value_by_unit(rec.get("value"), rec.get("unit"), display_unit), st, warn

    start_year = years[0]
    support_year = start_year - 1
    analysis_period = f"{start_year}–{latest_year}" if start_year != latest_year else str(latest_year)
    data_span = f"{support_year}–{latest_year}"
    roadmap_period = f"{latest_year + 1}–{latest_year + 5}"

    # Precompute context dictionary for every placeholder in report_template.md
    ctx: Dict[str, Any] = {
        "company_id": company_id,
        "company_name": g("company_name", company_id),
        "industry_icb_l3": g("industry_icb_l3"),
        "industry_icb_l3_raw": g("industry_icb_l3_raw"),
        "icb_version": g("icb_version"),
        "classification_source": g("classification_source"),
        "peer_set_id": f"{peer_set_id} ({', '.join(peer_companies)})" if peer_companies else peer_set_id,
        "peer_inclusion_policy": "inclusive (bao gồm DN mục tiêu khi đủ điều kiện)",
        "peer_count": str(len(peer_companies)) if peer_companies else "N/A",
        "statement_scope": g("statement_scope"),
        "audited": g("audited"),
        "audit_opinion": g("audit_opinion"),
        "restated": g("restated"),
        "currency": g("currency", "VND"),
        "display_unit": display_unit,
        "analysis_period": analysis_period,
        "support_year": str(support_year),
        "data_span": data_span,
        "latest_year": str(latest_year),
        "base_year": str(base_year),
        "roadmap_period": roadmap_period,
        "capm_anchor_month": "N/A",
        "run_timestamp": _fmt_str(meta.get("run_timestamp")),
        "source_commit_sha": _fmt_str(meta.get("source_commit_sha")),
        "validator_status": f"{'PASS' if meta.get('validation_is_valid') else 'FAIL'} | {sim_banner}",
    }

    # Section 1 summary table (2025 or latest year)
    rev_rec, _, rev_st, rev_w = r_val("revenue_growth")
    ni_rec, _, ni_st, ni_w = r_val("net_income_growth")
    ocf_rec, _, ocf_st, ocf_w = r_val("ocf_growth")
    ros_rec, ros_txt, _, _ = r_val("ROS")
    roa_rec, roa_txt, _, _ = r_val("ROA")
    roe_rec, roe_txt, roe_st, roe_w = r_val("ROE")
    ccc_rec, ccc_txt, ccc_st, ccc_w = r_val("CCC")

    rev_prev = _get_fin_row(fin_df, company_id, latest_year - 1)
    ros_prev_rec = _get_ratio_row(ratio_df, company_id, latest_year - 1, "ROS")
    ccc_prev_rec = _get_ratio_row(ratio_df, company_id, latest_year - 1, "CCC")

    delta_ros = "N/A"
    if ros_rec is not None and ros_prev_rec is not None and ros_rec.get("status") == "ok" and ros_prev_rec.get("status") == "ok":
        v1, v0 = _to_float(ros_rec.get("value")), _to_float(ros_prev_rec.get("value"))
        if v1 is not None and v0 is not None:
            delta_ros = _fmt_pp(v1 - v0)

    delta_ccc = "N/A"
    if ccc_rec is not None and ccc_prev_rec is not None and ccc_rec.get("status") == "ok" and ccc_prev_rec.get("status") == "ok":
        v1, v0 = _to_float(ccc_rec.get("value")), _to_float(ccc_prev_rec.get("value"))
        if v1 is not None and v0 is not None:
            delta_ccc = f"{v1 - v0:+,.1f} ngày"

    ctx.update({
        "revenue_2025": _fmt_money(fin_latest.get("revenue") if fin_latest is not None else None, display_unit),
        "revenue_growth_2025": _fmt_value_by_unit(rev_rec.get("value"), "ratio") if rev_rec is not None and rev_st == "ok" else "N/A",
        "benchmark_revenue_2025": "N/A (không benchmark quy mô tuyệt đối)",
        "status_revenue": rev_st,
        "warning_revenue": rev_w,
        "net_income_2025": _fmt_money(fin_latest.get("net_income") if fin_latest is not None else None, display_unit),
        "net_income_growth_2025": _fmt_value_by_unit(ni_rec.get("value"), "ratio") if ni_rec is not None and ni_st == "ok" else "N/A",
        "benchmark_net_income_2025": "N/A (không benchmark quy mô tuyệt đối)",
        "status_ni": ni_st,
        "warning_ni": ni_w,
        "ocf_2025": _fmt_money(fin_latest.get("operating_cash_flow") if fin_latest is not None else None, display_unit),
        "ocf_growth_2025": _fmt_value_by_unit(ocf_rec.get("value"), "ratio") if ocf_rec is not None and ocf_st == "ok" else "N/A",
        "benchmark_ocf_2025": "N/A (không benchmark quy mô tuyệt đối)",
        "status_ocf": ocf_st,
        "warning_ocf": ocf_w,
        "ros_2025": ros_txt,
        "roa_2025": roa_txt,
        "roe_2025": roe_txt,
        "delta_ros_2025": delta_ros,
        "median_roe_2025": _fmt_value_by_unit(roe_rec.get("industry_median"), "ratio") if roe_rec is not None else "N/A",
        "status_roe": roe_st,
        "warning_roe": roe_w,
        "ccc_2025": ccc_txt,
        "delta_ccc_2025": delta_ccc,
        "median_ccc_2025": _fmt_value_by_unit(ccc_rec.get("industry_median"), "days") if ccc_rec is not None else "N/A",
        "status_ccc": ccc_st,
        "warning_ccc": ccc_w,
    })

    # Section 2 validation summary
    err_cnt = int(meta.get("validation_error_count", 0))
    warn_cnt = int(meta.get("validation_warning_count", 0))
    issues = getattr(validation_result, "issues", []) if validation_result is not None else []
    issue_codes = {getattr(i, "code", "") for i in issues}

    bs_mismatch = any("BS_TIEOUT" in c or "BALANCE_SHEET" in c for c in issue_codes)
    cf_mismatch = any("CF_TIEOUT" in c or "CASH_FLOW" in c for c in issue_codes)

    cf_latest_note = "Chưa có dòng đối chiếu LCTT"
    if not cf_sum_df.empty:
        c_cf = cf_sum_df[
            (cf_sum_df["company_id"].astype(str).str.strip().str.upper() == company_id)
            & (pd.to_numeric(cf_sum_df["year"], errors="coerce") == latest_year)
        ]
        if not c_cf.empty:
            cr = c_cf.iloc[0]
            cf_latest_note = (
                f"NCF diff={_fmt_num(cr.get('ncf_diff'))}; "
                f"cash_end status={_fmt_str(cr.get('cash_reconciliation_status'))}"
            )

    ctx.update({
        "validation_is_valid": "True (PASS)" if meta.get("validation_is_valid") else "False (FAIL)",
        "validation_error_count": str(err_cnt),
        "validation_warning_count": str(warn_cnt),
        "validation_log_path": _fmt_str(meta.get("validation_log_path")),
        "rows_financials": str(meta.get("rows_financials", len(fin_df))),
        "rows_market_monthly": str(meta.get("rows_market_monthly", 0)),
        "rows_transport_ops": str(meta.get("rows_transport_ops", 0)),
        "rows_sources": str(meta.get("rows_sources", 0)),
        "tie_out_diff": display_unit,
        "check_headers_status": "FAIL" if "HEADER_MISMATCH" in issue_codes or "DUPLICATE_HEADER" in issue_codes else "PASS",
        "check_headers_detail": "Khớp schema chuẩn 9 sheet / 74 cột Financials / 63 Formula_Index" if "HEADER_MISMATCH" not in issue_codes else "Có lỗi lệch header",
        "check_headers_action": "Giữ nguyên cấu trúc mẫu chuẩn" if "HEADER_MISMATCH" not in issue_codes else "Sửa header trước khi chạy lại",
        "check_keys_status": "FAIL" if "DUPLICATE_KEY" in issue_codes else "PASS",
        "check_keys_detail": "Không có khóa trùng chặn phân tích" if "DUPLICATE_KEY" not in issue_codes else "Phát hiện khóa trùng",
        "check_keys_action": f"Đối chiếu phạm vi {data_span}",
        "check_scope_fx_status": "WARNING" if "FX_RATE_REQUIRED" in issue_codes or "MIXED_SCOPE" in issue_codes else "PASS",
        "check_scope_fx_detail": f"scope={g('statement_scope')}, currency={g('currency')}",
        "check_scope_fx_action": "Kiểm tra tỷ giá nếu dùng ngoại tệ; không trộn consolidated/separate",
        "check_bs_tieout_status": "WARNING" if bs_mismatch else "OK",
        "check_bs_tieout_diff": "Xem validation_log.csv" if bs_mismatch else "0 / không phát hiện cảnh báo lệch",
        "check_bs_tieout_action": "Không tự sửa số liệu gốc",
        "check_cf_tieout_status": "WARNING" if cf_mismatch else "OK",
        "check_cf_tieout_diff": cf_latest_note,
        "check_cf_tieout_action": "Xem sheet Cash_Flow_Summary và validation_log.csv",
        "check_sources_status": "PASS" if int(meta.get("rows_sources", 0)) > 0 else "WARNING",
        "check_sources_detail": f"{meta.get('rows_sources', 0)} bản ghi trong sheet Sources",
        "check_sources_action": "Bổ sung truy vết nguồn chi tiết khi hoàn thiện BCTC thật",
    })

    # Section 3 summary ratio groups (actual analysis years)
    for prefix, metrics in _GROUP_LABELS.items():
        for y in years:
            ctx[f"{prefix}_{str(y)[-2:]}"] = _sanitize_md(_build_group_cell(ratio_df, company_id, y, metrics, display_unit))
        st_s, w_s = _build_group_status_warning(ratio_df, company_id, latest_year, metrics)
        ctx[f"{prefix}_status"] = _sanitize_md(st_s)
        ctx[f"{prefix}_warning"] = _sanitize_md(w_s)

    ctx["price_date"] = g("price_date")
    ctx["valuation_method"] = "Giá đóng cửa ngày tham chiếu × số CP lưu hành cùng ngày"

    # Section 4 horizontal & vertical
    _, tr_rev, hv_st, hv_w = r_val("trend_index_revenue")
    _, tr_assets, _, _ = r_val("trend_index_assets_end")
    _, tr_ocf, _, _ = r_val("trend_index_operating_cash_flow")
    _, vis_cogs, _, _ = r_val("vertical_is_cogs")
    _, vis_ni, _, _ = r_val("vertical_is_net_income")
    _, vbs_ppe, _, _ = r_val("vertical_bs_net_ppe_end")
    _, vbs_liab, _, _ = r_val("vertical_bs_total_liabilities")
    _, vbs_eq, _, _ = r_val("vertical_bs_equity_end")
    ctx.update({
        "trend_rev_2025": tr_rev,
        "trend_assets_2025": tr_assets,
        "trend_ocf_2025": tr_ocf,
        "vis_cogs_2025": vis_cogs,
        "vis_ni_2025": vis_ni,
        "vbs_ppe_2025": vbs_ppe,
        "vbs_liab_2025": vbs_liab,
        "vbs_eq_2025": vbs_eq,
        "horizontal_vertical_narrative": (
            f"Chỉ số xu hướng năm {latest_year} (gốc {base_year}=100) và cơ cấu common-size được lấy trực tiếp "
            f"từ Ratio_Results. Không nối giả qua năm thiếu dữ liệu."
        ),
        "hv_status": hv_st,
        "hv_warning": hv_w,
    })

    # Section 5 DuPont 3-factor (actual analysis years)
    for y in years:
        yy = str(y)[-2:]
        _, ros_y, _, _ = r_val("ROS", y)
        _, ato_y, _, _ = r_val("ATO", y)
        _, em_y, _, _ = r_val("EM", y)
        _, roa_y, _, _ = r_val("ROA", y)
        _, roedp_y, roedp_st, roedp_w = r_val("ROE_DUPONT", y)
        _, roe_y, _, _ = r_val("ROE", y)
        diff_txt = "N/A"
        if not dup_df.empty and {"company_id", "year"}.issubset(dup_df.columns):
            ds = dup_df[
                (dup_df["company_id"].astype(str).str.strip().str.upper() == company_id)
                & (pd.to_numeric(dup_df["year"], errors="coerce") == y)
            ]
            if not ds.empty:
                d_row = ds.iloc[0]
                if "recon_diff" in d_row and _to_float(d_row.get("recon_diff")) is not None:
                    diff_txt = f"{float(d_row['recon_diff']):.2e}"
        ctx.update({
            f"ros_{yy}": ros_y,
            f"ato_{yy}": ato_y,
            f"em_{yy}": em_y,
            f"roa_{yy}": roa_y,
            f"roe_dp_{yy}": roedp_y,
            f"roe_{yy}": roe_y,
            f"dupont_diff_{yy}": diff_txt,
            f"dupont_warn_{yy}": f"{roedp_st} ({roedp_w})" if roedp_w != "Không có" else roedp_st,
        })

    d_tot = d_ros = d_ato = d_em = "N/A"
    if not dup_dec_df.empty and "company_id" in dup_dec_df.columns:
        dd = dup_dec_df[dup_dec_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        if not dd.empty:
            last_dd = dd.iloc[-1]
            d_tot = _fmt_pp(last_dd.get("delta_roe"))
            d_ros = _fmt_pp(last_dd.get("effect_ros"))
            d_ato = _fmt_pp(last_dd.get("effect_ato"))
            d_em = _fmt_pp(last_dd.get("effect_em"))
    ctx.update({
        "delta_roe_total": d_tot,
        "contrib_ros": d_ros,
        "contrib_ato": d_ato,
        "contrib_em": d_em,
    })

    # Section 6 Benchmark table
    bench_map = [
        ("ROS", "ros", "ratio"),
        ("ROE", "roe", "ratio"),
        ("ATO", "ato", "times"),
        ("current_ratio", "cr", "times"),
        ("debt_to_equity", "dte", "times"),
        ("ocf_margin", "ocfm", "ratio"),
        ("CCC", "ccc", "days"),
    ]
    for metric, key, unit in bench_map:
        rec = _get_ratio_row(ratio_df, company_id, latest_year, metric)
        if rec is None:
            ctx.update({
                f"{key}_25": "N/A",
                f"q1_{key}_25": "N/A",
                f"med_{key}_25": "N/A",
                f"q3_{key}_25": "N/A",
                f"gap_{key}_25": "N/A",
                f"n_{key}_25": "0",
                f"pos_{key}_25": "N/A (thiếu dữ liệu)",
            })
        else:
            st_val = _fmt_str(rec.get("status"), "missing_input")
            val_txt = _fmt_value_by_unit(rec.get("value"), unit, display_unit) if st_val == "ok" else "N/A"
            gap_v = rec.get("gap")
            gap_txt = _fmt_pp(gap_v) if unit == "ratio" else _fmt_value_by_unit(gap_v, unit, display_unit)
            n_val = _to_float(rec.get("peer_count"))
            ctx.update({
                f"{key}_25": val_txt,
                f"q1_{key}_25": _fmt_value_by_unit(rec.get("industry_q1"), unit, display_unit),
                f"med_{key}_25": _fmt_value_by_unit(rec.get("industry_median"), unit, display_unit),
                f"q3_{key}_25": _fmt_value_by_unit(rec.get("industry_q3"), unit, display_unit),
                f"gap_{key}_25": gap_txt,
                f"n_{key}_25": str(int(n_val)) if n_val is not None else "0",
                f"pos_{key}_25": _quartile_position(
                    rec.get("value"), rec.get("industry_q1"), rec.get("industry_median"),
                    rec.get("industry_q3"), rec.get("peer_count"),
                ),
            })

    # Section 7 CAPM placeholders
    _populate_capm_placeholders(ctx, capm_result, company_id, meta, market_monthly_df=mkt_df)

    # Section 8 WHAT -> WHY -> SO WHAT -> WHAT NEXT
    findings = _build_findings(ratio_df, company_id, latest_year, display_unit)
    for i, f in enumerate(findings, start=1):
        ctx[f"finding_{i}_metric"] = f["metric"]
        ctx[f"finding_{i}_what"] = f["what"]
        ctx[f"finding_{i}_why"] = f["why"]
        ctx[f"finding_{i}_so_what"] = f["so_what"]
        ctx[f"finding_{i}_what_next"] = f["what_next"]
        ctx[f"finding_{i}_status"] = f["status"]
        ctx[f"finding_{i}_source"] = f["source"]

    ocf_ni_rec, ocf_ni_txt, ocf_ni_st, _ = r_val("ocf_to_net_income")
    ctx["cross_signal_note"] = (
        f"Đối chiếu dòng tiền HĐKD / LNST (`ocf_to_net_income`, {latest_year}) = {ocf_ni_txt} "
        f"(status: {ocf_ni_st}). Cần kết hợp thêm phân tích công nợ, tồn kho và đầu tư TSCĐ để giải thích."
    )

    # Section 9-11 static/conditional governance placeholders
    ctx.update({
        "sol_wc_action": "Rà soát chính sách tín dụng, thu hồi phải thu và vòng quay tồn kho theo phân khúc.",
        "sol_wc_target": f"Cần chốt mục tiêu định lượng sau khi xác minh đầy đủ BCTC thực tế {analysis_period}.",
        "sol_wc_timeline_owner": f"{latest_year + 1}–{latest_year + 2} / Khối Tài chính & Kinh doanh",
        "sol_wc_risk_kpi": "KPI: DSO, DIO, DPO, CCC, ocf_to_net_income.",
        "sol_capex_action": "Đánh giá hiệu suất tài sản hiện hữu trước khi phê duyệt CAPEX mở rộng.",
        "sol_capex_target": "Đảm bảo FCF dương bền vững theo chu kỳ đầu tư.",
        "sol_capex_timeline_owner": f"{latest_year + 1}–{latest_year + 5} / Ban Đầu tư & Vận hành",
        "sol_capex_risk_kpi": "KPI: ATO, fixed_asset_turnover, FCF, capex_to_revenue.",
        "sol_debt_action": "Cân đối kỳ hạn nợ vay theo dòng tiền tạo ra và kiểm soát chi phí lãi vay.",
        "sol_debt_target": "Duy trì khả năng thanh toán ngắn hạn và interest_coverage an toàn.",
        "sol_debt_timeline_owner": f"{latest_year + 1}–{latest_year + 3} / Giám đốc Tài chính (CFO)",
        "sol_debt_risk_kpi": "KPI: debt_to_equity, net_debt_to_ebitda, interest_coverage.",
        "sol_esg_action": "Theo dõi cường độ nhiên liệu, phát thải và tuân thủ chuẩn mực quản trị công bố thông tin.",
        "sol_esg_target": "Chuẩn hóa số liệu vận hành và nhiên liệu theo phân khúc.",
        "sol_esg_timeline_owner": f"{latest_year + 1}–{latest_year + 5} / Khối Vận hành & ESG",
        "sol_esg_risk_kpi": "KPI: fuel_cost_ratio, mức độ đầy đủ dữ liệu Transport_Operations.",
        "data_limitations": (
            f"Cỡ mẫu so sánh {len(peer_companies) or 'N/A'} doanh nghiệp không đại diện toàn ngành; "
            f"một số chỉ tiêu có thể ở trạng thái N/A do thiếu đầu vào hoặc khác mô hình hoạt động."
        ),
        "model_limitations": (
            "Tương quan không đồng nghĩa nhân quả; hồi quy CAPM nhạy cảm với kỳ ước lượng, "
            "lãi suất phi rủi ro và giả định ERP; FCF đơn giản khác FCFF/FCFE."
        ),
        "ai_disclosure_ref": "Kê khai sử dụng AI theo quy định học phần IS61A (kiểm chứng lại toàn bộ số liệu gốc).",
        "primary_filings_list": "Xem sheet `Sources` trong workbook kết quả để truy vết chi tiết từng trường.",
        "course_references": f"IS61A — Tài liệu phân tích dữ liệu tài chính doanh nghiệp ({analysis_period}).",
        "unresolved_issues_note": (
            "Cần xác nhận mã ICB L3 chính thức của giảng viên (502060 vs 2770) và hoàn tất nhập liệu "
            "BCTC thật đã kiểm toán cho 5 doanh nghiệp nếu đang chạy trên dữ liệu mẫu."
        ),
        "generate_report_integration_note": (
            "Đã tích hợp tự động trong `financial-analysis-skill/scripts/generate_report.py` "
            "và `financial-analysis-skill/scripts/run_analysis.py`."
        ),
    })

    # Render template and guarantee zero unresolved placeholders
    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        return str(ctx.get(key, "N/A"))

    rendered = _PLACEHOLDER_RE.sub(_replace, template_text)
    if is_simulated:
        reason_txt = "; ".join(str(r) for r in sim_reasons) if sim_reasons else "chế độ mô phỏng/kiểm thử"
        warning_banner = (
            "> [!WARNING]\n"
            "> **CẢNH BÁO DỮ LIỆU MÔ PHỎNG / KIỂM THỬ:** Báo cáo này được sinh từ dữ liệu mô phỏng "
            f"({reason_txt}), **KHÔNG PHẢI** báo cáo tài chính thực tế của doanh nghiệp niêm yết. "
            "Không sử dụng các số liệu này cho mục đích đầu tư hoặc nộp làm kết quả thực tế.\n\n"
        )
        rendered = warning_banner + rendered
    rendered += _build_metric_appendix(ratio_df, company_id, years, display_unit)

    unresolved = _PLACEHOLDER_RE.findall(rendered)
    if unresolved:
        raise ValueError(f"Unresolved template placeholders remain: {sorted(set(unresolved))}")

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")
    return out_path


def _populate_capm_placeholders(
    ctx: Dict[str, Any],
    capm_result: Optional[Any],
    company_id: str,
    meta: Mapping[str, Any],
    market_monthly_df: Optional[pd.DataFrame] = None,
) -> None:
    """Populate Section 7 CAPM placeholders directly from CAPMResult / CAPM_* sheets.

    Matches the exact column schemas produced by `scripts/capm_analysis.py`:
    - CAPM_Regression: long format (`term` = 'alpha' | 'beta', `coefficient`, `std_error`,
      `t_stat`, `p_value`, `ci_low`, `ci_high`, `covariance`, `r_squared`, `adj_r_squared`,
      `n_obs`, `start_month`, `end_month`, `status`, `warning`)
    - CAPM_Metadata: `f_stat`, `f_pvalue`, `vif`, `selected_covariance`, `rf_conversion`,
      `start_month`, `end_month`, `status`, `warning`
    - CAPM_Diagnostics: long format (`test`, `statistic`, `p_value`, `lag`, `conclusion`, `status`)
    - CAPM_Correlation: `variable_1`, `variable_2`, `correlation`, `n`
    - CAPM_Comparison: `company_id`, `beta`, `ci_low`, `ci_high`, `n_obs`, `r_squared`, `status`
    - CAPM_Cost_of_Equity: `risk_free_rate_annual`, `equity_risk_premium_annual`,
      `cost_of_equity`, `valuation_date`, `source`, `status`, `warning`
    - CAPM_Descriptive: `variable`, `n`, `mean`, `std`, `min`, `max`, `median`
    """
    capm_status = _fmt_str(meta.get("capm_status"), "skipped_no_data")
    defaults: Dict[str, Any] = {
        "capm_start_month": "N/A",
        "capm_end_month": "N/A",
        "capm_n_obs": "N/A",
        "market_index_id": "N/A",
        "rf_annual": "N/A",
        "rf_monthly_method": "N/A",
        "capm_covariance_type": "N/A",
        "cost_of_equity": "N/A",
        "erp_annual": "N/A",
        "valuation_date": "N/A",
        "capm_status": capm_status,
        "capm_alpha": "N/A",
        "capm_alpha_se": "N/A",
        "capm_alpha_ci": "N/A",
        "capm_alpha_t": "N/A",
        "capm_alpha_p": "N/A",
        "capm_alpha_note": _fmt_str(meta.get("capm_note"), "Chưa chạy CAPM"),
        "capm_beta": "N/A",
        "capm_beta_se": "N/A",
        "capm_beta_ci": "N/A",
        "capm_beta_t": "N/A",
        "capm_beta_p": "N/A",
        "capm_r2": "N/A",
        "capm_adj_r2": "N/A",
        "capm_vif": "N/A",
        "capm_f_stat": "N/A",
        "capm_f_p": "N/A",
        "capm_model_note": "N/A",
        "diag_bp_stat": "N/A",
        "diag_bp_p": "N/A",
        "diag_bg_stat": "N/A",
        "diag_bg_lag": "N/A",
        "diag_bg_p": "N/A",
        "diag_conclusion": "N/A",
        "corr_ri_rm": "N/A",
        "corr_ri_rf": "N/A",
        "corr_rm_ri": "N/A",
        "corr_rm_rf": "N/A",
        "corr_rf_ri": "N/A",
        "corr_rf_rm": "N/A",
        "corr_ri_note": "N/A",
        "corr_rm_note": "N/A",
        "corr_rf_note": "N/A",
        "beta_comparison_summary": "Chưa đủ dữ liệu thị trường để so sánh beta.",
        "beta_risk_drivers": "Cần kiểm chứng mô hình kinh doanh, đòn bẩy và thanh khoản cổ phiếu khi có đủ chuỗi giá.",
        "beta_comparison_warning": _fmt_str(meta.get("capm_note"), "Chưa chạy CAPM"),
    }
    for prefix in ("ri", "rm", "rf"):
        for stat in ("n", "mean", "std", "min", "p50", "max", "status", "warn"):
            defaults[f"capm_desc_{prefix}_{stat}"] = "N/A"
    for ticker in ("tms", "gmd", "vsc", "pvt", "hah"):
        defaults[f"beta_{ticker}_n"] = "N/A"
        defaults[f"beta_{ticker}"] = "N/A"
        defaults[f"beta_{ticker}_se"] = "N/A"
        defaults[f"beta_{ticker}_ci"] = "N/A"
        defaults[f"beta_{ticker}_r2"] = "N/A"
        defaults[f"beta_diff_{ticker}_tms"] = "N/A"
        defaults[f"beta_{ticker}_status"] = "missing_input"
        defaults[f"beta_{ticker}_warn"] = "Chưa có dữ liệu CAPM"

    ctx.update(defaults)
    if capm_result is None:
        return

    # market_index_id from Market_Monthly
    if market_monthly_df is not None and not market_monthly_df.empty and "market_index_id" in market_monthly_df.columns:
        m_sub = market_monthly_df
        if "company_id" in market_monthly_df.columns:
            c_m = market_monthly_df[market_monthly_df["company_id"].astype(str).str.strip().str.upper() == company_id]
            if not c_m.empty:
                m_sub = c_m
        idx_vals = [str(v).strip() for v in m_sub["market_index_id"].dropna().tolist() if str(v).strip()]
        if idx_vals:
            ctx["market_index_id"] = idx_vals[0]

    cfg = getattr(capm_result, "config", {}) or {}
    if cfg.get("start_month"):
        ctx["capm_start_month"] = _fmt_str(cfg.get("start_month"))
    if cfg.get("end_month"):
        ctx["capm_end_month"] = _fmt_str(cfg.get("end_month"))
    if cfg.get("rf_conversion"):
        ctx["rf_monthly_method"] = _fmt_str(cfg.get("rf_conversion"))

    # 1. CAPM_Metadata
    meta_df = getattr(capm_result, "model_metadata", pd.DataFrame())
    selected_cov = ""
    if meta_df is not None and not meta_df.empty and "company_id" in meta_df.columns:
        t_meta = meta_df[meta_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        if not t_meta.empty:
            m = t_meta.iloc[0]
            ctx["capm_start_month"] = _fmt_str(m.get("start_month"), ctx["capm_start_month"])
            ctx["capm_end_month"] = _fmt_str(m.get("end_month"), ctx["capm_end_month"])
            ctx["rf_monthly_method"] = _fmt_str(m.get("rf_conversion"), ctx["rf_monthly_method"])
            selected_cov = _fmt_str(m.get("selected_covariance"), "")
            if selected_cov:
                ctx["capm_covariance_type"] = selected_cov
            ctx["capm_f_stat"] = _fmt_num(m.get("f_stat"), 3)
            ctx["capm_f_p"] = _fmt_num(m.get("f_pvalue"), 4)
            ctx["capm_vif"] = _fmt_num(m.get("vif"), 2)
            ctx["capm_status"] = _fmt_str(m.get("status"), ctx["capm_status"])
            ctx["capm_model_note"] = _fmt_str(m.get("warning"), "OLS 1 biến (không có đa cộng tuyến)")

    # Helper to pick preferred regression row (matching selected_covariance when available)
    reg_df = getattr(capm_result, "capm_regression", pd.DataFrame())

    def _pick_reg_term(cid: str, term: str) -> Optional[pd.Series]:
        if reg_df is None or reg_df.empty or not {"company_id", "term"}.issubset(reg_df.columns):
            return None
        sub = reg_df[
            (reg_df["company_id"].astype(str).str.strip().str.upper() == cid)
            & (reg_df["term"].astype(str).str.strip().str.lower() == term.lower())
        ]
        if sub.empty:
            return None
        # Prefer selected_covariance from CAPM_Metadata if available
        if meta_df is not None and not meta_df.empty and "company_id" in meta_df.columns:
            m_sub = meta_df[meta_df["company_id"].astype(str).str.strip().str.upper() == cid]
            if not m_sub.empty and "selected_covariance" in m_sub.columns:
                sc = _fmt_str(m_sub.iloc[0].get("selected_covariance"), "")
                if sc and "covariance" in sub.columns:
                    sc_match = sub[sub["covariance"].astype(str).str.strip() == sc]
                    if not sc_match.empty:
                        return sc_match.iloc[0]
        return sub.iloc[0]

    # 2. CAPM_Regression (long format: term='alpha' / 'beta')
    alpha_row = _pick_reg_term(company_id, "alpha")
    beta_row = _pick_reg_term(company_id, "beta")
    base_reg = beta_row if beta_row is not None else alpha_row
    if base_reg is not None:
        ctx["capm_n_obs"] = _fmt_str(base_reg.get("n_obs"), ctx["capm_n_obs"])
        ctx["capm_start_month"] = _fmt_str(base_reg.get("start_month"), ctx["capm_start_month"])
        ctx["capm_end_month"] = _fmt_str(base_reg.get("end_month"), ctx["capm_end_month"])
        if not selected_cov:
            ctx["capm_covariance_type"] = _fmt_str(base_reg.get("covariance"), "OLS")
        ctx["capm_status"] = _fmt_str(base_reg.get("status"), ctx["capm_status"])
        ctx["capm_r2"] = _fmt_num(base_reg.get("r_squared"), 4)
        ctx["capm_adj_r2"] = _fmt_num(base_reg.get("adj_r_squared"), 4)

    if alpha_row is not None:
        ctx["capm_alpha"] = _fmt_num(alpha_row.get("coefficient"), 6)
        ctx["capm_alpha_se"] = _fmt_num(alpha_row.get("std_error"), 6)
        ctx["capm_alpha_ci"] = f"[{_fmt_num(alpha_row.get('ci_low'), 4)}, {_fmt_num(alpha_row.get('ci_high'), 4)}]"
        ctx["capm_alpha_t"] = _fmt_num(alpha_row.get("t_stat"), 3)
        ctx["capm_alpha_p"] = _fmt_num(alpha_row.get("p_value"), 4)
        ctx["capm_alpha_note"] = _fmt_str(alpha_row.get("warning"), "Không có")

    if beta_row is not None:
        ctx["capm_beta"] = _fmt_num(beta_row.get("coefficient"), 4)
        ctx["capm_beta_se"] = _fmt_num(beta_row.get("std_error"), 4)
        ctx["capm_beta_ci"] = f"[{_fmt_num(beta_row.get('ci_low'), 4)}, {_fmt_num(beta_row.get('ci_high'), 4)}]"
        ctx["capm_beta_t"] = _fmt_num(beta_row.get("t_stat"), 3)
        ctx["capm_beta_p"] = _fmt_num(beta_row.get("p_value"), 4)

    # 3. CAPM_Diagnostics (long format: test='Breusch-Pagan' / 'Breusch-Godfrey' / 'VIF' / 'F-test')
    diag_df = getattr(capm_result, "capm_diagnostics", pd.DataFrame())
    if diag_df is not None and not diag_df.empty and "company_id" in diag_df.columns:
        t_diag = diag_df[diag_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        conclusions: List[str] = []
        if "test" in t_diag.columns:
            for _, d in t_diag.iterrows():
                tname = str(d.get("test", "")).strip().lower()
                if "breusch-pagan" in tname or tname == "bp":
                    ctx["diag_bp_stat"] = _fmt_num(d.get("statistic"), 3)
                    ctx["diag_bp_p"] = _fmt_num(d.get("p_value"), 4)
                    if not _is_blank(d.get("conclusion")):
                        conclusions.append(f"BP: {str(d['conclusion']).strip()}")
                elif "breusch-godfrey" in tname or tname == "bg":
                    ctx["diag_bg_stat"] = _fmt_num(d.get("statistic"), 3)
                    ctx["diag_bg_p"] = _fmt_num(d.get("p_value"), 4)
                    lag_f = _to_float(d.get("lag"))
                    ctx["diag_bg_lag"] = str(int(lag_f)) if lag_f is not None else "1"
                    if not _is_blank(d.get("conclusion")):
                        conclusions.append(f"BG: {str(d['conclusion']).strip()}")
                elif tname == "vif" and ctx["capm_vif"] == "N/A":
                    ctx["capm_vif"] = _fmt_num(d.get("statistic"), 2)
                elif "f-test" in tname and ctx["capm_f_stat"] == "N/A":
                    ctx["capm_f_stat"] = _fmt_num(d.get("statistic"), 3)
                    ctx["capm_f_p"] = _fmt_num(d.get("p_value"), 4)
        if conclusions:
            ctx["diag_conclusion"] = _sanitize_md("; ".join(conclusions))

    # 4. CAPM_Cost_of_Equity
    ke_df = getattr(capm_result, "capm_cost_of_equity", pd.DataFrame())
    if ke_df is not None and not ke_df.empty and "company_id" in ke_df.columns:
        t_ke = ke_df[ke_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        if not t_ke.empty:
            k = t_ke.iloc[0]
            ctx["rf_annual"] = _fmt_pct(k.get("risk_free_rate_annual"))
            ctx["erp_annual"] = _fmt_pct(k.get("equity_risk_premium_annual"))
            ctx["cost_of_equity"] = _fmt_pct(k.get("cost_of_equity"))
            ctx["valuation_date"] = _fmt_str(k.get("valuation_date"))

    # 5. CAPM_Descriptive
    desc_df = getattr(capm_result, "capm_descriptive", pd.DataFrame())
    var_map = {"stock_excess": "ri", "market_excess": "rm", "risk_free_rate": "rf"}
    if desc_df is not None and not desc_df.empty and {"company_id", "variable"}.issubset(desc_df.columns):
        t_desc = desc_df[desc_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        for var_name, prefix in var_map.items():
            vr = t_desc[t_desc["variable"] == var_name]
            if not vr.empty:
                row = vr.iloc[0]
                n_val = _to_float(row.get("n"))
                ctx[f"capm_desc_{prefix}_n"] = str(int(n_val)) if n_val is not None else "N/A"
                ctx[f"capm_desc_{prefix}_mean"] = _fmt_num(row.get("mean"), 5)
                ctx[f"capm_desc_{prefix}_std"] = _fmt_num(row.get("std"), 5)
                ctx[f"capm_desc_{prefix}_min"] = _fmt_num(row.get("min"), 5)
                ctx[f"capm_desc_{prefix}_p50"] = _fmt_num(row.get("median"), 5)
                ctx[f"capm_desc_{prefix}_max"] = _fmt_num(row.get("max"), 5)
                ctx[f"capm_desc_{prefix}_status"] = "ok"
                ctx[f"capm_desc_{prefix}_warn"] = "Không có"

    # 6. CAPM_Correlation (`variable_1`, `variable_2`, `correlation`)
    corr_df = getattr(capm_result, "capm_correlation", pd.DataFrame())
    if corr_df is not None and not corr_df.empty and "company_id" in corr_df.columns:
        t_corr = corr_df[corr_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        v1_col = "variable_1" if "variable_1" in t_corr.columns else "var_1"
        v2_col = "variable_2" if "variable_2" in t_corr.columns else "var_2"
        c_col = "correlation" if "correlation" in t_corr.columns else "corr"
        for _, row in t_corr.iterrows():
            v1 = str(row.get(v1_col, ""))
            v2 = str(row.get(v2_col, ""))
            p1, p2 = var_map.get(v1), var_map.get(v2)
            if p1 and p2 and p1 != p2:
                r_txt = _fmt_num(row.get(c_col), 4)
                ctx[f"corr_{p1}_{p2}"] = r_txt
                ctx[f"corr_{p2}_{p1}"] = r_txt
        ctx["corr_ri_note"] = "Tương quan Pearson trên các tháng sạch"
        ctx["corr_rm_note"] = "Tương quan Pearson trên các tháng sạch"
        if ctx["corr_ri_rf"] == "N/A":
            ctx["corr_rf_note"] = "N/A nếu risk_free_rate không đổi trong kỳ"
        else:
            ctx["corr_rf_note"] = "Tương quan Pearson trên các tháng sạch"

    # 7. CAPM_Comparison (beta, ci_low, ci_high, n_obs, r_squared, status; SE from CAPM_Regression)
    comp_df = getattr(capm_result, "capm_comparison", pd.DataFrame())
    target_beta: Optional[float] = None
    if comp_df is not None and not comp_df.empty and "company_id" in comp_df.columns:
        t_comp = comp_df[comp_df["company_id"].astype(str).str.strip().str.upper() == company_id]
        if not t_comp.empty:
            target_beta = _to_float(t_comp.iloc[0].get("beta"))
        if target_beta is None and beta_row is not None:
            target_beta = _to_float(beta_row.get("coefficient"))

        peer_notes: List[str] = []
        for ticker in ("TMS", "GMD", "VSC", "PVT", "HAH"):
            tk = ticker.lower()
            cr = comp_df[comp_df["company_id"].astype(str).str.strip().str.upper() == ticker]
            if not cr.empty:
                row = cr.iloc[0]
                b_val = _to_float(row.get("beta"))
                n_val = _to_float(row.get("n_obs"))
                p_beta_reg = _pick_reg_term(ticker, "beta")
                se_txt = _fmt_num(p_beta_reg.get("std_error"), 4) if p_beta_reg is not None else "N/A"
                warn_txt = "Không có"
                if meta_df is not None and not meta_df.empty and "company_id" in meta_df.columns:
                    pm = meta_df[meta_df["company_id"].astype(str).str.strip().str.upper() == ticker]
                    if not pm.empty and not _is_blank(pm.iloc[0].get("warning")):
                        warn_txt = _fmt_str(pm.iloc[0].get("warning"))
                elif p_beta_reg is not None and not _is_blank(p_beta_reg.get("warning")):
                    warn_txt = _fmt_str(p_beta_reg.get("warning"))

                diff_txt = "N/A"
                if b_val is not None and target_beta is not None:
                    diff_txt = f"{(b_val - target_beta):+.4f}"

                ctx[f"beta_{tk}_n"] = str(int(n_val)) if n_val is not None else "N/A"
                ctx[f"beta_{tk}"] = _fmt_num(b_val, 4)
                ctx[f"beta_{tk}_se"] = se_txt
                ctx[f"beta_{tk}_ci"] = f"[{_fmt_num(row.get('ci_low'), 4)}, {_fmt_num(row.get('ci_high'), 4)}]"
                ctx[f"beta_{tk}_r2"] = _fmt_num(row.get("r_squared"), 4)
                ctx[f"beta_diff_{tk}_tms"] = diff_txt
                ctx[f"beta_{tk}_status"] = _fmt_str(row.get("status"))
                ctx[f"beta_{tk}_warn"] = _sanitize_md(warn_txt)
                if b_val is not None:
                    peer_notes.append(f"{ticker}={b_val:.4f}")
        if peer_notes:
            ctx["beta_comparison_summary"] = f"So sánh beta trên tập tháng chung: {', '.join(peer_notes)}."

    comp_sum = getattr(capm_result, "comparison_summary", {}) or {}
    if comp_sum:
        if comp_sum.get("summary_text"):
            ctx["beta_comparison_summary"] = _fmt_str(comp_sum.get("summary_text"))
        if comp_sum.get("warning"):
            ctx["beta_comparison_warning"] = _fmt_str(comp_sum.get("warning"))
        elif comp_df is not None and not comp_df.empty:
            ctx["beta_comparison_warning"] = "Đã so sánh trên tập tháng chung; không diễn giải beta là nhân quả"
    elif comp_df is not None and not comp_df.empty:
        ctx["beta_comparison_warning"] = "Đã so sánh trên tập tháng chung; không diễn giải beta là nhân quả"

    # Derive CAPM anchor month from capm_start_month (separated from financial analysis_period)
    if ctx["capm_start_month"] != "N/A":
        ctx["capm_anchor_month"] = _previous_month(ctx["capm_start_month"])


def _parse_metadata_value(key: str, val: Any) -> Any:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    if key.endswith("_count") or key.startswith("rows_") or key in {"base_year", "ratio_result_rows", "unique_metrics_computed", "benchmark_rows"}:
        try:
            return int(float(val))
        except (TypeError, ValueError):
            pass
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val
    s = str(val).strip()
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
        try:
            return json.loads(s)
        except ValueError:
            return s
    return s


def regenerate_report_from_workbook(
    output_workbook: str | Path,
    output_path: str | Path,
    *,
    template_path: Optional[str | Path] = None,
    metadata_path: Optional[str | Path] = None,
) -> Path:
    """Re-render the full Markdown report from an existing output workbook without losing CAPM or validation log."""
    wb_path = Path(output_workbook)
    if not wb_path.is_file():
        raise FileNotFoundError(f"Workbook not found: {wb_path}")

    with pd.ExcelFile(wb_path) as xls:
        available = set(xls.sheet_names)

        def _read_sheet(name: str) -> pd.DataFrame:
            if name not in available:
                return pd.DataFrame()
            return pd.read_excel(xls, sheet_name=name)

        meta: Dict[str, Any] = {}
        if metadata_path and Path(metadata_path).is_file():
            meta = json.loads(Path(metadata_path).read_text(encoding="utf-8"))
        else:
            meta_df = _read_sheet("Run_Metadata")
            if not meta_df.empty and {"key", "value"}.issubset(meta_df.columns):
                for _, row in meta_df.iterrows():
                    k = str(row["key"])
                    meta[k] = _parse_metadata_value(k, row["value"])

        # Reconstruct validation_result issues from Validation_Log
        val_log_df = _read_sheet("Validation_Log")
        issues_list = []
        if not val_log_df.empty:
            for rec in val_log_df.to_dict(orient="records"):
                issues_list.append(SimpleNamespace(**rec))
        val_ns = SimpleNamespace(issues=issues_list)

        # Reconstruct capm_result from CAPM_* sheets when present
        capm_reg_df = _read_sheet("CAPM_Regression")
        capm_ns = None
        if not capm_reg_df.empty:
            capm_ns = SimpleNamespace(
                capm_input=_read_sheet("CAPM_Input"),
                capm_descriptive=_read_sheet("CAPM_Descriptive"),
                capm_correlation=_read_sheet("CAPM_Correlation"),
                capm_regression=capm_reg_df,
                capm_diagnostics=_read_sheet("CAPM_Diagnostics"),
                capm_comparison=_read_sheet("CAPM_Comparison"),
                capm_cost_of_equity=_read_sheet("CAPM_Cost_of_Equity"),
                exclusion_log=_read_sheet("CAPM_Exclusion_Log"),
                model_metadata=_read_sheet("CAPM_Metadata"),
                config={},
                comparison_summary={},
            )

        return generate_full_report(
            ratio_results_df=_read_sheet("Ratio_Results"),
            benchmark_df=_read_sheet("Industry_Benchmark"),
            financials_df=_read_sheet("Financials"),
            market_monthly_df=_read_sheet("Market_Monthly"),
            cash_flow_summary_df=_read_sheet("Cash_Flow_Summary"),
            dupont_summary_df=_read_sheet("DuPont_Summary"),
            dupont_decomp_df=_read_sheet("DuPont_Decomposition"),
            vertical_comp_df=_read_sheet("Vertical_Composition"),
            validation_result=val_ns,
            capm_result=capm_ns,
            metadata=meta,
            output_path=output_path,
            template_path=template_path,
        )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a Markdown analysis report from an IS61A output workbook."
    )
    parser.add_argument("output_workbook", help="Path to output workbook generated by run_analysis.py.")
    parser.add_argument(
        "--output",
        default="outputs/analysis_run/analysis_report.md",
        help="Destination Markdown report path.",
    )
    parser.add_argument(
        "--template",
        default=None,
        help="Optional custom report_template.md path.",
    )
    parser.add_argument(
        "--metadata",
        default=None,
        help="Optional run_metadata.json path.",
    )
    args = parser.parse_args(argv)

    wb_path = Path(args.output_workbook)
    if not wb_path.is_file():
        print(f"ERROR: Workbook not found: {wb_path}", file=sys.stderr)
        return 2

    out_path = regenerate_report_from_workbook(
        wb_path,
        args.output,
        template_path=args.template,
        metadata_path=args.metadata,
    )
    print(f"OK: Report written to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
