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
    seen_fin_keys: Set[Tuple[str, int]] = set()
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

        curr = row.get("currency")
        if _is_blank(curr):
            _add_issue(issues, missing_meta_sev, "MISSING_CURRENCY", "Financials", row_key, "currency", "Thiếu currency trong Financials.")
            curr_norm = ""
        else:
            curr_norm = str(curr).strip().upper()
            df_fin.at[idx, "currency"] = curr_norm
            currencies_by_company.setdefault(cid, set()).add(curr_norm)
            if curr_norm not in {"VND", "USD"}:
                _add_issue(issues, "WARNING", "FX_RATE_REQUIRED", "Financials", row_key, "currency", f"Đồng tiền {curr_norm} cần tỷ giá có nguồn xác minh nếu quy đổi VND.", "FCF,PB,money_benchmarks")

        unit_val: Optional[int] = None
        if _is_blank(row.get("unit")):
            _add_issue(issues, missing_meta_sev, "MISSING_UNIT", "Financials", row_key, "unit", "Thiếu unit trong Financials.")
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
                _add_issue(issues, "WARNING", "INVALID_PERIOD_RANGE", "Financials", row_key, "period_start+period_end", "period_end < period_start.", "time_series_comparability", non_comparable=True)
                row_non_comp = True
            else:
                months_len = (end_ts.year - start_ts.year) * 12 + (end_ts.month - start_ts.month) + 1
                df_fin.at[idx, "_period_months"] = months_len
                if not (11 <= months_len <= 13):
                    _add_issue(
                        issues, "WARNING", "NON_ANNUAL_PERIOD_LENGTH", "Financials", row_key, "period_start+period_end",
                        f"Độ dài kỳ báo cáo là {months_len} tháng (khác chuẩn 12 tháng; không so sánh trực tiếp với kỳ 12 tháng).",
                        affected_metrics="annual_ratios,benchmark",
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

        df_fin.at[idx, "_non_comparable"] = row_non_comp
        if
