"""
financial-analysis-skill/scripts/financial_ratios.py

Tính 51 mã chỉ tiêu tài chính (Nhóm 1, 2, 3, 4, 5, 7, 9 và 11) theo
references/financial_formulas.md, references/data_dictionary.md,
references/market_ratios.md và đồng bộ trực tiếp với scripts/validate_data.py.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

# =============================================================================
# HẰNG SỐ CHUẨN SCHEMA, 7 MÃ TRẠNG THÁI & GIAI ĐOẠN PHÂN TÍCH MẶC ĐỊNH
# =============================================================================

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

STATUS_OK = "ok"
STATUS_MISSING = "missing_input"
STATUS_ZERO_DENOM = "zero_denominator"
STATUS_INVALID_DENOM = "invalid_denominator"
STATUS_INVALID_INPUT = "invalid_input"
STATUS_NOT_COMPARABLE = "not_comparable"
STATUS_NOT_APPLICABLE = "not_applicable"

VALID_STATUSES: List[str] = [
    STATUS_OK,
    STATUS_MISSING,
    STATUS_ZERO_DENOM,
    STATUS_INVALID_DENOM,
    STATUS_INVALID_INPUT,
    STATUS_NOT_COMPARABLE,
    STATUS_NOT_APPLICABLE,
]

VALID_UNITS: Set[int] = {1, 1000, 1_000_000, 1_000_000_000}
VALID_SCOPES: Set[str] = {"consolidated", "separate"}
DEFAULT_ANALYSIS_YEARS: Tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)

# Mã phân khúc đại diện toàn doanh nghiệp -> KHÔNG gắn hậu tố __<segment_id>
COMPANY_WIDE_SEGMENT_IDS: Set[str] = {
    "",
    "ALL",
    "TOTAL",
    "WHOLE",
    "COMPANY",
    "CONSOLIDATED",
}

FINANCIAL_MONETARY_COLUMNS: List[str] = [
    "revenue", "net_income", "operating_cash_flow", "assets_begin", "assets_end",
    "equity_begin", "equity_end", "credit_sales", "purchases", "cogs", "gross_profit",
    "selling_expenses", "admin_expenses", "financial_revenue", "financial_expenses",
    "interest_expense", "profit_before_tax", "income_tax", "net_income_parent",
    "ebit", "depreciation_amortization", "ebitda", "current_assets",
    "non_current_assets", "cash", "short_term_investments", "inventory_begin",
    "inventory_end", "receivables_begin", "receivables_end", "payables_begin",
    "payables_end", "net_ppe_begin", "net_ppe_end", "total_liabilities",
    "current_liabilities", "non_current_liabilities", "short_term_debt",
    "long_term_debt", "total_debt", "lease_liabilities", "equity_parent_begin",
    "equity_parent_end", "investing_cash_flow", "financing_cash_flow", "capex",
    "dividends_paid", "net_cash_flow", "cash_begin", "cash_end", "fx_effect_on_cash",
]

TRANSPORT_MONETARY_COLUMNS: List[str] = [
    "segment_revenue", "segment_profit", "fuel_expense",
]

# Các chỉ tiêu dòng năm bị ảnh hưởng trực tiếp khi kỳ báo cáo không phải 12 tháng chuẩn
ANNUAL_FLOW_METRICS: Set[str] = {
    "ROA", "ROE", "ROE_PARENT", "ATO", "fixed_asset_turnover",
    "inventory_turnover", "receivables_turnover", "payables_turnover",
    "receivables_turnover_credit", "payables_turnover_credit",
    "DSO", "DIO", "DPO", "CCC", "DSO_CREDIT", "DPO_CREDIT", "CCC_CREDIT",
    "net_debt_to_ebitda", "revenue_growth", "net_income_growth",
    "asset_growth", "equity_growth", "ocf_growth", "revenue_cagr",
    "ocf_to_debt", "FCF", "EM", "ROE_DUPONT",
}

NON_ANNUAL_ISSUE_CODES: Set[str] = {
    "NON_ANNUAL_PERIOD_LENGTH",
    "PERIOD_BOUNDARY_MISMATCH",
    "INVALID_PERIOD_RANGE",
    "YEAR_PERIOD_END_MISMATCH",
    "FISCAL_YEAR_CROSS_BOUNDARY",
}

PROXY_METRICS: Set[str] = {
    "receivables_turnover",
    "payables_turnover",
    "DSO",
    "DPO",
    "CCC",
}

CREDIT_DIRECT_METRICS: Set[str] = {
    "receivables_turnover_credit",
    "payables_turnover_credit",
    "DSO_CREDIT",
    "DPO_CREDIT",
    "CCC_CREDIT",
}

MONETARY_SCALE_METRICS: Set[str] = {
    "working_capital",
    "net_debt",
    "FCF",
    "EPS",
    "market_cap",
    "port_revenue_per_teu",
    "shipping_revenue_per_teu",
    "revenue_per_ton",
}


# =============================================================================
# HÀM TIỆN ÍCH DÙNG CHUNG (EXPORT CHO cash_flow_analysis, dupont_analysis & benchmark)
# =============================================================================

def is_blank(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    try:
        if pd.isna(val):
            return True
    except (TypeError, ValueError):
        pass
    return False


def parse_numeric_strict(val: Any) -> Tuple[Optional[float], Optional[str]]:
    if is_blank(val):
        return None, "missing"
    if isinstance(val, bool):
        return None, "invalid"
    if isinstance(val, (int, float, np.integer, np.floating)):
        fval = float(val)
        return (fval, None) if math.isfinite(fval) else (None, "invalid")
    s = str(val).strip().replace(",", "")
    try:
        fval = float(s)
    except ValueError:
        return None, "invalid"
    return (fval, None) if math.isfinite(fval) else (None, "invalid")


def parse_date_strict(val: Any) -> Tuple[Optional[pd.Timestamp], Optional[str]]:
    if is_blank(val):
        return None, "missing"
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return None, "invalid"
    return pd.Timestamp(ts), None


def join_warnings(*parts: Optional[str]) -> Optional[str]:
    cleaned: List[str] = []
    for p in parts:
        if p is not None:
            s = str(p).strip()
            if s and s not in cleaned:
                cleaned.append(s)
    return "; ".join(cleaned) if cleaned else None


def resolve_target_years(
    target_years: Optional[Sequence[int]],
    include_all_years: bool = False,
) -> Optional[Set[int]]:
    """
    Giới hạn giai đoạn phân tích chính thức mặc định 2021–2025:
      - 2020 vẫn được nạp để tính YoY 2021 nhưng không xuất mặc định.
      - 2026 không xuất mặc định trừ khi truyền target_years hoặc include_all_years=True.
    """
    if include_all_years:
        return None
    if target_years is None:
        return set(DEFAULT_ANALYSIS_YEARS)
    return {int(y) for y in target_years}


def build_traceable_source(
    raw_source: Any,
    *,
    scope: str = "",
    method: str = "direct",
    proxy: str = "none",
    benchmark_eligible: bool = False,
) -> str:
    """
    Đóng gói metadata truy vết benchmark ngay trong cột `source` (giữ nguyên đúng schema 15 cột):
      - Nguồn dữ liệu gốc
      - Phạm vi BCTC (scope)
      - Phương pháp tính (method)
      - Phương pháp proxy (proxy)
      - Điều kiện đủ để so sánh trung vị (benchmark_eligible)
    """
    base_src = "unspecified" if is_blank(raw_source) else str(raw_source).strip()
    scope_clean = scope.strip().lower() if scope else ""
    if scope_clean in VALID_SCOPES:
        scope_tag = scope_clean
    elif scope_clean:
        scope_tag = f"invalid:{scope_clean}"
    else:
        scope_tag = "unknown"
    elig_tag = "yes" if benchmark_eligible else "no"
    return (
        f"{base_src} | scope={scope_tag} | method={method} "
        f"| proxy={proxy} | benchmark_eligible={elig_tag}"
    )


def parse_traceable_source(source_str: Any) -> Dict[str, str]:
    """Hàm hỗ trợ industry_benchmark.py đọc lại metadata truy vết từ cột `source`."""
    if is_blank(source_str):
        return {
            "raw_source": "",
            "scope": "unknown",
            "method": "",
            "proxy": "none",
            "benchmark_eligible": "no",
        }
    parts = [p.strip() for p in str(source_str).split("|")]
    out: Dict[str, str] = {"raw_source": parts[0]}
    for part in parts[1:]:
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def is_benchmark_eligible(
    *,
    status: str,
    scope: str,
    metric: str,
    unit: str,
    currency: str,
    has_period_issue: bool = False,
) -> bool:
    """Xác định dòng chỉ tiêu có đủ điều kiện đưa vào tính trung vị ngành hay không."""
    if status != STATUS_OK:
        return False
    if scope not in VALID_SCOPES:
        return False
    if has_period_issue:
        return False
    if not currency:
        return False
    base_metric = metric.split("__")[0]
    if base_metric in MONETARY_SCALE_METRICS:
        if not (unit == "VND" or unit.startswith("VND/")):
            return False
    return True


def resolve_fx_rate_to_vnd(
    row: pd.Series,
    currency: str,
    year: int,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
) -> Tuple[Optional[float], Optional[str]]:
    if currency == "VND":
        return 1.0, None

    if "fx_rate_to_vnd" in row.index and not is_blank(row.get("fx_rate_to_vnd")):
        rate, err = parse_numeric_strict(row.get("fx_rate_to_vnd"))
        if err == "invalid" or rate is None or rate <= 0:
            return None, "invalid"
        return rate, None

    if fx_rates_to_vnd:
        for key in ((currency, year), (currency.upper(), year), currency, currency.upper()):
            if key in fx_rates_to_vnd:
                rate, err = parse_numeric_strict(fx_rates_to_vnd[key])
                if err == "invalid" or rate is None or rate <= 0:
                    return None, "invalid"
                return rate, None

    return None, "missing"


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
    source: Any = None,
) -> Dict[str, Any]:
    if status not in VALID_STATUSES:
        raise ValueError(f"status không hợp lệ: {status!r}. Chỉ chấp nhận {VALID_STATUSES}.")
    final_val = float(value) if (status == STATUS_OK and value is not None and math.isfinite(float(value))) else np.nan
    if status == STATUS_OK and math.isnan(final_val):
        status = STATUS_INVALID_INPUT
        warning = join_warnings(warning, "Giá trị tính toán không hữu hạn (NaN/inf)")

    return {
        "company_id": str(company_id).strip(),
        "year": int(year),
        "industry_icb_l3": None if is_blank(industry_icb_l3) else str(industry_icb_l3).strip(),
        "metric": metric,
        "value": final_val,
        "unit": unit,
        "industry_median": np.nan,
        "industry_q1": np.nan,
        "industry_q3": np.nan,
        "peer_count": np.nan,
        "peer_set_id": None,
        "gap": np.nan,
        "status": status,
        "warning": warning,
        "source": None if is_blank(source) else str(source).strip(),
    }


def safe_divide(
    numerator: Optional[float],
    denominator: Optional[float],
    *,
    require_positive_denom: bool = False,
    allow_negative_num: bool = True,
    num_name: str = "tử số",
    denom_name: str = "mẫu số",
) -> Tuple[Optional[float], str, Optional[str]]:
    if numerator is None or denominator is None:
        missing = []
        if numerator is None:
            missing.append(num_name)
        if denominator is None:
            missing.append(denom_name)
        return None, STATUS_MISSING, f"Thiếu dữ liệu đầu vào: {', '.join(missing)}"

    if not (math.isfinite(numerator) and math.isfinite(denominator)):
        return None, STATUS_INVALID_INPUT, f"Giá trị không hữu hạn ở {num_name}/{denom_name}"

    if not allow_negative_num and numerator < 0:
        return None, STATUS_INVALID_INPUT, f"{num_name} âm bất thường ({numerator:g})"

    if denominator == 0:
        return None, STATUS_ZERO_DENOM, f"{denom_name} bằng 0"

    if require_positive_denom and denominator < 0:
        return None, STATUS_INVALID_DENOM, f"{denom_name} âm ({denominator:g}), tỷ số không có ý nghĩa phân tích"

    result = numerator / denominator
    if not math.isfinite(result):
        return None, STATUS_INVALID_INPUT, "Kết quả phép chia không hữu hạn"
    return result, STATUS_OK, None


def compute_average(
    begin_val: Optional[float],
    end_val: Optional[float],
    *,
    field_label: str = "số dư",
    allow_negative_components: bool = False,
    check_sign_flip: bool = False,
) -> Tuple[Optional[float], str, Optional[str]]:
    if begin_val is None or end_val is None:
        return None, STATUS_MISSING, f"Thiếu số đầu kỳ hoặc cuối kỳ của {field_label}"
    if not (math.isfinite(begin_val) and math.isfinite(end_val)):
        return None, STATUS_INVALID_INPUT, f"Giá trị không hữu hạn ở {field_label}"
    if not allow_negative_components and (begin_val < 0 or end_val < 0):
        return (
            None,
            STATUS_INVALID_INPUT,
            f"Số dư thành phần {field_label} âm bất thường (begin={begin_val:g}, end={end_val:g})",
        )

    avg = (begin_val + end_val) / 2.0
    if check_sign_flip and (begin_val * end_val < 0):
        return (
            avg,
            STATUS_NOT_COMPARABLE,
            f"{field_label} đổi dấu giữa đầu kỳ ({begin_val:g}) và cuối kỳ ({end_val:g}); giá trị bình quân={avg:g}",
        )
    return avg, STATUS_OK, None


# =============================================================================
# TÍCH HỢP KẾT QUẢ KIỂM TRA TỪ validate_data.py & KIỂM TRA KỲ ĐỘC LẬP
# =============================================================================

class ValidationContext:
    """Bóc tách và tra cứu có chọn lọc kết quả/issues từ validate_data.py."""

    def __init__(self, issues: Optional[Any] = None) -> None:
        self.by_sheet_row: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        self.by_sheet_company: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        self.invalid_fields: Dict[Tuple[str, str], Set[str]] = {}
        self._load(issues)

    def _load(self, issues: Optional[Any]) -> None:
        if issues is None:
            return
        records: List[Dict[str, Any]] = []
        if isinstance(issues, pd.DataFrame):
            records = issues.to_dict(orient="records")
        elif isinstance(issues, Iterable):
            for it in issues:
                if hasattr(it, "to_dict"):
                    records.append(it.to_dict())
                elif isinstance(it, dict):
                    records.append(it)

        for rec in records:
            sheet = str(rec.get("sheet", "")).strip()
            row_key = str(rec.get("row_key", "")).strip()
            code = str(rec.get("code", "")).strip()
            field = str(rec.get("field", "")).strip()
            if not sheet or not row_key:
                continue

            self.by_sheet_row.setdefault((sheet, row_key), []).append(rec)
            if "-" not in row_key:
                self.by_sheet_company.setdefault((sheet, row_key), []).append(rec)

            if code in {
                "INVALID_NUMERIC_INPUT",
                "NEGATIVE_CAPEX",
                "NEGATIVE_FUEL_EXPENSE",
                "NEGATIVE_OPS_METRIC",
                "NON_INTEGER_SHARES",
            } and field:
                self.invalid_fields.setdefault((sheet, row_key), set()).add(field)

    def get_row_issues(self, sheet: str, row_key: str, company_id: str = "") -> List[Dict[str, Any]]:
        out = list(self.by_sheet_row.get((sheet, row_key), []))
        if company_id:
            out.extend(self.by_sheet_company.get((sheet, company_id), []))
        return out

    def is_field_invalid(self, sheet: str, row_key: str, field_name: str) -> bool:
        return field_name in self.invalid_fields.get((sheet, row_key), set())

    def get_row_issue_codes(self, sheet: str, row_key: str, company_id: str = "") -> Set[str]:
        return {str(it.get("code", "")).strip() for it in self.get_row_issues(sheet, row_key, company_id)}

    def metric_warnings(self, sheet: str, row_key: str, metric: str, company_id: str = "") -> Optional[str]:
        msgs: List[str] = []
        base_metric = metric.split("__")[0]
        for it in self.get_row_issues(sheet, row_key, company_id):
            aff_raw = str(it.get("affected_metrics", "") or "")
            aff_tokens = {t.strip() for t in aff_raw.split(",") if t.strip()}
            if metric in aff_tokens or base_metric in aff_tokens:
                msg = str(it.get("message", "")).strip()
                if msg:
                    msgs.append(msg)
        return join_warnings(*msgs)

    def has_non_annual_period_issue(
        self,
        sheet: str,
        row_key: str,
        row: pd.Series,
        year: Optional[int] = None,
    ) -> Optional[str]:
        """
        Kiểm tra kỳ báo cáo không phải 12 tháng chuẩn — hoạt động CẢ KHI đi qua validate_data.py
        lẫn khi gọi trực tiếp script với period_start / period_end.
        """
        codes = self.get_row_issue_codes(sheet, row_key)
        hit = codes.intersection(NON_ANNUAL_ISSUE_CODES)
        if hit:
            msgs = [
                str(it.get("message", ""))
                for it in self.by_sheet_row.get((sheet, row_key), [])
                if str(it.get("code", "")) in hit
            ]
            return join_warnings(*msgs) or "Kỳ báo cáo không đúng chuẩn 12 tháng"

        if "_period_months" in row.index and not is_blank(row.get("_period_months")):
            pm, err = parse_numeric_strict(row.get("_period_months"))
            if err is None and pm is not None and int(pm) != 12:
                return f"Độ dài kỳ báo cáo là {int(pm)} tháng (không phải 12 tháng chuẩn)"

        # Kiểm tra độc lập trực tiếp từ period_start / period_end (Lỗi 4)
        start_ts, start_err = parse_date_strict(row.get("period_start") if "period_start" in row.index else None)
        end_ts, end_err = parse_date_strict(row.get("period_end") if "period_end" in row.index else None)
        if start_err == "invalid" or end_err == "invalid":
            return "Ngày period_start hoặc period_end không hợp lệ"

        if end_ts is not None and year is not None and end_ts.year != int(year):
            return f"year={year} không khớp với năm của period_end={end_ts.strftime('%Y-%m-%d')}"

        if start_ts is not None and end_ts is not None:
            if end_ts < start_ts:
                return "period_end < period_start"
            months_len = (end_ts.year - start_ts.year) * 12 + (end_ts.month - start_ts.month) + 1
            days_span = (end_ts - start_ts).days + 1
            expected_end_month = ((start_ts.month + 11 - 1) % 12) + 1
            is_month_aligned = (
                months_len == 12
                and start_ts.day == 1
                and end_ts.month == expected_end_month
                and end_ts == (end_ts + pd.offsets.MonthEnd(0))
            )
            is_day_span_ok = 360 <= days_span <= 370
            if months_len != 12:
                return f"Độ dài kỳ báo cáo là {months_len} tháng (không phải 12 tháng chuẩn)"
            if not (is_month_aligned and is_day_span_ok):
                return (
                    f"Ngày đầu/cuối kỳ ({start_ts.strftime('%Y-%m-%d')} -> {end_ts.strftime('%Y-%m-%d')}, "
                    f"{days_span} ngày) chưa khớp chuẩn kỳ 12 tháng"
                )

        return None


def extract_validation_inputs(
    financials_df: Optional[pd.DataFrame],
    transport_df: Optional[pd.DataFrame] = None,
    validation_result: Optional[Any] = None,
    validation_issues: Optional[Any] = None,
) -> Tuple[pd.DataFrame, Optional[pd.DataFrame], ValidationContext]:
    fin_df = financials_df
    to_df = transport_df
    issues = validation_issues

    if validation_result is not None:
        if fin_df is None and hasattr(validation_result, "sheets") and "Financials" in validation_result.sheets:
            fin_df = validation_result.sheets["Financials"]
        if to_df is None and hasattr(validation_result, "sheets") and "Transport_Operations" in validation_result.sheets:
            cand = validation_result.sheets["Transport_Operations"]
            if cand is not None and not cand.empty:
                to_df = cand
        if issues is None and hasattr(validation_result, "issues"):
            issues = validation_result.issues

    if fin_df is None:
        raise ValueError("Phải truyền financials_df hoặc validation_result có sheet Financials.")

    return fin_df.copy(), (to_df.copy() if to_df is not None else None), ValidationContext(issues)


# =============================================================================
# CHUẨN HÓA ĐƠN VỊ & ĐỌC GIÁ TRỊ AN TOÀN
# =============================================================================

def normalize_monetary_units(
    df: pd.DataFrame,
    monetary_columns: Sequence[str],
    *,
    apply_unit_multiplier: bool = False,
) -> Tuple[pd.DataFrame, Dict[int, str]]:
    out = df.copy()
    unit_errors: Dict[int, str] = {}

    if not apply_unit_multiplier:
        return out, unit_errors

    for idx, row in out.iterrows():
        already_norm = bool(row.get("_unit_normalized", False)) if "_unit_normalized" in out.columns else False
        if already_norm:
            continue

        raw_u = row.get("unit") if "unit" in out.columns else None
        u_val, u_err = parse_numeric_strict(raw_u)
        if u_err == "missing":
            unit_errors[idx] = STATUS_MISSING
            continue
        if u_err == "invalid" or u_val is None or not float(u_val).is_integer() or int(u_val) not in VALID_UNITS:
            unit_errors[idx] = STATUS_INVALID_INPUT
            continue

        mult = float(int(u_val))
        if mult != 1.0:
            for col in monetary_columns:
                if col in out.columns:
                    v, err = parse_numeric_strict(row.get(col))
                    if err is None and v is not None:
                        out.at[idx, col] = v * mult
        out.at[idx, "_original_unit"] = int(u_val)
        out.at[idx, "unit"] = 1
        out.at[idx, "_unit_normalized"] = True

    return out, unit_errors


def read_field(
    row: pd.Series,
    field_name: str,
    vctx: ValidationContext,
    sheet: str,
    row_key: str,
) -> Tuple[Optional[float], Optional[str]]:
    if vctx.is_field_invalid(sheet, row_key, field_name):
        return None, STATUS_INVALID_INPUT
    if field_name not in row.index:
        return None, STATUS_MISSING
    val, err = parse_numeric_strict(row.get(field_name))
    if err == "invalid":
        return None, STATUS_INVALID_INPUT
    if err == "missing":
        return None, STATUS_MISSING
    return val, None


def get_row_money_scale_to_vnd(row: pd.Series, money_unit_to_vnd: float) -> Tuple[Optional[float], Optional[str]]:
    already_norm = bool(row.get("_unit_normalized", False)) if "_unit_normalized" in row.index else False
    if already_norm:
        return 1.0, None

    if money_unit_to_vnd is not None and money_unit_to_vnd != 1.0:
        if not math.isfinite(money_unit_to_vnd) or money_unit_to_vnd <= 0:
            return None, STATUS_INVALID_INPUT
        return float(money_unit_to_vnd), None

    if "unit" in row.index:
        u_val, u_err = parse_numeric_strict(row.get("unit"))
        if u_err == "missing":
            return None, STATUS_MISSING
        if u_err == "invalid" or u_val is None or not float(u_val).is_integer() or int(u_val) not in VALID_UNITS:
            return None, STATUS_INVALID_INPUT
        return float(int(u_val)), None

    return None, STATUS_MISSING


def derive_intermediate_fields(
    row: pd.Series,
    vctx: ValidationContext,
    row_key: str,
) -> Tuple[Dict[str, Optional[float]], Dict[str, str], Dict[str, Optional[str]]]:
    fields_to_read = [
        "revenue", "credit_sales", "purchases", "cogs", "gross_profit",
        "ebit", "ebitda", "depreciation_amortization", "profit_before_tax",
        "interest_expense", "net_income", "net_income_parent",
        "assets_begin", "assets_end", "current_assets", "cash",
        "inventory_begin", "inventory_end", "receivables_begin", "receivables_end",
        "payables_begin", "payables_end", "net_ppe_begin", "net_ppe_end",
        "current_liabilities", "total_liabilities", "short_term_debt",
        "long_term_debt", "total_debt", "equity_begin", "equity_end",
        "equity_parent_begin", "equity_parent_end", "operating_cash_flow",
        "stock_price", "shares_outstanding", "eps", "market_cap",
    ]
    vals: Dict[str, Optional[float]] = {}
    errs: Dict[str, str] = {}
    notes: Dict[str, Optional[str]] = {}

    for f in fields_to_read:
        v, e = read_field(row, f, vctx, "Financials", row_key)
        vals[f] = v
        if e is not None:
            errs[f] = e

    if vals["gross_profit"] is None and errs.get("gross_profit") != STATUS_INVALID_INPUT:
        if errs.get("revenue") == STATUS_INVALID_INPUT or errs.get("cogs") == STATUS_INVALID_INPUT:
            errs["gross_profit"] = STATUS_INVALID_INPUT
        elif vals["revenue"] is not None and vals["cogs"] is not None:
            if vals["revenue"] < 0 or vals["cogs"] < 0:
                errs["gross_profit"] = STATUS_INVALID_INPUT
            else:
                vals["gross_profit"] = vals["revenue"] - vals["cogs"]
                errs.pop("gross_profit", None)
                notes["gross_profit"] = "Suy dẫn gross_profit = revenue - cogs"

    if vals["ebit"] is None and errs.get("ebit") != STATUS_INVALID_INPUT:
        if errs.get("profit_before_tax") == STATUS_INVALID_INPUT or errs.get("interest_expense") == STATUS_INVALID_INPUT:
            errs["ebit"] = STATUS_INVALID_INPUT
        elif vals["profit_before_tax"] is not None and vals["interest_expense"] is not None:
            if vals["interest_expense"] < 0:
                errs["ebit"] = STATUS_INVALID_INPUT
            else:
                vals["ebit"] = vals["profit_before_tax"] + vals["interest_expense"]
                errs.pop("ebit", None)
                notes["ebit"] = "Suy dẫn ebit = profit_before_tax + interest_expense"

    if vals["ebitda"] is None and errs.get("ebitda") != STATUS_INVALID_INPUT:
        if errs.get("ebit") == STATUS_INVALID_INPUT or errs.get("depreciation_amortization") == STATUS_INVALID_INPUT:
            errs["ebitda"] = STATUS_INVALID_INPUT
        elif vals["ebit"] is not None and vals["depreciation_amortization"] is not None:
            if vals["depreciation_amortization"] < 0:
                errs["ebitda"] = STATUS_INVALID_INPUT
            else:
                vals["ebitda"] = vals["ebit"] + vals["depreciation_amortization"]
                errs.pop("ebitda", None)
                notes["ebitda"] = "Suy dẫn ebitda = ebit + depreciation_amortization"

    if vals["total_debt"] is None and errs.get("total_debt") != STATUS_INVALID_INPUT:
        if errs.get("short_term_debt") == STATUS_INVALID_INPUT or errs.get("long_term_debt") == STATUS_INVALID_INPUT:
            errs["total_debt"] = STATUS_INVALID_INPUT
        elif vals["short_term_debt"] is not None and vals["long_term_debt"] is not None:
            if vals["short_term_debt"] < 0 or vals["long_term_debt"] < 0:
                errs["total_debt"] = STATUS_INVALID_INPUT
            else:
                vals["total_debt"] = vals["short_term_debt"] + vals["long_term_debt"]
                errs.pop("total_debt", None)
                notes["total_debt"] = "Suy dẫn total_debt = short_term_debt + long_term_debt"

    return vals, errs, notes


def _check_non_negative_inputs(
    vals: Dict[str, Optional[float]],
    errs: Dict[str, str],
    fields: Sequence[str],
) -> Tuple[Optional[str], Optional[str]]:
    for f in fields:
        if errs.get(f) == STATUS_INVALID_INPUT:
            return STATUS_INVALID_INPUT, f"Dữ liệu đầu vào không hợp lệ ở {f}"
        v = vals.get(f)
        if v is not None and v < 0:
            return STATUS_INVALID_INPUT, f"Giá trị âm bất thường ở {f} ({v:g})"
    for f in fields:
        if vals.get(f) is None:
            return STATUS_MISSING, f"Thiếu dữ liệu đầu vào: {f}"
    return None, None


def _check_any_invalid_input(errs: Dict[str, str], fields: Sequence[str]) -> Optional[str]:
    bad = [f for f in fields if errs.get(f) == STATUS_INVALID_INPUT]
    if bad:
        return f"Dữ liệu đầu vào không hợp lệ ở: {', '.join(bad)}"
    return None


def _check_market_price_date(
    row: pd.Series,
    year: int,
    *,
    require_price_date: bool = True,
) -> Tuple[Optional[str], Optional[str]]:
    """
    Kiểm tra ngày tham chiếu giá cổ phiếu theo market_ratios.md (Lỗi 1 & Lỗi 2):
      - Bắt buộc xác minh `price_date` theo mặc định -> thiếu trả `missing_input`.
      - Chặn `price_date` sau ngày kết thúc kỳ báo cáo (`period_end` hoặc 31/12/{year}) -> `not_comparable`.
      - Kiểm tra khớp ngày chốt cổ phiếu `shares_date`/`shares_as_of_date` nếu có.
    """
    p_ts, p_err = parse_date_strict(row.get("price_date") if "price_date" in row.index else None)
    if p_err == "invalid":
        return STATUS_INVALID_INPUT, f"price_date không hợp lệ: {row.get('price_date')!r}"
    if p_err == "missing":
        msg = "Thiếu price_date để xác minh ngày tham chiếu giá cổ phiếu theo market_ratios.md"
        return (STATUS_MISSING, msg) if require_price_date else (None, msg)

    warnings: List[str] = []
    pe_ts, pe_err = parse_date_strict(row.get("period_end") if "period_end" in row.index else None)
    if pe_err == "invalid":
        return STATUS_INVALID_INPUT, f"period_end không hợp lệ: {row.get('period_end')!r}"

    cutoff_ts = pe_ts if pe_ts is not None else pd.Timestamp(year=int(year), month=12, day=31)
    cutoff_label = f"period_end ({cutoff_ts.strftime('%Y-%m-%d')})" if pe_ts is not None else f"ngày chốt năm ({cutoff_ts.strftime('%Y-%m-%d')})"

    if p_ts is not None:
        # Lỗi 2: Giá đóng cửa không được sau ngày kết thúc kỳ báo cáo / ngày chốt năm
        if p_ts > cutoff_ts:
            return (
                STATUS_NOT_COMPARABLE,
                f"price_date ({p_ts.strftime('%Y-%m-%d')}) sau {cutoff_label}; vi phạm quy tắc ngày giá không sau ngày chốt kỳ",
            )
        gap_days = (cutoff_ts - p_ts).days
        if gap_days > 365:
            return (
                STATUS_NOT_COMPARABLE,
                f"price_date ({p_ts.strftime('%Y-%m-%d')}) cách {cutoff_label} quá 365 ngày ({gap_days} ngày)",
            )
        if gap_days > 120:
            warnings.append(
                f"price_date ({p_ts.strftime('%Y-%m-%d')}) trước {cutoff_label} {gap_days} ngày"
            )

    for scol in ("shares_date", "shares_as_of_date"):
        if scol in row.index and not is_blank(row.get(scol)):
            s_ts, s_err = parse_date_strict(row.get(scol))
            if s_err == "invalid":
                return STATUS_INVALID_INPUT, f"{scol} không hợp lệ: {row.get(scol)!r}"
            if s_ts is not None and p_ts is not None:
                sd_gap = abs((p_ts - s_ts).days)
                if sd_gap > 31:
                    return (
                        STATUS_NOT_COMPARABLE,
                        f"price_date ({p_ts.strftime('%Y-%m-%d')}) không khớp ngày chốt cổ phiếu {scol} ({s_ts.strftime('%Y-%m-%d')}, lệch {sd_gap} ngày)",
                    )

    return None, join_warnings(*warnings)


def _check_growth_comparability(
    *,
    curr_year: int,
    curr_row: pd.Series,
    curr_scope: str,
    curr_currency: str,
    curr_period_msg: Optional[str],
    other_year: int,
    other_row: pd.Series,
    other_key: str,
    vctx: ValidationContext,
    label: str,
) -> Tuple[Optional[str], Optional[str]]:
    """
    Kiểm tra đầy đủ điều kiện so sánh giữa hai năm cho cả YoY và CAGR (Lỗi 4):
      1. Phạm vi BCTC hợp lệ (consolidated / separate), không thiếu và không khác nhau.
      2. Đơn vị tiền tệ không thiếu và trùng khớp giữa hai năm.
      3. Cả hai năm đều là kỳ 12 tháng chuẩn (kiểm tra trực tiếp cả khi không qua validate_data.py).
      4. Nếu chưa chuẩn hóa đơn vị (`_unit_normalized` False), `unit` hai năm phải khớp nhau.
    """
    other_scope = "" if is_blank(other_row.get("statement_scope")) else str(other_row.get("statement_scope")).strip().lower()
    other_curr = "" if is_blank(other_row.get("currency")) else str(other_row.get("currency")).strip().upper()
    other_period_msg = vctx.has_non_annual_period_issue("Financials", other_key, other_row, year=other_year)

    # 1. Phạm vi BCTC
    if curr_scope and curr_scope not in VALID_SCOPES:
        return STATUS_INVALID_INPUT, f"statement_scope năm {curr_year} không hợp lệ ({curr_scope!r}); chỉ nhận consolidated/separate"
    if other_scope and other_scope not in VALID_SCOPES:
        return STATUS_INVALID_INPUT, f"statement_scope năm {other_year} không hợp lệ ({other_scope!r}); chỉ nhận consolidated/separate"
    if not curr_scope or not other_scope:
        return STATUS_NOT_COMPARABLE, f"Thiếu statement_scope ở năm {other_year} hoặc {curr_year}; không thể so sánh {label}"
    if curr_scope != other_scope:
        return STATUS_NOT_COMPARABLE, f"Khác phạm vi BCTC giữa {other_year} ({other_scope}) và {curr_year} ({curr_scope})"

    # 2. Đơn vị tiền tệ
    if not curr_currency or not other_curr:
        return STATUS_NOT_COMPARABLE, f"Thiếu đơn vị tiền tệ (currency) ở năm {other_year} hoặc {curr_year}; không thể so sánh {label}"
    if curr_currency != other_curr:
        return STATUS_NOT_COMPARABLE, f"Khác đồng tiền giữa {other_year} ({other_curr}) và {curr_year} ({curr_currency})"

    # 3. Độ dài kỳ báo cáo (chặn so sánh 6 tháng với 12 tháng)
    if curr_period_msg:
        return STATUS_NOT_COMPARABLE, f"Năm {curr_year}: {curr_period_msg}"
    if other_period_msg:
        return STATUS_NOT_COMPARABLE, f"Năm {other_year}: {other_period_msg}"

    # 4. Hệ số unit giữa 2 năm nếu chưa chuẩn hóa
    curr_norm = bool(curr_row.get("_unit_normalized", False)) if "_unit_normalized" in curr_row.index else False
    other_norm = bool(other_row.get("_unit_normalized", False)) if "_unit_normalized" in other_row.index else False
    if not curr_norm and not other_norm:
        u_curr, u_curr_err = parse_numeric_strict(curr_row.get("unit") if "unit" in curr_row.index else None)
        u_other, u_other_err = parse_numeric_strict(other_row.get("unit") if "unit" in other_row.index else None)
        if u_curr_err == "invalid" or u_other_err == "invalid":
            return STATUS_INVALID_INPUT, f"Đơn vị (unit) không hợp lệ ở năm {other_year} hoặc {curr_year}"
        if u_curr is not None and u_other is not None and u_curr != u_other:
            return STATUS_NOT_COMPARABLE, f"Khác hệ số đơn vị (unit) giữa {other_year} ({u_other:g}) và {curr_year} ({u_curr:g}) khi chưa chuẩn hóa"

    return None, None


# =============================================================================
# TÍNH CHỈ TIÊU ĐẶC THÙ NGÀNH VẬN TẢI (8 MÃ PHÂN KHÚC TRONG NHÓM 11)
# =============================================================================

def _format_transport_metric_name(
    base_metric: str,
    segment_id: str,
    include_segment_in_metric: bool,
) -> str:
    seg_clean = str(segment_id).strip()
    if not include_segment_in_metric or seg_clean.upper() in COMPANY_WIDE_SEGMENT_IDS:
        return base_metric
    return f"{base_metric}__{seg_clean}"


def _is_confirmed_container_segment(row: pd.Series) -> bool:
    if "is_container_fleet" in row.index and not is_blank(row.get("is_container_fleet")):
        v = str(row.get("is_container_fleet")).strip().lower()
        return v in {"true", "1", "yes"}
    seg_id = "" if is_blank(row.get("segment_id")) else str(row.get("segment_id")).strip().lower()
    seg_name = "" if is_blank(row.get("segment_name")) else str(row.get("segment_name")).strip().lower()
    combined = f"{seg_id} {seg_name}"
    return any(tok in combined for tok in ("container", "cont", "teu"))


def calculate_transport_ratios(
    transport_df: pd.DataFrame,
    *,
    vctx: ValidationContext,
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    target_years: Optional[Sequence[int]] = None,
    include_all_years: bool = False,
    include_segment_in_metric: bool = True,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
) -> List[Dict[str, Any]]:
    if transport_df is None or transport_df.empty:
        return []

    df_to, unit_errs = normalize_monetary_units(
        transport_df,
        TRANSPORT_MONETARY_COLUMNS,
        apply_unit_multiplier=apply_unit_multiplier,
    )

    results: List[Dict[str, Any]] = []
    seen_keys: Set[Tuple[str, int, str]] = set()
    target_year_set = resolve_target_years(target_years, include_all_years=include_all_years)

    for idx, row in df_to.iterrows():
        cid_raw = row.get("company_id")
        yr_raw = row.get("year")
        if is_blank(cid_raw) or is_blank(yr_raw):
            continue
        yr_f, yr_err = parse_numeric_strict(yr_raw)
        if yr_err is not None or yr_f is None or not float(yr_f).is_integer():
            continue
        cid = str(cid_raw).strip().upper()
        year = int(yr_f)
        if target_year_set is not None and year not in target_year_set:
            continue

        seg_id = "" if is_blank(row.get("segment_id")) else str(row.get("segment_id")).strip()
        key = (cid, year, seg_id)
        if key in seen_keys:
            raise ValueError(f"Trùng khóa phân khúc trong Transport_Operations: {key}")
        seen_keys.add(key)

        row_key = f"{cid}-{year}-{seg_id or 'NO_SEG'}"
        icb = row.get("industry_icb_l3")
        src = row.get("source")
        scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()
        currency = "VND" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()

        money_scale, scale_err = get_row_money_scale_to_vnd(row, money_unit_to_vnd)
        if idx in unit_errs:
            money_scale, scale_err = None, unit_errs[idx]

        fx_rate, fx_err = resolve_fx_rate_to_vnd(row, currency, year, fx_rates_to_vnd)

        def rf(col: str) -> Tuple[Optional[float], Optional[str]]:
            return read_field(row, col, vctx, "Transport_Operations", row_key)

        def emit(base_metric: str, val: Optional[float], unit: str, status: str, warn: Optional[str]) -> None:
            m_name = _format_transport_metric_name(base_metric, seg_id, include_segment_in_metric)
            extra_warn = vctx.metric_warnings("Transport_Operations", row_key, base_metric, cid)
            elig = is_benchmark_eligible(
                status=status,
                scope=scope or "consolidated",
                metric=base_metric,
                unit=unit,
                currency=currency,
                has_period_issue=False,
            ) and (scope in VALID_SCOPES or is_blank(row.get("statement_scope")))
            trace_src = build_traceable_source(
                src,
                scope=scope,
                method="segment_ops",
                proxy="none",
                benchmark_eligible=elig if scope in VALID_SCOPES else False,
            )
            results.append(
                make_result_row(
                    company_id=cid,
                    year=year,
                    industry_icb_l3=icb,
                    metric=m_name,
                    value=val,
                    unit=unit,
                    status=status,
                    warning=join_warnings(warn, extra_warn),
                    source=trace_src,
                )
            )

        seg_rev, seg_rev_err = rf("segment_revenue")
        seg_prof, seg_prof_err = rf("segment_profit")
        fuel_exp, fuel_err = rf("fuel_expense")
        port_tp, port_tp_err = rf("port_throughput_teu")
        port_cap, port_cap_err = rf("port_capacity_teu")
        ship_teu, ship_teu_err = rf("shipping_volume_teu")
        cargo_ton, cargo_ton_err = rf("cargo_volume_ton")
        vessels, vessels_err = rf("fleet_vessels")
        dwt, dwt_err = rf("fleet_capacity_dwt")
        teu_cap, teu_cap_err = rf("fleet_capacity_teu")

        def revenue_in_vnd() -> Tuple[Optional[float], Optional[str], Optional[str]]:
            if seg_rev_err == STATUS_INVALID_INPUT:
                return None, STATUS_INVALID_INPUT, "segment_revenue không hợp lệ"
            if seg_rev is None:
                return None, STATUS_MISSING, "Thiếu segment_revenue"
            if seg_rev < 0:
                return None, STATUS_INVALID_INPUT, f"segment_revenue âm bất thường ({seg_rev:g})"
            if scale_err is not None or money_scale is None:
                return None, scale_err or STATUS_MISSING, "Thiếu hoặc sai đơn vị (unit) cho segment_revenue"
            if currency != "VND":
                if fx_err == "invalid":
                    return None, STATUS_INVALID_INPUT, f"Tỷ giá quy đổi {currency}->VND không hợp lệ"
                if fx_rate is None:
                    return None, STATUS_NOT_COMPARABLE, f"segment_revenue bằng {currency} thiếu tỷ giá xác minh sang VND"
                return seg_rev * money_scale * fx_rate, None, f"Đã quy đổi từ {currency} sang VND"
            return seg_rev * money_scale, None, None

        if port_tp is not None or port_cap is not None or port_tp_err == STATUS_INVALID_INPUT or port_cap_err == STATUS_INVALID_INPUT:
            if port_tp_err == STATUS_INVALID_INPUT or port_cap_err == STATUS_INVALID_INPUT:
                emit("port_utilization", None, "ratio", STATUS_INVALID_INPUT, "Dữ liệu sản lượng/công suất cảng không hợp lệ")
            elif (port_tp is not None and port_tp < 0) or (port_cap is not None and port_cap < 0):
                emit("port_utilization", None, "ratio", STATUS_INVALID_INPUT, "Sản lượng hoặc công suất cảng âm bất thường")
            else:
                v, st, w = safe_divide(port_tp, port_cap, require_positive_denom=True, allow_negative_num=False,
                                       num_name="port_throughput_teu", denom_name="port_capacity_teu")
                emit("port_utilization", v, "ratio", st, w)

        if port_tp is not None or port_tp_err == STATUS_INVALID_INPUT:
            rev_vnd, rev_st, rev_w = revenue_in_vnd()
            if rev_st is not None:
                emit("port_revenue_per_teu", None, "VND/TEU", rev_st, rev_w)
            elif port_tp_err == STATUS_INVALID_INPUT or (port_tp is not None and port_tp < 0):
                emit("port_revenue_per_teu", None, "VND/TEU", STATUS_INVALID_INPUT, "port_throughput_teu âm hoặc không hợp lệ")
            else:
                v, st, w = safe_divide(rev_vnd, port_tp, require_positive_denom=True, allow_negative_num=False,
                                       num_name="segment_revenue", denom_name="port_throughput_teu")
                emit("port_revenue_per_teu", v, "VND/TEU", st, join_warnings(rev_w, w))

        if seg_prof is not None or seg_prof_err == STATUS_INVALID_INPUT:
            if seg_prof_err == STATUS_INVALID_INPUT or seg_rev_err == STATUS_INVALID_INPUT:
                emit("segment_margin", None, "ratio", STATUS_INVALID_INPUT, "segment_profit hoặc segment_revenue không hợp lệ")
            elif seg_rev is not None and seg_rev < 0:
                emit("segment_margin", None, "ratio", STATUS_INVALID_INPUT, f"segment_revenue âm bất thường ({seg_rev:g})")
            else:
                v, st, w = safe_divide(seg_prof, seg_rev, require_positive_denom=True, allow_negative_num=True,
                                       num_name="segment_profit", denom_name="segment_revenue")
                emit("segment_margin", v, "ratio", st, w)

        if ship_teu is not None or ship_teu_err == STATUS_INVALID_INPUT:
            rev_vnd, rev_st, rev_w = revenue_in_vnd()
            if rev_st is not None:
                emit("shipping_revenue_per_teu", None, "VND/TEU", rev_st, rev_w)
            elif ship_teu_err == STATUS_INVALID_INPUT or (ship_teu is not None and ship_teu < 0):
                emit("shipping_revenue_per_teu", None, "VND/TEU", STATUS_INVALID_INPUT, "shipping_volume_teu âm hoặc không hợp lệ")
            else:
                v, st, w = safe_divide(rev_vnd, ship_teu, require_positive_denom=True, allow_negative_num=False,
                                       num_name="segment_revenue", denom_name="shipping_volume_teu")
                emit("shipping_revenue_per_teu", v, "VND/TEU", st, join_warnings(rev_w, w))

        if fuel_exp is not None or fuel_err == STATUS_INVALID_INPUT:
            if fuel_err == STATUS_INVALID_INPUT or seg_rev_err == STATUS_INVALID_INPUT:
                emit("fuel_cost_ratio", None, "ratio", STATUS_INVALID_INPUT, "fuel_expense hoặc segment_revenue không hợp lệ")
            elif (fuel_exp is not None and fuel_exp < 0) or (seg_rev is not None and seg_rev < 0):
                emit("fuel_cost_ratio", None, "ratio", STATUS_INVALID_INPUT, "fuel_expense hoặc segment_revenue âm bất thường")
            else:
                v, st, w = safe_divide(fuel_exp, seg_rev, require_positive_denom=True, allow_negative_num=False,
                                       num_name="fuel_expense", denom_name="segment_revenue")
                emit("fuel_cost_ratio", v, "ratio", st, w)

        if dwt is not None or dwt_err == STATUS_INVALID_INPUT:
            if dwt_err == STATUS_INVALID_INPUT or vessels_err == STATUS_INVALID_INPUT:
                emit("fleet_dwt_per_vessel", None, "DWT/vessel", STATUS_INVALID_INPUT, "fleet_capacity_dwt hoặc fleet_vessels không hợp lệ")
            elif (dwt is not None and dwt < 0) or (vessels is not None and vessels < 0):
                emit("fleet_dwt_per_vessel", None, "DWT/vessel", STATUS_INVALID_INPUT, "fleet_capacity_dwt hoặc fleet_vessels âm bất thường")
            else:
                v, st, w = safe_divide(dwt, vessels, require_positive_denom=True, allow_negative_num=False,
                                       num_name="fleet_capacity_dwt", denom_name="fleet_vessels")
                emit("fleet_dwt_per_vessel", v, "DWT/vessel", st, w)

        if teu_cap is not None or teu_cap_err == STATUS_INVALID_INPUT:
            if not _is_confirmed_container_segment(row):
                emit("fleet_teu_per_vessel", None, "TEU/vessel", STATUS_NOT_APPLICABLE,
                     "Chưa xác nhận đội tàu chuyên container cùng phạm vi; không tính fleet_teu_per_vessel")
            elif teu_cap_err == STATUS_INVALID_INPUT or vessels_err == STATUS_INVALID_INPUT:
                emit("fleet_teu_per_vessel", None, "TEU/vessel", STATUS_INVALID_INPUT, "fleet_capacity_teu hoặc fleet_vessels không hợp lệ")
            elif (teu_cap is not None and teu_cap < 0) or (vessels is not None and vessels < 0):
                emit("fleet_teu_per_vessel", None, "TEU/vessel", STATUS_INVALID_INPUT, "fleet_capacity_teu hoặc fleet_vessels âm bất thường")
            else:
                v, st, w = safe_divide(teu_cap, vessels, require_positive_denom=True, allow_negative_num=False,
                                       num_name="fleet_capacity_teu", denom_name="fleet_vessels")
                emit("fleet_teu_per_vessel", v, "TEU/vessel", st, w)

        if cargo_ton is not None or cargo_ton_err == STATUS_INVALID_INPUT:
            rev_vnd, rev_st, rev_w = revenue_in_vnd()
            if rev_st is not None:
                emit("revenue_per_ton", None, "VND/ton", rev_st, rev_w)
            elif cargo_ton_err == STATUS_INVALID_INPUT or (cargo_ton is not None and cargo_ton < 0):
                emit("revenue_per_ton", None, "VND/ton", STATUS_INVALID_INPUT, "cargo_volume_ton âm hoặc không hợp lệ")
            else:
                v, st, w = safe_divide(rev_vnd, cargo_ton, require_positive_denom=True, allow_negative_num=False,
                                       num_name="segment_revenue", denom_name="cargo_volume_ton")
                emit("revenue_per_ton", v, "VND/ton", st, join_warnings(rev_w, w))

    return results


# =============================================================================
# HÀM CHÍNH: TÍNH 51 MÃ CHỈ TIÊU TÀI CHÍNH
# =============================================================================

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
    cagr_base_year: Optional[int] = None,
    cagr_end_year: Optional[int] = None,
    include_segment_in_metric: bool = True,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
    require_price_date: bool = True,
) -> pd.DataFrame:
    """
    Tính 51 mã chỉ tiêu chuẩn (Nhóm 1, 2, 3, 4, 5, 7, 9, 11) và trả về DataFrame
    đúng schema 15 cột `Ratio_Results`.
    - Mặc định giới hạn xuất giai đoạn chính thức 2021–2025 (2020 chỉ hỗ trợ tính YoY 2021).
    - Bắt buộc xác minh `price_date` theo mặc định (`require_price_date=True`).
    """
    fin_df, to_df, vctx = extract_validation_inputs(
        financials_df, transport_df, validation_result, validation_issues
    )

    if fin_df.empty:
        return pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    fin_df, unit_errs = normalize_monetary_units(
        fin_df, FINANCIAL_MONETARY_COLUMNS, apply_unit_multiplier=apply_unit_multiplier
    )

    company_year_rows: Dict[str, Dict[int, Tuple[int, pd.Series]]] = {}
    for idx, row in fin_df.iterrows():
        cid_raw = row.get("company_id")
        yr_raw = row.get("year")
        if is_blank(cid_raw) or is_blank(yr_raw):
            raise ValueError(f"Dòng {idx} trong Financials thiếu khóa company_id hoặc year.")
        yr_f, yr_err = parse_numeric_strict(yr_raw)
        if yr_err is not None or yr_f is None or not float(yr_f).is_integer():
            raise ValueError(f"Dòng {idx} trong Financials có year không hợp lệ: {yr_raw!r}")
        cid = str(cid_raw).strip().upper()
        year = int(yr_f)
        if year in company_year_rows.setdefault(cid, {}):
            raise ValueError(f"Trùng khóa (company_id, year) trong Financials: ({cid}, {year})")
        company_year_rows[cid][year] = (idx, row)

    target_year_set = resolve_target_years(target_years, include_all_years=include_all_years)
    rows_out: List[Dict[str, Any]] = []

    for cid, year_map in company_year_rows.items():
        sorted_years = sorted(year_map.keys())
        analysis_years = [y for y in sorted_years if (target_year_set is None or y in target_year_set)]
        if not analysis_years:
            continue

        eff_cagr_end = int(cagr_end_year) if cagr_end_year is not None else max(analysis_years)
        if cagr_base_year is not None:
            eff_cagr_base: Optional[int] = int(cagr_base_year)
        else:
            cand_bases = [y for y in analysis_years if y < eff_cagr_end]
            eff_cagr_base = min(cand_bases) if cand_bases else None

        for year in analysis_years:
            idx, row = year_map[year]
            row_key = f"{cid}-{year}"
            icb = row.get("industry_icb_l3")
            src = row.get("source")
            currency = "" if is_blank(row.get("currency")) else str(row.get("currency")).strip().upper()
            money_unit_label = currency if currency else "money"
            scope = "" if is_blank(row.get("statement_scope")) else str(row.get("statement_scope")).strip().lower()

            vals, errs, derived_notes = derive_intermediate_fields(row, vctx, row_key)
            period_issue_msg = vctx.has_non_annual_period_issue("Financials", row_key, row, year=year)
            row_codes = vctx.get_row_issue_codes("Financials", row_key, cid)
            missing_scope_warn = (
                "Thiếu statement_scope; chưa xác nhận phạm vi BCTC"
                if (not scope or "MISSING_SCOPE" in row_codes)
                else (f"statement_scope không hợp lệ ({scope!r})" if scope not in VALID_SCOPES else None)
            )

            unit_block_status: Optional[str] = unit_errs.get(idx)
            if unit_block_status is None:
                if "INVALID_UNIT" in row_codes:
                    unit_block_status = STATUS_INVALID_INPUT
                elif "MISSING_UNIT" in row_codes:
                    unit_block_status = STATUS_MISSING

            def emit(
                metric: str,
                val: Optional[float],
                unit: str,
                status: str,
                warn: Optional[str] = None,
                *,
                method: str = "direct",
                proxy: Optional[str] = None,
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

                if missing_scope_warn and final_status == STATUS_OK:
                    final_warn = join_warnings(final_warn, missing_scope_warn)

                proxy_tag = proxy
                if proxy_tag is None:
                    if metric in PROXY_METRICS:
                        proxy_tag = "proxy"
                    elif metric in CREDIT_DIRECT_METRICS:
                        proxy_tag = "credit_direct"
                    else:
                        proxy_tag = "none"

                elig = is_benchmark_eligible(
                    status=final_status,
                    scope=scope,
                    metric=metric,
                    unit=unit,
                    currency=currency,
                    has_period_issue=bool(period_issue_msg),
                )
                trace_src = build_traceable_source(
                    src,
                    scope=scope,
                    method=method,
                    proxy=proxy_tag,
                    benchmark_eligible=elig,
                )

                rows_out.append(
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

            inv_applicable = True
            if "inventory_applicable" in row.index and not is_blank(row.get("inventory_applicable")):
                inv_applicable = str(row.get("inventory_applicable")).strip().lower() not in {"false", "0", "no"}

            if _check_any_invalid_input(errs, ("assets_begin", "assets_end")):
                avg_assets, avg_assets_st, avg_assets_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("assets_begin", "assets_end"))
            else:
                avg_assets, avg_assets_st, avg_assets_w = compute_average(
                    vals["assets_begin"], vals["assets_end"], field_label="tài sản", allow_negative_components=False
                )

            if _check_any_invalid_input(errs, ("equity_begin", "equity_end")):
                avg_eq, avg_eq_st, avg_eq_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("equity_begin", "equity_end"))
            else:
                avg_eq, avg_eq_st, avg_eq_w = compute_average(
                    vals["equity_begin"], vals["equity_end"], field_label="VCSH", allow_negative_components=True, check_sign_flip=True
                )

            if _check_any_invalid_input(errs, ("equity_parent_begin", "equity_parent_end")):
                avg_eq_p, avg_eq_p_st, avg_eq_p_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("equity_parent_begin", "equity_parent_end"))
            else:
                avg_eq_p, avg_eq_p_st, avg_eq_p_w = compute_average(
                    vals["equity_parent_begin"], vals["equity_parent_end"], field_label="VCSH công ty mẹ", allow_negative_components=True, check_sign_flip=True
                )

            if _check_any_invalid_input(errs, ("net_ppe_begin", "net_ppe_end")):
                avg_ppe, avg_ppe_st, avg_ppe_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("net_ppe_begin", "net_ppe_end"))
            else:
                avg_ppe, avg_ppe_st, avg_ppe_w = compute_average(
                    vals["net_ppe_begin"], vals["net_ppe_end"], field_label="TSCĐ thuần", allow_negative_components=False
                )

            if not inv_applicable:
                avg_inv, avg_inv_st, avg_inv_w = None, STATUS_NOT_APPLICABLE, "Doanh nghiệp không áp dụng hàng tồn kho"
            elif _check_any_invalid_input(errs, ("inventory_begin", "inventory_end")):
                avg_inv, avg_inv_st, avg_inv_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("inventory_begin", "inventory_end"))
            else:
                avg_inv, avg_inv_st, avg_inv_w = compute_average(
                    vals["inventory_begin"], vals["inventory_end"], field_label="hàng tồn kho", allow_negative_components=False
                )

            if _check_any_invalid_input(errs, ("receivables_begin", "receivables_end")):
                avg_rec, avg_rec_st, avg_rec_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("receivables_begin", "receivables_end"))
            else:
                avg_rec, avg_rec_st, avg_rec_w = compute_average(
                    vals["receivables_begin"], vals["receivables_end"], field_label="phải thu", allow_negative_components=False
                )

            if _check_any_invalid_input(errs, ("payables_begin", "payables_end")):
                avg_pay, avg_pay_st, avg_pay_w = None, STATUS_INVALID_INPUT, _check_any_invalid_input(errs, ("payables_begin", "payables_end"))
            else:
                avg_pay, avg_pay_st, avg_pay_w = compute_average(
                    vals["payables_begin"], vals["payables_end"], field_label="phải trả", allow_negative_components=False
                )

            rev_bad = _check_any_invalid_input(errs, ("revenue",))
            rev_neg = (vals["revenue"] is not None and vals["revenue"] < 0)
            cogs_bad = _check_any_invalid_input(errs, ("cogs",))
            cogs_neg = (vals["cogs"] is not None and vals["cogs"] < 0)

            # -----------------------------------------------------------------
            # NHÓM 1: KHẢ NĂNG SINH LỜI (7 mã)
            # -----------------------------------------------------------------
            for m_name, num_key in (
                ("gross_margin", "gross_profit"),
                ("ebit_margin", "ebit"),
                ("ebitda_margin", "ebitda"),
                ("ROS", "net_income"),
            ):
                m_method = "derived" if num_key in derived_notes else "direct"
                bad = _check_any_invalid_input(errs, (num_key, "revenue"))
                if bad:
                    emit(m_name, None, "ratio", STATUS_INVALID_INPUT, bad, method=m_method)
                elif rev_neg:
                    emit(m_name, None, "ratio", STATUS_INVALID_INPUT, f"revenue âm bất thường ({vals['revenue']:g})", method=m_method)
                else:
                    v, st, w = safe_divide(vals[num_key], vals["revenue"], require_positive_denom=True,
                                           allow_negative_num=True, num_name=num_key, denom_name="revenue")
                    emit(m_name, v, "ratio", st, join_warnings(derived_notes.get(num_key), w), method=m_method)

            if errs.get("net_income") == STATUS_INVALID_INPUT:
                emit("ROA", None, "ratio", STATUS_INVALID_INPUT, "net_income không hợp lệ", method="avg_balance")
            elif avg_assets_st != STATUS_OK:
                emit("ROA", None, "ratio", avg_assets_st, avg_assets_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["net_income"], avg_assets, require_positive_denom=True,
                                       allow_negative_num=True, num_name="net_income", denom_name="avg_assets")
                emit("ROA", v, "ratio", st, w, method="avg_balance")

            if errs.get("net_income") == STATUS_INVALID_INPUT:
                emit("ROE", None, "ratio", STATUS_INVALID_INPUT, "net_income không hợp lệ", method="avg_balance")
            elif avg_eq_st != STATUS_OK:
                emit("ROE", None, "ratio", avg_eq_st, avg_eq_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["net_income"], avg_eq, require_positive_denom=True,
                                       allow_negative_num=True, num_name="net_income", denom_name="avg_equity")
                emit("ROE", v, "ratio", st, w, method="avg_balance")

            if scope == "separate" and vals["net_income_parent"] is None and vals["equity_parent_end"] is None:
                emit("ROE_PARENT", None, "ratio", STATUS_NOT_APPLICABLE, "BCTC riêng (separate) không áp dụng ROE_PARENT", method="avg_balance")
            elif errs.get("net_income_parent") == STATUS_INVALID_INPUT:
                emit("ROE_PARENT", None, "ratio", STATUS_INVALID_INPUT, "net_income_parent không hợp lệ", method="avg_balance")
            elif avg_eq_p_st != STATUS_OK:
                emit("ROE_PARENT", None, "ratio", avg_eq_p_st, avg_eq_p_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["net_income_parent"], avg_eq_p, require_positive_denom=True,
                                       allow_negative_num=True, num_name="net_income_parent", denom_name="avg_equity_parent")
                emit("ROE_PARENT", v, "ratio", st, w, method="avg_balance")

            # -----------------------------------------------------------------
            # NHÓM 2: KHẢ NĂNG THANH TOÁN (4 mã)
            # -----------------------------------------------------------------
            st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("current_assets", "current_liabilities"))
            if st_chk is not None:
                emit("current_ratio", None, "times", st_chk, w_chk, method="end_balance")
            else:
                v, st, w = safe_divide(vals["current_assets"], vals["current_liabilities"],
                                       require_positive_denom=True, allow_negative_num=False,
                                       num_name="current_assets", denom_name="current_liabilities")
                emit("current_ratio", v, "times", st, w, method="end_balance")

            if _check_any_invalid_input(errs, ("current_assets", "inventory_end", "current_liabilities")):
                emit("quick_ratio", None, "times", STATUS_INVALID_INPUT,
                     _check_any_invalid_input(errs, ("current_assets", "inventory_end", "current_liabilities")), method="end_balance")
            elif any(vals[k] is not None and vals[k] < 0 for k in ("current_assets", "inventory_end", "current_liabilities")):
                emit("quick_ratio", None, "times", STATUS_INVALID_INPUT, "current_assets, inventory_end hoặc current_liabilities âm bất thường", method="end_balance")
            elif vals["current_assets"] is None or vals["current_liabilities"] is None or (vals["inventory_end"] is None and inv_applicable):
                emit("quick_ratio", None, "times", STATUS_MISSING, "Thiếu dữ liệu đầu vào tính quick_ratio", method="end_balance")
            else:
                inv_used = 0.0 if (vals["inventory_end"] is None and not inv_applicable) else float(vals["inventory_end"])
                if inv_used > float(vals["current_assets"]):
                    emit("quick_ratio", None, "times", STATUS_INVALID_INPUT,
                         f"inventory_end ({inv_used:g}) > current_assets ({vals['current_assets']:g})", method="end_balance")
                else:
                    v, st, w = safe_divide(float(vals["current_assets"]) - inv_used, vals["current_liabilities"],
                                           require_positive_denom=True, allow_negative_num=False,
                                           num_name="quick_assets", denom_name="current_liabilities")
                    emit("quick_ratio", v, "times", st, w, method="end_balance", proxy="proxy_broad")

            st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("cash", "current_liabilities"))
            if st_chk is not None:
                emit("cash_ratio", None, "times", st_chk, w_chk, method="end_balance")
            else:
                v, st, w = safe_divide(vals["cash"], vals["current_liabilities"],
                                       require_positive_denom=True, allow_negative_num=False,
                                       num_name="cash", denom_name="current_liabilities")
                emit("cash_ratio", v, "times", st, w, method="end_balance")

            if unit_block_status is not None:
                emit("working_capital", None, money_unit_label, unit_block_status, "Thiếu hoặc sai đơn vị (unit) cho working_capital", method="end_balance")
            else:
                st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("current_assets", "current_liabilities"))
                if st_chk is not None:
                    emit("working_capital", None, money_unit_label, st_chk, w_chk, method="end_balance")
                else:
                    emit("working_capital", float(vals["current_assets"]) - float(vals["current_liabilities"]),
                         money_unit_label, STATUS_OK, None, method="end_balance")

            # -----------------------------------------------------------------
            # NHÓM 3: HIỆU QUẢ HOẠT ĐỘNG (5 mã)
            # -----------------------------------------------------------------
            if rev_bad or rev_neg:
                emit("ATO", None, "times", STATUS_INVALID_INPUT, rev_bad or f"revenue âm bất thường ({vals['revenue']:g})", method="avg_balance")
            elif avg_assets_st != STATUS_OK:
                emit("ATO", None, "times", avg_assets_st, avg_assets_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["revenue"], avg_assets, require_positive_denom=True,
                                       allow_negative_num=False, num_name="revenue", denom_name="avg_assets")
                emit("ATO", v, "times", st, w, method="avg_balance")

            if rev_bad or rev_neg:
                emit("fixed_asset_turnover", None, "times", STATUS_INVALID_INPUT, rev_bad or f"revenue âm bất thường ({vals['revenue']:g})", method="avg_balance")
            elif avg_ppe_st != STATUS_OK:
                emit("fixed_asset_turnover", None, "times", avg_ppe_st, avg_ppe_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["revenue"], avg_ppe, require_positive_denom=True,
                                       allow_negative_num=False, num_name="revenue", denom_name="avg_net_ppe")
                emit("fixed_asset_turnover", v, "times", st, w, method="avg_balance")

            if avg_inv_st == STATUS_NOT_APPLICABLE:
                emit("inventory_turnover", None, "times", STATUS_NOT_APPLICABLE, avg_inv_w, method="avg_balance")
            elif cogs_bad or cogs_neg:
                emit("inventory_turnover", None, "times", STATUS_INVALID_INPUT, cogs_bad or f"cogs âm bất thường ({vals['cogs']:g})", method="avg_balance")
            elif avg_inv_st != STATUS_OK:
                emit("inventory_turnover", None, "times", avg_inv_st, avg_inv_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["cogs"], avg_inv, require_positive_denom=True,
                                       allow_negative_num=False, num_name="cogs", denom_name="avg_inventory")
                emit("inventory_turnover", v, "times", st, w, method="avg_balance")

            if rev_bad or rev_neg:
                emit("receivables_turnover", None, "times", STATUS_INVALID_INPUT, rev_bad or f"revenue âm bất thường ({vals['revenue']:g})", method="avg_balance")
            elif avg_rec_st != STATUS_OK:
                emit("receivables_turnover", None, "times", avg_rec_st, avg_rec_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["revenue"], avg_rec, require_positive_denom=True,
                                       allow_negative_num=False, num_name="revenue", denom_name="avg_receivables")
                emit("receivables_turnover", v, "times", st, w, method="avg_balance")

            if cogs_bad or cogs_neg:
                emit("payables_turnover", None, "times", STATUS_INVALID_INPUT, cogs_bad or f"cogs âm bất thường ({vals['cogs']:g})", method="avg_balance")
            elif avg_pay_st != STATUS_OK:
                emit("payables_turnover", None, "times", avg_pay_st, avg_pay_w, method="avg_balance")
            else:
                v, st, w = safe_divide(vals["cogs"], avg_pay, require_positive_denom=True,
                                       allow_negative_num=False, num_name="cogs", denom_name="avg_payables")
                emit("payables_turnover", v, "times", st, w, method="avg_balance")

            # -----------------------------------------------------------------
            # NHÓM 4: CƠ CẤU VỐN & KHẢ NĂNG TRẢ NỢ (7 mã)
            # -----------------------------------------------------------------
            st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("total_liabilities", "assets_end"))
            if st_chk is not None:
                emit("liabilities_to_assets", None, "ratio", st_chk, w_chk, method="end_balance")
            else:
                v, st, w = safe_divide(vals["total_liabilities"], vals["assets_end"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="total_liabilities", denom_name="assets_end")
                emit("liabilities_to_assets", v, "ratio", st, w, method="end_balance")

            bad_le = _check_any_invalid_input(errs, ("total_liabilities", "equity_end"))
            if bad_le:
                emit("liabilities_to_equity", None, "times", STATUS_INVALID_INPUT, bad_le, method="end_balance")
            elif vals["total_liabilities"] is not None and vals["total_liabilities"] < 0:
                emit("liabilities_to_equity", None, "times", STATUS_INVALID_INPUT, "total_liabilities âm bất thường", method="end_balance")
            else:
                v, st, w = safe_divide(vals["total_liabilities"], vals["equity_end"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="total_liabilities", denom_name="equity_end")
                emit("liabilities_to_equity", v, "times", st, w, method="end_balance")

            td_method = "derived" if "total_debt" in derived_notes else "end_balance"
            st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("total_debt", "assets_end"))
            if st_chk is not None:
                emit("debt_to_assets", None, "ratio", st_chk, w_chk, method=td_method)
            else:
                v, st, w = safe_divide(vals["total_debt"], vals["assets_end"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="total_debt", denom_name="assets_end")
                emit("debt_to_assets", v, "ratio", st, join_warnings(derived_notes.get("total_debt"), w), method=td_method)

            bad_de = _check_any_invalid_input(errs, ("total_debt", "equity_end"))
            if bad_de:
                emit("debt_to_equity", None, "times", STATUS_INVALID_INPUT, bad_de, method=td_method)
            elif vals["total_debt"] is not None and vals["total_debt"] < 0:
                emit("debt_to_equity", None, "times", STATUS_INVALID_INPUT, "total_debt âm bất thường", method=td_method)
            else:
                v, st, w = safe_divide(vals["total_debt"], vals["equity_end"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="total_debt", denom_name="equity_end")
                emit("debt_to_equity", v, "times", st, join_warnings(derived_notes.get("total_debt"), w), method=td_method)

            ic_method = "derived" if "ebit" in derived_notes else "direct"
            bad_ic = _check_any_invalid_input(errs, ("ebit", "interest_expense"))
            if bad_ic:
                emit("interest_coverage", None, "times", STATUS_INVALID_INPUT, bad_ic, method=ic_method)
            elif vals["interest_expense"] is not None and vals["interest_expense"] < 0:
                emit("interest_coverage", None, "times", STATUS_INVALID_INPUT, "interest_expense âm bất thường", method=ic_method)
            else:
                v, st, w = safe_divide(vals["ebit"], vals["interest_expense"], require_positive_denom=True,
                                       allow_negative_num=True, num_name="ebit", denom_name="interest_expense")
                emit("interest_coverage", v, "times", st, join_warnings(derived_notes.get("ebit"), w), method=ic_method)

            net_debt_val: Optional[float] = None
            net_debt_st = STATUS_OK
            net_debt_w: Optional[str] = None
            st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("total_debt", "cash"))
            if unit_block_status is not None:
                net_debt_st, net_debt_w = unit_block_status, "Thiếu hoặc sai đơn vị (unit) cho net_debt"
            elif st_chk is not None:
                net_debt_st, net_debt_w = st_chk, w_chk
            else:
                net_debt_val = float(vals["total_debt"]) - float(vals["cash"])
                net_debt_w = derived_notes.get("total_debt")
            emit("net_debt", net_debt_val, money_unit_label, net_debt_st, net_debt_w, method=td_method)

            nde_method = "derived" if ("ebitda" in derived_notes or "total_debt" in derived_notes) else "direct"
            if errs.get("ebitda") == STATUS_INVALID_INPUT:
                emit("net_debt_to_ebitda", None, "times", STATUS_INVALID_INPUT, "ebitda không hợp lệ", method=nde_method)
            elif net_debt_st != STATUS_OK:
                emit("net_debt_to_ebitda", None, "times", net_debt_st, net_debt_w, method=nde_method)
            else:
                v, st, w = safe_divide(net_debt_val, vals["ebitda"], require_positive_denom=True,
                                       allow_negative_num=True, num_name="net_debt", denom_name="ebitda")
                emit("net_debt_to_ebitda", v, "times", st, join_warnings(derived_notes.get("ebitda"), w), method=nde_method)

            # -----------------------------------------------------------------
            # NHÓM 5: TĂNG TRƯỞNG (6 mã — Lỗi 4: kiểm tra đầy đủ cho cả YoY & CAGR)
            # -----------------------------------------------------------------
            prev_entry = year_map.get(year - 1)

            def compute_yoy(metric: str, col: str, non_negative_col: bool = False) -> None:
                if prev_entry is None:
                    emit(metric, None, "ratio", STATUS_MISSING, f"Thiếu dữ liệu năm liền trước ({year - 1})", method="yoy")
                    return
                _, prev_row = prev_entry
                prev_key = f"{cid}-{year - 1}"

                comp_st, comp_w = _check_growth_comparability(
                    curr_year=year,
                    curr_row=row,
                    curr_scope=scope,
                    curr_currency=currency,
                    curr_period_msg=period_issue_msg,
                    other_year=year - 1,
                    other_row=prev_row,
                    other_key=prev_key,
                    vctx=vctx,
                    label="YoY",
                )
                if comp_st is not None:
                    emit(metric, None, "ratio", comp_st, comp_w, method="yoy")
                    return

                curr_val = vals.get(col)
                curr_err = errs.get(col)
                prev_val, prev_err = read_field(prev_row, col, vctx, "Financials", prev_key)

                if curr_err == STATUS_INVALID_INPUT or prev_err == STATUS_INVALID_INPUT:
                    emit(metric, None, "ratio", STATUS_INVALID_INPUT, f"Giá trị {col} không hợp lệ ở năm {year - 1} hoặc {year}", method="yoy")
                    return
                if curr_val is None or prev_val is None:
                    emit(metric, None, "ratio", STATUS_MISSING, f"Thiếu {col} ở năm {year - 1} hoặc {year}", method="yoy")
                    return
                if non_negative_col and (curr_val < 0 or prev_val < 0):
                    emit(metric, None, "ratio", STATUS_INVALID_INPUT,
                         f"{col} âm bất thường (prev={prev_val:g}, curr={curr_val:g})", method="yoy")
                    return
                if prev_val == 0:
                    emit(metric, None, "ratio", STATUS_ZERO_DENOM, f"{col} năm {year - 1} bằng 0", method="yoy")
                    return
                if prev_val < 0:
                    abs_diff = curr_val - prev_val
                    sign_str = f"+{abs_diff:g}" if abs_diff >= 0 else f"{abs_diff:g}"
                    emit(metric, None, "ratio", STATUS_INVALID_DENOM,
                         f"Kỳ gốc {col} ({year - 1}) âm ({prev_val:g}); chênh lệch tuyệt đối = {sign_str}", method="yoy")
                    return

                emit(metric, (curr_val - prev_val) / prev_val, "ratio", STATUS_OK, None, method="yoy")

            compute_yoy("revenue_growth", "revenue", non_negative_col=True)
            compute_yoy("net_income_growth", "net_income", non_negative_col=False)
            compute_yoy("asset_growth", "assets_end", non_negative_col=True)
            compute_yoy("equity_growth", "equity_end", non_negative_col=False)
            compute_yoy("ocf_growth", "operating_cash_flow", non_negative_col=False)

            if year == eff_cagr_end:
                if eff_cagr_base is None or eff_cagr_base not in year_map or eff_cagr_base >= eff_cagr_end:
                    emit("revenue_cagr", None, "ratio", STATUS_MISSING, "Không đủ năm gốc hợp lệ để tính revenue_cagr", method="cagr")
                else:
                    _, base_row = year_map[eff_cagr_base]
                    base_key = f"{cid}-{eff_cagr_base}"
                    comp_st, comp_w = _check_growth_comparability(
                        curr_year=eff_cagr_end,
                        curr_row=row,
                        curr_scope=scope,
                        curr_currency=currency,
                        curr_period_msg=period_issue_msg,
                        other_year=eff_cagr_base,
                        other_row=base_row,
                        other_key=base_key,
                        vctx=vctx,
                        label="CAGR",
                    )
                    if comp_st is not None:
                        emit("revenue_cagr", None, "ratio", comp_st, comp_w, method="cagr")
                    else:
                        base_rev, base_rev_err = read_field(base_row, "revenue", vctx, "Financials", base_key)
                        if rev_bad or base_rev_err == STATUS_INVALID_INPUT:
                            emit("revenue_cagr", None, "ratio", STATUS_INVALID_INPUT, "revenue không hợp lệ ở năm gốc hoặc năm cuối", method="cagr")
                        elif vals["revenue"] is None or base_rev is None:
                            emit("revenue_cagr", None, "ratio", STATUS_MISSING, f"Thiếu revenue năm {eff_cagr_base} hoặc {eff_cagr_end}", method="cagr")
                        elif base_rev < 0 or vals["revenue"] < 0:
                            emit("revenue_cagr", None, "ratio", STATUS_INVALID_INPUT, "revenue âm bất thường khi tính CAGR", method="cagr")
                        elif base_rev == 0:
                            emit("revenue_cagr", None, "ratio", STATUS_ZERO_DENOM, f"revenue năm gốc {eff_cagr_base} bằng 0", method="cagr")
                        else:
                            n_years = eff_cagr_end - eff_cagr_base
                            emit("revenue_cagr", (vals["revenue"] / base_rev) ** (1.0 / n_years) - 1.0, "ratio", STATUS_OK, None, method="cagr")

            # -----------------------------------------------------------------
            # NHÓM 7: QUẢN TRỊ VỐN LƯU ĐỘNG (9 mã — tách bạch proxy & _CREDIT)
            # -----------------------------------------------------------------
            if rev_bad or rev_neg:
                dso_v, dso_st, dso_w = None, STATUS_INVALID_INPUT, rev_bad or f"revenue âm bất thường ({vals['revenue']:g})"
            elif avg_rec_st != STATUS_OK:
                dso_v, dso_st, dso_w = None, avg_rec_st, avg_rec_w
            else:
                q, st, w = safe_divide(avg_rec, vals["revenue"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="avg_receivables", denom_name="revenue")
                dso_v, dso_st, dso_w = (q * 365.0 if q is not None else None), st, w
            emit("DSO", dso_v, "days", dso_st, dso_w, method="avg_balance")

            if avg_inv_st == STATUS_NOT_APPLICABLE:
                dio_v, dio_st, dio_w = None, STATUS_NOT_APPLICABLE, avg_inv_w
            elif cogs_bad or cogs_neg:
                dio_v, dio_st, dio_w = None, STATUS_INVALID_INPUT, cogs_bad or f"cogs âm bất thường ({vals['cogs']:g})"
            elif avg_inv_st != STATUS_OK:
                dio_v, dio_st, dio_w = None, avg_inv_st, avg_inv_w
            else:
                q, st, w = safe_divide(avg_inv, vals["cogs"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="avg_inventory", denom_name="cogs")
                dio_v, dio_st, dio_w = (q * 365.0 if q is not None else None), st, w
            emit("DIO", dio_v, "days", dio_st, dio_w, method="avg_balance")

            if cogs_bad or cogs_neg:
                dpo_v, dpo_st, dpo_w = None, STATUS_INVALID_INPUT, cogs_bad or f"cogs âm bất thường ({vals['cogs']:g})"
            elif avg_pay_st != STATUS_OK:
                dpo_v, dpo_st, dpo_w = None, avg_pay_st, avg_pay_w
            else:
                q, st, w = safe_divide(avg_pay, vals["cogs"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="avg_payables", denom_name="cogs")
                dpo_v, dpo_st, dpo_w = (q * 365.0 if q is not None else None), st, w
            emit("DPO", dpo_v, "days", dpo_st, dpo_w, method="avg_balance")

            def _combine_ccc(
                dso_tup: Tuple[Optional[float], str, Optional[str]],
                dio_tup: Tuple[Optional[float], str, Optional[str]],
                dpo_tup: Tuple[Optional[float], str, Optional[str]],
            ) -> Tuple[Optional[float], str, Optional[str]]:
                parts = [dso_tup, dio_tup, dpo_tup]
                if all(st == STATUS_OK for _, st, _ in parts):
                    return float(dso_tup[0]) + float(dio_tup[0]) - float(dpo_tup[0]), STATUS_OK, None
                priority = [
                    STATUS_NOT_APPLICABLE,
                    STATUS_INVALID_INPUT,
                    STATUS_NOT_COMPARABLE,
                    STATUS_INVALID_DENOM,
                    STATUS_ZERO_DENOM,
                    STATUS_MISSING,
                ]
                for p_st in priority:
                    for _, st, w in parts:
                        if st == p_st:
                            return None, p_st, w
                return None, STATUS_MISSING, "Không đủ thành phần tính CCC"

            ccc_v, ccc_st, ccc_w = _combine_ccc((dso_v, dso_st, dso_w), (dio_v, dio_st, dio_w), (dpo_v, dpo_st, dpo_w))
            emit("CCC", ccc_v, "days", ccc_st, ccc_w, method="avg_balance")

            cs_bad = _check_any_invalid_input(errs, ("credit_sales",))
            cs_neg = (vals["credit_sales"] is not None and vals["credit_sales"] < 0)
            pur_bad = _check_any_invalid_input(errs, ("purchases",))
            pur_neg = (vals["purchases"] is not None and vals["purchases"] < 0)

            if cs_bad or cs_neg:
                rtc_v, rtc_st, rtc_w = None, STATUS_INVALID_INPUT, cs_bad or f"credit_sales âm bất thường ({vals['credit_sales']:g})"
                dsoc_v, dsoc_st, dsoc_w = None, STATUS_INVALID_INPUT, rtc_w
            elif avg_rec_st != STATUS_OK:
                rtc_v, rtc_st, rtc_w = None, avg_rec_st, avg_rec_w
                dsoc_v, dsoc_st, dsoc_w = None, avg_rec_st, avg_rec_w
            else:
                rtc_v, rtc_st, rtc_w = safe_divide(vals["credit_sales"], avg_rec, require_positive_denom=True,
                                                   allow_negative_num=False, num_name="credit_sales", denom_name="avg_receivables")
                q, dsoc_st, dsoc_w = safe_divide(avg_rec, vals["credit_sales"], require_positive_denom=True,
                                                 allow_negative_num=False, num_name="avg_receivables", denom_name="credit_sales")
                dsoc_v = q * 365.0 if q is not None else None
            emit("receivables_turnover_credit", rtc_v, "times", rtc_st, rtc_w, method="avg_balance")
            emit("DSO_CREDIT", dsoc_v, "days", dsoc_st, dsoc_w, method="avg_balance")

            if pur_bad or pur_neg:
                ptc_v, ptc_st, ptc_w = None, STATUS_INVALID_INPUT, pur_bad or f"purchases âm bất thường ({vals['purchases']:g})"
                dpoc_v, dpoc_st, dpoc_w = None, STATUS_INVALID_INPUT, ptc_w
            elif avg_pay_st != STATUS_OK:
                ptc_v, ptc_st, ptc_w = None, avg_pay_st, avg_pay_w
                dpoc_v, dpoc_st, dpoc_w = None, avg_pay_st, avg_pay_w
            else:
                ptc_v, ptc_st, ptc_w = safe_divide(vals["purchases"], avg_pay, require_positive_denom=True,
                                                   allow_negative_num=False, num_name="purchases", denom_name="avg_payables")
                q, dpoc_st, dpoc_w = safe_divide(avg_pay, vals["purchases"], require_positive_denom=True,
                                                 allow_negative_num=False, num_name="avg_payables", denom_name="purchases")
                dpoc_v = q * 365.0 if q is not None else None
            emit("payables_turnover_credit", ptc_v, "times", ptc_st, ptc_w, method="avg_balance")
            emit("DPO_CREDIT", dpoc_v, "days", dpoc_st, dpoc_w, method="avg_balance")

            cccc_v, cccc_st, cccc_w = _combine_ccc((dsoc_v, dsoc_st, dsoc_w), (dio_v, dio_st, dio_w), (dpoc_v, dpoc_st, dpoc_w))
            emit("CCC_CREDIT", cccc_v, "days", cccc_st, cccc_w, method="avg_balance")

            # -----------------------------------------------------------------
            # NHÓM 9: CHỈ TIÊU THỊ TRƯỜNG (4 mã — Lỗi 1, 2, 3)
            # -----------------------------------------------------------------
            price_date_st, price_date_w = _check_market_price_date(row, year, require_price_date=require_price_date)
            stock_curr = currency
            if "stock_price_currency" in row.index and not is_blank(row.get("stock_price_currency")):
                stock_curr = str(row.get("stock_price_currency")).strip().upper()
            eps_unit_label = f"{stock_curr or 'VND'}/share"

            # EPS
            if errs.get("eps") == STATUS_INVALID_INPUT:
                emit("EPS", None, eps_unit_label, STATUS_INVALID_INPUT, "eps không hợp lệ", method="market")
            elif vals["eps"] is None:
                emit("EPS", None, eps_unit_label, STATUS_MISSING, "Thiếu dữ liệu eps", method="market")
            elif not currency:
                emit("EPS", None, "currency/share", STATUS_MISSING, "Thiếu currency để xác minh đơn vị EPS", method="market")
            else:
                emit("EPS", vals["eps"], eps_unit_label, STATUS_OK, None, method="market")

            # market_cap (Lỗi 1: bắt buộc price_date; Lỗi 2: <= period_end; Lỗi 3: shares_outstanding nguyên dương)
            mcap_vnd: Optional[float] = None
            mcap_st = STATUS_OK
            mcap_w: Optional[str] = None
            money_scale, scale_err = get_row_money_scale_to_vnd(row, money_unit_to_vnd)
            if unit_block_status is not None:
                money_scale, scale_err = None, unit_block_status

            if errs.get("stock_price") == STATUS_INVALID_INPUT or errs.get("shares_outstanding") == STATUS_INVALID_INPUT:
                mcap_st, mcap_w = STATUS_INVALID_INPUT, "stock_price hoặc shares_outstanding không hợp lệ"
            elif vals["stock_price"] is not None and vals["stock_price"] <= 0:
                mcap_st, mcap_w = STATUS_INVALID_INPUT, f"stock_price phải > 0 (nhận {vals['stock_price']:g})"
            elif vals["shares_outstanding"] is not None and (
                vals["shares_outstanding"] <= 0 or not float(vals["shares_outstanding"]).is_integer()
            ):
                mcap_st = STATUS_INVALID_INPUT
                mcap_w = f"shares_outstanding phải là số nguyên dương (nhận {vals['shares_outstanding']:g})"
            elif vals["stock_price"] is not None and vals["shares_outstanding"] is not None:
                if price_date_st is not None:
                    mcap_st, mcap_w = price_date_st, price_date_w
                elif not stock_curr:
                    mcap_st, mcap_w = STATUS_MISSING, "Thiếu currency cho stock_price"
                elif stock_curr != "VND":
                    fx_p, fx_p_err = resolve_fx_rate_to_vnd(row, stock_curr, year, fx_rates_to_vnd)
                    if fx_p_err == "invalid":
                        mcap_st, mcap_w = STATUS_INVALID_INPUT, f"Tỷ giá {stock_curr}->VND không hợp lệ"
                    elif fx_p is None:
                        raw_mc = float(vals["stock_price"]) * float(vals["shares_outstanding"])
                        mcap_st, mcap_w = (
                            STATUS_NOT_COMPARABLE,
                            f"market_cap gốc = {raw_mc:,.2f} {stock_curr}, thiếu tỷ giá xác minh sang VND",
                        )
                    else:
                        mcap_vnd = float(vals["stock_price"]) * float(vals["shares_outstanding"]) * fx_p
                        mcap_w = join_warnings(price_date_w, f"Đã quy đổi market_cap từ {stock_curr} sang VND theo tỷ giá {fx_p:,.2f}")
                else:
                    mcap_vnd = float(vals["stock_price"]) * float(vals["shares_outstanding"])
                    mcap_w = price_date_w
            elif vals["market_cap"] is not None:
                if errs.get("market_cap") == STATUS_INVALID_INPUT or vals["market_cap"] <= 0:
                    mcap_st, mcap_w = STATUS_INVALID_INPUT, "market_cap không hợp lệ hoặc <= 0"
                elif price_date_st is not None:
                    mcap_st, mcap_w = price_date_st, price_date_w
                elif scale_err is not None or money_scale is None:
                    mcap_st, mcap_w = scale_err or STATUS_MISSING, "Thiếu/sai đơn vị (unit) cho market_cap"
                elif not currency:
                    mcap_st, mcap_w = STATUS_MISSING, "Thiếu currency cho market_cap"
                elif currency != "VND":
                    fx_r, fx_e = resolve_fx_rate_to_vnd(row, currency, year, fx_rates_to_vnd)
                    if fx_e == "invalid":
                        mcap_st, mcap_w = STATUS_INVALID_INPUT, f"Tỷ giá {currency}->VND không hợp lệ"
                    elif fx_r is None:
                        mcap_st, mcap_w = STATUS_NOT_COMPARABLE, f"market_cap bằng {currency} thiếu tỷ giá xác minh sang VND"
                    else:
                        mcap_vnd = float(vals["market_cap"]) * money_scale * fx_r
                        mcap_w = price_date_w
                else:
                    mcap_vnd = float(vals["market_cap"]) * money_scale
                    mcap_w = price_date_w
            else:
                mcap_st, mcap_w = STATUS_MISSING, "Thiếu stock_price hoặc shares_outstanding để tính market_cap"
            emit("market_cap", mcap_vnd, "VND", mcap_st, mcap_w, method="market")

            # PE = stock_price / eps
            if errs.get("stock_price") == STATUS_INVALID_INPUT or errs.get("eps") == STATUS_INVALID_INPUT:
                emit("PE", None, "times", STATUS_INVALID_INPUT, "stock_price hoặc eps không hợp lệ", method="market")
            elif vals["stock_price"] is not None and vals["stock_price"] <= 0:
                emit("PE", None, "times", STATUS_INVALID_INPUT, f"stock_price phải > 0 ({vals['stock_price']:g})", method="market")
            elif vals["stock_price"] is None or vals["eps"] is None:
                emit("PE", None, "times", STATUS_MISSING, "Thiếu stock_price hoặc eps", method="market")
            elif vals["eps"] == 0:
                emit("PE", None, "times", STATUS_ZERO_DENOM, "eps bằng 0", method="market")
            elif vals["eps"] < 0:
                emit("PE", None, "times", STATUS_INVALID_DENOM, f"eps âm ({vals['eps']:g}), P/E không có ý nghĩa", method="market")
            elif price_date_st is not None:
                emit("PE", None, "times", price_date_st, price_date_w, method="market")
            elif stock_curr and currency and stock_curr != currency:
                fx_pe, fx_pe_err = resolve_fx_rate_to_vnd(row, currency, year, fx_rates_to_vnd)
                if fx_pe_err == "invalid":
                    emit("PE", None, "times", STATUS_INVALID_INPUT, f"Tỷ giá {currency}->VND không hợp lệ", method="market")
                elif fx_pe is None:
                    emit("PE", None, "times", STATUS_NOT_COMPARABLE,
                         f"Khác đồng tiền giữa stock_price ({stock_curr}) và eps ({currency}), thiếu tỷ giá xác minh", method="market")
                else:
                    emit("PE", float(vals["stock_price"]) / (float(vals["eps"]) * fx_pe), "times", STATUS_OK,
                         join_warnings(price_date_w, f"Đã quy đổi EPS từ {currency} sang {stock_curr}"), method="market")
            else:
                emit("PE", float(vals["stock_price"]) / float(vals["eps"]), "times", STATUS_OK, price_date_w, method="market")

            # PB = market_cap_vnd / equity_for_pb_vnd
            use_parent_eq = (scope != "separate") and (vals["equity_parent_end"] is not None or errs.get("equity_parent_end") == STATUS_INVALID_INPUT)
            pb_eq_key = "equity_parent_end" if use_parent_eq else "equity_end"
            pb_eq_val = vals[pb_eq_key]
            pb_eq_err = errs.get(pb_eq_key)
            pb_proxy = "none" if (use_parent_eq or scope == "separate") else "proxy_total_equity"
            pb_note = None if pb_proxy == "none" else "Dùng equity_end thay cho equity_parent_end do thiếu VCSH cổ đông công ty mẹ"

            if mcap_st != STATUS_OK:
                emit("PB", None, "times", mcap_st, mcap_w, method="market", proxy=pb_proxy)
            elif pb_eq_err == STATUS_INVALID_INPUT:
                emit("PB", None, "times", STATUS_INVALID_INPUT, f"{pb_eq_key} không hợp lệ", method="market", proxy=pb_proxy)
            elif pb_eq_val is None:
                emit("PB", None, "times", STATUS_MISSING, f"Thiếu {pb_eq_key} để tính PB", method="market", proxy=pb_proxy)
            elif pb_eq_val == 0:
                emit("PB", None, "times", STATUS_ZERO_DENOM, f"{pb_eq_key} bằng 0", method="market", proxy=pb_proxy)
            elif pb_eq_val < 0:
                emit("PB", None, "times", STATUS_INVALID_DENOM, f"{pb_eq_key} âm ({pb_eq_val:g}), P/B không có ý nghĩa", method="market", proxy=pb_proxy)
            elif scale_err is not None or money_scale is None:
                emit("PB", None, "times", scale_err or STATUS_MISSING, "Thiếu/sai đơn vị (unit) của VCSH khi quy đổi về VND tính P/B", method="market", proxy=pb_proxy)
            elif not currency:
                emit("PB", None, "times", STATUS_MISSING, "Thiếu currency của BCTC khi quy đổi VCSH về VND tính P/B", method="market", proxy=pb_proxy)
            else:
                fx_eq, fx_eq_err = resolve_fx_rate_to_vnd(row, currency, year, fx_rates_to_vnd)
                if currency != "VND":
                    if fx_eq_err == "invalid":
                        emit("PB", None, "times", STATUS_INVALID_INPUT, f"Tỷ giá {currency}->VND không hợp lệ", method="market", proxy=pb_proxy)
                    elif fx_eq is None:
                        emit("PB", None, "times", STATUS_NOT_COMPARABLE,
                             f"VCSH bằng {currency} thiếu tỷ giá xác minh quy đổi về VND khi tính P/B", method="market", proxy=pb_proxy)
                    else:
                        eq_vnd = float(pb_eq_val) * money_scale * fx_eq
                        emit("PB", float(mcap_vnd) / eq_vnd, "times", STATUS_OK,
                             join_warnings(mcap_w, pb_note, f"Đã quy đổi {pb_eq_key} từ {currency} sang VND"), method="market", proxy=pb_proxy)
                else:
                    eq_vnd = float(pb_eq_val) * money_scale
                    emit("PB", float(mcap_vnd) / eq_vnd, "times", STATUS_OK, join_warnings(mcap_w, pb_note), method="market", proxy=pb_proxy)

            # -----------------------------------------------------------------
            # NHÓM 11 (PHẦN CHUNG TRÊN FINANCIALS): fixed_asset_intensity (1 mã)
            # -----------------------------------------------------------------
            st_chk, w_chk = _check_non_negative_inputs(vals, errs, ("net_ppe_end", "assets_end"))
            if st_chk is not None:
                emit("fixed_asset_intensity", None, "ratio", st_chk, w_chk, method="end_balance")
            else:
                v, st, w = safe_divide(vals["net_ppe_end"], vals["assets_end"], require_positive_denom=True,
                                       allow_negative_num=False, num_name="net_ppe_end", denom_name="assets_end")
                emit("fixed_asset_intensity", v, "ratio", st, w, method="end_balance")

    if to_df is not None and not to_df.empty:
        rows_out.extend(
            calculate_transport_ratios(
                to_df,
                vctx=vctx,
                apply_unit_multiplier=apply_unit_multiplier,
                money_unit_to_vnd=money_unit_to_vnd,
                target_years=target_years,
                include_all_years=include_all_years,
                include_segment_in_metric=include_segment_in_metric,
                fx_rates_to_vnd=fx_rates_to_vnd,
            )
        )

    return pd.DataFrame(rows_out, columns=RATIO_RESULTS_COLUMNS)
