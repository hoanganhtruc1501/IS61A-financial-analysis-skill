"""
tests/test_formulas.py

Bộ 16 bài kiểm thử đơn vị và tích hợp cho:
- financial-analysis-skill/scripts/financial_ratios.py (51 chỉ tiêu)
- financial-analysis-skill/scripts/cash_flow_analysis.py (5 chỉ tiêu)
- financial-analysis-skill/scripts/dupont_analysis.py (2 chỉ tiêu)
- Tích hợp validate_data.py, sample_data.xlsx / expected_results.xlsx và industry_benchmark.py.

Chạy bằng `pytest tests/test_formulas.py` hoặc trực tiếp `python tests/test_formulas.py`.
"""

from __future__ import annotations

import math
import sys
import traceback
from pathlib import Path
from typing import Any, Dict, Tuple

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "financial-analysis-skill" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cash_flow_analysis import analyze_cash_flow  # noqa: E402
from dupont_analysis import analyze_dupont  # noqa: E402
from financial_ratios import (  # noqa: E402
    RATIO_RESULTS_COLUMNS,
    STATUS_INVALID_DENOM,
    STATUS_INVALID_INPUT,
    STATUS_MISSING,
    STATUS_NOT_APPLICABLE,
    STATUS_NOT_COMPARABLE,
    STATUS_OK,
    STATUS_ZERO_DENOM,
    VALID_STATUSES,
    calculate_financial_ratios,
    parse_traceable_source,
)


def _get_metric(df: pd.DataFrame, metric: str, company_id: str | None = None, year: int | None = None) -> pd.Series:
    sub = df[df["metric"] == metric]
    if company_id is not None:
        sub = sub[sub["company_id"].astype(str).str.upper() == company_id.upper()]
    if year is not None:
        sub = sub[sub["year"].astype(int) == int(year)]
    assert len(sub) == 1, f"Kỳ vọng đúng 1 dòng cho ({company_id}, {year}, {metric}), thực tế={len(sub)}"
    return sub.iloc[0]


def _parse_expected_value(raw_val: Any) -> Tuple[bool, float | None]:
    if raw_val is None or pd.isna(raw_val):
        return True, None
    if isinstance(raw_val, str):
        s = raw_val.strip()
        if s == "" or s.upper() in {"N/A", "NA", "NONE", "NULL", "-"}:
            return True, None
        if s.endswith("%"):
            return False, float(s[:-1].strip().replace(",", ".")) / 100.0
        return False, float(s.replace(",", "."))
    return False, float(raw_val)


def _build_full_58_dataset() -> Tuple[pd.DataFrame, pd.DataFrame]:
    fin_rows = [
        {
            "company_id": "VSC_SIM",
            "industry_icb_l3": "502060",
            "year": 2021,
            "statement_scope": "consolidated",
            "period_start": "2021-01-01",
            "period_end": "2021-12-31",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_SIM_2021",
            "revenue": 800.0,
        },
        {
            "company_id": "VSC_SIM",
            "industry_icb_l3": "502060",
            "year": 2024,
            "statement_scope": "consolidated",
            "period_start": "2024-01-01",
            "period_end": "2024-12-31",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_SIM_2024",
            "revenue": 800.0,
            "net_income": 80.0,
            "assets_end": 1000.0,
            "equity_end": 500.0,
            "operating_cash_flow": 100.0,
        },
        {
            "company_id": "VSC_SIM",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "period_start": "2025-01-01",
            "period_end": "2025-12-31",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_SIM_2025",
            "revenue": 1000.0,
            "cogs": 600.0,
            "gross_profit": 400.0,
            "ebit": 200.0,
            "depreciation_amortization": 50.0,
            "ebitda": 250.0,
            "interest_expense": 40.0,
            "net_income": 100.0,
            "net_income_parent": 90.0,
            "assets_begin": 1000.0,
            "assets_end": 1000.0,
            "equity_begin": 500.0,
            "equity_end": 500.0,
            "equity_parent_begin": 450.0,
            "equity_parent_end": 450.0,
            "current_assets": 400.0,
            "current_liabilities": 200.0,
            "cash": 150.0,
            "inventory_begin": 100.0,
            "inventory_end": 100.0,
            "receivables_begin": 200.0,
            "receivables_end": 200.0,
            "payables_begin": 120.0,
            "payables_end": 120.0,
            "net_ppe_begin": 500.0,
            "net_ppe_end": 500.0,
            "credit_sales": 800.0,
            "purchases": 480.0,
            "total_liabilities": 500.0,
            "total_debt": 400.0,
            "operating_cash_flow": 160.0,
            "investing_cash_flow": -60.0,
            "financing_cash_flow": -50.0,
            "capex": 60.0,
            "net_cash_flow": 50.0,
            "cash_begin": 100.0,
            "cash_end": 150.0,
            "fx_effect_on_cash": 0.0,
            "price_date": "2025-12-31",
            "stock_price": 18.0,
            "shares_outstanding": 50,
            "eps": 2.0,
        },
    ]
    to_rows = [
        {
            "company_id": "VSC_SIM",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "segment_id": "ALL",
            "segment_revenue": 600.0,
            "segment_profit": 90.0,
            "port_throughput_teu": 300.0,
            "port_capacity_teu": 400.0,
            "shipping_volume_teu": 200.0,
            "cargo_volume_ton": 1500.0,
            "fuel_expense": 120.0,
            "fleet_vessels": 10,
            "fleet_capacity_dwt": 50000.0,
            "fleet_capacity_teu": 4000.0,
            "source": "OPS_SIM_2025",
        }
    ]
    return pd.DataFrame(fin_rows), pd.DataFrame(to_rows)


