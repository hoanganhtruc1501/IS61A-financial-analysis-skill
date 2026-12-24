"""Validation and normalization module for IS61A Financial Analysis Skill.

Reads an Excel workbook (.xlsx) matching the 9-sheet schema without modifying
the source file, separates blocking errors (fatal) from warnings (row/metric
scoped), normalizes monetary values using `unit` once, checks accounting
tie-outs when sufficient fields are present, and returns normalized tables
plus an error/warning log.
"""

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import openpyxl
import pandas as pd

EXPECTED_SHEETS: List[str] = [
    "Financials",
    "Source",
    "Market_Monthly",
    "Transport_Operations",
    "Sources",
    "Ratio_Results",
    "Industry_Benchmark",
    "Field_Dictionary",
    "Formula_Index",
]

REQUIRED_INPUT_SHEETS: List[str] = [
    "Financials",
    "Market_Monthly",
    "Transport_Operations",
    "Sources",
]

EXPECTED_HEADERS: Dict[str, List[str]] = {
    "Financials": [
        "company_id", "industry_icb_l3", "year", "currency", "unit", "source",
        "revenue", "net_income", "operating_cash_flow", "assets_begin", "assets_end",
        "equity_begin", "equity_end", "company_name", "industry_name",
        "industry_icb_l3_raw", "icb_version", "classification_source",
        "period_start", "period_end", "statement_scope", "audited", "audit_opinion",
        "restated", "credit_sales", "purchases", "cogs", "gross_profit",
        "selling_expenses", "admin_expenses", "financial_revenue", "financial_expenses",
        "interest_expense", "profit_before_tax", "income_tax", "net_income_parent",
        "ebit", "depreciation_amortization", "ebitda", "current_assets",
        "non_current_assets", "cash", "short_term_investments", "inventory_begin",
        "inventory_end", "receivables_begin", "receivables_end", "payables_begin",
        "payables_end", "net_ppe_begin", "net_ppe_end", "total_liabilities",
        "current_liabilities", "non_current_liabilities", "short_term_debt",
        "long_term_debt", "total_debt", "lease_liabilities", "equity_parent_begin",
        "equity_parent_end", "investing_cash_flow", "financing_cash_flow", "capex",
        "dividends_paid", "net_cash_flow", "cash_begin", "cash_end",
        "fx_effect_on_cash", "price_date", "stock_price", "shares_outstanding",
        "weighted_average_shares", "eps", "market_cap",
    ],
    "Source": ["field", "note"],
    "Market_Monthly": [
        "company_id", "period_month", "price_date", "adjusted_close", "stock_return",
        "market_index_id", "market_return", "risk_free_rate_annual", "risk_free_rate", "source",
    ],
    "Transport_Operations": [
        "company_id", "year", "period_end", "statement_scope", "currency", "unit",
        "segment_id", "segment_name", "segment_revenue", "segment_profit",
        "port_throughput_teu", "port_capacity_teu", "shipping_volume_teu",
        "cargo_volume_ton", "fleet_vessels", "fleet_capacity_dwt", "fleet_capacity_teu",
        "fuel_expense", "warehouse_area_m2", "source",
    ],
    "Sources": [
        "dataset", "record_key", "field_name", "source_url", "source_page",
        "access_date", "original_value", "original_unit", "transformation", "note",
    ],
    "Ratio_Results": [
        "company_id", "year", "industry_icb_l3", "metric", "value", "unit",
        "industry_median", "industry_q1", "industry_q3", "peer_count",
        "peer_set_id", "gap", "status", "warning", "source",
    ],
    "Industry_Benchmark": [
        "year", "industry_icb_l3", "metric", "peer_set_id", "unit",
        "industry_median", "industry_q1", "industry_q3", "peer_count",
        "status", "warning", "source",
    ],
    "Field_Dictionary": [
        "sheet", "group", "field", "label_vi", "data_type", "unit", "level", "source", "definition",
    ],
    "Formula_Index": [
        "group", "metric", "name_vi_en", "formula", "unit", "meaning", "condition", "example_simulated", "reference",
    ],
}

VALID_UNITS: List[int] = [1, 1000, 1000000, 1000000000]
VALID_SCOPES: List[str] = ["consolidated", "separate"]
VALID_DATASETS: List[str] = [
    "Financials",
    "Market_Monthly",
    "Transport_Operations",
    "Ratio_Results",
    "Industry_Benchmark",
]
VALID_STATUSES: List[str] = [
    "ok",
    "missing_input",
    "zero_denominator",
    "invalid_denominator",
    "invalid_input",
    "not_comparable",
    "not_applicable",
]

FINANCIALS_MONEY_FIELDS: List[str] = [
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
    "market_cap",
]

FINANCIALS_CORE_METRIC_FIELDS: List[str] = [
    "revenue",
    "net_income",
    "operating_cash_flow",
    "assets_end",
    "equity_end",
    "total_liabilities",
    "cash_end",
    "stock_price",
    "shares_outstanding",
]

FINANCIALS_NON_SCALED_NUMERIC: List[str] = [
    "stock_price", "shares_outstanding", "weighted_average_shares", "eps",
]

TRANSPORT_MONEY_FIELDS: List[str] = [
    "segment_revenue", "segment_profit", "fuel_expense",
]

TRANSPORT_OPS_DATA_FIELDS: List[str] = [
    "segment_revenue", "segment_profit", "port_throughput_teu", "port_capacity_teu",
    "shipping_volume_teu", "cargo_volume_ton", "fleet_vessels", "fleet_capacity_dwt",
    "fleet_capacity_teu", "fuel_expense", "warehouse_area_m2",
]

PERIOD_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
MIN_PERIOD_MONTH = "2020-12"
MAX_PERIOD_MONTH = "2025-12"


@dataclass
class ValidationIssue:
    severity: str  # "ERROR" (blocking) or "WARNING" (non-blocking)
    code: str
    sheet: str
    row_key: str
    field: str
    message: str
    affected_metrics: str = ""
    non_comparable: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "code": self.code,
            "sheet": self.sheet,
            "row_key": self.row_key,
            "field": self.field,
            "message": self.message,
            "affected_metrics": self.affected_metrics,
            "non_comparable": self.non_comparable,
        }


@dataclass
class ValidationResult:
    is_valid: bool
    source_path: str
    sheets: Dict[str, pd.DataFrame] = field(default_factory=dict)
    issues: List[ValidationIssue] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)
    blocked_records: Dict[str, List[str]] = field(default_factory=dict)

    @property
    def errors(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == "ERROR"]

    @property
    def warnings(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == "WARNING"]

    def issues_df(self) -> pd.DataFrame:
        cols = ["severity", "code", "sheet", "row_key", "field", "message", "affected_metrics", "non_comparable"]
        if not self.issues:
            return pd.DataFrame(columns=cols)
        return pd.DataFrame([i.to_dict() for i in self.issues], columns=cols)


