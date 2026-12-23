"""
financial-analysis-skill/scripts/financial_ratios.py

Tính toán 51 chỉ tiêu tài chính chuẩn (Nhóm 1, 2, 3, 4, 5, 7, 9 và 11) khớp 100%
Formula_Index & data_dictionary.md (IS61A), kết hợp cash_flow_analysis.py (5 mã)
và dupont_analysis.py (2 mã) tạo thành đủ 58 chỉ tiêu theo schema 15 cột Ratio_Results.

Chuẩn hóa đồng nhất:
- Giai đoạn phân tích mặc định: 2021–2025 (năm 2020 chỉ dùng làm nền YoY/CAGR).
- Metadata truy vết benchmark trong cột `source`:
  source=<nguồn> | scope=<phạm_vi> | method=<phương_pháp> | proxy=<loại_proxy> | benchmark_eligible=<true|false>
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

RATIO_RESULTS_COLUMNS: List[str] = [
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

DAYS_IN_YEAR: float = 365.0
DEFAULT_ANALYSIS_YEARS: Tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)
VALID_UNITS: Tuple[int, ...] = (1, 1000, 1_000_000, 1_000_000_000)
VALID_SCOPES: Tuple[str, ...] = ("consolidated", "separate")

STATUS_OK = "ok"
STATUS_MISSING = "missing_input"
STATUS_ZERO_DENOM = "zero_denominator"
STATUS_INVALID_DENOM = "invalid_denominator"
STATUS_INVALID_INPUT = "invalid_input"
STATUS_NOT_COMPARABLE = "not_comparable"
STATUS_NOT_APPLICABLE = "not_applicable"

VALID_STATUSES: Tuple[str, ...] = (
    STATUS_OK,
    STATUS_MISSING,
    STATUS_ZERO_DENOM,
    STATUS_INVALID_DENOM,
    STATUS_INVALID_INPUT,
    STATUS_NOT_COMPARABLE,
    STATUS_NOT_APPLICABLE,
)

FINANCIAL_MONETARY_COLUMNS: Tuple[str, ...] = (
    "revenue",
    "net_income",
    "operating_cash_flow",
    "assets_begin",
    "assets_end",
    "equity_begin",
    "equity_end",
    "credit_sales",
    "purchases",
    "cogs",
    "gross_profit",
    "selling_expenses",
    "admin_expenses",
    "financial_revenue",
    "financial_expenses",
    "interest_expense",
    "profit_before_tax",
    "income_tax",
    "net_income_parent",
    "ebit",
    "depreciation_amortization",
    "ebitda",
    "current_assets",
    "non_current_assets",
    "cash",
    "short_term_investments",
    "inventory_begin",
    "inventory_end",
    "receivables_begin",
    "receivables_end",
    "payables_begin",
    "payables_end",
    "net_ppe_begin",
    "net_ppe_end",
    "total_liabilities",
    "current_liabilities",
    "non_current_liabilities",
    "short_term_debt",
    "long_term_debt",
    "total_debt",
    "lease_liabilities",
    "equity_parent_begin",
    "equity_parent_end",
    "investing_cash_flow",
    "financing_cash_flow",
    "capex",
    "dividends_paid",
    "net_cash_flow",
    "cash_begin",
    "cash_end",
    "fx_effect_on_cash",
    "market_cap",
)

TRANSPORT_MONETARY_COLUMNS: Tuple[str, ...] = (
    "segment_revenue",
    "segment_profit",
    "fuel_expense",
)

ANNUAL_FLOW_METRICS: Set[str] = {
    "gross_margin",
    "ebit_margin",
    "ebitda_margin",
    "ROS",
    "ROA",
    "ROE",
    "ROE_PARENT",
    "ATO",
    "fixed_asset_turnover",
    "inventory_turnover",
    "receivables_turnover",
    "payables_turnover",
    "interest_coverage",
    "net_debt_to_ebitda",
    "revenue_growth",
    "net_income_growth",
    "asset_growth",
    "equity_growth",
    "ocf_growth",
    "revenue_cagr",
    "ocf_margin",
    "ocf_to_net_income",
    "ocf_to_debt",
    "FCF",
    "capex_to_revenue",
    "DSO",
    "DIO",
    "DPO",
    "CCC",
    "DSO_CREDIT",
    "DPO_CREDIT",
    "CCC_CREDIT",
    "receivables_turnover_credit",
    "payables_turnover_credit",
    "EM",
    "ROE_DUPONT",
    "EPS",
    "PE",
    "port_utilization",
    "port_revenue_per_teu",
    "shipping_revenue_per_teu",
    "revenue_per_ton",
    "fuel_cost_ratio",
    "segment_margin",
}

PROXY_METHOD_BY_METRIC: Dict[str, str] = {
    "DSO": "revenue_proxy",
    "receivables_turnover": "revenue_proxy",
    "DPO": "cogs_proxy",
    "payables_turnover": "cogs_proxy",
    "DSO_CREDIT": "credit_sales_exact",
    "receivables_turnover_credit": "credit_sales_exact",
    "DPO_CREDIT": "purchases_exact",
    "payables_turnover_credit": "purchases_exact",
    "CCC": "revenue_cogs_proxy",
    "CCC_CREDIT": "credit_direct_exact",
}

_VALID_PROXY_VALUES: Set[str] = {
    "none",
    "revenue_proxy",
    "cogs_proxy",
    "credit_sales_exact",
    "purchases_exact",
    "revenue_cogs_proxy",
    "credit_direct_exact",
}

_FIELD_INVALID_ISSUE_CODES: Set[str] = {
    "INVALID_NUMERIC_INPUT",
    "NON_INTEGER_SHARES",
    "NON_INTEGER_FLEET",
    "NON_POSITIVE_PRICE",
    "NEGATIVE_CAPEX",
    "NEGATIVE_FUEL_EXPENSE",
    "NEGATIVE_OPS_METRIC",
    "INVALID_DATE",
}

_PERIOD_ISSUE_CODES: Set[str] = {
    "NON_ANNUAL_PERIOD_LENGTH",
    "FISCAL_YEAR_CROSS_BOUNDARY",
    "PERIOD_BOUNDARY_MISMATCH",
    "INVALID_PERIOD_RANGE",
    "YEAR_PERIOD_END_MISMATCH",
}


def is_blank(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, (float, np.floating)) and math.isnan(float(val)):
        return True
    try:
        if pd.isna(val):
            return True
    except (TypeError, ValueError):
        pass
    if isinstance(val, str) and val.strip() == "":
        return True
    return False


def join_warnings(*warnings: Optional[str]) -> Optional[str]:
    parts: List[str] = []
    for w in warnings:
        if is_blank(w):
            continue
        for token in str(w).split(";"):
            clean = token.strip()
            if clean and clean not in parts:
                parts.append(clean)
    return "; ".join(parts) if parts else None


def parse_numeric_strict(val: Any) -> Tuple[Optional[float], Optional[str]]:
    if is_blank(val):
        return None, None
    if isinstance(val, (bool, np.bool_)):
        return None, STATUS_INVALID_INPUT
    if isinstance(val, (int, float, np.number)):
        fval = float(val)
        return (fval, None) if math.isfinite(fval) else (None, STATUS_INVALID_INPUT)
    s = str(val).strip()
    if s.endswith("%"):
        return None, STATUS_INVALID_INPUT
    try:
        fval = float(s.replace(",", ""))
    except ValueError:
        return None, STATUS_INVALID_INPUT
    return (fval, None) if math.isfinite(fval) else (None, STATUS_INVALID_INPUT)


def _parse_date_strict(val: Any) -> Tuple[Optional[pd.Timestamp], Optional[str]]:
    if is_blank(val):
        return None, None
    if isinstance(val, (bool, np.bool_)):
        return None, STATUS_INVALID_INPUT
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return None, STATUS_INVALID_INPUT
    return pd.Timestamp(ts).normalize(), None


def resolve_target_years(
    target_years: Optional[Sequence[int]] = None,
    *,
    include_all_years: bool = False,
) -> Optional[Set[int]]:
    if include_all_years:
        return None
    if target_years is not None:
        return {int(y) for y in target_years}
    return set(DEFAULT_ANALYSIS_YEARS)


def _issue_to_dict(item: Any) -> Dict[str, Any]:
    if isinstance(item, dict):
        return item
    if hasattr(item, "to_dict") and callable(item.to_dict):
        return dict(item.to_dict())
    return {
        "severity": getattr(item, "severity", ""),
        "code": getattr(item, "code", ""),
        "sheet": getattr(item, "sheet", ""),
        "row_key": getattr(item, "row_key", ""),
        "field": getattr(item, "field", ""),
        "message": getattr(item, "message", ""),
        "affected_metrics": getattr(item, "affected_metrics", ""),
        "non_comparable": getattr(item, "non_comparable", False),
    }


class ValidationContext:
    """Ngữ cảnh tích hợp danh sách issue từ scripts/validate_data.py."""

    def __init__(self, issues: Optional[Iterable[Any]] = None) -> None:
        self.issues: List[Dict[str, Any]] = []
        if issues is None:
            return
        if isinstance(issues, pd.DataFrame):
            for rec in issues.to_dict(orient="records"):
                self.issues.append(_issue_to_dict(rec))
        else:
            for item in issues:
                self.issues.append(_issue_to_dict(item))

    def _matches_row(
        self,
        issue: Dict[str, Any],
        sheet: str,
        row_key: str,
        company_id: Optional[str] = None,
    ) -> bool:
        if str(issue.get("sheet", "")).strip() != sheet:
            return False
        rk = str(issue.get("row_key", "")).strip().upper()
        target_keys = {str(row_key).strip().upper()}
        if company_id:
            target_keys.add(str(company_id).strip().upper())
        return rk in target_keys

    def get_row_issue_codes(
        self,
        sheet: str,
        row_key: str,
        company_id: Optional[str] = None,
    ) -> Set[str]:
        return {
            str(i.get("code", "")).strip()
            for i in self.issues
            if self._matches_row(i, sheet, row_key, company_id)
        }

    def has_field_invalid(self, sheet: str, row_key: str, field_name: str) -> bool:
        for i in self.issues:
            if not self._matches_row(i, sheet, row_key):
                continue
            if str(i.get("field", "")).strip() != field_name:
                continue
            code = str(i.get("code", "")).strip()
            if code in _FIELD_INVALID_ISSUE_CODES:
                return True
        return False

    def has_non_annual_period_issue(
        self,
        sheet: str,
        row_key: str,
        row: Optional[pd.Series] = None,
        *,
        year: Optional[int] = None,
    ) -> Optional[str]:
        msgs: List[str] = []
        for i in self.issues:
            if not self._matches_row(i, sheet, row_key):
                continue
            if str(i.get("code", "")).strip() in _PERIOD_ISSUE_CODES:
                msg = str(i.get("message", "")).strip()
                msgs.append(msg or f"Kỳ báo cáo không chuẩn 12 tháng ({i.get('code')})")
        if msgs:
            return join_warnings(*msgs)

        if row is None:
            return None

        pm, pm_err = (
            parse_numeric_strict(row.get("_period_months"))
            if "_period_months" in row.index
            else (None, None)
        )
        if pm_err is None and pm is not None and not (11.5 <= pm <= 12.5):
            return (
                f"Độ dài kỳ báo cáo không đủ 12 tháng (_period_months={pm:g}); "
                "không so sánh trực tiếp (not_comparable)"
            )

        pd_days, pd_err = (
            parse_numeric_strict(row.get("_period_days"))
            if "_period_days" in row.index
            else (None, None)
        )
        if pd_err is None and pd_days is not None and not (350.0 <= pd_days <= 380.0):
            return (
                f"Độ dài kỳ báo cáo bất thường ({pd_days:g} ngày); "
                "không so sánh trực tiếp (not_comparable)"
            )

        p_start_raw = row.get("period_start") if "period_start" in row.index else None
        p_end_raw = row.get("period_end") if "period_end" in row.index else None
        if not is_blank(p_start_raw) and not is_blank(p_end_raw):
            p_start, s_err = _parse_date_strict(p_start_raw)
            p_end, e_err = _parse_date_strict(p_end_raw)
            if s_err is not None or e_err is not None or p_start is None or p_end is None:
                return "period_start hoặc period_end không hợp lệ; loại khỏi so sánh kỳ năm (not_comparable)"
            if p_end < p_start:
                return (
                    f"period_end ({p_end.date()}) nhỏ hơn period_start ({p_start.date()}); "
                    "loại khỏi so sánh (not_comparable)"
                )
            span_days = (p_end - p_start).days + 1
            if not (350 <= span_days <= 380):
                return (
                    f"Kỳ báo cáo chỉ có {span_days} ngày (không phải kỳ năm chuẩn 12 tháng); "
                    "loại khỏi benchmark (not_comparable)"
                )
            if year is not None and p_end.year != int(year):
                return f"Năm của period_end ({p_end.year}) không khớp year ({year}); cần kiểm tra kỳ báo cáo"
        elif not is_blank(p_end_raw) and year is not None:
            p_end, e_err = _parse_date_strict(p_end_raw)
            if e_err is None and p_end is not None and p_end.year != int(year):
                return (
                    f"Năm của period_end ({p_end.year}) không khớp year ({year}); "
                    "loại khỏi so sánh (not_comparable)"
                )

        return None

    def metric_warnings(
        self,
        sheet: str,
        row_key: str,
        metric: str,
        company_id: Optional[str] = None,
    ) -> Optional[str]:
        msgs: List[str] = []
        m_low = metric.strip().lower()
        for i in self.issues:
            if not self._matches_row(i, sheet, row_key, company_id):
                continue
            aff = str(i.get("affected_metrics", "")).strip()
            if not aff:
                continue
            tokens = {t.strip().lower() for t in aff.split(",") if t.strip()}
            if (
                m_low in tokens
                or "all" in tokens
                or ("annual_ratios" in tokens and metric in ANNUAL_FLOW_METRICS)
            ):
                msg = str(i.get("message", "")).strip()
                if msg:
                    msgs.append(msg)
        return join_warnings(*msgs)


def extract_validation_inputs(
    financials_df: Optional[pd.DataFrame],
    transport_df: Optional[pd.DataFrame],
    validation_result: Optional[Any],
    validation_issues: Optional[Any],
) -> Tuple[pd.DataFrame, Optional[pd.DataFrame], ValidationContext]:
    fin = financials_df
    to = transport_df
    issues: List[Any] = []

    if validation_result is not None:
        sheets = getattr(validation_result, "sheets", None) or {}
        if fin is None and "Financials" in sheets:
            fin = sheets["Financials"]
        if to is None and "Transport_Operations" in sheets:
            to = sheets["Transport_Operations"]
        vr_issues = getattr(validation_result, "issues", None)
        if vr_issues is not None:
            issues.extend(list(vr_issues))

    if validation_issues is not None:
        if isinstance(validation_issues, pd.DataFrame):
            issues.extend(validation_issues.to_dict(orient="records"))
        else:
            issues.extend(list(validation_issues))

    fin_out = pd.DataFrame() if fin is None else fin.copy()
    to_out = None if to is None else to.copy()
    return fin_out, to_out, ValidationContext(issues)


def normalize_monetary_units(
    df: pd.DataFrame,
    monetary_cols: Sequence[str],
    *,
    apply_unit_multiplier: bool = False,
) -> Tuple[pd.DataFrame, Dict[Any, str]]:
    out = df.copy()
    unit_errs: Dict[Any, str] = {}
    if out.empty:
        return out, unit_errs

    has_unit_col = "unit" in out.columns
    has_norm_col = "_unit_normalized" in out.columns

    for idx, row in out.iterrows():
        already_norm = bool(row.get("_unit_normalized", False)) if has_norm_col else False
        if not has_unit_col or is_blank(row.get("unit")):
            unit_errs[idx] = STATUS_MISSING
            continue
        u_val, u_err = parse_numeric_strict(row.get("unit"))
        if (
            u_err is not None
            or u_val is None
            or not float(u_val).is_integer()
            or int(u_val) not in VALID_UNITS
        ):
            unit_errs[idx] = STATUS_INVALID_INPUT
            continue

        mult = int(u_val)
        if apply_unit_multiplier and not already_norm and mult != 1:
            for col in monetary_cols:
                if col not in out.columns:
                    continue
                val, err = parse_numeric_strict(row.get(col))
                if err is None and val is not None:
                    out.at[idx, col] = float(val) * float(mult)
            out.at[idx, "_original_unit"] = mult
            out.at[idx, "unit"] = 1
            out.at[idx, "_unit_normalized"] = True

    return out, unit_errs


def read_field(
    row: pd.Series,
    col: str,
    vctx: ValidationContext,
    sheet: str,
    row_key: str,
) -> Tuple[Optional[float], Optional[str]]:
    if vctx.has_field_invalid(sheet, row_key, col):
        return None, STATUS_INVALID_INPUT
    if col not in row.index:
        return None, None
    return parse_numeric_strict(row.get(col))


def safe_divide(
    num: Optional[float],
    denom: Optional[float],
    *,
    require_positive_denom: bool = True,
    allow_negative_num: bool = True,
    num_name: str = "numerator",
    denom_name: str = "denominator",
) -> Tuple[Optional[float], str, Optional[str]]:
    if num is None or denom is None:
        return None, STATUS_MISSING, f"Thiếu {num_name} hoặc {denom_name}"
    if not allow_negative_num and num < 0:
        return None, STATUS_INVALID_INPUT, f"{num_name} âm không hợp lệ ({num:g})"
    if denom == 0:
        return None, STATUS_ZERO_DENOM, f"{denom_name} bằng 0"
    if require_positive_denom and denom < 0:
        return None, STATUS_INVALID_DENOM, f"{denom_name} âm ({denom:g}); không có ý nghĩa tỷ số chuẩn"
    res = float(num) / float(denom)
    if not math.isfinite(res):
        return None, STATUS_INVALID_INPUT, f"Kết quả chia {num_name}/{denom_name} không hữu hạn"
    return res, STATUS_OK, None


def compute_average(
    begin_val: Optional[float],
    end_val: Optional[float],
    *,
    field_label: str = "",
    allow_negative_components: bool = False,
    check_sign_flip: bool = False,
) -> Tuple[Optional[float], str, Optional[str]]:
    label = field_label or "chỉ tiêu"
    if begin_val is None or end_val is None:
        return None, STATUS_MISSING, f"Thiếu số dư đầu kỳ hoặc cuối kỳ của {label}"
    if not allow_negative_components and (begin_val < 0 or end_val < 0):
        return None, STATUS_INVALID_INPUT, f"Số dư {label} âm bất thường (begin={begin_val:g}, end={end_val:g})"
    if check_sign_flip and ((begin_val > 0 and end_val < 0) or (begin_val < 0 and end_val > 0)):
        return (
            None,
            STATUS_NOT_COMPARABLE,
            f"{label} đổi dấu giữa đầu kỳ ({begin_val:g}) và cuối kỳ ({end_val:g}); loại khỏi benchmark (not_comparable)",
        )
    avg_val = 0.5 * (float(begin_val) + float(end_val))
    if not math.isfinite(avg_val):
        return None, STATUS_INVALID_INPUT, f"Số dư bình quân của {label} không hữu hạn"
    return avg_val, STATUS_OK, None


def resolve_fx_rate_to_vnd(
    row: pd.Series,
    currency: str,
    year: int,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
) -> Tuple[Optional[float], Optional[str]]:
    curr = str(currency or "").strip().upper()
    if curr == "VND":
        return 1.0, None

    raw_fx: Any = None
    if fx_rates_to_vnd:
        for key in ((curr, int(year)), (curr, str(year)), f"{curr}_{year}", f"{curr}-{year}", curr):
            if key in fx_rates_to_vnd:
                raw_fx = fx_rates_to_vnd[key]
                break

    if is_blank(raw_fx) and "fx_rate_to_vnd" in row.index:
        raw_fx = row.get("fx_rate_to_vnd")

    if is_blank(raw_fx):
        return None, None

    fx_val, fx_err = parse_numeric_strict(raw_fx)
    if fx_err is not None or fx_val is None or fx_val <= 0:
        return None, "invalid"
    return fx_val, None


def get_row_money_scale_to_vnd(
    row: pd.Series,
    money_unit_to_vnd: float = 1.0,
) -> Tuple[Optional[float], Optional[str]]:
    base_scale, base_err = parse_numeric_strict(money_unit_to_vnd)
    if base_err is not None or base_scale is None or base_scale <= 0:
        return None, STATUS_INVALID_INPUT

    if "unit" not in row.index or is_blank(row.get("unit")):
        return None, STATUS_MISSING

    u_val, u_err = parse_numeric_strict(row.get("unit"))
    if (
        u_err is not None
        or u_val is None
        or not float(u_val).is_integer()
        or int(u_val) not in VALID_UNITS
    ):
        return None, STATUS_INVALID_INPUT

    already_norm = bool(row.get("_unit_normalized", False)) if "_unit_normalized" in row.index else False
    if already_norm:
        return float(base_scale), None
    return float(u_val) * float(base_scale), None


def is_benchmark_eligible(
    *,
    status: str,
    scope: str,
    metric: str,
    unit: str,
    currency: str = "",
    has_period_issue: bool = False,
    company_id: str = "",
    method: str = "direct",
) -> bool:
    """
    Xác định một dòng Ratio_Results có đủ điều kiện tham gia tính benchmark ngành hay không.
    Tự động loại: trạng thái != ok, kỳ không đủ 12 tháng, mã mô phỏng SIM_*,
    phạm vi BCTC không hợp lệ, hoặc chỉ tiêu tiền tệ chưa chuẩn hóa về VND.
    """
    if status != STATUS_OK or has_period_issue:
        return False
    cid_clean = str(company_id or "").strip().upper()
    if cid_clean.startswith("SIM_"):
        return False
    scope_clean = str(scope or "").strip().lower()
    if scope_clean not in VALID_SCOPES:
        return False
    method_clean = str(method or "").strip().lower()
    if (
        unit == "money"
        and str(currency or "").strip().upper() != "VND"
        and "fx_converted" not in method_clean
    ):
        return False
    return True


def build_traceable_source(
    raw_source: Any,
    *,
    scope: Any = None,
    method: str = "direct",
    proxy: Optional[str] = "none",
    benchmark_eligible: bool = True,
    metric: Optional[str] = None,
) -> str:
    """
    Chuẩn hóa chuỗi metadata truy vết trong cột `source` (giữ nguyên schema 15 cột):
        source=<nguồn> | scope=<phạm_vi> | method=<phương_pháp> | proxy=<loại_proxy> | benchmark_eligible=<true|false>
    """
    if is_blank(raw_source):
        src_val = "unknown"
    else:
        src_raw = str(raw_source).strip()
        if src_raw.startswith("source="):
            src_val = src_raw.split("|", 1)[0].split("=", 1)[1].strip() or "unknown"
        else:
            src_val = src_raw.replace("|", "/").strip() or "unknown"

    scope_val = "unknown" if is_blank(scope) else str(scope).strip().lower()
    method_val = "direct" if is_blank(method) else str(method).strip()

    raw_proxy = "" if is_blank(proxy) else str(proxy).strip().lower()
    if metric is not None and metric in PROXY_METHOD_BY_METRIC:
        proxy_val = PROXY_METHOD_BY_METRIC[metric]
    elif raw_proxy in _VALID_PROXY_VALUES:
        proxy_val = raw_proxy
    elif raw_proxy in {"proxy", "credit_direct"} and metric is not None:
        proxy_val = PROXY_METHOD_BY_METRIC.get(metric, "none")
    else:
        proxy_val = raw_proxy or "none"

    elig_val = "true" if bool(benchmark_eligible) else "false"
    return (
        f"source={src_val} | "
        f"scope={scope_val} | "
        f"method={method_val} | "
        f"proxy={proxy_val} | "
        f"benchmark_eligible={elig_val}"
    )


def parse_traceable_source(source_cell: Any) -> Dict[str, str]:
    """Giải mã chuỗi metadata cột `source` cho `industry_benchmark.py` và bộ kiểm thử."""
    out: Dict[str, str] = {}
    if is_blank(source_cell):
        return out
    for part in str(source_cell).split("|"):
        token = part.strip()
        if "=" in token:
            k, v = token.split("=", 1)
            out[k.strip().lower()] = v.strip()
        elif token and "source" not in out:
            out["source"] = token
    return out


def make_result_row(
    *,
    company_id: str,
    year: int,
    industry_icb_l3: Any,
    metric: str,
    value: Optional[float],
    unit: str,
    status: str,
    warning: Optional[str] = None,
    source: Optional[str] = None,
    industry_median: Any = np.nan,
    industry_q1: Any = np.nan,
    industry_q3: Any = np.nan,
    peer_count: Any = np.nan,
    peer_set_id: Any = None,
    gap: Any = np.nan,
) -> Dict[str, Any]:
    val_out = np.nan if (value is None or status != STATUS_OK) else float(value)
    return {
        "company_id": company_id,
        "year": int(year),
        "industry_icb_l3": None if is_blank(industry_icb_l3) else str(industry_icb_l3).strip(),
        "metric": metric,
        "value": val_out,
        "unit": unit,
        "industry_median": industry_median,
        "industry_q1": industry_q1,
        "industry_q3": industry_q3,
        "peer_count": peer_count,
        "peer_set_id": peer_set_id,
        "gap": gap,
        "status": status,
        "warning": None if is_blank(warning) else str(warning).strip(),
        "source": None if is_blank(source) else str(source).strip(),
    }


def _convert_money_to_vnd(
    raw_val: Optional[float],
    row: pd.Series,
    currency: str,
    year: int,
    unit_block_status: Optional[str],
    money_unit_to_vnd: float,
    fx_rates_to_vnd: Optional[Dict[Any, float]],
    metric_label: str,
) -> Tuple[Optional[float], str, Optional[str], str]:
    if raw_val is None:
        return None, STATUS_MISSING, f"Thiếu dữ liệu tính {metric_label}", "direct"
    if unit_block_status is not None:
        return None, unit_block_status, f"Thiếu hoặc sai đơn vị (unit) cho {metric_label}", "direct"
    if not currency:
        return None, STATUS_MISSING, f"Thiếu currency để xác minh đơn vị {metric_label}", "direct"

    money_scale, scale_err = get_row_money_scale_to_vnd(row, money_unit_to_vnd)
    if scale_err is not None or money_scale is None:
        return None, scale_err or STATUS_MISSING, f"Thiếu hoặc sai đơn vị (unit) cho {metric_label}", "direct"

    if currency == "VND":
        return float(raw_val) * money_scale, STATUS_OK, None, "direct"

    fx_rate, fx_err = resolve_fx_rate_to_vnd(row, currency, year, fx_rates_to_vnd)
    if fx_err == "invalid":
        return None, STATUS_INVALID_INPUT, f"Tỷ giá quy đổi {currency}->VND không hợp lệ", "direct"
    if fx_rate is None:
        return (
            None,
            STATUS_NOT_COMPARABLE,
            f"{metric_label} gốc = {raw_val:g} {currency} nhưng chưa có tỷ giá xác minh sang VND; "
            f"đặt N/A (not_comparable) để không trộn đơn vị benchmark",
            "direct",
        )
    return (
        float(raw_val) * money_scale * fx_rate,
        STATUS_OK,
        f"Đã quy đổi {metric_label} từ {currency} sang VND theo tỷ giá xác minh {fx_rate:g}",
        "fx_converted",
    )


def _check_time_comparability(
    row_curr: pd.Series,
    row_base: pd.Series,
    *,
    year_curr: int,
    year_base: int,
    period_issue_curr: Optional[str],
    period_issue_base: Optional[str],
    money_unit_to_vnd: float,
) -> Tuple[Optional[str], Optional[str], Optional[float], Optional[float]]:
    scope_curr = "" if is_blank(row_curr.get("statement_scope")) else str(row_curr.get("statement_scope")).strip().lower()
    scope_base = "" if is_blank(row_base.get("statement_scope")) else str(row_base.get("statement_scope")).strip().lower()

    if (scope_curr and scope_curr not in VALID_SCOPES) or (scope_base and scope_base not in VALID_SCOPES):
        return (
            STATUS_INVALID_INPUT,
            f"statement_scope không hợp lệ giữa năm {year_base} ({scope_base!r}) và {year_curr} ({scope_curr!r})",
            None,
            None,
        )
    if not scope_curr or not scope_base:
        return (
            STATUS_NOT_COMPARABLE,
            f"Thiếu statement_scope ở năm {year_base} hoặc {year_curr}; không xác minh được tính so sánh cùng phạm vi BCTC (not_comparable)",
            None,
            None,
        )
    if scope_curr != scope_base:
        return (
            STATUS_NOT_COMPARABLE,
            f"Khác phạm vi BCTC giữa năm {year_base} ({scope_base}) và {year_curr} ({scope_curr}); không tính tốc độ tăng trưởng (not_comparable)",
            None,
            None,
        )

    curr_c = "" if is_blank(row_curr.get("currency")) else str(row_curr.get("currency")).strip().upper()
    curr_b = "" if is_blank(row_base.get("currency")) else str(row_base.get("currency")).strip().upper()
    if not curr_c or not curr_b:
        return (
            STATUS_NOT_COMPARABLE,
            f"Thiếu currency ở năm {year_base} hoặc {year_curr}; không đảm bảo cùng đơn vị tiền tệ (not_comparable)",
            None,
            None,
        )
    if curr_c != curr_b:
        return (
            STATUS_NOT_COMPARABLE,
            f"Khác loại tiền tệ giữa năm {year_base} ({curr_b}) và {year_curr} ({curr_c}); loại khỏi so sánh (not_comparable)",
            None,
            None,
        )

    if period_issue_curr or period_issue_base:
        return (
            STATUS_NOT_COMPARABLE,
            join_warnings(
                f"Kỳ báo cáo không tương đồng 12 tháng giữa {year_base} và {year_curr} (not_comparable)",
                period_issue_base,
                period_issue_curr,
            ),
            None,
            None,
        )

    scale_curr, err_sc = get_row_money_scale_to_vnd(row_curr, money_unit_to_vnd)
    scale_base, err_sb = get_row_money_scale_to_vnd(row_base, money_unit_to_vnd)
    if err_sc is not None or err_sb is not None or scale_curr is None or scale_base is None:
        st = (
            STATUS_INVALID_INPUT
            if (err_sc == STATUS_INVALID_INPUT or err_sb == STATUS_INVALID_INPUT)
            else STATUS_MISSING
        )
        return st, f"Thiếu hoặc sai đơn vị (unit) giữa năm {year_base} và {year_curr}", None, None

    return None, None, scale_curr, scale_base


def calculate_financial_ratios(
    financials_df: Optional[pd.DataFrame] = None,
    *,
    transport_df: Optional[pd.DataFrame] = None,
    validation_result: Optional[Any] = None,
    validation_issues: Optional[Any] = None,
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    target_years: Optional[Sequence[int]] = None,
    include_all_years: bool = False,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
    days_in_year: float = DAYS_IN_YEAR,
) -> pd.DataFrame:
    fin_df, to_df, vctx = extract_validation_inputs(
        financials_df, transport_df, validation_result, validation_issues
    )

    if fin_df.empty and (to_df is None or to_df.empty):
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    fin_df, fin_unit_errs = normalize_monetary_units(
        fin_df, FINANCIAL_MONETARY_COLUMNS, apply_unit_multiplier=apply_unit_multiplier
    )

    to_unit_errs: Dict[Any, str] = {}
    if to_df is not None and not to_df.empty:
        to_df, to_unit_errs = normalize_monetary_units(
            to_df, TRANSPORT_MONETARY_COLUMNS, apply_unit_multiplier=apply_unit_multiplier
        )

    target_year_set = resolve_target_years(target_years, include_all_years=include_all_years)
    ratio_rows: List[Dict[str, Any]] = []

    # Lập chỉ mục theo (company_id, year)
    company_year_rows: Dict[str, Dict[int, Tuple[Any, pd.Series]]] = {}
    company_icb_map: Dict[Tuple[str, int], Any] = {}
    for idx, row in fin_df.iterrows():
        cid_raw = row.get("company_id")
        yr_raw = row.get("year")
        if is_blank(cid_raw) or is_blank(yr_raw):
            raise ValueError(f"Dòng {idx} trong Financials thiếu khóa company_id hoặc year.")
        yr_f, yr_err = parse_numeric_strict(yr_raw)
        if yr_err is not None or yr_f is None or not float(yr_f).is_integer():
            raise ValueError(f"Dòng {idx} có year không hợp lệ: {yr_raw!r}")
        cid = str(cid_raw).strip().upper()
        year = int(yr_f)
        if year in company_year_rows.setdefault(cid, {}):
            raise ValueError(f"Trùng khóa (company_id, year) trong Financials: ({cid}, {year})")
        company_year_rows[cid][year] = (idx, row)
        company_icb_map[(cid, year)] = row.get("industry_icb_l3")

    for cid, year_map in company_year_rows.items():
        all_years = sorted(year_map.keys())
        period_issues_by_year: Dict[int, Optional[str]] = {}
        for y in all_years:
            _, r_y = year_map[y]
            period_issues_by_year[y] = vctx.has_non_annual_period_issue("Financials", f"{cid}-{y}", r_y, year=y)

        for year in all_years:
            if target_year_set is not None and year not in target_year_set:
                continue

            idx, row = year_map[year]
            row_key = f"{cid}-{year}"
            icb = row.get("industry_icb_l3")
            src = row.get("source")
            scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
            currency = "" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()
            period_issue_msg = period_issues_by_year[year]
            row_codes = vctx.get_row_issue_codes("Financials", row_key, cid)

            unit_block_status = fin_unit_errs.get(idx)
            if unit_block_status is None:
                if "INVALID_UNIT" in row_codes:
                    unit_block_status = STATUS_INVALID_INPUT
                elif "MISSING_UNIT" in row_codes:
                    unit_block_status = STATUS_MISSING

            def rf(col: str) -> Tuple[Optional[float], Optional[str]]:
                return read_field(row, col, vctx, "Financials", row_key)

            def emit(
                metric: str,
                val: Optional[float],
                unit: str,
                status: str,
                warn: Optional[str] = None,
                *,
                method: str = "direct",
                proxy: str = "none",
            ) -> None:
                final_val = val
                final_status = status
                final_warn = join_warnings(warn, vctx.metric_warnings("Financials", row_key, metric, cid))
                if period_issue_msg:
                    if metric in ANNUAL_FLOW_METRICS and final_status == STATUS_OK:
                        final_val = None
                        final_status = STATUS_NOT_COMPARABLE
                        final_warn = join_warnings(final_warn, period_issue_msg)
                    elif final_status == STATUS_OK:
                        final_warn = join_warnings(final_warn, period_issue_msg)

                elig = is_benchmark_eligible(
                    status=final_status,
                    scope=scope,
                    metric=metric,
                    unit=unit,
                    currency=currency,
                    has_period_issue=bool(period_issue_msg),
                    company_id=cid,
                    method=method,
                )
                trace_src = build_traceable_source(
                    src,
                    scope=scope,
                    method=method,
                    proxy=proxy,
                    benchmark_eligible=elig,
                    metric=metric,
                )
                ratio_rows.append(
                    make_result_row(
                        company_id=cid,
                        year=year,
                        industry_icb_l3=icb,
                        metric=metric,
                        value=final_val,
                        unit=unit,
                        status=final_status,
                        warning=final_warn,
                        source=trace_src,
                    )
                )

            # Đọc các trường Financials
            rev, rev_err = rf("revenue")
            cogs, cogs_err = rf("cogs")
            gp, gp_err = rf("gross_profit")
            pbt, pbt_err = rf("profit_before_tax")
            int_exp, int_err = rf("interest_expense")
            ebit, ebit_err = rf("ebit")
            da, da_err = rf("depreciation_amortization")
            ebitda, ebitda_err = rf("ebitda")
            ni, ni_err = rf("net_income")
            ni_parent, nip_err = rf("net_income_parent")
            ocf, ocf_err = rf("operating_cash_flow")

            a_beg, a_beg_err = rf("assets_begin")
            a_end, a_end_err = rf("assets_end")
            e_beg, e_beg_err = rf("equity_begin")
            e_end, e_end_err = rf("equity_end")
            ep_beg, ep_beg_err = rf("equity_parent_begin")
            ep_end, ep_end_err = rf("equity_parent_end")

            ca, ca_err = rf("current_assets")
            cl, cl_err = rf("current_liabilities")
            cash, cash_err = rf("cash")
            inv_beg, inv_beg_err = rf("inventory_begin")
            inv_end, inv_end_err = rf("inventory_end")
            rec_beg, rec_beg_err = rf("receivables_begin")
            rec_end, rec_end_err = rf("receivables_end")
            pay_beg, pay_beg_err = rf("payables_begin")
            pay_end, pay_end_err = rf("payables_end")
            ppe_beg, ppe_beg_err = rf("net_ppe_begin")
            ppe_end, ppe_end_err = rf("net_ppe_end")
            credit_sales, cs_err = rf("credit_sales")
            purchases, pur_err = rf("purchases")

            tot_liab, tl_err = rf("total_liabilities")
            tot_debt, td_err = rf("total_debt")
            st_debt, std_err = rf("short_term_debt")
            lt_debt, ltd_err = rf("long_term_debt")

            # Dẫn xuất có kiểm soát
            gp_method = "direct"
            if (
                gp is None
                and gp_err is None
                and rev is not None
                and cogs is not None
                and rev_err is None
                and cogs_err is None
            ):
                if rev >= 0 and cogs >= 0:
                    gp = float(rev) - float(cogs)
                    gp_method = "derived_rev_minus_cogs"

            ebit_method = "direct"
            if (
                ebit is None
                and ebit_err is None
                and pbt is not None
                and int_exp is not None
                and pbt_err is None
                and int_err is None
            ):
                if int_exp >= 0:
                    ebit = float(pbt) + float(int_exp)
                    ebit_method = "derived_pbt_plus_interest"

            ebitda_method = "direct"
            if (
                ebitda is None
                and ebitda_err is None
                and ebit is not None
                and da is not None
                and ebit_err is None
                and da_err is None
            ):
                if da >= 0:
                    ebitda = float(ebit) + float(da)
                    ebitda_method = "derived_ebit_plus_da"

            td_method = "direct"
            if tot_debt is None and td_err is None:
                if std_err == STATUS_INVALID_INPUT or ltd_err == STATUS_INVALID_INPUT:
                    td_err = STATUS_INVALID_INPUT
                elif st_debt is not None and lt_debt is not None:
                    if st_debt < 0 or lt_debt < 0:
                        td_err = STATUS_INVALID_INPUT
                    else:
                        tot_debt = float(st_debt) + float(lt_debt)
                        td_method = "derived_st_plus_lt_debt"

            # Số dư bình quân dùng chung
            if a_beg_err == STATUS_INVALID_INPUT or a_end_err == STATUS_INVALID_INPUT:
                avg_assets, aa_st, aa_w = None, STATUS_INVALID_INPUT, "assets_begin hoặc assets_end không hợp lệ"
            else:
                avg_assets, aa_st, aa_w = compute_average(
                    a_beg, a_end, field_label="tài sản", allow_negative_components=False
                )

            if e_beg_err == STATUS_INVALID_INPUT or e_end_err == STATUS_INVALID_INPUT:
                avg_equity, ae_st, ae_w = None, STATUS_INVALID_INPUT, "equity_begin hoặc equity_end không hợp lệ"
            else:
                avg_equity, ae_st, ae_w = compute_average(
                    e_beg, e_end, field_label="VCSH", allow_negative_components=True, check_sign_flip=True
                )

            if ep_beg_err == STATUS_INVALID_INPUT or ep_end_err == STATUS_INVALID_INPUT:
                avg_eq_parent, aep_st, aep_w = (
                    None,
                    STATUS_INVALID_INPUT,
                    "equity_parent_begin hoặc equity_parent_end không hợp lệ",
                )
            else:
                avg_eq_parent, aep_st, aep_w = compute_average(
                    ep_beg,
                    ep_end,
                    field_label="VCSH cổ đông mẹ",
                    allow_negative_components=True,
                    check_sign_flip=True,
                )

            if ppe_beg_err == STATUS_INVALID_INPUT or ppe_end_err == STATUS_INVALID_INPUT:
                avg_ppe, appe_st, appe_w = None, STATUS_INVALID_INPUT, "net_ppe_begin hoặc net_ppe_end không hợp lệ"
            else:
                avg_ppe, appe_st, appe_w = compute_average(
                    ppe_beg, ppe_end, field_label="TSCĐ hữu hình", allow_negative_components=False
                )

            if inv_beg_err == STATUS_INVALID_INPUT or inv_end_err == STATUS_INVALID_INPUT:
                avg_inv, ainv_st, ainv_w = None, STATUS_INVALID_INPUT, "inventory_begin hoặc inventory_end không hợp lệ"
            else:
                avg_inv, ainv_st, ainv_w = compute_average(
                    inv_beg, inv_end, field_label="hàng tồn kho", allow_negative_components=False
                )

            if rec_beg_err == STATUS_INVALID_INPUT or rec_end_err == STATUS_INVALID_INPUT:
                avg_rec, arec_st, arec_w = (
                    None,
                    STATUS_INVALID_INPUT,
                    "receivables_begin hoặc receivables_end không hợp lệ",
                )
            else:
                avg_rec, arec_st, arec_w = compute_average(
                    rec_beg, rec_end, field_label="phải thu", allow_negative_components=False
                )

            if pay_beg_err == STATUS_INVALID_INPUT or pay_end_err == STATUS_INVALID_INPUT:
                avg_pay, apay_st, apay_w = (
                    None,
                    STATUS_INVALID_INPUT,
                    "payables_begin hoặc payables_end không hợp lệ",
                )
            else:
                avg_pay, apay_st, apay_w = compute_average(
                    pay_beg, pay_end, field_label="phải trả", allow_negative_components=False
                )

            # =========================================================
            # NHÓM 1: KHẢ NĂNG SINH LỜI (7 chỉ tiêu)
            # =========================================================
            def _emit_rev_margin(
                metric_name: str,
                num_val: Optional[float],
                num_err: Optional[str],
                num_label: str,
                method: str = "direct",
            ) -> None:
                if num_err == STATUS_INVALID_INPUT or rev_err == STATUS_INVALID_INPUT:
                    emit(metric_name, None, "ratio", STATUS_INVALID_INPUT, f"{num_label} hoặc revenue không hợp lệ", method=method)
                elif rev is not None and rev < 0:
                    emit(metric_name, None, "ratio", STATUS_INVALID_INPUT, f"revenue âm bất thường ({rev:g})", method=method)
                else:
                    v, st, w = safe_divide(
                        num_val,
                        rev,
                        require_positive_denom=True,
                        allow_negative_num=True,
                        num_name=num_label,
                        denom_name="revenue",
                    )
                    emit(metric_name, v, "ratio", st, w, method=method)

            _emit_rev_margin("gross_margin", gp, gp_err, "gross_profit", method=gp_method)
            _emit_rev_margin("ebit_margin", ebit, ebit_err, "ebit", method=ebit_method)
            _emit_rev_margin("ebitda_margin", ebitda, ebitda_err, "ebitda", method=ebitda_method)
            _emit_rev_margin("ROS", ni, ni_err, "net_income")

            # ROA
            if ni_err == STATUS_INVALID_INPUT or aa_st == STATUS_INVALID_INPUT:
                emit("ROA", None, "ratio", STATUS_INVALID_INPUT, aa_w or "net_income hoặc tài sản không hợp lệ")
            elif aa_st != STATUS_OK:
                emit("ROA", None, "ratio", aa_st, aa_w)
            else:
                v, st, w = safe_divide(
                    ni, avg_assets, require_positive_denom=True, allow_negative_num=True, num_name="net_income", denom_name="avg_assets"
                )
                emit("ROA", v, "ratio", st, w)

            # ROE
            if ni_err == STATUS_INVALID_INPUT or ae_st == STATUS_INVALID_INPUT:
                emit("ROE", None, "ratio", STATUS_INVALID_INPUT, ae_w or "net_income hoặc VCSH không hợp lệ")
            elif ae_st != STATUS_OK:
                emit("ROE", None, "ratio", ae_st, ae_w)
            else:
                v, st, w = safe_divide(
                    ni, avg_equity, require_positive_denom=True, allow_negative_num=True, num_name="net_income", denom_name="avg_equity"
                )
                emit("ROE", v, "ratio", st, w)

            # ROE_PARENT
            if (
                scope == "separate"
                and ni_parent is None
                and ep_beg is None
                and ep_end is None
                and nip_err is None
                and ep_beg_err is None
                and ep_end_err is None
            ):
                emit("ROE_PARENT", None, "ratio", STATUS_NOT_APPLICABLE, "BCTC riêng lẻ (separate) không áp dụng ROE_PARENT tách lợi ích cổ đông mẹ")
            elif nip_err == STATUS_INVALID_INPUT or aep_st == STATUS_INVALID_INPUT:
                emit("ROE_PARENT", None, "ratio", STATUS_INVALID_INPUT, aep_w or "net_income_parent hoặc VCSH cổ đông mẹ không hợp lệ")
            elif aep_st != STATUS_OK:
                emit("ROE_PARENT", None, "ratio", aep_st, aep_w)
            else:
                v, st, w = safe_divide(
                    ni_parent,
                    avg_eq_parent,
                    require_positive_denom=True,
                    allow_negative_num=True,
                    num_name="net_income_parent",
                    denom_name="avg_equity_parent",
                )
                emit("ROE_PARENT", v, "ratio", st, w)

            # =========================================================
            # NHÓM 2: KHẢ NĂNG THANH TOÁN (4 chỉ tiêu)
            # =========================================================
            if ca_err == STATUS_INVALID_INPUT or cl_err == STATUS_INVALID_INPUT:
                emit("current_ratio", None, "times", STATUS_INVALID_INPUT, "current_assets hoặc current_liabilities không hợp lệ")
            elif (ca is not None and ca < 0) or (cl is not None and cl < 0):
                emit("current_ratio", None, "times", STATUS_INVALID_INPUT, "current_assets hoặc current_liabilities âm bất thường")
            else:
                v, st, w = safe_divide(
                    ca, cl, require_positive_denom=True, allow_negative_num=False, num_name="current_assets", denom_name="current_liabilities"
                )
                emit("current_ratio", v, "times", st, w)

            if ca_err == STATUS_INVALID_INPUT or inv_end_err == STATUS_INVALID_INPUT or cl_err == STATUS_INVALID_INPUT:
                emit("quick_ratio", None, "times", STATUS_INVALID_INPUT, "current_assets, inventory_end hoặc current_liabilities không hợp lệ")
            elif (ca is not None and ca < 0) or (inv_end is not None and inv_end < 0) or (cl is not None and cl < 0):
                emit("quick_ratio", None, "times", STATUS_INVALID_INPUT, "Tài sản ngắn hạn, hàng tồn kho hoặc nợ ngắn hạn âm bất thường")
            elif ca is not None and inv_end is not None and inv_end > ca:
                emit("quick_ratio", None, "times", STATUS_INVALID_INPUT, f"inventory_end ({inv_end:g}) vượt quá current_assets ({ca:g})")
            elif ca is None or inv_end is None or cl is None:
                emit("quick_ratio", None, "times", STATUS_MISSING, "Thiếu current_assets, inventory_end hoặc current_liabilities")
            else:
                v, st, w = safe_divide(
                    float(ca) - float(inv_end),
                    cl,
                    require_positive_denom=True,
                    allow_negative_num=False,
                    num_name="quick_assets",
                    denom_name="current_liabilities",
                )
                emit("quick_ratio", v, "times", st, w)

            if cash_err == STATUS_INVALID_INPUT or cl_err == STATUS_INVALID_INPUT:
                emit("cash_ratio", None, "times", STATUS_INVALID_INPUT, "cash hoặc current_liabilities không hợp lệ")
            elif (cash is not None and cash < 0) or (cl is not None and cl < 0):
                emit("cash_ratio", None, "times", STATUS_INVALID_INPUT, "cash hoặc current_liabilities âm bất thường")
            else:
                v, st, w = safe_divide(
                    cash, cl, require_positive_denom=True, allow_negative_num=False, num_name="cash", denom_name="current_liabilities"
                )
                emit("cash_ratio", v, "times", st, w)

            if ca_err == STATUS_INVALID_INPUT or cl_err == STATUS_INVALID_INPUT:
                emit("working_capital", None, "VND", STATUS_INVALID_INPUT, "current_assets hoặc current_liabilities không hợp lệ")
            elif (ca is not None and ca < 0) or (cl is not None and cl < 0):
                emit("working_capital", None, "VND", STATUS_INVALID_INPUT, "current_assets hoặc current_liabilities âm bất thường")
            elif ca is None or cl is None:
                emit("working_capital", None, "VND", STATUS_MISSING, "Thiếu current_assets hoặc current_liabilities")
            else:
                wc_val, wc_st, wc_w, wc_m = _convert_money_to_vnd(
                    float(ca) - float(cl),
                    row,
                    currency,
                    year,
                    unit_block_status,
                    money_unit_to_vnd,
                    fx_rates_to_vnd,
                    "working_capital",
                )
                emit("working_capital", wc_val, "VND", wc_st, wc_w, method=wc_m)

            # =========================================================
            # NHÓM 3: HIỆU QUẢ HOẠT ĐỘNG (5 chỉ tiêu)
            # =========================================================
            def _emit_turnover(
                metric_name: str,
                num_val: Optional[float],
                num_err: Optional[str],
                num_label: str,
                avg_val: Optional[float],
                avg_st: str,
                avg_w: Optional[str],
                denom_label: str,
                proxy: str = "none",
            ) -> None:
                if num_err == STATUS_INVALID_INPUT or avg_st == STATUS_INVALID_INPUT:
                    emit(metric_name, None, "times", STATUS_INVALID_INPUT, avg_w or f"{num_label} hoặc {denom_label} không hợp lệ", proxy=proxy)
                elif num_val is not None and num_val < 0:
                    emit(metric_name, None, "times", STATUS_INVALID_INPUT, f"{num_label} âm bất thường ({num_val:g})", proxy=proxy)
                elif avg_st != STATUS_OK:
                    emit(metric_name, None, "times", avg_st, avg_w, proxy=proxy)
                else:
                    v, st, w = safe_divide(
                        num_val, avg_val, require_positive_denom=True, allow_negative_num=False, num_name=num_label, denom_name=denom_label
                    )
                    emit(metric_name, v, "times", st, w, proxy=proxy)

            _emit_turnover("ATO", rev, rev_err, "revenue", avg_assets, aa_st, aa_w, "avg_assets")
            _emit_turnover("fixed_asset_turnover", rev, rev_err, "revenue", avg_ppe, appe_st, appe_w, "avg_net_ppe")
            _emit_turnover("inventory_turnover", cogs, cogs_err, "cogs", avg_inv, ainv_st, ainv_w, "avg_inventory")
            _emit_turnover("receivables_turnover", rev, rev_err, "revenue", avg_rec, arec_st, arec_w, "avg_receivables", proxy="revenue_proxy")
            _emit_turnover("payables_turnover", cogs, cogs_err, "cogs", avg_pay, apay_st, apay_w, "avg_payables", proxy="cogs_proxy")

            # =========================================================
            # NHÓM 4: CƠ CẤU VỐN VÀ KHẢ NĂNG TRẢ NỢ (7 chỉ tiêu)
            # =========================================================
            if tl_err == STATUS_INVALID_INPUT or a_end_err == STATUS_INVALID_INPUT:
                emit("liabilities_to_assets", None, "ratio", STATUS_INVALID_INPUT, "total_liabilities hoặc assets_end không hợp lệ")
            elif (tot_liab is not None and tot_liab < 0) or (a_end is not None and a_end < 0):
                emit("liabilities_to_assets", None, "ratio", STATUS_INVALID_INPUT, "total_liabilities hoặc assets_end âm bất thường")
            else:
                v, st, w = safe_divide(
                    tot_liab, a_end, require_positive_denom=True, allow_negative_num=False, num_name="total_liabilities", denom_name="assets_end"
                )
                emit("liabilities_to_assets", v, "ratio", st, w)

            if tl_err == STATUS_INVALID_INPUT or e_end_err == STATUS_INVALID_INPUT:
                emit("liabilities_to_equity", None, "times", STATUS_INVALID_INPUT, "total_liabilities hoặc equity_end không hợp lệ")
            elif tot_liab is not None and tot_liab < 0:
                emit("liabilities_to_equity", None, "times", STATUS_INVALID_INPUT, f"total_liabilities âm bất thường ({tot_liab:g})")
            else:
                v, st, w = safe_divide(
                    tot_liab, e_end, require_positive_denom=True, allow_negative_num=False, num_name="total_liabilities", denom_name="equity_end"
                )
                emit("liabilities_to_equity", v, "times", st, w)

            if td_err == STATUS_INVALID_INPUT or a_end_err == STATUS_INVALID_INPUT:
                emit("debt_to_assets", None, "ratio", STATUS_INVALID_INPUT, "total_debt hoặc assets_end không hợp lệ", method=td_method)
            elif (tot_debt is not None and tot_debt < 0) or (a_end is not None and a_end < 0):
                emit("debt_to_assets", None, "ratio", STATUS_INVALID_INPUT, "total_debt hoặc assets_end âm bất thường", method=td_method)
            else:
                v, st, w = safe_divide(
                    tot_debt, a_end, require_positive_denom=True, allow_negative_num=False, num_name="total_debt", denom_name="assets_end"
                )
                emit("debt_to_assets", v, "ratio", st, w, method=td_method)

            if td_err == STATUS_INVALID_INPUT or e_end_err == STATUS_INVALID_INPUT:
                emit("debt_to_equity", None, "times", STATUS_INVALID_INPUT, "total_debt hoặc equity_end không hợp lệ", method=td_method)
            elif tot_debt is not None and tot_debt < 0:
                emit("debt_to_equity", None, "times", STATUS_INVALID_INPUT, f"total_debt âm bất thường ({tot_debt:g})", method=td_method)
            else:
                v, st, w = safe_divide(
                    tot_debt, e_end, require_positive_denom=True, allow_negative_num=False, num_name="total_debt", denom_name="equity_end"
                )
                emit("debt_to_equity", v, "times", st, w, method=td_method)

            if ebit_err == STATUS_INVALID_INPUT or int_err == STATUS_INVALID_INPUT:
                emit("interest_coverage", None, "times", STATUS_INVALID_INPUT, "ebit hoặc interest_expense không hợp lệ", method=ebit_method)
            elif int_exp is not None and int_exp < 0:
                emit("interest_coverage", None, "times", STATUS_INVALID_INPUT, f"interest_expense âm bất thường ({int_exp:g})", method=ebit_method)
            elif int_exp is not None and int_exp == 0:
                emit("interest_coverage", None, "times", STATUS_ZERO_DENOM, "Không phát sinh chi phí lãi vay (interest_expense = 0)", method=ebit_method)
            else:
                v, st, w = safe_divide(
                    ebit, int_exp, require_positive_denom=True, allow_negative_num=True, num_name="ebit", denom_name="interest_expense"
                )
                emit("interest_coverage", v, "times", st, w, method=ebit_method)

            net_debt_raw: Optional[float] = None
            net_debt_err: Optional[str] = None
            if td_err == STATUS_INVALID_INPUT or cash_err == STATUS_INVALID_INPUT:
                net_debt_err = STATUS_INVALID_INPUT
                emit("net_debt", None, "VND", STATUS_INVALID_INPUT, "total_debt hoặc cash không hợp lệ", method=td_method)
            elif (tot_debt is not None and tot_debt < 0) or (cash is not None and cash < 0):
                net_debt_err = STATUS_INVALID_INPUT
                emit("net_debt", None, "VND", STATUS_INVALID_INPUT, "total_debt hoặc cash âm bất thường", method=td_method)
            elif tot_debt is None or cash is None:
                emit("net_debt", None, "VND", STATUS_MISSING, "Thiếu total_debt hoặc cash", method=td_method)
            else:
                net_debt_raw = float(tot_debt) - float(cash)
                nd_val, nd_st, nd_w, nd_m = _convert_money_to_vnd(
                    net_debt_raw, row, currency, year, unit_block_status, money_unit_to_vnd, fx_rates_to_vnd, "net_debt"
                )
                if nd_st == STATUS_OK and net_debt_raw < 0:
                    nd_w = join_warnings(nd_w, "Vị thế tiền ròng (net_debt < 0)")
                emit("net_debt", nd_val, "VND", nd_st, nd_w, method=td_method if nd_m == "direct" else nd_m)

            if net_debt_err == STATUS_INVALID_INPUT or ebitda_err == STATUS_INVALID_INPUT:
                emit("net_debt_to_ebitda", None, "times", STATUS_INVALID_INPUT, "net_debt hoặc ebitda không hợp lệ", method=ebitda_method)
            else:
                v, st, w = safe_divide(
                    net_debt_raw, ebitda, require_positive_denom=True, allow_negative_num=True, num_name="net_debt", denom_name="ebitda"
                )
                if st == STATUS_OK and net_debt_raw is not None and net_debt_raw < 0:
                    w = join_warnings(w, "Vị thế tiền ròng (net_debt < 0)")
                emit("net_debt_to_ebitda", v, "times", st, w, method=ebitda_method)

            # =========================================================
            # NHÓM 5: TĂNG TRƯỞNG (6 chỉ tiêu)
            # =========================================================
            yoy_specs = [
                ("revenue_growth", "revenue", rev, rev_err),
                ("net_income_growth", "net_income", ni, ni_err),
                ("asset_growth", "assets_end", a_end, a_end_err),
                ("equity_growth", "equity_end", e_end, e_end_err),
                ("ocf_growth", "operating_cash_flow", ocf, ocf_err),
            ]
            prev_entry = year_map.get(year - 1)
            for m_name, col_name, curr_val, curr_err in yoy_specs:
                if prev_entry is None:
                    emit(m_name, None, "ratio", STATUS_MISSING, f"Thiếu dữ liệu năm liền trước ({year - 1}) để tính {m_name}")
                    continue

                _, prev_row = prev_entry
                prev_key = f"{cid}-{year - 1}"
                prev_val, prev_err = read_field(prev_row, col_name, vctx, "Financials", prev_key)

                if curr_err == STATUS_INVALID_INPUT or prev_err == STATUS_INVALID_INPUT:
                    emit(m_name, None, "ratio", STATUS_INVALID_INPUT, f"{col_name} không hợp lệ ở năm {year - 1} hoặc {year}")
                    continue

                comp_st, comp_w, sc_curr, sc_prev = _check_time_comparability(
                    row,
                    prev_row,
                    year_curr=year,
                    year_base=year - 1,
                    period_issue_curr=period_issue_msg,
                    period_issue_base=period_issues_by_year.get(year - 1),
                    money_unit_to_vnd=money_unit_to_vnd,
                )
                if comp_st is not None:
                    emit(m_name, None, "ratio", comp_st, comp_w)
                    continue

                if curr_val is None or prev_val is None:
                    emit(m_name, None, "ratio", STATUS_MISSING, f"Thiếu {col_name} ở năm {year - 1} hoặc {year}")
                    continue

                c_scaled = float(curr_val) * float(sc_curr)
                p_scaled = float(prev_val) * float(sc_prev)
                abs_diff = c_scaled - p_scaled
                if p_scaled == 0:
                    emit(m_name, None, "ratio", STATUS_ZERO_DENOM, f"{col_name} năm {year - 1} bằng 0 (chênh lệch tuyệt đối = {abs_diff:g})")
                elif p_scaled < 0:
                    emit(m_name, None, "ratio", STATUS_INVALID_DENOM, f"{col_name} năm {year - 1} âm ({p_scaled:g}); chênh lệch tuyệt đối = {abs_diff:g}")
                else:
                    emit(m_name, abs_diff / p_scaled, "ratio", STATUS_OK, None)

            # revenue_cagr
            earlier_in_window = [y for y in all_years if y < year and (target_year_set is None or y in target_year_set)]
            earlier_any = [y for y in all_years if y < year]
            base_year = min(earlier_in_window) if earlier_in_window else (min(earlier_any) if earlier_any else None)

            if base_year is None:
                emit("revenue_cagr", None, "ratio", STATUS_MISSING, f"Thiếu năm gốc trước {year} để tính revenue_cagr")
            else:
                _, base_row = year_map[base_year]
                base_key = f"{cid}-{base_year}"
                rev_base, rev_base_err = read_field(base_row, "revenue", vctx, "Financials", base_key)
                if rev_err == STATUS_INVALID_INPUT or rev_base_err == STATUS_INVALID_INPUT:
                    emit("revenue_cagr", None, "ratio", STATUS_INVALID_INPUT, f"revenue không hợp lệ ở năm gốc {base_year} hoặc năm {year}")
                else:
                    comp_st, comp_w, sc_curr, sc_base = _check_time_comparability(
                        row,
                        base_row,
                        year_curr=year,
                        year_base=base_year,
                        period_issue_curr=period_issue_msg,
                        period_issue_base=period_issues_by_year.get(base_year),
                        money_unit_to_vnd=money_unit_to_vnd,
                    )
                    if comp_st is not None:
                        emit("revenue_cagr", None, "ratio", comp_st, comp_w)
                    elif rev is None or rev_base is None:
                        emit("revenue_cagr", None, "ratio", STATUS_MISSING, f"Thiếu revenue ở năm gốc {base_year} hoặc năm {year}")
                    else:
                        rc = float(rev) * float(sc_curr)
                        rb = float(rev_base) * float(sc_base)
                        n_years = year - base_year
                        if rb == 0:
                            emit("revenue_cagr", None, "ratio", STATUS_ZERO_DENOM, f"revenue năm gốc {base_year} bằng 0")
                        elif rb < 0:
                            emit("revenue_cagr", None, "ratio", STATUS_INVALID_DENOM, f"revenue năm gốc {base_year} âm ({rb:g})")
                        elif rc <= 0:
                            emit("revenue_cagr", None, "ratio", STATUS_INVALID_INPUT, f"revenue năm {year} <= 0 ({rc:g}) không tính được CAGR")
                        else:
                            cagr = (rc / rb) ** (1.0 / float(n_years)) - 1.0
                            emit("revenue_cagr", cagr, "ratio", STATUS_OK, None, method=f"cagr_{base_year}_{year}")

            # =========================================================
            # NHÓM 7: VỐN LƯU ĐỘNG VÀ CHU KỲ TIỀN MẶT (9 chỉ tiêu)
            # =========================================================
            def _calc_days(
                avg_val: Optional[float],
                avg_st: str,
                avg_w: Optional[str],
                flow_val: Optional[float],
                flow_err: Optional[str],
                num_label: str,
                denom_label: str,
            ) -> Tuple[Optional[float], str, Optional[str]]:
                if avg_st == STATUS_INVALID_INPUT or flow_err == STATUS_INVALID_INPUT:
                    return None, STATUS_INVALID_INPUT, avg_w or f"{num_label} hoặc {denom_label} không hợp lệ"
                if flow_val is not None and flow_val < 0:
                    return None, STATUS_INVALID_INPUT, f"{denom_label} âm bất thường ({flow_val:g})"
                if avg_st != STATUS_OK:
                    return None, avg_st, avg_w
                v, st, w = safe_divide(
                    avg_val, flow_val, require_positive_denom=True, allow_negative_num=False, num_name=num_label, denom_name=denom_label
                )
                if st != STATUS_OK or v is None:
                    return None, st, w
                return v * float(days_in_year), STATUS_OK, w

            dso_val, dso_st, dso_w = _calc_days(avg_rec, arec_st, arec_w, rev, rev_err, "avg_receivables", "revenue")
            dio_val, dio_st, dio_w = _calc_days(avg_inv, ainv_st, ainv_w, cogs, cogs_err, "avg_inventory", "cogs")
            dpo_val, dpo_st, dpo_w = _calc_days(avg_pay, apay_st, apay_w, cogs, cogs_err, "avg_payables", "cogs")

            emit("DSO", dso_val, "days", dso_st, dso_w, proxy="revenue_proxy")
            emit("DIO", dio_val, "days", dio_st, dio_w, proxy="none")
            emit("DPO", dpo_val, "days", dpo_st, dpo_w, proxy="cogs_proxy")

            if dso_st == STATUS_OK and dio_st == STATUS_OK and dpo_st == STATUS_OK:
                emit("CCC", float(dso_val) + float(dio_val) - float(dpo_val), "days", STATUS_OK, None, proxy="revenue_cogs_proxy")
            else:
                ccc_st, ccc_w = _first_error_status([("DSO", dso_st, dso_w), ("DIO", dio_st, dio_w), ("DPO", dpo_st, dpo_w)])
                emit("CCC", None, "days", ccc_st, ccc_w, proxy="revenue_cogs_proxy")

            dsoc_val, dsoc_st, dsoc_w = _calc_days(avg_rec, arec_st, arec_w, credit_sales, cs_err, "avg_receivables", "credit_sales")
            dpoc_val, dpoc_st, dpoc_w = _calc_days(avg_pay, apay_st, apay_w, purchases, pur_err, "avg_payables", "purchases")

            emit("DSO_CREDIT", dsoc_val, "days", dsoc_st, dsoc_w, proxy="credit_sales_exact")
            emit("DPO_CREDIT", dpoc_val, "days", dpoc_st, dpoc_w, proxy="purchases_exact")

            if dsoc_st == STATUS_OK and dio_st == STATUS_OK and dpoc_st == STATUS_OK:
                emit("CCC_CREDIT", float(dsoc_val) + float(dio_val) - float(dpoc_val), "days", STATUS_OK, None, proxy="credit_direct_exact")
            else:
                cccc_st, cccc_w = _first_error_status([("DSO_CREDIT", dsoc_st, dsoc_w), ("DIO", dio_st, dio_w), ("DPO_CREDIT", dpoc_st, dpoc_w)])
                emit("CCC_CREDIT", None, "days", cccc_st, cccc_w, proxy="credit_direct_exact")

            _emit_turnover("receivables_turnover_credit", credit_sales, cs_err, "credit_sales", avg_rec, arec_st, arec_w, "avg_receivables", proxy="credit_sales_exact")
            _emit_turnover("payables_turnover_credit", purchases, pur_err, "purchases", avg_pay, apay_st, apay_w, "avg_payables", proxy="purchases_exact")

            # =========================================================
            # NHÓM 9: CHỈ TIÊU THỊ TRƯỜNG (4 chỉ tiêu)
            # =========================================================
            eps_val, eps_err = rf("eps")
            price_val, price_err = rf("stock_price")
            shares_val, shares_err = rf("shares_outstanding")
            p_date_raw = row.get("price_date") if "price_date" in row.index else None
            p_date, p_date_err = _parse_date_strict(p_date_raw)

            p_end_raw = row.get("period_end") if "period_end" in row.index else None
            p_end_ts, p_end_err = _parse_date_strict(p_end_raw)
            ref_period_end = p_end_ts if (p_end_ts is not None and p_end_err is None) else pd.Timestamp(year=year, month=12, day=31)

            price_date_block_st: Optional[str] = None
            price_date_block_w: Optional[str] = None
            if p_date_err == STATUS_INVALID_INPUT or vctx.has_field_invalid("Financials", row_key, "price_date"):
                price_date_block_st = STATUS_INVALID_INPUT
                price_date_block_w = f"price_date không hợp lệ ({p_date_raw!r})"
            elif p_date is None:
                price_date_block_st = STATUS_MISSING
                price_date_block_w = "Thiếu price_date đã xác minh cho chỉ tiêu thị trường"
            elif p_date > ref_period_end:
                price_date_block_st = STATUS_NOT_COMPARABLE
                price_date_block_w = (
                    f"price_date ({p_date.date()}) sau ngày kết thúc kỳ báo cáo ({ref_period_end.date()}); "
                    f"chặn tính chỉ tiêu thị trường (not_comparable)"
                )

            if eps_err == STATUS_INVALID_INPUT:
                emit("EPS", None, "VND/share", STATUS_INVALID_INPUT, "eps không hợp lệ")
            elif eps_val is None:
                emit("EPS", None, "VND/share", STATUS_MISSING, "Thiếu eps cơ bản công bố")
            else:
                eps_w = "EPS <= 0 (lỗ hoặc hòa vốn)" if eps_val <= 0 else None
                emit("EPS", float(eps_val), "VND/share", STATUS_OK, eps_w)

            mcap_val: Optional[float] = None
            mcap_st = STATUS_OK
            mcap_w: Optional[str] = None

            if price_err == STATUS_INVALID_INPUT or shares_err == STATUS_INVALID_INPUT:
                mcap_st, mcap_w = STATUS_INVALID_INPUT, "stock_price hoặc shares_outstanding không hợp lệ"
            elif price_val is not None and price_val <= 0:
                mcap_st, mcap_w = STATUS_INVALID_INPUT, f"stock_price phải > 0 (nhận {price_val:g})"
            elif shares_val is not None and (shares_val <= 0 or not float(shares_val).is_integer()):
                mcap_st, mcap_w = STATUS_INVALID_INPUT, f"shares_outstanding phải là số nguyên dương (nhận {shares_val:g})"
            elif price_date_block_st is not None:
                mcap_st, mcap_w = price_date_block_st, price_date_block_w
            elif price_val is None or shares_val is None:
                mcap_st, mcap_w = STATUS_MISSING, "Thiếu stock_price hoặc shares_outstanding để tính market_cap"
            else:
                mcap_val = float(price_val) * float(shares_val)
                mcap_st = STATUS_OK

            emit("market_cap", mcap_val, "VND", mcap_st, mcap_w)

            if price_err == STATUS_INVALID_INPUT or eps_err == STATUS_INVALID_INPUT:
                emit("PE", None, "times", STATUS_INVALID_INPUT, "stock_price hoặc eps không hợp lệ")
            elif price_val is not None and price_val <= 0:
                emit("PE", None, "times", STATUS_INVALID_INPUT, f"stock_price phải > 0 (nhận {price_val:g})")
            elif price_date_block_st is not None:
                emit("PE", None, "times", price_date_block_st, price_date_block_w)
            elif price_val is None or eps_val is None:
                emit("PE", None, "times", STATUS_MISSING, "Thiếu stock_price hoặc eps để tính PE")
            elif eps_val == 0:
                emit("PE", None, "times", STATUS_ZERO_DENOM, "EPS = 0; P/E không xác định")
            elif eps_val < 0:
                emit("PE", None, "times", STATUS_INVALID_DENOM, f"EPS âm ({eps_val:g}); P/E không có ý nghĩa định giá thông thường")
            else:
                emit("PE", float(price_val) / float(eps_val), "times", STATUS_OK, None)

            if mcap_st != STATUS_OK or mcap_val is None:
                emit("PB", None, "times", mcap_st, mcap_w)
            elif scope not in VALID_SCOPES:
                emit("PB", None, "times", STATUS_NOT_COMPARABLE, "Thiếu hoặc sai statement_scope; không xác định được phạm vi vốn sổ sách cho PB")
            else:
                if scope == "consolidated":
                    bv_raw, bv_err, bv_name = ep_end, ep_end_err, "equity_parent_end"
                else:
                    bv_raw = e_end if e_end is not None else ep_end
                    bv_err = e_end_err if e_end is not None else ep_end_err
                    bv_name = "equity_end" if e_end is not None else "equity_parent_end"

                if bv_err == STATUS_INVALID_INPUT:
                    emit("PB", None, "times", STATUS_INVALID_INPUT, f"{bv_name} không hợp lệ")
                elif bv_raw is None:
                    emit("PB", None, "times", STATUS_MISSING, f"Thiếu {bv_name} để tính PB")
                else:
                    bv_vnd, bv_st, bv_w, bv_m = _convert_money_to_vnd(
                        bv_raw, row, currency, year, unit_block_status, money_unit_to_vnd, fx_rates_to_vnd, bv_name
                    )
                    if bv_st != STATUS_OK or bv_vnd is None:
                        emit("PB", None, "times", bv_st, bv_w, method=bv_m)
                    else:
                        v, st, w = safe_divide(
                            mcap_val, bv_vnd, require_positive_denom=True, allow_negative_num=False, num_name="market_cap", denom_name=bv_name
                        )
                        emit("PB", v, "times", st, join_warnings(bv_w, w), method=bv_m)

            # =========================================================
            # NHÓM 11 (phần Financials): fixed_asset_intensity (1 chỉ tiêu)
            # =========================================================
            if ppe_end_err == STATUS_INVALID_INPUT or a_end_err == STATUS_INVALID_INPUT:
                emit("fixed_asset_intensity", None, "ratio", STATUS_INVALID_INPUT, "net_ppe_end hoặc assets_end không hợp lệ")
            elif (ppe_end is not None and ppe_end < 0) or (a_end is not None and a_end < 0):
                emit("fixed_asset_intensity", None, "ratio", STATUS_INVALID_INPUT, "net_ppe_end hoặc assets_end âm bất thường")
            else:
                v, st, w = safe_divide(
                    ppe_end, a_end, require_positive_denom=True, allow_negative_num=False, num_name="net_ppe_end", denom_name="assets_end"
                )
                emit("fixed_asset_intensity", v, "ratio", st, w)

    # =========================================================================
    # NHÓM 11 (phần Transport_Operations): 8 chỉ tiêu đặc thù vận tải & cảng biển
    # =========================================================================
    if to_df is not None and not to_df.empty:
        seg_counts: Dict[Tuple[str, int], int] = {}
        parsed_to_rows: List[Tuple[Any, str, int, str, pd.Series]] = []

        for idx, row in to_df.iterrows():
            cid_raw = row.get("company_id")
            yr_raw = row.get("year")
            if is_blank(cid_raw) or is_blank(yr_raw):
                raise ValueError(f"Dòng {idx} trong Transport_Operations thiếu company_id hoặc year.")
            yr_f, yr_err = parse_numeric_strict(yr_raw)
            if yr_err is not None or yr_f is None or not float(yr_f).is_integer():
                raise ValueError(f"Dòng {idx} trong Transport_Operations có year không hợp lệ: {yr_raw!r}")
            cid = str(cid_raw).strip().upper()
            year = int(yr_f)
            if target_year_set is not None and year not in target_year_set:
                continue
            seg_id = "" if is_blank(row.get("segment_id")) else str(row.get("segment_id")).strip()
            seg_counts[(cid, year)] = seg_counts.get((cid, year), 0) + 1
            parsed_to_rows.append((idx, cid, year, seg_id, row))

        for idx, cid, year, seg_id, row in parsed_to_rows:
            row_key = f"{cid}-{year}-{seg_id}" if seg_id else f"{cid}-{year}"
            icb = row.get("industry_icb_l3") if "industry_icb_l3" in row.index else company_icb_map.get((cid, year))
            src = row.get("source")
            scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
            currency = "" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()
            period_issue_msg = vctx.has_non_annual_period_issue("Transport_Operations", row_key, row, year=year)
            unit_block_status = to_unit_errs.get(idx)
            multi_seg = seg_counts[(cid, year)] > 1

            def trf(col: str) -> Tuple[Optional[float], Optional[str]]:
                return read_field(row, col, vctx, "Transport_Operations", row_key)

            seg_rev, seg_rev_err = trf("segment_revenue")
            seg_prof, seg_prof_err = trf("segment_profit")
            port_tp, port_tp_err = trf("port_throughput_teu")
            port_cap, port_cap_err = trf("port_capacity_teu")
            ship_teu, ship_teu_err = trf("shipping_volume_teu")
            cargo_ton, cargo_ton_err = trf("cargo_volume_ton")
            fleet_v, fleet_v_err = trf("fleet_vessels")
            fleet_dwt, fleet_dwt_err = trf("fleet_capacity_dwt")
            fleet_teu, fleet_teu_err = trf("fleet_capacity_teu")
            fuel_exp, fuel_exp_err = trf("fuel_expense")

            def emit_to(
                base_metric: str,
                val: Optional[float],
                unit: str,
                status: str,
                warn: Optional[str] = None,
                *,
                method: str = "transport_ops",
            ) -> None:
                metric_name = f"{base_metric}::{seg_id}" if (multi_seg and seg_id) else base_metric
                final_val = val
                final_status = status
                final_warn = join_warnings(warn, vctx.metric_warnings("Transport_Operations", row_key, base_metric, cid))
                if period_issue_msg and base_metric in ANNUAL_FLOW_METRICS and final_status == STATUS_OK:
                    final_val = None
                    final_status = STATUS_NOT_COMPARABLE
                    final_warn = join_warnings(final_warn, period_issue_msg)

                elig = is_benchmark_eligible(
                    status=final_status,
                    scope=scope,
                    metric=base_metric,
                    unit=unit,
                    currency=currency,
                    has_period_issue=bool(period_issue_msg),
                    company_id=cid,
                    method=method,
                )
                ratio_rows.append(
                    make_result_row(
                        company_id=cid,
                        year=year,
                        industry_icb_l3=icb,
                        metric=metric_name,
                        value=final_val,
                        unit=unit,
                        status=final_status,
                        warning=final_warn,
                        source=build_traceable_source(
                            src,
                            scope=scope,
                            method=method,
                            proxy="none",
                            benchmark_eligible=elig,
                            metric=base_metric,
                        ),
                    )
                )

            seg_rev_vnd: Optional[float] = None
            seg_rev_vnd_st = STATUS_MISSING
            seg_rev_vnd_w: Optional[str] = None
            seg_rev_vnd_m = "transport_ops"
            if seg_rev_err == STATUS_INVALID_INPUT:
                seg_rev_vnd_st, seg_rev_vnd_w = STATUS_INVALID_INPUT, "segment_revenue không hợp lệ"
            elif seg_rev is not None and seg_rev < 0:
                seg_rev_vnd_st, seg_rev_vnd_w = STATUS_INVALID_INPUT, f"segment_revenue âm bất thường ({seg_rev:g})"
            elif seg_rev is not None:
                seg_rev_vnd, seg_rev_vnd_st, seg_rev_vnd_w, conv_m = _convert_money_to_vnd(
                    seg_rev, row, currency, year, unit_block_status, money_unit_to_vnd, fx_rates_to_vnd, "segment_revenue"
                )
                seg_rev_vnd_m = "transport_ops" if conv_m == "direct" else "transport_ops_fx_converted"

            # 1. port_utilization
            if port_tp is None and port_cap is None and port_tp_err is None and port_cap_err is None:
                emit_to("port_utilization", None, "ratio", STATUS_NOT_APPLICABLE, "Không có dữ liệu hoạt động khai thác cảng")
            elif port_tp_err == STATUS_INVALID_INPUT or port_cap_err == STATUS_INVALID_INPUT:
                emit_to("port_utilization", None, "ratio", STATUS_INVALID_INPUT, "port_throughput_teu hoặc port_capacity_teu không hợp lệ")
            elif (port_tp is not None and port_tp < 0) or (port_cap is not None and port_cap < 0):
                emit_to("port_utilization", None, "ratio", STATUS_INVALID_INPUT, "Sản lượng hoặc công suất cảng âm bất thường")
            else:
                v, st, w = safe_divide(
                    port_tp, port_cap, require_positive_denom=True, allow_negative_num=False, num_name="port_throughput_teu", denom_name="port_capacity_teu"
                )
                if st == STATUS_OK and v is not None and v > 1.0:
                    w = join_warnings(w, f"Công suất sử dụng cảng vượt 100% ({v:.2%}); giữ nguyên giá trị và cần giải thích nguyên nhân")
                emit_to("port_utilization", v, "ratio", st, w)

            # 2. port_revenue_per_teu
            if port_tp is None and port_tp_err is None and (port_cap is None and port_cap_err is None):
                emit_to("port_revenue_per_teu", None, "VND/TEU", STATUS_NOT_APPLICABLE, "Không có hoạt động cảng biển")
            elif seg_rev_vnd_st == STATUS_INVALID_INPUT or port_tp_err == STATUS_INVALID_INPUT:
                emit_to("port_revenue_per_teu", None, "VND/TEU", STATUS_INVALID_INPUT, seg_rev_vnd_w or "port_throughput_teu không hợp lệ")
            elif port_tp is not None and port_tp < 0:
                emit_to("port_revenue_per_teu", None, "VND/TEU", STATUS_INVALID_INPUT, f"port_throughput_teu âm ({port_tp:g})")
            elif seg_rev_vnd_st != STATUS_OK:
                emit_to("port_revenue_per_teu", None, "VND/TEU", seg_rev_vnd_st, seg_rev_vnd_w)
            else:
                v, st, w = safe_divide(
                    seg_rev_vnd, port_tp, require_positive_denom=True, allow_negative_num=False, num_name="segment_revenue", denom_name="port_throughput_teu"
                )
                emit_to("port_revenue_per_teu", v, "VND/TEU", st, join_warnings(seg_rev_vnd_w, w), method=seg_rev_vnd_m)

            # 3. shipping_revenue_per_teu
            if ship_teu is None and ship_teu_err is None:
                emit_to("shipping_revenue_per_teu", None, "VND/TEU", STATUS_NOT_APPLICABLE, "Không có sản lượng vận tải container (shipping_volume_teu)")
            elif seg_rev_vnd_st == STATUS_INVALID_INPUT or ship_teu_err == STATUS_INVALID_INPUT:
                emit_to("shipping_revenue_per_teu", None, "VND/TEU", STATUS_INVALID_INPUT, seg_rev_vnd_w or "shipping_volume_teu không hợp lệ")
            elif ship_teu is not None and ship_teu < 0:
                emit_to("shipping_revenue_per_teu", None, "VND/TEU", STATUS_INVALID_INPUT, f"shipping_volume_teu âm ({ship_teu:g})")
            elif seg_rev_vnd_st != STATUS_OK:
                emit_to("shipping_revenue_per_teu", None, "VND/TEU", seg_rev_vnd_st, seg_rev_vnd_w)
            else:
                v, st, w = safe_divide(
                    seg_rev_vnd, ship_teu, require_positive_denom=True, allow_negative_num=False, num_name="segment_revenue", denom_name="shipping_volume_teu"
                )
                emit_to("shipping_revenue_per_teu", v, "VND/TEU", st, join_warnings(seg_rev_vnd_w, w), method=seg_rev_vnd_m)

            # 4. revenue_per_ton
            if cargo_ton is None and cargo_ton_err is None:
                emit_to("revenue_per_ton", None, "VND/ton", STATUS_NOT_APPLICABLE, "Không có sản lượng hàng hóa theo tấn (cargo_volume_ton)")
            elif seg_rev_vnd_st == STATUS_INVALID_INPUT or cargo_ton_err == STATUS_INVALID_INPUT:
                emit_to("revenue_per_ton", None, "VND/ton", STATUS_INVALID_INPUT, seg_rev_vnd_w or "cargo_volume_ton không hợp lệ")
            elif cargo_ton is not None and cargo_ton < 0:
                emit_to("revenue_per_ton", None, "VND/ton", STATUS_INVALID_INPUT, f"cargo_volume_ton âm ({cargo_ton:g})")
            elif seg_rev_vnd_st != STATUS_OK:
                emit_to("revenue_per_ton", None, "VND/ton", seg_rev_vnd_st, seg_rev_vnd_w)
            else:
                v, st, w = safe_divide(
                    seg_rev_vnd, cargo_ton, require_positive_denom=True, allow_negative_num=False, num_name="segment_revenue", denom_name="cargo_volume_ton"
                )
                emit_to("revenue_per_ton", v, "VND/ton", st, join_warnings(seg_rev_vnd_w, w), method=seg_rev_vnd_m)

            # 5. fuel_cost_ratio
            if fuel_exp is None and fuel_exp_err is None:
                emit_to("fuel_cost_ratio", None, "ratio", STATUS_MISSING, "Thiếu fuel_expense (không dùng giá vốn thay cho chi phí nhiên liệu)")
            elif fuel_exp_err == STATUS_INVALID_INPUT or seg_rev_err == STATUS_INVALID_INPUT:
                emit_to("fuel_cost_ratio", None, "ratio", STATUS_INVALID_INPUT, "fuel_expense hoặc segment_revenue không hợp lệ")
            elif (fuel_exp is not None and fuel_exp < 0) or (seg_rev is not None and seg_rev < 0):
                emit_to("fuel_cost_ratio", None, "ratio", STATUS_INVALID_INPUT, "fuel_expense hoặc segment_revenue âm bất thường")
            else:
                v, st, w = safe_divide(
                    fuel_exp, seg_rev, require_positive_denom=True, allow_negative_num=False, num_name="fuel_expense", denom_name="segment_revenue"
                )
                emit_to("fuel_cost_ratio", v, "ratio", st, w)

            # 6. segment_margin
            if seg_prof_err == STATUS_INVALID_INPUT or seg_rev_err == STATUS_INVALID_INPUT:
                emit_to("segment_margin", None, "ratio", STATUS_INVALID_INPUT, "segment_profit hoặc segment_revenue không hợp lệ")
            elif seg_rev is not None and seg_rev < 0:
                emit_to("segment_margin", None, "ratio", STATUS_INVALID_INPUT, f"segment_revenue âm bất thường ({seg_rev:g})")
            else:
                v, st, w = safe_divide(
                    seg_prof, seg_rev, require_positive_denom=True, allow_negative_num=True, num_name="segment_profit", denom_name="segment_revenue"
                )
                emit_to("segment_margin", v, "ratio", st, w)

            fleet_invalid_msg: Optional[str] = None
            if fleet_v_err == STATUS_INVALID_INPUT:
                fleet_invalid_msg = "fleet_vessels không hợp lệ"
            elif fleet_v is not None and (fleet_v < 0 or not float(fleet_v).is_integer()):
                fleet_invalid_msg = f"fleet_vessels phải là số nguyên không âm (nhận {fleet_v:g})"

            # 7. fleet_dwt_per_vessel
            if fleet_dwt is None and fleet_v is None and fleet_dwt_err is None and fleet_v_err is None:
                emit_to("fleet_dwt_per_vessel", None, "DWT/vessel", STATUS_NOT_APPLICABLE, "Không có đội tàu chở hàng DWT")
            elif fleet_invalid_msg or fleet_dwt_err == STATUS_INVALID_INPUT:
                emit_to("fleet_dwt_per_vessel", None, "DWT/vessel", STATUS_INVALID_INPUT, fleet_invalid_msg or "fleet_capacity_dwt không hợp lệ")
            elif fleet_dwt is not None and fleet_dwt < 0:
                emit_to("fleet_dwt_per_vessel", None, "DWT/vessel", STATUS_INVALID_INPUT, f"fleet_capacity_dwt âm ({fleet_dwt:g})")
            else:
                v, st, w = safe_divide(
                    fleet_dwt, fleet_v, require_positive_denom=True, allow_negative_num=False, num_name="fleet_capacity_dwt", denom_name="fleet_vessels"
                )
                emit_to("fleet_dwt_per_vessel", v, "DWT/vessel", st, w)

            # 8. fleet_teu_per_vessel
            if fleet_teu is None and fleet_v is None and fleet_teu_err is None and fleet_v_err is None:
                emit_to("fleet_teu_per_vessel", None, "TEU/vessel", STATUS_NOT_APPLICABLE, "Không có đội tàu container TEU")
            elif fleet_invalid_msg or fleet_teu_err == STATUS_INVALID_INPUT:
                emit_to("fleet_teu_per_vessel", None, "TEU/vessel", STATUS_INVALID_INPUT, fleet_invalid_msg or "fleet_capacity_teu không hợp lệ")
            elif fleet_teu is not None and fleet_teu < 0:
                emit_to("fleet_teu_per_vessel", None, "TEU/vessel", STATUS_INVALID_INPUT, f"fleet_capacity_teu âm ({fleet_teu:g})")
            else:
                v, st, w = safe_divide(
                    fleet_teu, fleet_v, require_positive_denom=True, allow_negative_num=False, num_name="fleet_capacity_teu", denom_name="fleet_vessels"
                )
                emit_to("fleet_teu_per_vessel", v, "TEU/vessel", st, w)

    return pd.DataFrame(ratio_rows, columns=RATIO_RESULTS_COLUMNS)


def _first_error_status(
    items: Sequence[Tuple[str, str, Optional[str]]],
) -> Tuple[str, Optional[str]]:
    priority = [
        STATUS_INVALID_INPUT,
        STATUS_NOT_COMPARABLE,
        STATUS_INVALID_DENOM,
        STATUS_ZERO_DENOM,
        STATUS_MISSING,
        STATUS_NOT_APPLICABLE,
    ]
    for p_st in priority:
        hits = [(name, w) for name, st, w in items if st == p_st]
        if hits:
            return p_st, join_warnings(*(f"{name}: {w}" if w else f"{name} ({p_st})" for name, w in hits))
    return STATUS_MISSING, None