# =============================================================================
# TEST 01: Dữ liệu mô phỏng SIM_A
# =============================================================================
def test_01_simulated_data_basic():
    df = pd.DataFrame(
        [
            {
                "company_id": "SIM_A",
                "industry_icb_l3": "DEMO",
                "year": 2024,
                "statement_scope": "consolidated",
                "currency": "USD",
                "unit": 1,
                "source": "Lumen mô phỏng",
                "revenue": 20_000_000,
                "net_income": 2_220_000,
                "operating_cash_flow": 2_100_000,
            },
            {
                "company_id": "SIM_A",
                "industry_icb_l3": "DEMO",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "USD",
                "unit": 1,
                "source": "Lumen mô phỏng",
                "revenue": 24_000_000,
                "net_income": 2_400_000,
                "operating_cash_flow": 200_000,
            },
        ]
    )
    res = calculate_financial_ratios(df)
    assert math.isclose(_get_metric(res, "ROS", "SIM_A", 2024)["value"], 0.111, rel_tol=1e-9)
    assert math.isclose(_get_metric(res, "ROS", "SIM_A", 2025)["value"], 0.10, rel_tol=1e-9)
    assert math.isclose(_get_metric(res, "revenue_growth", "SIM_A", 2025)["value"], 0.20, rel_tol=1e-9)
    assert math.isclose(_get_metric(res, "ocf_growth", "SIM_A", 2025)["value"], (200_000 - 2_100_000) / 2_100_000, rel_tol=1e-9)
    roa_25 = _get_metric(res, "ROA", "SIM_A", 2025)
    assert roa_25["status"] == STATUS_MISSING and pd.isna(roa_25["value"])


# =============================================================================
# TEST 02: Đối chiếu đầy đủ sample_data.xlsx với expected_results.xlsx
# =============================================================================
def test_02_excel_sample_matches_expected_results():
    tests_dir = Path(__file__).resolve().parent
    sample_path = tests_dir / "sample_data.xlsx"
    expected_path = tests_dir / "expected_results.xlsx"
    assert sample_path.is_file(), f"Không tìm thấy {sample_path}"
    assert expected_path.is_file(), f"Không tìm thấy {expected_path}"

    xl_sample = pd.ExcelFile(sample_path)
    fin_sheet = "Financials" if "Financials" in xl_sample.sheet_names else xl_sample.sheet_names[0]
    fin_df = pd.read_excel(sample_path, sheet_name=fin_sheet)
    to_df = (
        pd.read_excel(sample_path, sheet_name="Transport_Operations")
        if "Transport_Operations" in xl_sample.sheet_names
        else None
    )

    xl_exp = pd.ExcelFile(expected_path)
    if "Expected" in xl_exp.sheet_names:
        exp_sheet = "Expected"
    elif "Expected_Results" in xl_exp.sheet_names:
        exp_sheet = "Expected_Results"
    else:
        exp_sheet = xl_exp.sheet_names[0]
    exp_df = pd.read_excel(expected_path, sheet_name=exp_sheet)

    col_map = {str(c).strip().lower(): c for c in exp_df.columns}
    for req in ("company_id", "year", "metric"):
        assert req in col_map, f"Thiếu cột bắt buộc {req!r} trong {expected_path.name}: {list(exp_df.columns)}"

    val_col = None
    for cand in ("expected", "expected_value", "value"):
        if cand in col_map:
            val_col = col_map[cand]
            break
    assert val_col is not None, (
        "Không tìm thấy cột giá trị kỳ vọng ('expected' / 'expected_value' / 'value') "
        f"trong {expected_path.name}. Các cột hiện có: {list(exp_df.columns)}"
    )

    cid_col = col_map["company_id"]
    year_col = col_map["year"]
    metric_col = col_map["metric"]
    status_col = col_map.get("expected_status") or col_map.get("status")

    exp_df = exp_df.dropna(subset=[cid_col, year_col, metric_col])
    assert len(exp_df) > 0, "expected_results.xlsx không có dòng dữ liệu nào"

    r_main = calculate_financial_ratios(fin_df, transport_df=to_df)
    r_cf = analyze_cash_flow(fin_df)["ratios"]
    r_dp = analyze_dupont(fin_df, ratios_df=r_main)["ratios"]
    combined = pd.concat([r_main, r_cf, r_dp], ignore_index=True)

    checked_numeric = 0
    checked_na = 0

    for _, erow in exp_df.iterrows():
        cid = str(erow[cid_col]).strip().upper()
        year = int(float(erow[year_col]))
        metric = str(erow[metric_col]).strip()
        actual = _get_metric(combined, metric, cid, year)

        if status_col is not None and pd.notna(erow.get(status_col)):
            assert actual["status"] == str(erow[status_col]).strip()

        is_na, exp_num = _parse_expected_value(erow[val_col])
        if is_na:
            assert actual["status"] != STATUS_OK, f"Kỳ vọng N/A tại ({cid}, {year}, {metric}), nhận ok"
            assert pd.isna(actual["value"]), f"Kỳ vọng value=NaN tại ({cid}, {year}, {metric}), nhận {actual['value']}"
            checked_na += 1
        else:
            assert actual["status"] == STATUS_OK, (
                f"Kỳ vọng {exp_num} tại ({cid}, {year}, {metric}) nhưng status={actual['status']!r} "
                f"(warning={actual['warning']!r}). Hãy kiểm tra cột statement_scope trong tests/sample_data.xlsx."
            )
            assert pd.notna(actual["value"])
            assert math.isclose(float(actual["value"]), float(exp_num), rel_tol=1e-4, abs_tol=1e-5), (
                f"Sai lệch tại ({cid}, {year}, {metric}): thực tế={actual['value']}, kỳ vọng={exp_num}"
            )
            checked_numeric += 1

    assert checked_numeric + checked_na == len(exp_df)
    assert checked_numeric >= 1 and checked_na >= 1