def _is_blank(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    if isinstance(val, str) and val.strip() == "":
        return True
    return False


def _to_finite_float(val: Any) -> Tuple[Optional[float], Optional[str]]:
    if _is_blank(val):
        return None, "blank"
    if isinstance(val, bool):
        return None, "bool_not_number"
    if isinstance(val, (int, float)):
        fval = float(val)
        return (fval, None) if math.isfinite(fval) else (None, "non_finite")
    s = str(val).strip().replace(",", "")
    try:
        fval = float(s)
    except ValueError:
        return None, "parse_error"
    return (fval, None) if math.isfinite(fval) else (None, "non_finite")


def _to_bool_or_none(val: Any) -> Tuple[Optional[bool], bool]:
    if _is_blank(val):
        return None, False
    if isinstance(val, bool):
        return val, False
    s = str(val).strip().lower()
    if s in {"true", "1", "yes"}:
        return True, False
    if s in {"false", "0", "no"}:
        return False, False
    return None, True


def _normalize_date_str(val: Any) -> Tuple[Optional[str], bool]:
    if _is_blank(val):
        return None, False
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return None, True
    return ts.strftime("%Y-%m-%d"), False


def _drop_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    mask = df.apply(lambda row: any(not _is_blank(v) for v in row), axis=1)
    return df.loc[mask].copy().reset_index(drop=True)


def _add_issue(
    issues: List[ValidationIssue],
    severity: str,
    code: str,
    sheet: str,
    row_key: str,
    field_name: str,
    message: str,
    affected_metrics: str = "",
    non_comparable: bool = False,
) -> None:
    issues.append(
        ValidationIssue(
            severity=severity,
            code=code,
            sheet=sheet,
            row_key=row_key,
            field=field_name,
            message=message,
            affected_metrics=affected_metrics,
            non_comparable=non_comparable,
        )
    )


def _check_tie_out(
    issues: List[ValidationIssue],
    row_key: str,
    name: str,
    lhs: Optional[float],
    rhs: Optional[float],
    scale_ref: Optional[float],
    affected_metrics: str,
    rel_tol: float = 1e-4,
    abs_tol: float = 1_000_000.0,
) -> None:
    if lhs is None or rhs is None:
        return
    diff = lhs - rhs
    tol = max(abs_tol, rel_tol * max(abs(lhs), abs(rhs), abs(scale_ref or 0.0)))
    if abs(diff) > tol:
        _add_issue(
            issues,
            "WARNING",
            "ACCOUNTING_TIE_OUT_MISMATCH",
            "Financials",
            row_key,
            name,
            f"Lệch đối chiếu {name}: vế trái={lhs:,.0f}, vế phải={rhs:,.0f}, chênh lệch={diff:,.0f} (không tự sửa số gốc).",
            affected_metrics=affected_metrics,
        )


FIELD_BLOCKED_METRICS: Dict[str, Dict[str, str]] = {
    "Financials": {
        "company_id": "all_metrics",
        "year": "all_metrics",
        "currency": "FCF,PB,money_benchmarks",
        "unit": "all_money_metrics",
        "source": "audit_traceability",
        "statement_scope": "cross_company_benchmark",
        "revenue": "ROS,ATO,revenue_growth,DSO",
        "net_income": "ROS,ROA,ROE,EPS",
        "operating_cash_flow": "ocf_margin,ocf_to_net_income,FCF",
        "assets_end": "ROA,ATO,liabilities_to_assets",
        "equity_end": "ROE,debt_to_equity,PB",
    },
    "Market_Monthly": {
        "company_id": "CAPM",
        "period_month": "CAPM",
        "adjusted_close": "CAPM_stock_return",
        "stock_return": "CAPM_alpha,CAPM_beta",
        "market_index_id": "CAPM_benchmark",
        "market_return": "CAPM_beta,CAPM_R2",
        "risk_free_rate": "CAPM_excess_returns",
        "source": "CAPM_audit_traceability",
    },
    "Transport_Operations": {
        "company_id": "industry_specific_ratios",
        "year": "industry_specific_ratios",
        "segment_id": "segment_margin,port_utilization",
        "unit": "segment_margin,fuel_cost_ratio",
        "source": "ops_audit_traceability",
    },
    "Sources": {
        "dataset": "audit_traceability",
        "record_key": "audit_traceability",
        "field_name": "audit_traceability",
        "source_url": "audit_traceability",
        "access_date": "audit_traceability",
    },
}

BLOCKING_LEVEL_B_FIELDS: Dict[str, Set[str]] = {
    "Financials": {"company_id", "year", "currency", "unit"},
    "Market_Monthly": {"company_id", "period_month"},
    "Transport_Operations": {"company_id", "year", "segment_id"},
    "Sources": {"dataset", "record_key", "field_name"},
}


ISO_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
COMMON_ISO_CURRENCIES = {
    "AED", "AUD", "BRL", "CAD", "CHF", "CNY", "EUR", "GBP", "HKD",
    "IDR", "INR", "JPY", "KRW", "MYR", "PHP", "SGD", "THB", "USD", "VND",
}


def _validate_currency_value(
    issues: List[ValidationIssue],
    sheet: str,
    row_key: str,
    raw_val: object,
    *,
    missing_severity: str = "ERROR",
    affected_metrics: str = "FCF,PB,money_benchmarks",
) -> str:
    if _is_blank(raw_val):
        _add_issue(
            issues,
            missing_severity,
            "MISSING_CURRENCY",
            sheet,
            row_key,
            "currency",
            f"Thiếu currency trong {sheet}.",
            affected_metrics,
        )
        return ""

    curr_norm = str(raw_val).strip().upper()
    if not ISO_CURRENCY_RE.fullmatch(curr_norm):
        _add_issue(
            issues,
            "ERROR",
            "INVALID_CURRENCY_FORMAT",
            sheet,
            row_key,
            "currency",
            f"Mã tiền tệ không hợp lệ ({raw_val!r}) trong {sheet}; yêu cầu mã ISO 3 chữ cái.",
            affected_metrics,
        )
        return curr_norm

    if curr_norm not in COMMON_ISO_CURRENCIES:
        _add_issue(
            issues,
            "ERROR",
            "INVALID_CURRENCY_CODE",
            sheet,
            row_key,
            "currency",
            f"Mã tiền tệ không thuộc chuẩn ISO hỗ trợ ({curr_norm}) trong {sheet}.",
            affected_metrics,
        )
        return curr_norm

    if curr_norm != "VND":
        _add_issue(
            issues,
            "WARNING",
            "FX_RATE_REQUIRED",
            sheet,
            row_key,
            "currency",
            f"Đồng tiền {curr_norm} cần tỷ giá có nguồn xác minh nếu quy đổi VND.",
            affected_metrics,
        )
    return curr_norm


def _check_level_b_fields(
    issues: List[ValidationIssue],
    sheet_name: str,
    row_key: str,
    row: pd.Series,
    req_fields: Set[str],
    mode: str,
    row_has_data: bool = True,
) -> None:
    if not req_fields or not row_has_data:
        return
    blocking_set = BLOCKING_LEVEL_B_FIELDS.get(sheet_name, set())
    metric_map = FIELD_BLOCKED_METRICS.get(sheet_name, {})
    for req_f in sorted(req_fields):
        if req_f in row.index and _is_blank(row.get(req_f)):
            sev = "ERROR" if (mode == "data" and req_f in blocking_set) else "WARNING"
            affected = metric_map.get(req_f, "")
            _add_issue(
                issues,
                sev,
                "MISSING_REQUIRED_FIELD",
                sheet_name,
                row_key,
                req_f,
                f"Thiếu trường bắt buộc (level B) {req_f} trong {sheet_name}.",
                affected_metrics=affected,
            )


def _row_has_financial_figures(
    parsed_money: Dict[str, Optional[float]],
    df_fin: pd.DataFrame,
    idx: int,
) -> bool:
    if any(
        parsed_money.get(f) is not None
        for f in FINANCIALS_CORE_METRIC_FIELDS
        if f in FINANCIALS_MONEY_FIELDS
    ):
        return True
    for ncol in ("stock_price", "shares_outstanding"):
        if ncol in df_fin.columns and not _is_blank(df_fin.at[idx, ncol]):
            return True
    return False


def validate_workbook(
    workbook_path: str | Path,
    strict_required_sheets: bool = True,
    mode: str = "data",
) -> ValidationResult:
    """Validate and normalize IS61A workbook without modifying the source file."""
    if mode not in {"data", "template"}:
        raise ValueError(f"mode không hợp lệ: {mode!r}. Chỉ chấp nhận 'data' hoặc 'template'.")

    path = Path(workbook_path)
    issues: List[ValidationIssue] = []

    if not path.exists():
        _add_issue(issues, "ERROR", "FILE_NOT_FOUND", "Workbook", str(path), "", "Không tìm thấy file nguồn.")
        return ValidationResult(is_valid=False, source_path=str(path), issues=issues)

    wb = openpyxl.load_workbook(path, data_only=True)
    actual_sheets = list(wb.sheetnames)
    sheets_raw: Dict[str, pd.DataFrame] = {}

    missing_sheets = [s for s in EXPECTED_SHEETS if s not in actual_sheets]
    extra_sheets = [s for s in actual_sheets if s not in EXPECTED_SHEETS]
    if missing_sheets:
        sev = "ERROR" if strict_required_sheets else "WARNING"
        _add_issue(issues, sev, "MISSING_SHEETS", "Workbook", "ALL", "", f"Thiếu sheet: {missing_sheets}.")
    if extra_sheets:
        _add_issue(issues, "WARNING", "EXTRA_SHEETS", "Workbook", "ALL", "", f"Có thêm sheet ngoài chuẩn: {extra_sheets}.")
    if actual_sheets != EXPECTED_SHEETS:
        _add_issue(issues, "WARNING", "SHEET_ORDER_MISMATCH", "Workbook", "ALL", "", f"Thứ tự sheet khác chuẩn ({actual_sheets}).")

    header_error = False
    for sh in EXPECTED_SHEETS:
        if sh not in actual_sheets:
            continue
        ws = wb[sh]
        rows_iter = ws.iter_rows(values_only=True)
        raw_hdr = list(next(rows_iter, []))
        while raw_hdr and raw_hdr[-1] is None:
            raw_hdr.pop()
        exp_hdr = EXPECTED_HEADERS[sh]

        # Detect duplicate column names before reading/normalizing
        seen_hdr: Set[str] = set()
        dup_hdr: List[str] = []
        for col in raw_hdr:
            if col is None:
                continue
            c_str = str(col).strip()
            if c_str in seen_hdr and c_str not in dup_hdr:
                dup_hdr.append(c_str)
            seen_hdr.add(c_str)

        if dup_hdr:
            header_error = True
            _add_issue(
                issues, "ERROR", "DUPLICATE_HEADER", sh, "ROW_1", ",".join(dup_hdr),
                f"Header có cột trùng tên: {dup_hdr}.",
            )

        missing_cols = [c for c in exp_hdr if c not in raw_hdr]
        extra_cols = [c for c in raw_hdr if c not in exp_hdr]
        if missing_cols or extra_cols:
            header_error = True
            _add_issue(
                issues, "ERROR", "HEADER_MISMATCH", sh, "ROW_1", "",
                f"Header lệch chuẩn. Thiếu={missing_cols}, thừa={extra_cols}.",
            )
        elif raw_hdr != exp_hdr and not dup_hdr:
            _add_issue(
                issues, "WARNING", "HEADER_ORDER_MISMATCH", sh, "ROW_1", "",
                "Tên cột đủ nhưng thứ tự khác chuẩn; đã ánh xạ theo tên cột.",
            )

        data_rows = [list(r[: len(raw_hdr)]) for r in rows_iter]
        df = pd.DataFrame(data_rows, columns=raw_hdr)
        present_cols = [c for c in exp_hdr if c in df.columns] + [c for c in df.columns if c not in exp_hdr]
        df = df[present_cols]
        sheets_raw[sh] = _drop_empty_rows(df)

    missing_req = [s for s in REQUIRED_INPUT_SHEETS if s not in sheets_raw]
    if missing_req or header_error:
        return ValidationResult(
            is_valid=False,
            source_path=str(path),
            sheets=sheets_raw,
            issues=issues,
            summary={
                "mode": mode,
                "errors": len([i for i in issues if i.severity == "ERROR"]),
                "warnings": len([i for i in issues if i.severity == "WARNING"]),
                "fatal_stop": True,
            },
        )

    norm_sheets: Dict[str, pd.DataFrame] = {k: v.copy() for k, v in sheets_raw.items()}
    missing_meta_sev = "ERROR" if mode == "data" else "WARNING"
    blocked_records: Dict[str, List[str]] = {"Financials": [], "Market_Monthly": [], "Transport_Operations": []}

    # Build Field_Dictionary required-field map if present
    req_fields_by_sheet: Dict[str, Set[str]] = {}
    df_fd = norm_sheets.get("Field_Dictionary")
    if df_fd is not None and not df_fd.empty and {"sheet", "field", "level"}.issubset(df_fd.columns):
        for _, frow in df_fd.iterrows():
            s_name = "" if _is_blank(frow.get("sheet")) else str(frow["sheet"]).strip()
            f_name = "" if _is_blank(frow.get("field")) else str(frow["field"]).strip()
            lvl = "" if _is_blank(frow.get("level")) else str(frow["level"]).strip().upper()
            if s_name and f_name and lvl == "B":
                req_fields_by_sheet.setdefault(s_name, set()).add(f_name)

    # 2. Validate Financials
    df_fin = norm_sheets["Financials"]
    df_fin["_original_unit"] = None
    df_fin["_unit_normalized"] = False
    df_fin["_non_comparable"] = False
    df_fin["_period_months"] = None
    df_fin["_period_days"] = None
    seen_fin_keys: Set[Tuple[str, int]] = set()
    populated_financial_keys: Set[str] = set()
    scopes_by_company: Dict[str, Set[str]] = {}
    currencies_by_company: Dict[str, Set[str]] = {}
    years_by_company: Dict[str, Set[int]] = {}
    valid_record_keys: Dict[str, Set[str]] = {
        "Financials": set(),
        "Market_Monthly": set(),
        "Transport_Operations": set(),
    }

    for idx, row in df_fin.iterrows():
        row_non_comp = False
        cid = "" if _is_blank(row.get("company_id")) else str(row["company_id"]).strip().upper()
        yr_raw = row.get("year")
        yr_val: Optional[int] = None
        if _is_blank(yr_raw):
            _add_issue(issues, "ERROR", "MISSING_KEY", "Financials", f"row_{idx+2}", "year", "Thiếu year trong Financials.")
        else:
            f_yr, err_yr = _to_finite_float(yr_raw)
            if err_yr or f_yr is None or not float(f_yr).is_integer():
                _add_issue(issues, "ERROR", "INVALID_YEAR", "Financials", f"row_{idx+2}", "year", f"year không hợp lệ: {yr_raw!r}.")
            else:
                yr_val = int(f_yr)
                df_fin.at[idx, "year"] = yr_val
                if yr_val < 2020 or yr_val > 2025:
                    _add_issue(issues, "WARNING", "YEAR_OUT_OF_RANGE", "Financials", f"{cid}-{yr_val}", "year", f"Năm {yr_val} ngoài phạm vi chuẩn 2020–2025.")

        if not cid:
            _add_issue(issues, "ERROR", "MISSING_KEY", "Financials", f"row_{idx+2}", "company_id", "Thiếu company_id trong Financials.")
            continue

        df_fin.at[idx, "company_id"] = cid
        row_key = f"{cid}-{yr_val if yr_val is not None else 'NA'}"
        if yr_val is not None:
            valid_record_keys["Financials"].add(row_key)

        if cid.startswith("SIM_"):
            _add_issue(issues, "WARNING", "SIMULATED_DATA_IN_REAL_SHEET", "Financials", row_key, "company_id", "Phát hiện mã mô phỏng SIM_* trong sheet Financials.")

        if yr_val is not None:
            key = (cid, yr_val)
            if key in seen_fin_keys:
                _add_issue(issues, "ERROR", "DUPLICATE_KEY", "Financials", row_key, "company_id+year", f"Trùng khóa Financials: {key}.")
            seen_fin_keys.add(key)
            years_by_company.setdefault(cid, set()).add(yr_val)

        # Required fields from Field_Dictionary (level B) in data mode
        for req_f in sorted(req_fields_by_sheet.get("Financials", set())):
            if req_f in df_fin.columns and _is_blank(row.get(req_f)):
                sev_req = "ERROR" if (mode == "data" and req_f in {"company_id", "year", "currency", "unit"}) else "WARNING"
                _add_issue(issues, sev_req, "MISSING_REQUIRED_FIELD", "Financials", row_key, req_f, f"Thiếu trường bắt buộc (level B) {req_f}.")

        icb = row.get("industry_icb_l3")
        if _is_blank(icb):
            _add_issue(issues, "WARNING", "MISSING_ICB_L3", "Financials", row_key, "industry_icb_l3", "Chưa xác minh industry_icb_l3; giữ trống tạm thời cho mẫu cố định.", "benchmark_industry_level")
        else:
            df_fin.at[idx, "industry_icb_l3"] = str(icb).strip()

        curr_norm = _validate_currency_value(
            issues,
            "Financials",
            row_key,
            row.get("currency"),
            missing_severity=missing_meta_sev,
            affected_metrics="FCF,PB,money_benchmarks",
        )
        if curr_norm:
            df_fin.at[idx, "currency"] = curr_norm
            currencies_by_company.setdefault(cid, set()).add(curr_norm)

        unit_val: Optional[int] = None
        if _is_blank(row.get("unit")):
            _add_issue(issues, missing_meta_sev, "MISSING_UNIT", "Financials", row_key, "unit", "Thiếu unit trong Financials.", affected_metrics="all_money_metrics")
        else:
            f_u, err_u = _to_finite_float(row.get("unit"))
            if err_u or f_u is None or int(f_u) not in VALID_UNITS or float(f_u) != int(f_u):
                _add_issue(issues, "ERROR", "INVALID_UNIT", "Financials", row_key, "unit", f"unit không hợp lệ ({row.get('unit')!r}); chỉ nhận {VALID_UNITS}.")
            else:
                unit_val = int(f_u)
                df_fin.at[idx, "_original_unit"] = unit_val

        scope = row.get("statement_scope")
        if _is_blank(scope):
            _add_issue(issues, "WARNING", "MISSING_SCOPE", "Financials", row_key, "statement_scope", "Thiếu statement_scope; cần xác nhận consolidated/separate.", "cross_company_benchmark", non_comparable=True)
            row_non_comp = True
        else:
            scope_norm = str(scope).strip().lower()
            df_fin.at[idx, "statement_scope"] = scope_norm
            if scope_norm not in VALID_SCOPES:
                _add_issue(issues, "ERROR", "INVALID_SCOPE", "Financials", row_key, "statement_scope", f"statement_scope không hợp lệ: {scope!r}.")
            else:
                scopes_by_company.setdefault(cid, set()).add(scope_norm)

        if _is_blank(row.get("source")):
            _add_issue(issues, "WARNING", "MISSING_SOURCE", "Financials", row_key, "source", "Thiếu nguồn chính trong Financials.")

        start_ts = pd.NaT
        end_ts = pd.NaT
        for dcol in ("period_start", "period_end", "price_date"):
            d_norm, d_err = _normalize_date_str(row.get(dcol))
            if d_err:
                _add_issue(issues, "WARNING", "INVALID_DATE", "Financials", row_key, dcol, f"Ngày không hợp lệ ở {dcol}: {row.get(dcol)!r}.")
            elif d_norm is not None:
                df_fin.at[idx, dcol] = d_norm
                ts_val = pd.to_datetime(d_norm)
                if dcol == "period_start":
                    start_ts = ts_val
                elif dcol == "period_end":
                    end_ts = ts_val
                    if yr_val is not None and not d_norm.startswith(f"{yr_val}-"):
                        _add_issue(
                            issues, "WARNING", "YEAR_PERIOD_END_MISMATCH", "Financials", row_key, "period_end",
                            f"year={yr_val} không khớp với năm của period_end={d_norm}.",
                            affected_metrics="time_series_comparability",
                            non_comparable=True,
                        )
                        row_non_comp = True

        if pd.notna(start_ts) and pd.notna(end_ts):
            if end_ts < start_ts:
                _add_issue(
                    issues, "WARNING", "INVALID_PERIOD_RANGE", "Financials", row_key,
                    "period_start+period_end", "period_end < period_start.",
                    "time_series_comparability", non_comparable=True,
                )
                row_non_comp = True
            else:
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

                df_fin.at[idx, "_period_months"] = months_len
                df_fin.at[idx, "_period_days"] = days_span

                if months_len != 12:
                    _add_issue(
                        issues, "WARNING", "NON_ANNUAL_PERIOD_LENGTH", "Financials", row_key,
                        "period_start+period_end",
                        f"Độ dài kỳ báo cáo là {months_len} tháng (không phải 12 tháng chuẩn); không so sánh trực tiếp với kỳ năm.",
                        affected_metrics="annual_ratios,benchmark",
                        non_comparable=True,
                    )
                    row_non_comp = True
                elif not (is_month_aligned and is_day_span_ok):
                    _add_issue(
                        issues, "WARNING", "PERIOD_BOUNDARY_MISMATCH", "Financials", row_key,
                        "period_start+period_end",
                        f"Ngày đầu/cuối kỳ ({start_ts.strftime('%Y-%m-%d')} → {end_ts.strftime('%Y-%m-%d')}, {days_span} ngày) chưa khớp chuẩn kỳ 12 tháng.",
                        affected_metrics="annual_ratios,benchmark",
                        non_comparable=True,
                    )
                    row_non_comp = True
                elif yr_val is not None and end_ts.year != yr_val:
                    _add_issue(
                        issues, "WARNING", "FISCAL_YEAR_CROSS_BOUNDARY", "Financials", row_key,
                        "period_end",
                        f"Kỳ 12 tháng kết thúc ở {end_ts.strftime('%Y-%m-%d')} khác năm khai báo year={yr_val} (cần kiểm tra niên độ).",
                        affected_metrics="time_series_comparability,benchmark",
                        non_comparable=True,
                    )
                    row_non_comp = True

        for bcol in ("audited", "restated"):
            b_val, b_err = _to_bool_or_none(row.get(bcol))
            if b_err:
                _add_issue(issues, "WARNING", "INVALID_BOOLEAN", "Financials", row_key, bcol, f"Giá trị boolean không hợp lệ ở {bcol}: {row.get(bcol)!r}.")
            elif b_val is not None:
                df_fin.at[idx, bcol] = b_val

        parsed_money: Dict[str, Optional[float]] = {}
        mult = float(unit_val) if unit_val is not None else 1.0
        for mcol in FINANCIALS_MONEY_FIELDS:
            raw_v = row.get(mcol)
            fval, err_kind = _to_finite_float(raw_v)
            if err_kind is None and fval is not None:
                norm_v = fval * mult
                df_fin.at[idx, mcol] = norm_v
                parsed_money[mcol] = norm_v
            else:
                parsed_money[mcol] = None
                if err_kind in {"non_finite", "parse_error", "bool_not_number"}:
                    df_fin.at[idx, mcol] = None
                    _add_issue(
                        issues, "WARNING", "INVALID_NUMERIC_INPUT", "Financials", row_key, mcol,
                        f"Giá trị không hợp lệ ({err_kind}) tại {mcol}: {raw_v!r}; đã đặt None trong dữ liệu chuẩn hóa (status: invalid_input).",
                        affected_metrics=mcol,
                    )

        if unit_val is not None:
            df_fin.at[idx, "unit"] = 1
            df_fin.at[idx, "_unit_normalized"] = True

        for ncol in FINANCIALS_NON_SCALED_NUMERIC:
            raw_v = row.get(ncol)
            fval, err_kind = _to_finite_float(raw_v)
            if err_kind is None and fval is not None:
                if ncol == "shares_outstanding" and not float(fval).is_integer():
                    _add_issue(issues, "WARNING", "NON_INTEGER_SHARES", "Financials", row_key, ncol, f"shares_outstanding có phần lẻ: {raw_v!r}.", "market_cap,PB")
                df_fin.at[idx, ncol] = fval
            elif err_kind in {"non_finite", "parse_error", "bool_not_number"}:
                df_fin.at[idx, ncol] = None
                _add_issue(
                    issues, "WARNING", "INVALID_NUMERIC_INPUT", "Financials", row_key, ncol,
                    f"Giá trị không hợp lệ tại {ncol}: {raw_v!r}; đã đặt None trong dữ liệu chuẩn hóa.",
                    affected_metrics="EPS,market_cap,PE,PB",
                )

        capex_v = parsed_money.get("capex")
        if capex_v is not None and capex_v < 0:
            _add_issue(issues, "WARNING", "NEGATIVE_CAPEX", "Financials", row_key, "capex", "capex âm (status: invalid_input).", "FCF,capex_to_revenue")

        ca_v = parsed_money.get("current_assets")
        inv_v = parsed_money.get("inventory_end")
        if ca_v is not None and inv_v is not None and inv_v > ca_v:
            _add_issue(issues, "WARNING", "INVENTORY_EXCEEDS_CA", "Financials", row_key, "inventory_end", "inventory_end > current_assets.", "quick_ratio")

        td_v = parsed_money.get("total_debt")
        tl_v = parsed_money.get("total_liabilities")
        if td_v is not None and tl_v is not None and td_v > tl_v:
            _add_issue(issues, "WARNING", "DEBT_EXCEEDS_LIABILITIES", "Financials", row_key, "total_debt", "total_debt > total_liabilities.", "debt_to_assets,debt_to_equity")

        rev_v = parsed_money.get("revenue")
        cogs_v = parsed_money.get("cogs")
        gp_v = parsed_money.get("gross_profit")
        if gp_v is not None and rev_v is not None and cogs_v is not None:
            _check_tie_out(issues, row_key, "gross_profit = revenue - cogs", gp_v, rev_v - cogs_v, rev_v, "gross_margin")

        pbt_v = parsed_money.get("profit_before_tax")
        int_v = parsed_money.get("interest_expense")
        ebit_v = parsed_money.get("ebit")
        if ebit_v is not None and pbt_v is not None and int_v is not None:
            _check_tie_out(issues, row_key, "ebit = PBT + interest_expense", ebit_v, pbt_v + int_v, ebit_v, "ebit_margin,interest_coverage")

        da_v = parsed_money.get("depreciation_amortization")
        ebitda_v = parsed_money.get("ebitda")
        if ebitda_v is not None and ebit_v is not None and da_v is not None:
            _check_tie_out(issues, row_key, "ebitda = ebit + D&A", ebitda_v, ebit_v + da_v, ebitda_v, "ebitda_margin,net_debt_to_ebitda")

        ae_v = parsed_money.get("assets_end")
        ee_v = parsed_money.get("equity_end")
        if ae_v is not None and tl_v is not None and ee_v is not None:
            _check_tie_out(issues, row_key, "assets_end = total_liabilities + equity_end", ae_v, tl_v + ee_v, ae_v, "liabilities_to_assets,ROE")

        nca_v = parsed_money.get("non_current_assets")
        if ae_v is not None and ca_v is not None and nca_v is not None:
            _check_tie_out(issues, row_key, "assets_end = CA + NCA", ae_v, ca_v + nca_v, ae_v, "vertical_bs")

        cl_v = parsed_money.get("current_liabilities")
        ncl_v = parsed_money.get("non_current_liabilities")
        if tl_v is not None and cl_v is not None and ncl_v is not None:
            _check_tie_out(issues, row_key, "total_liabilities = CL + NCL", tl_v, cl_v + ncl_v, tl_v, "liabilities_to_assets")

        cfo_v = parsed_money.get("operating_cash_flow")
        cfi_v = parsed_money.get("investing_cash_flow")
        cff_v = parsed_money.get("financing_cash_flow")
        ncf_v = parsed_money.get("net_cash_flow")
        if ncf_v is not None and cfo_v is not None and cfi_v is not None and cff_v is not None:
            _check_tie_out(issues, row_key, "net_cash_flow = CFO + CFI + CFF", ncf_v, cfo_v + cfi_v + cff_v, cfo_v, "cash_flow_reconciliation")

        cb_v = parsed_money.get("cash_begin")
        ce_v = parsed_money.get("cash_end")
        fx_v = parsed_money.get("fx_effect_on_cash") or 0.0
        if ce_v is not None and cb_v is not None and ncf_v is not None:
            _check_tie_out(issues, row_key, "cash_end = cash_begin + NCF + FX", ce_v, cb_v + ncf_v + fx_v, ce_v, "cash_flow_reconciliation")

        cash_v = parsed_money.get("cash")
        if cash_v is not None and ce_v is not None:
            _check_tie_out(issues, row_key, "cash (BS) = cash_end (CF)", cash_v, ce_v, ce_v, "cash_ratio,net_debt")

        if _row_has_financial_figures(parsed_money, df_fin, idx):
            populated_financial_keys.add(row_key)
        elif mode == "data" and yr_val is not None:
            _add_issue(
                issues,
                "WARNING",
                "METADATA_ONLY_ROW",
                "Financials",
                row_key,
                "revenue",
                "Dòng chỉ có thông tin định danh/khung, không có số liệu tài chính thực tế.",
                affected_metrics="all_metrics",
                non_comparable=True,
            )
            row_non_comp = True

        df_fin.at[idx, "_non_comparable"] = row_non_comp
        if row_non_comp:
            blocked_records["Financials"].append(row_key)

    if mode == "data" and len(valid_record_keys["Financials"]) == 0:
        _add_issue(
            issues, "ERROR", "EMPTY_FINANCIALS_DATA", "Financials", "ALL", "",
            "Workbook không có bản ghi tài chính hợp lệ nào trong chế độ data.",
        )
    elif mode == "data" and len(populated_financial_keys) == 0:
        _add_issue(
            issues, "ERROR", "NO_FINANCIAL_FIGURES_DATA", "Financials", "ALL", "",
            "Workbook chỉ chứa dòng khung/định danh, không có số liệu tài chính thực tế để kiểm tra ở chế độ data.",
        )

    for cid, scopes in scopes_by_company.items():
        if len(scopes) > 1:
            _add_issue(issues, "WARNING", "MIXED_STATEMENT_SCOPE", "Financials", cid, "statement_scope", f"Doanh nghiệp {cid} trộn phạm vi BCTC: {sorted(scopes)}.", "time_series_comparability", non_comparable=True)
    for cid, currs in currencies_by_company.items():
        if len(currs) > 1:
            _add_issue(issues, "WARNING", "MIXED_CURRENCY", "Financials", cid, "currency", f"Doanh nghiệp {cid} trộn đồng tiền: {sorted(currs)}.", "FCF,PB,money_benchmarks", non_comparable=True)
    for cid, yrs in years_by_company.items():
        if 2021 in yrs and 2020 not in yrs:
            _add_issue(issues, "WARNING", "MISSING_BASE_2020", "Financials", cid, "year", f"Thiếu năm 2020 cho {cid}; YoY 2021 và số bình quân đầu 2021 sẽ là N/A.", "YoY_2021,avg_balances")

    # 3. Validate Market_Monthly
    df_mkt = norm_sheets["Market_Monthly"]
    seen_mkt_keys: Set[Tuple[str, str]] = set()
    for idx, row in df_mkt.iterrows():
        cid = "" if _is_blank(row.get("company_id")) else str(row["company_id"]).strip().upper()
        pm = "" if _is_blank(row.get("period_month")) else str(row["period_month"]).strip()
        row_key = f"{cid or f'row_{idx+2}'}-{pm or 'NA'}"

        if not cid:
            _add_issue(issues, "ERROR", "MISSING_KEY", "Market_Monthly", row_key, "company_id", "Thiếu company_id.")
            continue
        df_mkt.at[idx, "company_id"] = cid
        if cid.startswith("SIM_"):
            _add_issue(issues, "WARNING", "SIMULATED_DATA_IN_REAL_SHEET", "Market_Monthly", row_key, "company_id", "Phát hiện mã mô phỏng SIM_* trong Market_Monthly.")

        if not pm:
            _add_issue(issues, "ERROR", "MISSING_KEY", "Market_Monthly", row_key, "period_month", "Thiếu period_month (khóa chính).")
        elif not PERIOD_MONTH_RE.match(pm):
            _add_issue(issues, "ERROR", "INVALID_PERIOD_MONTH", "Market_Monthly", row_key, "period_month", f"period_month sai định dạng YYYY-MM: {pm!r}.")
        else:
            df_mkt.at[idx, "period_month"] = pm
            valid_record_keys["Market_Monthly"].add(row_key)
            if pm < MIN_PERIOD_MONTH or pm > MAX_PERIOD_MONTH:
                _add_issue(issues, "WARNING", "PERIOD_MONTH_OUT_OF_RANGE", "Market_Monthly", row_key, "period_month", f"period_month={pm} ngoài phạm vi {MIN_PERIOD_MONTH}..{MAX_PERIOD_MONTH}.", "CAPM")
            key = (cid, pm)
            if key in seen_mkt_keys:
                _add_issue(issues, "ERROR", "DUPLICATE_KEY", "Market_Monthly", row_key, "company_id+period_month", f"Trùng khóa Market_Monthly: {key}.")
            seen_mkt_keys.add(key)

        d_norm, d_err = _normalize_date_str(row.get("price_date"))
        if d_err:
            _add_issue(issues, "WARNING", "INVALID_DATE", "Market_Monthly", row_key, "price_date", f"Ngày không hợp lệ: {row.get('price_date')!r}.", "CAPM")
        elif d_norm is not None:
            df_mkt.at[idx, "price_date"] = d_norm
            if pm and PERIOD_MONTH_RE.match(pm) and not d_norm.startswith(pm):
                _add_issue(issues, "WARNING", "PRICE_DATE_MONTH_MISMATCH", "Market_Monthly", row_key, "price_date", f"price_date={d_norm} không khớp period_month={pm}.", "CAPM")

        for ncol in ("adjusted_close", "stock_return", "market_return", "risk_free_rate_annual", "risk_free_rate"):
            raw_v = row.get(ncol)
            fval, err_kind = _to_finite_float(raw_v)
            if err_kind is None and fval is not None:
                df_mkt.at[idx, ncol] = fval
                if ncol == "adjusted_close" and fval <= 0:
                    _add_issue(issues, "WARNING", "NON_POSITIVE_PRICE", "Market_Monthly", row_key, ncol, "adjusted_close <= 0.", "CAPM")
            elif err_kind in {"non_finite", "parse_error", "bool_not_number"}:
                df_mkt.at[idx, ncol] = None
                _add_issue(issues, "WARNING", "INVALID_NUMERIC_INPUT", "Market_Monthly", row_key, ncol, f"Giá trị không hợp lệ tại {ncol}: {raw_v!r}; đã đặt None.", "CAPM")

        has_any_mkt_data = any(not _is_blank(row.get(c)) for c in ("adjusted_close", "stock_return", "market_return", "risk_free_rate"))
        _check_level_b_fields(issues, "Market_Monthly", row_key, row, req_fields_by_sheet.get("Market_Monthly", set()), mode, row_has_data=has_any_mkt_data or bool(cid or pm))
        if has_any_mkt_data and _is_blank(row.get("source")):
            _add_issue(issues, "WARNING", "MISSING_SOURCE", "Market_Monthly", row_key, "source", "Thiếu nguồn cho dòng Market_Monthly có dữ liệu.", "CAPM")

    # 4. Validate Transport_Operations
    df_to = norm_sheets["Transport_Operations"]
    df_to["_original_unit"] = None
    df_to["_unit_normalized"] = False
    seen_to_keys: Set[Tuple[str, int, str]] = set()
    for idx, row in df_to.iterrows():
        cid = "" if _is_blank(row.get("company_id")) else str(row["company_id"]).strip().upper()
        yr_raw = row.get("year")
        yr_val: Optional[int] = None
        if not _is_blank(yr_raw):
            f_yr, err_yr = _to_finite_float(yr_raw)
            if err_yr or f_yr is None or not float(f_yr).is_integer():
                _add_issue(issues, "ERROR", "INVALID_YEAR", "Transport_Operations", f"row_{idx+2}", "year", f"year không hợp lệ: {yr_raw!r}.")
            else:
                yr_val = int(f_yr)
                df_to.at[idx, "year"] = yr_val

        seg = "" if _is_blank(row.get("segment_id")) else str(row["segment_id"]).strip()
        row_key = f"{cid or f'row_{idx+2}'}-{yr_val or 'NA'}-{seg or 'NO_SEG'}"
        if cid.startswith("SIM_"):
            _add_issue(issues, "WARNING", "SIMULATED_DATA_IN_REAL_SHEET", "Transport_Operations", row_key, "company_id", "Phát hiện mã mô phỏng SIM_* trong Transport_Operations.")
        curr_norm = _validate_currency_value(
            issues,
            "Transport_Operations",
            row_key,
            row.get("currency"),
            missing_severity=missing_meta_sev,
            affected_metrics="fuel_expense,revenue",
        )
        if curr_norm:
            df_to.at[idx, "currency"] = curr_norm

        has_seg_data = any(not _is_blank(row.get(c)) for c in TRANSPORT_OPS_DATA_FIELDS)
        _check_level_b_fields(issues, "Transport_Operations", row_key, row, req_fields_by_sheet.get("Transport_Operations", set()), mode, row_has_data=has_seg_data)
        if has_seg_data and not (cid and yr_val is not None and seg):
            _add_issue(issues, "ERROR", "MISSING_KEY", "Transport_Operations", row_key, "company_id+year+segment_id", "Dòng phân khúc có dữ liệu nhưng thiếu khóa đầy đủ (company_id, year, segment_id).")

        if cid and yr_val is not None and seg:
            valid_record_keys["Transport_Operations"].add(row_key)
            key = (cid, yr_val, seg)
            if key in seen_to_keys:
                _add_issue(issues, "ERROR", "DUPLICATE_KEY", "Transport_Operations", row_key, "company_id+year+segment_id", f"Trùng khóa phân khúc: {key}.")
            seen_to_keys.add(key)

        scope = row.get("statement_scope")
        if not _is_blank(scope):
            scope_norm = str(scope).strip().lower()
            df_to.at[idx, "statement_scope"] = scope_norm
            if scope_norm not in VALID_SCOPES:
                _add_issue(issues, "ERROR", "INVALID_SCOPE", "Transport_Operations", row_key, "statement_scope", f"statement_scope không hợp lệ: {scope!r}.")
        elif has_seg_data:
            _add_issue(issues, "WARNING", "MISSING_SCOPE", "Transport_Operations", row_key, "statement_scope", "Thiếu statement_scope ở dòng phân khúc.")

        unit_val: Optional[int] = None
        if not _is_blank(row.get("unit")):
            f_u, err_u = _to_finite_float(row.get("unit"))
            if err_u or f_u is None or int(f_u) not in VALID_UNITS or float(f_u) != int(f_u):
                _add_issue(issues, "ERROR", "INVALID_UNIT", "Transport_Operations", row_key, "unit", f"unit phân khúc không hợp lệ: {row.get('unit')!r}.")
            else:
                unit_val = int(f_u)
                df_to.at[idx, "_original_unit"] = unit_val
        elif has_seg_data:
            _add_issue(issues, missing_meta_sev, "MISSING_UNIT", "Transport_Operations", row_key, "unit", "Thiếu unit ở dòng phân khúc có dữ liệu tiền.")

        d_norm, d_err = _normalize_date_str(row.get("period_end"))
        if d_err:
            _add_issue(issues, "WARNING", "INVALID_DATE", "Transport_Operations", row_key, "period_end", f"Ngày không hợp lệ: {row.get('period_end')!r}.")
        elif d_norm is not None:
            df_to.at[idx, "period_end"] = d_norm
            if yr_val is not None and not d_norm.startswith(f"{yr_val}-"):
                _add_issue(issues, "WARNING", "YEAR_PERIOD_END_MISMATCH", "Transport_Operations", row_key, "period_end", f"year={yr_val} không khớp năm của period_end={d_norm}.")

        mult = float(unit_val) if unit_val is not None else 1.0
        for mcol in TRANSPORT_MONEY_FIELDS:
            raw_v = row.get(mcol)
            fval, err_kind = _to_finite_float(raw_v)
            if err_kind is None and fval is not None:
                df_to.at[idx, mcol] = fval * mult
                if mcol == "fuel_expense" and fval < 0:
                    _add_issue(issues, "WARNING", "NEGATIVE_FUEL_EXPENSE", "Transport_Operations", row_key, mcol, "fuel_expense âm (status: invalid_input).", "fuel_cost_ratio")
            elif err_kind in {"non_finite", "parse_error", "bool_not_number"}:
                df_to.at[idx, mcol] = None
                _add_issue(issues, "WARNING", "INVALID_NUMERIC_INPUT", "Transport_Operations", row_key, mcol, f"Giá trị không hợp lệ tại {mcol}: {raw_v!r}; đã đặt None.", "industry_specific_ratios")

        if unit_val is not None:
            df_to.at[idx, "unit"] = 1
            df_to.at[idx, "_unit_normalized"] = True

        for ocol in ("port_throughput_teu", "port_capacity_teu", "shipping_volume_teu", "cargo_volume_ton", "fleet_vessels", "fleet_capacity_dwt", "fleet_capacity_teu", "warehouse_area_m2"):
            raw_v = row.get(ocol)
            fval, err_kind = _to_finite_float(raw_v)
            if err_kind is None and fval is not None:
                df_to.at[idx, ocol] = fval
                if ocol == "fleet_vessels" and not float(fval).is_integer():
                    _add_issue(issues, "WARNING", "NON_INTEGER_FLEET", "Transport_Operations", row_key, ocol, f"fleet_vessels có phần lẻ: {raw_v!r}.", "fleet_dwt_per_vessel,fleet_teu_per_vessel")
                if ocol != "warehouse_area_m2" and fval < 0:
                    _add_issue(issues, "WARNING", "NEGATIVE_OPS_METRIC", "Transport_Operations", row_key, ocol, f"{ocol} âm.", "industry_specific_ratios")
            elif err_kind in {"non_finite", "parse_error", "bool_not_number"}:
                df_to.at[idx, ocol] = None
                _add_issue(issues, "WARNING", "INVALID_NUMERIC_INPUT", "Transport_Operations", row_key, ocol, f"Giá trị không hợp lệ tại {ocol}: {raw_v!r}; đã đặt None.", "industry_specific_ratios")

    # 5. Validate Sources + field_name existence + linkage to actual records
    df_src = norm_sheets["Sources"]
    seen_src_keys: Set[Tuple[str, str, str]] = set()
    for idx, row in df_src.iterrows():
        ds = "" if _is_blank(row.get("dataset")) else str(row["dataset"]).strip()
        rk = "" if _is_blank(row.get("record_key")) else str(row["record_key"]).strip()
        fn = "" if _is_blank(row.get("field_name")) else str(row["field_name"]).strip()
        row_key = f"{ds or 'NA'}:{rk or 'NA'}:{fn or f'row_{idx+2}'}"

        _check_level_b_fields(issues, "Sources", row_key, row, req_fields_by_sheet.get("Sources", set()), mode, row_has_data=True)
        if ds and ds not in VALID_DATASETS:
            _add_issue(issues, "ERROR", "INVALID_DATASET", "Sources", row_key, "dataset", f"dataset không hợp lệ: {ds!r}.")
        if not (ds and rk and fn):
            _add_issue(issues, "ERROR", "MISSING_KEY", "Sources", row_key, "dataset+record_key+field_name", "Thiếu khóa chính trong Sources.")
        else:
            key = (ds, rk, fn)
            if key in seen_src_keys:
                _add_issue(issues, "ERROR", "DUPLICATE_KEY", "Sources", row_key, "dataset+record_key+field_name", f"Trùng khóa Sources: {key}.")
            seen_src_keys.add(key)

            expected_ds_fields = EXPECTED_HEADERS.get(ds)
            if expected_ds_fields and fn not in expected_ds_fields:
                _add_issue(
                    issues, "WARNING", "UNKNOWN_SOURCE_FIELD", "Sources", row_key, "field_name",
                    f"field_name={fn!r} không tồn tại trong schema/Data Dictionary của dataset {ds}.",
                )

            if ds in valid_record_keys and rk not in valid_record_keys[ds]:
                _add_issue(
                    issues, "WARNING", "ORPHAN_SOURCE_RECORD", "Sources", row_key, "record_key",
                    f"record_key={rk!r} không tìm thấy bản ghi tương ứng trong sheet {ds}.",
                )

        if _is_blank(row.get("source_url")):
            _add_issue(issues, "WARNING", "MISSING_SOURCE_URL", "Sources", row_key, "source_url", "Thiếu source_url trong Sources.")
        d_norm, d_err = _normalize_date_str(row.get("access_date"))
        if _is_blank(row.get("access_date")):
            _add_issue(issues, "WARNING", "MISSING_ACCESS_DATE", "Sources", row_key, "access_date", "Thiếu access_date trong Sources.")
        elif d_err:
            _add_issue(issues, "WARNING", "INVALID_DATE", "Sources", row_key, "access_date", f"access_date không hợp lệ: {row.get('access_date')!r}.")
        elif d_norm is not None:
            df_src.at[idx, "access_date"] = d_norm

    # 6. Validate optional output status values
    for out_sh, st_col in [("Ratio_Results", "status"), ("Industry_Benchmark", "status")]:
        df_o = norm_sheets.get(out_sh)
        if df_o is not None and not df_o.empty and st_col in df_o.columns:
            for idx, row in df_o.iterrows():
                st = row.get(st_col)
                if not _is_blank(st) and str(st).strip() not in VALID_STATUSES:
                    _add_issue(issues, "WARNING", "INVALID_STATUS_VALUE", out_sh, f"row_{idx+2}", st_col, f"status không nằm trong 7 mã chuẩn: {st!r}.")

    err_count = sum(1 for i in issues if i.severity == "ERROR")
    warn_count = sum(1 for i in issues if i.severity == "WARNING")
    return ValidationResult(
        is_valid=(err_count == 0),
        source_path=str(path),
        sheets=norm_sheets,
        issues=issues,
        blocked_records=blocked_records,
        summary={
            "mode": mode,
            "errors": err_count,
            "warnings": warn_count,
            "fatal_stop": False,
            "financials_rows": len(df_fin),
            "populated_financial_rows": len(populated_financial_keys),
            "market_monthly_rows": len(df_mkt),
            "transport_operations_rows": len(df_to),
            "sources_rows": len(df_src),
            "non_comparable_rows": len(blocked_records["Financials"]),
        },
    )


def export_validation_log(result: ValidationResult, output_path: str | Path) -> Path:
    """Export validation log to CSV/XLSX without touching the source workbook."""
    out = Path(output_path)
    if out.resolve() == Path(result.source_path).resolve():
        raise ValueError("Không được ghi đè nhật ký lên workbook đầu vào.")
    out.parent.mkdir(parents=True, exist_ok=True)
    df_log = result.issues_df()
    if out.suffix.lower() == ".csv":
        df_log.to_csv(out, index=False, encoding="utf-8-sig")
    else:
        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            df_log.to_excel(writer, sheet_name="Validation_Log", index=False)
            pd.DataFrame([result.summary]).to_excel(writer, sheet_name="Summary", index=False)
    return out


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Validate IS61A input workbook without modifying source.")
    parser.add_argument("workbook", nargs="?", default="assets/input_template.xlsx", help="Path to .xlsx file")
    parser.add_argument("--mode", choices=["data", "template"], default="data", help="Validation mode")
    parser.add_argument("--log-out", default="", help="Optional output path (.csv or .xlsx) for error/warning log")
    args = parser.parse_args()

    res = validate_workbook(args.workbook, mode=args.mode)
    print(f"mode={args.mode} | is_valid={res.is_valid} | errors={res.summary.get('errors')} | warnings={res.summary.get('warnings')}")
    for it in res.issues:
        print(f"[{it.severity}] {it.code} | {it.sheet} | {it.row_key} | {it.field}: {it.message}")
    if args.log_out:
        saved = export_validation_log(res, args.log_out)
        print(f"Log exported to: {saved}")
    if not res.is_valid:
        sys.exit(1)