# =============================================================================
# TEST 03: Schema 15 cột và đủ 7 trạng thái chuẩn
# =============================================================================
def test_03_schema_15_columns_and_7_statuses():
    df = pd.DataFrame(
        [
            {
                "company_id": "S7",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "separate",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_S7",
                "revenue": 100.0,
                "net_income": 10.0,
                "interest_expense": 0.0,
                "ebit": 20.0,
                "equity_begin": 100.0,
                "equity_end": -50.0,
                "total_debt": 50.0,
                "capex": -10.0,
                "operating_cash_flow": 30.0,
            }
        ]
    )
    r_main = calculate_financial_ratios(df)
    r_cf = analyze_cash_flow(df)["ratios"]
    r_dp = analyze_dupont(df, ratios_df=r_main)["ratios"]
    all_r = pd.concat([r_main, r_cf, r_dp], ignore_index=True)

    assert list(r_main.columns) == RATIO_RESULTS_COLUMNS
    assert list(r_cf.columns) == RATIO_RESULTS_COLUMNS
    assert list(r_dp.columns) == RATIO_RESULTS_COLUMNS
    assert set(all_r["status"]).issubset(set(VALID_STATUSES))

    seen = set(all_r["status"])
    for st in VALID_STATUSES:
        assert st in seen, f"Thiếu trạng thái chuẩn {st!r} trong kiểm thử 7 trạng thái; hiện có: {seen}"


# =============================================================================
# TEST 04: Đối chiếu GIÁ TRỊ cho ĐỦ 58/58 công thức tài chính (kể cả ocf_margin)
# =============================================================================
def test_04_all_58_financial_formulas_exact():
    fin_df, to_df = _build_full_58_dataset()
    r_main = calculate_financial_ratios(fin_df, transport_df=to_df)
    r_cf = analyze_cash_flow(fin_df)["ratios"]
    r_dp = analyze_dupont(fin_df, ratios_df=r_main)["ratios"]

    m_2025 = r_main[(r_main["company_id"] == "VSC_SIM") & (r_main["year"] == 2025)]
    cf_2025 = r_cf[(r_cf["company_id"] == "VSC_SIM") & (r_cf["year"] == 2025)]
    dp_2025 = r_dp[(r_dp["company_id"] == "VSC_SIM") & (r_dp["year"] == 2025)]

    dio_expected = (100.0 / 600.0) * 365.0
    expected_main: Dict[str, float] = {
        # Nhóm 1 (7)
        "gross_margin": 0.4,
        "ebit_margin": 0.2,
        "ebitda_margin": 0.25,
        "ROS": 0.1,
        "ROA": 0.1,
        "ROE": 0.2,
        "ROE_PARENT": 0.2,
        # Nhóm 2 (4)
        "current_ratio": 2.0,
        "quick_ratio": 1.5,
        "cash_ratio": 0.75,
        "working_capital": 200.0,
        # Nhóm 3 (5)
        "ATO": 1.0,
        "fixed_asset_turnover": 2.0,
        "inventory_turnover": 6.0,
        "receivables_turnover": 5.0,
        "payables_turnover": 5.0,
        # Nhóm 4 (7)
        "liabilities_to_assets": 0.5,
        "liabilities_to_equity": 1.0,
        "debt_to_assets": 0.4,
        "debt_to_equity": 0.8,
        "interest_coverage": 5.0,
        "net_debt": 250.0,
        "net_debt_to_ebitda": 1.0,
        # Nhóm 5 (6)
        "revenue_growth": 0.25,
        "net_income_growth": 0.25,
        "asset_growth": 0.0,
        "equity_growth": 0.0,
        "ocf_growth": 0.6,
        "revenue_cagr": (1000.0 / 800.0) ** 0.25 - 1.0,
        # Nhóm 7 (9)
        "DSO": 73.0,
        "DIO": dio_expected,
        "DPO": 73.0,
        "CCC": 73.0 + dio_expected - 73.0,
        "DSO_CREDIT": 91.25,
        "DPO_CREDIT": 91.25,
        "CCC_CREDIT": 91.25 + dio_expected - 91.25,
        "receivables_turnover_credit": 4.0,
        "payables_turnover_credit": 4.0,
        # Nhóm 9 (4)
        "EPS": 2.0,
        "market_cap": 900.0,
        "PE": 9.0,
        "PB": 2.0,
        # Nhóm 11 (9)
        "fixed_asset_intensity": 0.5,
        "port_utilization": 0.75,
        "port_revenue_per_teu": 2.0,
        "shipping_revenue_per_teu": 3.0,
        "revenue_per_ton": 0.4,
        "fuel_cost_ratio": 0.2,
        "segment_margin": 0.15,
        "fleet_dwt_per_vessel": 5000.0,
        "fleet_teu_per_vessel": 400.0,
    }
    expected_cf: Dict[str, float] = {
        "ocf_margin": 160.0 / 1000.0,
        "ocf_to_net_income": 160.0 / 100.0,
        "ocf_to_debt": 160.0 / 400.0,
        "FCF": 160.0 - 60.0,
        "capex_to_revenue": 60.0 / 1000.0,
    }
    expected_dp: Dict[str, float] = {
        "EM": 2.0,
        "ROE_DUPONT": 0.2,
    }

    assert set(m_2025["metric"]) == set(expected_main.keys())
    assert set(cf_2025["metric"]) == set(expected_cf.keys())
    assert set(dp_2025["metric"]) == set(expected_dp.keys())

    checked = 0
    for df_part, exp_map in ((m_2025, expected_main), (cf_2025, expected_cf), (dp_2025, expected_dp)):
        for metric, exp_val in exp_map.items():
            row = _get_metric(df_part, metric)
            assert row["status"] == STATUS_OK, f"{metric} lỗi: {row['status']} ({row['warning']})"
            assert math.isclose(float(row["value"]), exp_val, rel_tol=1e-9, abs_tol=1e-9), (
                f"Sai giá trị {metric}: thực tế={row['value']}, kỳ vọng={exp_val}"
            )
            checked += 1

    assert checked == 58, f"Phải đối chiếu giá trị đủ 58/58 chỉ tiêu, thực tế={checked}"


# =============================================================================
# TEST 05: Liên kết giữa các công thức
# =============================================================================
def test_05_formula_cross_links():
    fin_df, to_df = _build_full_58_dataset()
    r_main = calculate_financial_ratios(fin_df, transport_df=to_df)
    r_dp = analyze_dupont(fin_df, ratios_df=r_main)["ratios"]
    m = pd.concat([r_main, r_dp], ignore_index=True)

    def val(name: str) -> float:
        return float(_get_metric(m, name, "VSC_SIM", 2025)["value"])

    assert abs(val("ROE") - val("ROS") * val("ATO") * val("EM")) <= 1e-10
    assert abs(val("ROE") - val("ROE_DUPONT")) <= 1e-10
    assert math.isclose(val("DSO"), 365.0 / val("receivables_turnover"), rel_tol=1e-10)
    assert math.isclose(val("DIO"), 365.0 / val("inventory_turnover"), rel_tol=1e-10)
    assert math.isclose(val("DPO"), 365.0 / val("payables_turnover"), rel_tol=1e-10)
    assert math.isclose(val("DSO_CREDIT"), 365.0 / val("receivables_turnover_credit"), rel_tol=1e-10)
    assert math.isclose(val("DPO_CREDIT"), 365.0 / val("payables_turnover_credit"), rel_tol=1e-10)
    assert math.isclose(val("CCC"), val("DSO") + val("DIO") - val("DPO"), rel_tol=1e-10)
    assert math.isclose(val("CCC_CREDIT"), val("DSO_CREDIT") + val("DIO") - val("DPO_CREDIT"), rel_tol=1e-10)


# =============================================================================
# TEST 06: Doanh thu âm và số dư bất thường
# =============================================================================
def test_06_negative_revenue_and_abnormal_balances():
    df = pd.DataFrame(
        [
            {
                "company_id": "ABN",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_ABN",
                "revenue": -500.0,
                "net_income": 10.0,
                "current_assets": 100.0,
                "inventory_end": 150.0,
                "current_liabilities": 50.0,
                "assets_begin": -10.0,
                "assets_end": 100.0,
                "operating_cash_flow": 40.0,
                "capex": -20.0,
            }
        ]
    )
    r_main = calculate_financial_ratios(df)
    r_cf = analyze_cash_flow(df)["ratios"]

    assert _get_metric(r_main, "ROS")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(r_main, "quick_ratio")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(r_main, "ROA")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(r_cf, "ocf_margin")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(r_cf, "FCF")["status"] == STATUS_INVALID_INPUT


# =============================================================================
# TEST 07: Tích hợp validate_data.py
# =============================================================================
def test_07_validate_data_integration():
    df = pd.DataFrame(
        [
            {
                "company_id": "VAL1",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "_unit_normalized": True,
                "_period_months": 6,
                "source": "BCTC_6M",
                "revenue": 1_000_000.0,
                "net_income": 100_000.0,
                "current_assets": 400_000.0,
                "current_liabilities": 200_000.0,
                "operating_cash_flow": 150_000.0,
                "capex": 50_000.0,
            }
        ]
    )
    issues = [
        {
            "severity": "WARNING",
            "code": "NON_ANNUAL_PERIOD_LENGTH",
            "sheet": "Financials",
            "row_key": "VAL1-2025",
            "field": "period_end",
            "message": "Kỳ báo cáo 6 tháng không so sánh với kỳ 12 tháng",
            "affected_metrics": "annual_ratios,benchmark",
            "non_comparable": True,
        }
    ]
    r_main = calculate_financial_ratios(df, validation_issues=issues, apply_unit_multiplier=True)
    r_cf = analyze_cash_flow(df, validation_issues=issues, apply_unit_multiplier=True)["ratios"]

    assert _get_metric(r_main, "ROS")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r_cf, "FCF")["status"] == STATUS_NOT_COMPARABLE
    # Chỉ tiêu bảng cân đối (stock/stock) vẫn tính được nhưng gắn cảnh báo kỳ ngắn và không đạt benchmark
    cr = _get_metric(r_main, "current_ratio")
    assert cr["status"] == STATUS_OK and math.isclose(float(cr["value"]), 2.0)
    assert parse_traceable_source(cr["source"])["benchmark_eligible"] == "false"


# =============================================================================
# TEST 08: Chỉ tiêu thị trường và quy đổi tỷ giá
# =============================================================================
def test_08_market_ratios_and_fx_conversion():
    df = pd.DataFrame(
        [
            {
                "company_id": "FXCO",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "period_start": "2025-01-01",
                "period_end": "2025-12-31",
                "currency": "USD",
                "unit": 1,
                "source": "BCTC_USD",
                "operating_cash_flow": 1000.0,
                "capex": 200.0,
                "equity_parent_end": 100.0,
                "price_date": "2025-12-31",
                "stock_price": 25_000.0,
                "shares_outstanding": 200,
                "eps": 2_500.0,
            }
        ]
    )
    # Chưa có tỷ giá -> FCF và PB phải not_comparable
    r_main_no_fx = calculate_financial_ratios(df)
    r_cf_no_fx = analyze_cash_flow(df)["ratios"]
    assert _get_metric(r_cf_no_fx, "FCF")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r_main_no_fx, "PB")["status"] == STATUS_NOT_COMPARABLE

    # Có tỷ giá xác minh 25,000 VND/USD
    fx = {("USD", 2025): 25_000.0}
    r_main_fx = calculate_financial_ratios(df, fx_rates_to_vnd=fx)
    r_cf_fx = analyze_cash_flow(df, fx_rates_to_vnd=fx)["ratios"]

    assert math.isclose(float(_get_metric(r_cf_fx, "FCF")["value"]), 800.0 * 25_000.0, rel_tol=1e-9)
    assert math.isclose(float(_get_metric(r_main_fx, "market_cap")["value"]), 5_000_000.0, rel_tol=1e-9)
    assert math.isclose(float(_get_metric(r_main_fx, "PE")["value"]), 10.0, rel_tol=1e-9)
    assert math.isclose(float(_get_metric(r_main_fx, "PB")["value"]), 5_000_000.0 / (100.0 * 25_000.0), rel_tol=1e-9)


# =============================================================================
# TEST 09: Chỉ tiêu đặc thù ngành vận tải, cảng biển và logistics
# =============================================================================
def test_09_industry_specific_transport_ratios():
    to_df = pd.DataFrame(
        [
            {
                "company_id": "PORT_X",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "segment_id": "PORT",
                "segment_revenue": 1_000_000.0,
                "segment_profit": 250_000.0,
                "port_throughput_teu": 1200.0,
                "port_capacity_teu": 1000.0,
                "fleet_vessels": 2.5,  # không nguyên -> invalid_input
                "fleet_capacity_dwt": 10_000.0,
                "source": "OPS_PORT_X",
            }
        ]
    )
    r = calculate_financial_ratios(pd.DataFrame(), transport_df=to_df)
    pu = _get_metric(r, "port_utilization__PORT")
    assert pu["status"] == STATUS_OK and math.isclose(float(pu["value"]), 1.2)
    assert "100%" in str(pu["warning"])
    assert _get_metric(r, "fleet_dwt_per_vessel__PORT")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(r, "shipping_revenue_per_teu__PORT")["status"] == STATUS_NOT_APPLICABLE


# =============================================================================
# TEST 10: Phân tích dòng tiền và đối chiếu số dư tiền
# =============================================================================
def test_10_cash_flow_analysis_and_reconciliation():
    df = pd.DataFrame(
        [
            {
                "company_id": "CF1",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_CF1",
                "revenue": 1000.0,
                "net_income": 100.0,
                "total_debt": 400.0,
                "operating_cash_flow": 160.0,
                "investing_cash_flow": -60.0,
                "financing_cash_flow": -50.0,
                "capex": 60.0,
                "net_cash_flow": 50.0,
                "cash_begin": 100.0,
                "cash_end": 150.0,
                "cash": 150.0,
            }
        ]
    )
    out = analyze_cash_flow(df)
    summary = out["summary"].iloc[0]
    assert bool(summary["ncf_reconciled"]) is True
    # Thiếu fx_effect_on_cash -> không tự giả định fx = 0 để kết luận reconciled
    assert summary["cash_reconciliation_status"] == "unverified_missing_fx"
    assert bool(summary["cash_reconciled"]) is False

    df["fx_effect_on_cash"] = 0.0
    out2 = analyze_cash_flow(df)
    summary2 = out2["summary"].iloc[0]
    assert summary2["cash_reconciliation_status"] == "reconciled"
    assert bool(summary2["cash_reconciled"]) is True


# =============================================================================
# TEST 11: DuPont, đối chiếu ROE trực tiếp và metadata benchmark
# =============================================================================
def test_11_dupont_and_benchmark_metadata():
    fin_df, _ = _build_full_58_dataset()
    r_main = calculate_financial_ratios(fin_df)
    dp_ok = analyze_dupont(fin_df, ratios_df=r_main)
    row_dp = _get_metric(dp_ok["ratios"], "ROE_DUPONT", "VSC_SIM", 2025)
    assert row_dp["status"] == STATUS_OK
    assert math.isclose(float(row_dp["value"]), 0.2, rel_tol=1e-10)

    meta_ok = parse_traceable_source(row_dp["source"])
    assert meta_ok["source"] == "BCTC_SIM_2025"
    assert meta_ok["scope"] == "consolidated"
    assert meta_ok["benchmark_eligible"] == "true"

    # Cố tình tạo sai lệch giữa ROE trực tiếp và ROE_DUPONT -> phải chặn benchmark
    tampered = r_main.copy()
    mask_roe = (tampered["company_id"] == "VSC_SIM") & (tampered["year"] == 2025) & (tampered["metric"] == "ROE")
    tampered.loc[mask_roe, "value"] = 0.25
    dp_bad = analyze_dupont(fin_df, ratios_df=tampered)
    row_bad = _get_metric(dp_bad["ratios"], "ROE_DUPONT", "VSC_SIM", 2025)
    assert row_bad["status"] == STATUS_NOT_COMPARABLE
    assert pd.isna(row_bad["value"])
    meta_bad = parse_traceable_source(row_bad["source"])
    assert meta_bad["benchmark_eligible"] == "false"


# =============================================================================
# TEST 12: VCSH âm, VCSH đổi dấu và EBITDA âm
# =============================================================================
def test_12_negative_equity_and_negative_ebitda():
    df = pd.DataFrame(
        [
            {
                "company_id": "NEG_EQ",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_NEG",
                "revenue": 1000.0,
                "net_income": -100.0,
                "ebitda": -50.0,
                "total_debt": 300.0,
                "cash": 100.0,
                "assets_begin": 1000.0,
                "assets_end": 1000.0,
                "equity_begin": -200.0,
                "equity_end": -300.0,
            },
            {
                "company_id": "FLIP_EQ",
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_FLIP",
                "revenue": 1000.0,
                "net_income": 50.0,
                "assets_begin": 1000.0,
                "assets_end": 1000.0,
                "equity_begin": -100.0,
                "equity_end": 300.0,
            },
        ]
    )
    r_main = calculate_financial_ratios(df)
    r_dp = analyze_dupont(df, ratios_df=r_main)["ratios"]

    assert _get_metric(r_main, "ROE", "NEG_EQ", 2025)["status"] == STATUS_INVALID_DENOM
    assert _get_metric(r_dp, "EM", "NEG_EQ", 2025)["status"] == STATUS_INVALID_DENOM
    assert _get_metric(r_main, "debt_to_equity", "NEG_EQ", 2025)["status"] == STATUS_INVALID_DENOM
    assert math.isclose(float(_get_metric(r_main, "net_debt", "NEG_EQ", 2025)["value"]), 200.0)
    assert _get_metric(r_main, "net_debt_to_ebitda", "NEG_EQ", 2025)["status"] == STATUS_INVALID_DENOM
    assert math.isclose(float(_get_metric(r_main, "ebitda_margin", "NEG_EQ", 2025)["value"]), -0.05)

    assert _get_metric(r_main, "ROE", "FLIP_EQ", 2025)["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r_dp, "EM", "FLIP_EQ", 2025)["status"] == STATUS_NOT_COMPARABLE


# =============================================================================
# TEST 13: Kiểm soát price_date và shares_outstanding
# =============================================================================
def test_13_price_date_and_shares_outstanding_guards():
    df = pd.DataFrame(
        [
            {
                "company_id": "MKT_NO_DATE",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "MKT",
                "stock_price": 20_000.0,
                "shares_outstanding": 1000,
                "eps": 2_000.0,
                "equity_parent_end": 10_000_000.0,
            },
            {
                "company_id": "MKT_FUTURE",
                "year": 2025,
                "statement_scope": "consolidated",
                "period_end": "2025-12-31",
                "price_date": "2026-01-15",
                "currency": "VND",
                "unit": 1,
                "source": "MKT",
                "stock_price": 20_000.0,
                "shares_outstanding": 1000,
                "eps": 2_000.0,
                "equity_parent_end": 10_000_000.0,
            },
            {
                "company_id": "MKT_FRAC_SH",
                "year": 2025,
                "statement_scope": "consolidated",
                "period_end": "2025-12-31",
                "price_date": "2025-12-31",
                "currency": "VND",
                "unit": 1,
                "source": "MKT",
                "stock_price": 20_000.0,
                "shares_outstanding": 1000.5,
                "eps": 2_000.0,
                "equity_parent_end": 10_000_000.0,
            },
        ]
    )
    r = calculate_financial_ratios(df)
    assert _get_metric(r, "market_cap", "MKT_NO_DATE", 2025)["status"] == STATUS_MISSING
    assert _get_metric(r, "PE", "MKT_NO_DATE", 2025)["status"] == STATUS_MISSING

    assert _get_metric(r, "market_cap", "MKT_FUTURE", 2025)["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r, "PE", "MKT_FUTURE", 2025)["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r, "PB", "MKT_FUTURE", 2025)["status"] == STATUS_NOT_COMPARABLE

    assert _get_metric(r, "market_cap", "MKT_FRAC_SH", 2025)["status"] == STATUS_INVALID_INPUT


# =============================================================================
# TEST 14: Kiểm soát điều kiện so sánh YoY và CAGR
# =============================================================================
def test_14_yoy_and_cagr_comparability_guards():
    df = pd.DataFrame(
        [
            # Thiếu statement_scope -> not_comparable
            {"company_id": "NO_SC", "year": 2024, "currency": "VND", "unit": 1, "source": "S", "revenue": 100.0},
            {"company_id": "NO_SC", "year": 2025, "currency": "VND", "unit": 1, "source": "S", "revenue": 120.0},
            # Lệch scope consolidated vs separate -> not_comparable
            {"company_id": "MIX_SC", "year": 2024, "statement_scope": "separate", "currency": "VND", "unit": 1, "source": "S", "revenue": 100.0},
            {"company_id": "MIX_SC", "year": 2025, "statement_scope": "consolidated", "currency": "VND", "unit": 1, "source": "S", "revenue": 120.0},
            # Kỳ gốc âm -> invalid_denominator
            {"company_id": "NEG_B", "year": 2024, "statement_scope": "consolidated", "currency": "VND", "unit": 1, "source": "S", "net_income": -50.0},
            {"company_id": "NEG_B", "year": 2025, "statement_scope": "consolidated", "currency": "VND", "unit": 1, "source": "S", "net_income": 50.0},
        ]
    )
    r = calculate_financial_ratios(df)
    assert _get_metric(r, "revenue_growth", "NO_SC", 2025)["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r, "revenue_cagr", "NO_SC", 2025)["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r, "revenue_growth", "MIX_SC", 2025)["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(r, "net_income_growth", "NEG_B", 2025)["status"] == STATUS_INVALID_DENOM


# =============================================================================
# TEST 15: Giai đoạn mặc định 2021–2025 và chuẩn metadata thống nhất toàn bộ 3 script
# =============================================================================
def test_15_default_analysis_period_and_unified_metadata():
    fin_df, _ = _build_full_58_dataset()
    # Thêm năm 2020 (nền YoY cho 2021) và năm 2026 (ngoài 2021-2025)
    extra = pd.DataFrame(
        [
            {
                "company_id": "VSC_SIM",
                "industry_icb_l3": "502060",
                "year": 2020,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_SIM_2020",
                "revenue": 640.0,
            },
            {
                "company_id": "VSC_SIM",
                "industry_icb_l3": "502060",
                "year": 2026,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": "BCTC_SIM_2026",
                "revenue": 1200.0,
            },
        ]
    )
    df_all = pd.concat([extra, fin_df], ignore_index=True)

    r_default = calculate_financial_ratios(df_all)
    years_default = set(r_default["year"].astype(int))
    assert 2020 not in years_default and 2026 not in years_default
    assert {2021, 2024, 2025}.issubset(years_default)
    # Năm 2021 vẫn dùng được 2020 làm nền tính revenue_growth
    rg_2021 = _get_metric(r_default, "revenue_growth", "VSC_SIM", 2021)
    assert rg_2021["status"] == STATUS_OK and math.isclose(float(rg_2021["value"]), 0.25, rel_tol=1e-9)

    r_all_years = calculate_financial_ratios(df_all, include_all_years=True)
    assert {2020, 2021, 2024, 2025, 2026}.issubset(set(r_all_years["year"].astype(int)))

    # Kiểm tra quy ước metadata chuẩn hóa 100% theo báo cáo kiểm tra
    dso_meta = parse_traceable_source(_get_metric(r_default, "DSO", "VSC_SIM", 2025)["source"])
    dpo_meta = parse_traceable_source(_get_metric(r_default, "DPO", "VSC_SIM", 2025)["source"])
    dsoc_meta = parse_traceable_source(_get_metric(r_default, "DSO_CREDIT", "VSC_SIM", 2025)["source"])
    dpoc_meta = parse_traceable_source(_get_metric(r_default, "DPO_CREDIT", "VSC_SIM", 2025)["source"])
    ccc_meta = parse_traceable_source(_get_metric(r_default, "CCC", "VSC_SIM", 2025)["source"])
    cccc_meta = parse_traceable_source(_get_metric(r_default, "CCC_CREDIT", "VSC_SIM", 2025)["source"])

    assert dso_meta["source"] == "BCTC_SIM_2025" and dso_meta["proxy"] == "revenue_proxy" and dso_meta["benchmark_eligible"] == "true"
    assert dpo_meta["source"] == "BCTC_SIM_2025" and dpo_meta["proxy"] == "cogs_proxy" and dpo_meta["benchmark_eligible"] == "true"
    assert dsoc_meta["proxy"] == "credit_sales_exact" and dsoc_meta["benchmark_eligible"] == "true"
    assert dpoc_meta["proxy"] == "purchases_exact" and dpoc_meta["benchmark_eligible"] == "true"
    assert ccc_meta["proxy"] == "revenue_cogs_proxy"
    assert cccc_meta["proxy"] == "credit_direct_exact"

    # Kiểm tra dòng không đủ điều kiện benchmark phải ghi benchmark_eligible=false
    r_cf = analyze_cash_flow(df_all)["ratios"]
    fcf_2021_meta = parse_traceable_source(_get_metric(r_cf, "FCF", "VSC_SIM", 2021)["source"])
    assert fcf_2021_meta["source"] == "BCTC_SIM_2021"
    assert fcf_2021_meta["benchmark_eligible"] == "false"


# =============================================================================
# TEST 16: Kiểm thử tích hợp Ratio_Results (3 script) với industry_benchmark.py
# =============================================================================
def test_16_integration_with_industry_benchmark():
    rows = []
    # Dùng đúng 5 mã cố định của GROUP_5_LOGISTICS để kiểm thử tích hợp thực tế với industry_benchmark.py
    # Với revenue=1000, equity_avg=500 -> ROE lần lượt là 0.16, 0.20, 0.24, 0.28, 0.32
    peer_specs = [
        ("GMD", 0.08),
        ("VSC", 0.10),
        ("TMS", 0.12),
        ("PVT", 0.14),
        ("HAH", 0.16),
    ]
    for ticker, ros in peer_specs:
        rows.append(
            {
                "company_id": ticker,
                "industry_icb_l3": "502060",
                "year": 2025,
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1,
                "source": f"BCTC_{ticker}_2025",
                "revenue": 1000.0,
                "cogs": 600.0,
                "net_income": 1000.0 * ros,
                "assets_begin": 1000.0,
                "assets_end": 1000.0,
                "equity_begin": 500.0,
                "equity_end": 500.0,
                "operating_cash_flow": 160.0,
                "capex": 60.0,
                "total_debt": 400.0,
            }
        )
    # 1 DN VCSH âm + 1 DN mô phỏng SIM_* phải bị loại khỏi tập benchmark ROE
    rows.append(
        {
            "company_id": "PEER_NEG_EQ",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_BAD_2025",
            "revenue": 1000.0,
            "cogs": 600.0,
            "net_income": -100.0,
            "assets_begin": 1000.0,
            "assets_end": 1000.0,
            "equity_begin": -100.0,
            "equity_end": -200.0,
            "operating_cash_flow": 50.0,
            "capex": 20.0,
            "total_debt": 400.0,
        }
    )
    rows.append(
        {
            "company_id": "SIM_DEMO",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "SIM_2025",
            "revenue": 1000.0,
            "cogs": 600.0,
            "net_income": 900.0,
            "assets_begin": 1000.0,
            "assets_end": 1000.0,
            "equity_begin": 500.0,
            "equity_end": 500.0,
            "operating_cash_flow": 500.0,
            "capex": 10.0,
            "total_debt": 100.0,
        }
    )

    fin_df = pd.DataFrame(rows)
    r_main = calculate_financial_ratios(fin_df)
    r_cf = analyze_cash_flow(fin_df)["ratios"]
    r_dp = analyze_dupont(fin_df, ratios_df=r_main)["ratios"]
    ratio_results = pd.concat([r_main, r_cf, r_dp], ignore_index=True)

    assert list(ratio_results.columns) == RATIO_RESULTS_COLUMNS
    assert not ratio_results.duplicated(subset=["company_id", "year", "metric"]).any()

    for _, r in ratio_results.iterrows():
        meta = parse_traceable_source(r["source"])
        assert {"source", "scope", "method", "proxy", "benchmark_eligible"}.issubset(meta.keys())
        assert meta["benchmark_eligible"] in {"true", "false"}
        if r["status"] != STATUS_OK:
            assert meta["benchmark_eligible"] == "false"

    # Kiểm tra SIM_DEMO bị gắn benchmark_eligible=false đồng bộ trên cả 3 module
    for sim_metric in ("ROE", "FCF", "EM", "ROE_DUPONT"):
        sim_row = _get_metric(ratio_results, sim_metric, "SIM_DEMO", 2025)
        assert parse_traceable_source(sim_row["source"])["benchmark_eligible"] == "false"

    # Bắt buộc chạy tích hợp trực tiếp với scripts/industry_benchmark.py (không skip im lặng)
    import industry_benchmark as ib  # type: ignore[import-not-found]

    bench_fn = getattr(ib, "apply_industry_benchmark", None)
    assert callable(bench_fn), "scripts/industry_benchmark.py phải định nghĩa hàm apply_industry_benchmark"

    # 1. Tập mặc định GROUP_5_LOGISTICS: ROE = [0.16, 0.20, 0.24, 0.28, 0.32]
    enriched_rows, bench_rows = bench_fn(ratio_results.to_dict(orient="records"))
    enriched_df = pd.DataFrame(enriched_rows)
    bench_df = pd.DataFrame(bench_rows)

    assert list(enriched_df.columns) == RATIO_RESULTS_COLUMNS
    assert list(bench_df.columns) == ib.INDUSTRY_BENCHMARK_COLUMNS

    roe_tms = _get_metric(enriched_df, "ROE", "TMS", 2025)
    assert roe_tms["peer_set_id"] == "GROUP_5_LOGISTICS"
    assert int(roe_tms["peer_count"]) == 5
    assert math.isclose(float(roe_tms["industry_q1"]), 0.20, rel_tol=1e-9)
    assert math.isclose(float(roe_tms["industry_median"]), 0.24, rel_tol=1e-9)
    assert math.isclose(float(roe_tms["industry_q3"]), 0.28, rel_tol=1e-9)
    assert math.isclose(float(roe_tms["gap"]), 0.0, abs_tol=1e-9)

    roe_sim = _get_metric(enriched_df, "ROE", "SIM_DEMO", 2025)
    assert int(roe_sim["peer_count"]) == 0
    assert pd.isna(roe_sim["gap"])
    roe_neg = _get_metric(enriched_df, "ROE", "PEER_NEG_EQ", 2025)
    assert pd.isna(roe_neg["gap"])

    # 2. Chế độ song song 5 DN vs 4 DN cố định loại TMS: ROE = [0.16, 0.20, 0.28, 0.32]
    # Q1 = 0.19, Median = 0.24, Q3 = 0.29, peer_count = 4 cho cả 5 DN
    if callable(getattr(ib, "run_group5_vs_group4_benchmark", None)):
        bundle = ib.run_group5_vs_group4_benchmark(ratio_results, target_company="TMS")
        res_4 = bundle["ratio_results_4dn_ex_target"]
        tms_4 = _get_metric(res_4, "ROE", "TMS", 2025)
        assert tms_4["peer_set_id"] == "GROUP_4_LOGISTICS_EX_TMS"
        assert int(tms_4["peer_count"]) == 4
        assert math.isclose(float(tms_4["industry_q1"]), 0.19, rel_tol=1e-9)
        assert math.isclose(float(tms_4["industry_median"]), 0.24, rel_tol=1e-9)
        assert math.isclose(float(tms_4["industry_q3"]), 0.29, rel_tol=1e-9)
        assert math.isclose(float(tms_4["gap"]), 0.0, abs_tol=1e-9)

    # 3. Tập peer tùy chỉnh khác 5 mã cố định -> tự đổi sang CUSTOM_PEER_SET
    # ROE = [0.16, 0.20, 0.28] -> Median = 0.20, GMD gap = 0.16 - 0.20 = -0.04
    custom_enriched, _ = bench_fn(
        ratio_results.to_dict(orient="records"),
        peer_set_id="GROUP_5_LOGISTICS",
        peer_companies=["GMD", "VSC", "PVT"],
    )
    custom_df = pd.DataFrame(custom_enriched)
    roe_gmd = _get_metric(custom_df, "ROE", "GMD", 2025)
    assert roe_gmd["peer_set_id"] == "CUSTOM_PEER_SET"
    assert int(roe_gmd["peer_count"]) == 3
    assert math.isclose(float(roe_gmd["industry_median"]), 0.20, rel_tol=1e-9)
    assert math.isclose(float(roe_gmd["gap"]), -0.04, abs_tol=1e-9)



def test_17_transport_segment_keys_and_duplicates():
    base = {"year": 2025, "statement_scope": "consolidated", "currency": "VND",
            "unit": 1, "port_throughput_teu": 750, "port_capacity_teu": 1000,
            "source": "SIM_TEST"}
    rows = [dict(base, company_id="SIM_PORT", segment_id="PORT"),
            dict(base, company_id="SIM_ALL", segment_id="ALL"),
            dict(base, company_id="SIM_TOTAL", segment_id="TOTAL"),
            dict(base, company_id="SIM_MULTI", segment_id="PORT"),
            dict(base, company_id="SIM_MULTI", segment_id="ALL"),
            dict(base, company_id="SIM_DUP", segment_id="ALL"),
            dict(base, company_id="SIM_DUP", segment_id="TOTAL", port_throughput_teu=500)]
    result = calculate_financial_ratios(pd.DataFrame(), transport_df=pd.DataFrame(rows))
    assert not result.duplicated(["company_id", "year", "metric"]).any()
    for cid, metric in [("SIM_PORT", "port_utilization__PORT"),
                        ("SIM_ALL", "port_utilization"),
                        ("SIM_TOTAL", "port_utilization"),
                        ("SIM_MULTI", "port_utilization__PORT"),
                        ("SIM_MULTI", "port_utilization")]:
        r = _get_metric(result, metric, cid, 2025)
        assert r["status"] == STATUS_OK and math.isclose(float(r["value"]), 0.75)
    r = _get_metric(result, "port_utilization", "SIM_DUP", 2025)
    assert r["status"] == STATUS_INVALID_INPUT and pd.isna(r["value"])
    assert "benchmark_eligible=false" in r["source"]


if __name__ == "__main__":
    tests = [obj for name, obj in sorted(globals().items()) if name.startswith("test_") and callable(obj)]
    passed = 0
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"[PASS] {fn.__name__}")
            passed += 1
        except Exception as exc:
            print(f"[FAIL] {fn.__name__}: {exc}")
            traceback.print_exc()
            failed += 1
    print(f"\nTổng kết: {passed}/{len(tests)} PASS, {failed} FAIL")
    sys.exit(1 if failed else 0)
