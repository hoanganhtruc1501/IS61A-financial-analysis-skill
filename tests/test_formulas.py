"""
tests/test_formulas.py

Kiểm thử độc lập 63 mã theo Formula_Index và 7 trạng thái.
  - scripts/financial_ratios.py (51 mã)
  - scripts/cash_flow_analysis.py (5 mã + đối chiếu tiền)
  - scripts/dupont_analysis.py (2 mã + đối chiếu ROE <= 1e-10)
  - 5 mã chiều ngang/dọc, benchmark, validator và báo cáo

Chạy kiểm thử:
  pytest tests/test_formulas.py -v
  hoặc: python tests/test_formulas.py
"""

from __future__ import annotations

from importlib import import_module
from functools import lru_cache
from openpyxl import load_workbook

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
for path in (
    REPO_ROOT,
    REPO_ROOT / "financial-analysis-skill",
    REPO_ROOT / "financial-analysis-skill" / "scripts",
    REPO_ROOT / "scripts",
):
    if path.exists() and str(path) not in sys.path:
        sys.path.insert(0, str(path))

try:
    from scripts.financial_ratios import (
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
    )
    from scripts.cash_flow_analysis import analyze_cash_flow
    from scripts.dupont_analysis import DUPONT_RECON_ABS_TOL, analyze_dupont
    from scripts.validate_data import ValidationIssue, ValidationResult
except ImportError:
    from financial_ratios import (  # type: ignore[no-redef]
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
    )
    from cash_flow_analysis import analyze_cash_flow  # type: ignore[no-redef]
    from dupont_analysis import DUPONT_RECON_ABS_TOL, analyze_dupont  # type: ignore[no-redef]
    from validate_data import ValidationIssue, ValidationResult  # type: ignore[no-redef]

BENCHMARK_COLUMNS = [
    "industry_median",
    "industry_q1",
    "industry_q3",
    "peer_count",
    "peer_set_id",
    "gap",
]


# =============================================================================
# HELPER ĐỌC DỮ LIỆU & TRA CỨU KẾT QUẢ
# =============================================================================

def _read_excel_sheet(path: Path, preferred_sheets: tuple[str, ...]) -> pd.DataFrame:
    xl = pd.ExcelFile(path)
    for name in preferred_sheets:
        if name in xl.sheet_names:
            return xl.parse(name)
    return xl.parse(xl.sheet_names[0])


def _get_metric(
    df: pd.DataFrame,
    metric: str,
    *,
    year: int = 2025,
    company_id: str | None = None,
) -> pd.Series:
    mask = (df["metric"] == metric) & (df["year"] == year)
    if company_id is not None:
        mask &= df["company_id"] == company_id
    sub = df[mask]
    assert len(sub) == 1, f"Kỳ vọng đúng 1 dòng cho ({company_id}, {year}, {metric}), nhận {len(sub)}"
    return sub.iloc[0]


def _run_all_modules(
    financials_df: pd.DataFrame,
    *,
    transport_df: pd.DataFrame | None = None,
    validation_result=None,
    validation_issues=None,
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    target_years: list[int] | None = None,
    cagr_base_year: int | None = None,
    cagr_end_year: int | None = None,
    fx_rates_to_vnd: dict | None = None,
) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    ratios_main = calculate_financial_ratios(
        financials_df,
        transport_df=transport_df,
        validation_result=validation_result,
        validation_issues=validation_issues,
        apply_unit_multiplier=apply_unit_multiplier,
        money_unit_to_vnd=money_unit_to_vnd,
        target_years=target_years,
        cagr_base_year=cagr_base_year,
        cagr_end_year=cagr_end_year,
        fx_rates_to_vnd=fx_rates_to_vnd,
    )
    cf_out = analyze_cash_flow(
        financials_df,
        validation_result=validation_result,
        validation_issues=validation_issues,
        apply_unit_multiplier=apply_unit_multiplier,
        money_unit_to_vnd=money_unit_to_vnd,
        target_years=target_years,
        fx_rates_to_vnd=fx_rates_to_vnd,
    )
    dp_out = analyze_dupont(
        financials_df,
        ratios_df=ratios_main,
        validation_result=validation_result,
        validation_issues=validation_issues,
        apply_unit_multiplier=apply_unit_multiplier,
        target_years=target_years,
    )
    combined = pd.concat([ratios_main, cf_out["ratios"], dp_out["ratios"]], ignore_index=True)
    return combined, cf_out, dp_out


# =============================================================================
# FIXTURES CHUẨN THEO financial_formulas.md (MỤC A.2 & D.2)
# =============================================================================

@pytest.fixture
def standard_financials_df() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2021,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "financial_formulas.md A.2",
            "revenue": 800.0,
        },
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2024,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "financial_formulas.md A.2",
            "revenue": 1000.0,
            "net_income": 100.0,
            "assets_end": 1400.0,
            "equity_end": 550.0,
            "operating_cash_flow": 150.0,
        },
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_start": "2025-01-01",
            "period_end": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "financial_formulas.md A.2",
            "revenue": 1200.0,
            "credit_sales": 900.0,
            "purchases": 600.0,
            "cogs": 720.0,
            "gross_profit": 480.0,
            "ebit": 175.0,
            "ebitda": 225.0,
            "depreciation_amortization": 50.0,
            "profit_before_tax": 150.0,
            "interest_expense": 25.0,
            "net_income": 120.0,
            "net_income_parent": 100.0,
            "assets_begin": 1400.0,
            "assets_end": 1600.0,
            "current_assets": 550.0,
            "cash": 150.0,
            "inventory_begin": 90.0,
            "inventory_end": 110.0,
            "receivables_begin": 160.0,
            "receivables_end": 200.0,
            "net_ppe_begin": 800.0,
            "net_ppe_end": 1000.0,
            "current_liabilities": 400.0,
            "total_liabilities": 950.0,
            "payables_begin": 70.0,
            "payables_end": 90.0,
            "total_debt": 500.0,
            "equity_begin": 550.0,
            "equity_end": 650.0,
            "equity_parent_begin": 500.0,
            "equity_parent_end": 600.0,
            "operating_cash_flow": 180.0,
            "investing_cash_flow": -250.0,
            "financing_cash_flow": 100.0,
            "capex": 240.0,
            "net_cash_flow": 30.0,
            "cash_begin": 120.0,
            "cash_end": 150.0,
            "fx_effect_on_cash": 0.0,
            "price_date": "2025-12-31",
            "stock_price": 24000.0,
            "shares_outstanding": 50_000_000,
            "eps": 2000.0,
        },
    ])


@pytest.fixture
def standard_transport_df() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "segment_id": "PORT",
            "segment_name": "Khai thác cảng",
            "segment_revenue": 360.0,
            "segment_profit": 54.0,
            "port_throughput_teu": 180_000.0,
            "port_capacity_teu": 240_000.0,
            "source": "financial_formulas.md A.2",
        },
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "segment_id": "SHIP_CONT",
            "segment_name": "Vận tải container",
            "segment_revenue": 360.0,
            "fuel_expense": 60.0,
            "shipping_volume_teu": 120_000.0,
            "fleet_vessels": 10,
            "fleet_capacity_dwt": 500_000.0,
            "fleet_capacity_teu": 14_000.0,
            "source": "financial_formulas.md A.2",
        },
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "segment_id": "BULK",
            "segment_name": "Vận tải hàng rời",
            "segment_revenue": 360.0,
            "cargo_volume_ton": 900_000.0,
            "source": "financial_formulas.md A.2",
        },
    ])


@pytest.fixture
def lumen_df() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "company_id": "SIM_A",
            "industry_icb_l3": "DEMO",
            "year": 2024,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "source": "tests/sample_data.xlsx",
            "revenue": 20_000_000.0,
            "net_income": 2_220_000.0,
            "operating_cash_flow": 2_100_000.0,
        },
        {
            "company_id": "SIM_A",
            "industry_icb_l3": "DEMO",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "source": "tests/sample_data.xlsx",
            "revenue": 24_000_000.0,
            "net_income": 2_400_000.0,
            "operating_cash_flow": 200_000.0,
        },
    ])


# =============================================================================
# 1. ĐỐI CHIẾU LUMEN & EXCEL expected_results.xlsx (LỖI 11)
# =============================================================================

def test_lumen_inline_expected_results(lumen_df):
    combined, _, _ = _run_all_modules(lumen_df)

    assert _get_metric(combined, "ROS", year=2024, company_id="SIM_A")["value"] == pytest.approx(0.111, abs=1e-9)
    assert _get_metric(combined, "ROS", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.10, abs=1e-9)
    assert _get_metric(combined, "revenue_growth", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.20, abs=1e-9)
    assert _get_metric(combined, "ocf_growth", year=2025, company_id="SIM_A")["value"] == pytest.approx(
        -0.9047619047619048, abs=1e-12
    )
    roa_2025 = _get_metric(combined, "ROA", year=2025, company_id="SIM_A")
    assert roa_2025["status"] == STATUS_MISSING
    assert math.isnan(roa_2025["value"])


def test_excel_sample_matches_expected_results():
    """Đọc cột `expected` (Lỗi 11) từ tests/expected_results.xlsx để đối chiếu chính xác."""
    sample_path = TESTS_DIR / "sample_data.xlsx"
    expected_path = TESTS_DIR / "expected_results.xlsx"
    if not (sample_path.exists() and expected_path.exists()):
        pytest.fail("Thiếu tests/sample_data.xlsx hoặc tests/expected_results.xlsx")

    sample_df = _read_excel_sheet(sample_path, ("Financials", "Data", "Sheet1"))
    expected_df = _read_excel_sheet(expected_path, ("Ratio_Results", "Expected", "Sheet1"))

    if "statement_scope" not in sample_df.columns:
        sample_df["statement_scope"] = "consolidated"

    combined, _, _ = _run_all_modules(sample_df, apply_unit_multiplier=True)

    # Chuẩn hóa tên cột kết quả kỳ vọng: ưu tiên `expected`, fallback `value`
    exp_col = "expected" if "expected" in expected_df.columns else "value"
    assert exp_col in expected_df.columns, f"Không tìm thấy cột 'expected' hoặc 'value' trong {expected_path.name}"

    exp = expected_df.dropna(subset=["metric", "year"]).copy()
    matched_count = 0
    for _, row in exp.iterrows():
        metric = str(row["metric"]).strip()
        year = int(row["year"])
        cid = str(row["company_id"]).strip().upper() if ("company_id" in exp.columns and pd.notna(row["company_id"])) else None

        mask = (combined["metric"] == metric) & (combined["year"] == year)
        if cid is not None:
            mask &= combined["company_id"] == cid
        assert mask.sum() == 1, (cid, year, metric)

        matched_count += 1
        actual = combined[mask].iloc[0]
        exp_val = row.get(exp_col, np.nan)
        exp_status = str(row["status"]).strip() if ("status" in exp.columns and pd.notna(row["status"])) else None

        if pd.isna(exp_val) or str(exp_val).strip().upper() == "N/A":
            assert pd.isna(actual["value"]), f"{cid}-{year}-{metric}: kỳ vọng N/A nhưng ra {actual['value']}"
            if exp_status:
                assert actual["status"] == exp_status
        else:
            assert actual["status"] == STATUS_OK, f"{cid}-{year}-{metric}: status={actual['status']} ({actual['warning']})"
            assert float(actual["value"]) == pytest.approx(float(exp_val), rel=1e-6, abs=1e-6)

    assert matched_count == len(exp) > 0, "Không đối chiếu được chỉ tiêu nào giữa sample_data.xlsx và expected_results.xlsx"


# =============================================================================
# 2. KIỂM TRA SCHEMA 15 CỘT, 7 MÃ TRẠNG THÁI & 58/58 MÃ CHUẨN
# =============================================================================

def test_schema_15_columns_and_7_statuses(standard_financials_df, standard_transport_df):
    assert len(VALID_STATUSES) == 7
    assert STATUS_INVALID_INPUT in VALID_STATUSES

    combined, _, _ = _run_all_modules(
        standard_financials_df,
        transport_df=standard_transport_df,
        money_unit_to_vnd=1e9,
        target_years=[2025],
        cagr_base_year=2021,
        cagr_end_year=2025,
    )

    assert list(combined.columns) == RATIO_RESULTS_COLUMNS
    assert set(combined["status"].unique()).issubset(set(VALID_STATUSES))
    for col in BENCHMARK_COLUMNS:
        assert combined[col].isna().all()
    assert not combined.duplicated(subset=["company_id", "year", "metric"]).any()


def test_all_58_formulas_exact_values(standard_financials_df, standard_transport_df):
    combined, _, _ = _run_all_modules(
        standard_financials_df,
        transport_df=standard_transport_df,
        money_unit_to_vnd=1e9,
        target_years=[2025],
        cagr_base_year=2021,
        cagr_end_year=2025,
    )

    expected = {
        # Nhóm 1 (7)
        "gross_margin": 0.40,
        "ebit_margin": 175 / 1200,
        "ebitda_margin": 0.1875,
        "ROS": 0.10,
        "ROA": 0.08,
        "ROE": 0.20,
        "ROE_PARENT": 100 / 550,
        # Nhóm 2 (4)
        "current_ratio": 1.375,
        "quick_ratio": 1.10,
        "cash_ratio": 0.375,
        "working_capital": 150.0,
        # Nhóm 3 (5)
        "ATO": 0.80,
        "fixed_asset_turnover": 1200 / 900,
        "inventory_turnover": 7.20,
        "receivables_turnover": 1200 / 180,
        "payables_turnover": 9.00,
        # Nhóm 4 (7)
        "liabilities_to_assets": 0.59375,
        "liabilities_to_equity": 950 / 650,
        "debt_to_assets": 0.3125,
        "debt_to_equity": 500 / 650,
        "interest_coverage": 7.00,
        "net_debt": 350.0,
        "net_debt_to_ebitda": 350 / 225,
        # Nhóm 5 (6)
        "revenue_growth": 0.20,
        "net_income_growth": 0.20,
        "asset_growth": 200 / 1400,
        "equity_growth": 100 / 550,
        "ocf_growth": 0.20,
        "revenue_cagr": (1200 / 800) ** 0.25 - 1,
        # Nhóm 6 (5)
        "ocf_margin": 0.15,
        "ocf_to_net_income": 1.50,
        "ocf_to_debt": 0.36,
        "FCF": -60.0,
        "capex_to_revenue": 0.20,
        # Nhóm 7 (9)
        "DSO": 54.75,
        "DIO": 100 / 720 * 365,
        "DPO": 80 / 720 * 365,
        "CCC": (180 / 1200 + 100 / 720 - 80 / 720) * 365,
        "DSO_CREDIT": 73.0,
        "DPO_CREDIT": 80 / 600 * 365,
        "CCC_CREDIT": (180 / 900 + 100 / 720 - 80 / 600) * 365,
        "receivables_turnover_credit": 5.0,
        "payables_turnover_credit": 7.5,
        # Nhóm 8 (2)
        "EM": 2.50,
        "ROE_DUPONT": 0.20,
        # Nhóm 9 (4)
        "EPS": 2000.0,
        "market_cap": 1_200_000_000_000.0,
        "PE": 12.0,
        "PB": 2.0,
        # Nhóm 11 (9)
        "fixed_asset_intensity": 0.625,
        "port_utilization__PORT": 0.75,
        "port_revenue_per_teu__PORT": 2_000_000.0,
        "segment_margin__PORT": 0.15,
        "shipping_revenue_per_teu__SHIP_CONT": 3_000_000.0,
        "fuel_cost_ratio__SHIP_CONT": 60 / 360,
        "fleet_dwt_per_vessel__SHIP_CONT": 50_000.0,
        "fleet_teu_per_vessel__SHIP_CONT": 1_400.0,
        "revenue_per_ton__BULK": 400_000.0,
    }

    assert len(expected) == 58
    for metric, exp_val in expected.items():
        rec = _get_metric(combined, metric, year=2025, company_id="SIM_STD")
        assert rec["status"] == STATUS_OK, f"{metric}: status={rec['status']} ({rec['warning']})"
        assert rec["value"] == pytest.approx(exp_val, rel=1e-9, abs=1e-10), f"Sai giá trị {metric}"


def test_cross_formula_identities(standard_financials_df):
    combined, cf_out, dp_out = _run_all_modules(standard_financials_df, target_years=[2025])

    roe_direct = _get_metric(combined, "ROE")["value"]
    roe_dupont = _get_metric(combined, "ROE_DUPONT")["value"]
    assert abs(roe_dupont - roe_direct) <= DUPONT_RECON_ABS_TOL
    assert bool(dp_out["summary"].iloc[0]["recon_ok"]) is True

    for days_m, turn_m in (
        ("DSO", "receivables_turnover"),
        ("DIO", "inventory_turnover"),
        ("DPO", "payables_turnover"),
        ("DSO_CREDIT", "receivables_turnover_credit"),
        ("DPO_CREDIT", "payables_turnover_credit"),
    ):
        assert _get_metric(combined, days_m)["value"] == pytest.approx(
            365.0 / _get_metric(combined, turn_m)["value"], rel=1e-12
        )

    cf_row = cf_out["summary"].iloc[0]
    assert bool(cf_row["ncf_reconciled"]) is True
    assert bool(cf_row["fx_verified"]) is True
    assert bool(cf_row["cash_reconciled"]) is True
    assert cf_row["bs_cash_diff"] == pytest.approx(0.0, abs=1e-9)


# =============================================================================
# 3. KIỂM THỬ CÁC LỖI MỚI ĐƯỢC RÀ SOÁT TRONG DOCS (LỖI 1–10 & 12)
# =============================================================================

def test_negative_revenue_and_component_balance_invalid_input():
    """Lỗi 2: Doanh thu âm ở ATO và tồn kho đầu kỳ âm (dù bình quân dương) -> N/A + invalid_input."""
    df = pd.DataFrame([
        {
            "company_id": "BAD_REV",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": -1000.0,
            "cogs": 600.0,
            "assets_begin": 1400.0,
            "assets_end": 1600.0,
            "inventory_begin": -50.0,   # âm dù bình quân = (-50 + 250)/2 = +100 > 0
            "inventory_end": 250.0,
        }
    ])
    ratios = calculate_financial_ratios(df)

    ato = _get_metric(ratios, "ATO", company_id="BAD_REV")
    assert ato["status"] == STATUS_INVALID_INPUT
    assert math.isnan(ato["value"])

    inv_t = _get_metric(ratios, "inventory_turnover", company_id="BAD_REV")
    assert inv_t["status"] == STATUS_INVALID_INPUT
    assert math.isnan(inv_t["value"])

    dio = _get_metric(ratios, "DIO", company_id="BAD_REV")
    assert dio["status"] == STATUS_INVALID_INPUT
    assert math.isnan(dio["value"])


def test_validate_data_integration_selective_blocking():
    """Lỗi 3: Tiếp nhận ValidationResult, không nhân đôi unit, chỉ chặn chọn lọc theo lỗi."""
    df_fin = pd.DataFrame([
        {
            "company_id": "VAL_INT",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "_original_unit": 1_000_000,
            "_unit_normalized": True,
            "_non_comparable": True,
            "_period_months": 6,        # kỳ 6 tháng -> chỉ chặn chỉ tiêu dòng năm, không chặn tỷ số cùng kỳ
            "revenue": 1_000_000_000.0,
            "net_income": 100_000_000.0,
            "assets_begin": 1_800_000_000.0,
            "assets_end": 2_200_000_000.0,
            "current_assets": 600_000_000.0,
            "current_liabilities": 300_000_000.0,
            "cash": None,               # bị validate_data.py đặt None do INVALID_NUMERIC_INPUT
        }
    ])
    issues = [
        ValidationIssue(
            severity="WARNING",
            code="INVALID_NUMERIC_INPUT",
            sheet="Financials",
            row_key="VAL_INT-2025",
            field="cash",
            message="Giá trị không hợp lệ tại cash",
            affected_metrics="cash",
        ),
        ValidationIssue(
            severity="WARNING",
            code="NON_ANNUAL_PERIOD_LENGTH",
            sheet="Financials",
            row_key="VAL_INT-2025",
            field="period_start+period_end",
            message="Độ dài kỳ báo cáo là 6 tháng (không phải 12 tháng chuẩn)",
            affected_metrics="annual_ratios,benchmark",
            non_comparable=True,
        ),
    ]
    vres = ValidationResult(is_valid=True, source_path="mock.xlsx", sheets={"Financials": df_fin}, issues=issues)

    ratios = calculate_financial_ratios(validation_result=vres, apply_unit_multiplier=True)

    # cash bị INVALID_NUMERIC_INPUT -> cash_ratio phải là invalid_input (không phải missing_input)
    assert _get_metric(ratios, "cash_ratio", company_id="VAL_INT")["status"] == STATUS_INVALID_INPUT

    # Kỳ 6 tháng -> ROA (dòng năm) bị chặn not_comparable, nhưng current_ratio và ROS vẫn ok kèm cảnh báo
    assert _get_metric(ratios, "ROA", company_id="VAL_INT")["status"] == STATUS_NOT_COMPARABLE
    cr = _get_metric(ratios, "current_ratio", company_id="VAL_INT")
    assert cr["status"] == STATUS_OK
    assert cr["value"] == pytest.approx(2.0)
    assert "6 tháng" in (cr["warning"] or "")
    # Không nhân đôi unit cho working_capital (vẫn = 300 triệu, không bị nhân thêm 1e6)
    assert _get_metric(ratios, "working_capital", company_id="VAL_INT")["value"] == pytest.approx(300_000_000.0)


def test_market_ratios_conditions_and_pb_fx_conversion():
    """Lỗi 4: Kiểm tra price_date, shares_date và quy đổi VCSH ngoại tệ sang VND khi tính P/B."""
    df = pd.DataFrame([
        {
            "company_id": "MKT_USD_NOFX",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "USD",
            "stock_price_currency": "VND",
            "unit": 1,
            "equity_parent_end": 10_000_000.0,
            "price_date": "2025-12-31",
            "stock_price": 25_000.0,
            "shares_outstanding": 10_000_000,
            "eps": 2_000.0,
        },
        {
            "company_id": "MKT_USD_FX",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "USD",
            "stock_price_currency": "VND",
            "unit": 1,
            "fx_rate_to_vnd": 25_000.0,
            "equity_parent_end": 10_000_000.0,   # = 250 tỷ VND
            "price_date": "2025-12-31",
            "stock_price": 50_000.0,
            "shares_outstanding": 10_000_000,    # market_cap = 500 tỷ VND -> PB = 2.0
        },
        {
            "company_id": "MKT_BAD_DATE",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "equity_parent_end": 100_000_000_000.0,
            "price_date": "2025-12-31",
            "shares_date": "2025-06-30",         # lệch > 31 ngày so với price_date
            "stock_price": 20_000.0,
            "shares_outstanding": 10_000_000,
        },
    ])
    ratios = calculate_financial_ratios(df)

    # USD thiếu tỷ giá -> PB phải là not_comparable
    assert _get_metric(ratios, "PB", company_id="MKT_USD_NOFX")["status"] == STATUS_NOT_COMPARABLE
    # USD có tỷ giá xác minh -> PB = 500 tỷ / 250 tỷ = 2.0
    pb_ok = _get_metric(ratios, "PB", company_id="MKT_USD_FX")
    assert pb_ok["status"] == STATUS_OK
    assert pb_ok["value"] == pytest.approx(2.0)
    # Ngày giá và ngày chốt cổ phiếu lệch > 31 ngày -> not_comparable
    assert _get_metric(ratios, "market_cap", company_id="MKT_BAD_DATE")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(ratios, "PB", company_id="MKT_BAD_DATE")["status"] == STATUS_NOT_COMPARABLE


def test_transport_all_and_total_segment_no_suffix(standard_financials_df):
    """Lỗi 5: segment_id = ALL / TOTAL không được thêm hậu tố __ALL / __TOTAL."""
    to_df = pd.DataFrame([
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "segment_id": "ALL",
            "segment_name": "Toàn doanh nghiệp",
            "segment_revenue": 500.0,
            "segment_profit": 100.0,
            "port_throughput_teu": 150_000.0,
            "port_capacity_teu": 200_000.0,
        },
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "segment_id": "TOTAL",
            "segment_name": "Tổng hợp đội tàu",
            "fleet_vessels": 5,
            "fleet_capacity_dwt": 250_000.0,
        },
    ])
    ratios = calculate_financial_ratios(standard_financials_df, transport_df=to_df, target_years=[2025])

    assert "port_utilization" in set(ratios["metric"])
    assert "segment_margin" in set(ratios["metric"])
    assert "fleet_dwt_per_vessel" in set(ratios["metric"])
    assert "port_utilization__ALL" not in set(ratios["metric"])
    assert "fleet_dwt_per_vessel__TOTAL" not in set(ratios["metric"])
    assert _get_metric(ratios, "port_utilization")["value"] == pytest.approx(0.75)
    assert _get_metric(ratios, "fleet_dwt_per_vessel")["value"] == pytest.approx(50_000.0)


def test_cash_flow_capex_negative_fcf_foreign_and_missing_fx():
    """Lỗi 6, 7, 8: CAPEX âm -> invalid_input; FCF USD thiếu tỷ giá -> not_comparable; thiếu fx_effect -> không kết luận đối chiếu đủ."""
    df = pd.DataFrame([
        {
            "company_id": "CF_NEG",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "operating_cash_flow": 180.0,
            "capex": -240.0,
        },
        {
            "company_id": "CF_USD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "operating_cash_flow": 40.0,
            "capex": 10.0,
            "net_cash_flow": 20.0,
            "cash_begin": 100.0,
            "cash_end": 120.0,          # thiếu fx_effect_on_cash -> không kết luận đã đối chiếu đầy đủ
        },
        {
            "company_id": "CF_USD_FX",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "fx_rate_to_vnd": 25_000.0,
            "operating_cash_flow": 40.0,
            "capex": 10.0,
        },
    ])
    out = analyze_cash_flow(df)
    cf_r, cf_s = out["ratios"], out["summary"]

    # Lỗi 6: CAPEX âm -> invalid_input cho cả FCF và capex_to_revenue
    assert _get_metric(cf_r, "FCF", company_id="CF_NEG")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(cf_r, "capex_to_revenue", company_id="CF_NEG")["status"] == STATUS_INVALID_INPUT

    # Lỗi 7: FCF bằng USD thiếu tỷ giá -> N/A + not_comparable trong Ratio_Results, giữ 30 USD ở summary
    fcf_usd = _get_metric(cf_r, "FCF", company_id="CF_USD")
    assert fcf_usd["status"] == STATUS_NOT_COMPARABLE
    assert math.isnan(fcf_usd["value"])
    assert "30" in (fcf_usd["warning"] or "") and "USD" in (fcf_usd["warning"] or "")

    sum_usd = cf_s[cf_s["company_id"] == "CF_USD"].iloc[0]
    assert sum_usd["fcf_original"] == pytest.approx(30.0)

    # Có tỷ giá xác minh -> quy đổi sang VND và ok
    fcf_usd_fx = _get_metric(cf_r, "FCF", company_id="CF_USD_FX")
    assert fcf_usd_fx["status"] == STATUS_OK
    assert fcf_usd_fx["unit"] == "VND"
    assert fcf_usd_fx["value"] == pytest.approx(750_000.0)

    # Lỗi 8: Thiếu fx_effect_on_cash -> fx_verified=False, cash_reconciled=False, cảnh báo rõ
    assert bool(sum_usd["fx_verified"]) is False
    assert bool(sum_usd["cash_reconciled"]) is False
    assert sum_usd["cash_reconciliation_status"] == "unverified_missing_fx"
    assert "fx_effect_on_cash" in (sum_usd["cash_reconciliation_warning"] or "")


def test_dupont_invalid_input_and_reconciliation_mismatch(standard_financials_df):
    """Lỗi 9 & 10: Tài sản âm/thành phần invalid_input -> invalid_input; lệch ROE_DUPONT vs ROE -> chặn ok."""
    # Trường hợp 1: tài sản đầu kỳ âm và doanh thu âm -> EM và ROE_DUPONT đều invalid_input
    df_bad = pd.DataFrame([
        {
            "company_id": "DP_BAD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": -500.0,
            "net_income": 50.0,
            "assets_begin": -100.0,
            "assets_end": 500.0,
            "equity_begin": 200.0,
            "equity_end": 300.0,
        }
    ])
    dp_bad = analyze_dupont(df_bad)
    assert _get_metric(dp_bad["ratios"], "EM", company_id="DP_BAD")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(dp_bad["ratios"], "ROE_DUPONT", company_id="DP_BAD")["status"] == STATUS_INVALID_INPUT

    # Trường hợp 2 (Lỗi 10): Cố tình tạo sai lệch ROE trực tiếp -> ROE_DUPONT không được mang status=ok
    ratios_tampered = calculate_financial_ratios(standard_financials_df, target_years=[2025])
    ratios_tampered.loc[ratios_tampered["metric"] == "ROE", "value"] = 0.25  # ROE đúng là 0.20

    dp_mis = analyze_dupont(standard_financials_df, ratios_df=ratios_tampered, target_years=[2025])
    roe_dp = _get_metric(dp_mis["ratios"], "ROE_DUPONT", company_id="SIM_STD")
    assert roe_dp["status"] == STATUS_NOT_COMPARABLE
    assert math.isnan(roe_dp["value"])
    assert bool(dp_mis["summary"].iloc[0]["recon_ok"]) is False
    assert dp_mis["summary"].iloc[0]["recon_diff"] == pytest.approx(0.05, abs=1e-12)


# =============================================================================
# 4. CÁC TRƯỜNG HỢP BIÊN CƠ BẢN (MỤC D.3)
# =============================================================================

def test_edge_zero_negative_equity_scope_and_proxy_credit():
    df = pd.DataFrame([
        {
            "company_id": "NEG_EQ",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 500.0,
            "net_income": -40.0,
            "assets_begin": 900.0,
            "assets_end": 1100.0,
            "equity_begin": -100.0,
            "equity_end": -200.0,
            # Isolate the negative denominator with a known numerator.
            "total_debt": 100.0, "cash": 20.0,
            "ebitda": -20.0,
            "price_date": "2025-12-31",
            "stock_price": 15000.0,
            "eps": -800.0,
        },
        {
            "company_id": "FLIP_EQ",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 500.0,
            "net_income": 50.0,
            "assets_begin": 900.0,
            "assets_end": 1100.0,
            "equity_begin": -50.0,
            "equity_end": 200.0,
        },
        {
            "company_id": "NO_INV",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "cogs": 600.0,
            "inventory_applicable": False,
        },
    ])
    combined, _, _ = _run_all_modules(df)

    assert _get_metric(combined, "ROA", company_id="NEG_EQ")["value"] == pytest.approx(-0.04)
    for m in ("ROE", "EM", "ROE_DUPONT", "net_debt_to_ebitda", "PE"):
        assert _get_metric(combined, m, company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM
    for m in ("ROE", "EM", "ROE_DUPONT"):
        assert _get_metric(combined, m, company_id="FLIP_EQ")["status"] == STATUS_NOT_COMPARABLE
    for m in ("inventory_turnover", "DIO", "CCC"):
        assert _get_metric(combined, m, company_id="NO_INV")["status"] == STATUS_NOT_APPLICABLE


# Kiểm thử độc lập theo Formula_Index. Không dùng kết quả script làm đáp án.
APP = REPO_ROOT / "financial-analysis-skill"
SAMPLE = TESTS_DIR / "sample_data.xlsx"
EXPECTED = TESTS_DIR / "expected_results.xlsx"


@lru_cache(maxsize=None)
def _sheet(path, name):
    return pd.read_excel(path, sheet_name=name)


def _module(name):
    path = APP / "scripts" / (name + ".py")
    if not path.exists() or not path.read_bytes().strip():
        pytest.skip(f"Chưa có mã trong scripts/{name}.py")
    # Module có nội dung nhưng lỗi cú pháp hoặc sai đường dẫn phải gây lỗi thật.
    module = import_module("scripts." + name)
    assert Path(module.__file__).resolve() == path
    return module


def _data():
    frame = _sheet(SAMPLE, "Financials")
    return frame[frame.company_id == "SIM_B"].copy()


def _mutation(case):
    src = _sheet(SAMPLE, "Source").set_index("field")
    field, value = src.loc[case, "note"].split(" | ")[0].split("=", 1)
    if value == "NULL":
        value = None
    elif value.lstrip("-").isdigit():
        value = int(value)
    return field, value


def test_workbook_schema_and_trace():
    template = APP / "assets" / "input_template.xlsx"
    original = load_workbook(template, read_only=True)
    sample = load_workbook(SAMPLE, read_only=True)
    try:
        assert len(original.sheetnames) == 9 and sample.sheetnames == original.sheetnames
        for sheet in original:
            assert next(sheet.values) == next(sample[sheet.title].values), sheet.title
        assert sample["Financials"].max_column == 74
        assert sample["Ratio_Results"].max_column == 15
        assert sample["Industry_Benchmark"].max_column == 12
        for name in ("Ratio_Results", "Industry_Benchmark"):
            assert sample[name].max_row == 1
        idx = list(original["Formula_Index"].values)
        assert list(sample["Formula_Index"].values) == idx
        target = _sheet(EXPECTED, "Formula63")
        assert list(target.metric) == [r[1] for r in idx[1:]]
        assert target.metric.nunique() == target.output_metric.nunique() == 63
        assert target.id.tolist() == [f"F{i:02}" for i in range(1, 64)]
        for name in ("Financials", "Market_Monthly", "Transport_Operations"):
            assert _sheet(SAMPLE, name).company_id.str.startswith("SIM_").all()
    finally:
        original.close()
        sample.close()


@pytest.fixture(scope="module")
def checked():
    before = SAMPLE.read_bytes()
    result = _module("validate_data").validate_workbook(SAMPLE)
    assert SAMPLE.read_bytes() == before
    assert result.is_valid, result.errors
    return result


def test_validator_normal(checked):
    codes = {i.code for i in checked.warnings}
    assert "SIMULATED_DATA_IN_REAL_SHEET" in codes
    assert not codes.intersection({"ORPHAN_SOURCE_RECORD", "SHEET_ORDER_MISMATCH", "EXTRA_SHEETS"})
    assert len(checked.sheets["Financials"]) == 5


@pytest.mark.parametrize("case", ["E09", "E10", "E11", "E12", "E13", "E14"])
def test_validator_replay(case, tmp_path):
    field, val = _mutation(case)
    ref = _sheet(EXPECTED, "Cases").set_index("id").loc[case]
    book = load_workbook(SAMPLE)
    s = book["Financials"]
    head = list(next(s.values))
    row = next(i for i, r in enumerate(s.values, 1) if r[0] == "SIM_B" and r[2] == 2025)
    if field == "duplicate":
        s.append([c.value for c in s[row]])
    elif field == "bad_header":
        s.cell(1, head.index("revenue") + 1).value = val
    else:
        s.cell(row, head.index(field) + 1).value = val
    path = tmp_path / (case + ".xlsx")
    book.save(path)
    book.close()
    before = path.read_bytes()
    result = _module("validate_data").validate_workbook(path)
    assert before == path.read_bytes()
    assert result.is_valid == (ref.warning_rule == "WARNING")
    issues = [i for i in result.issues if i.code == ref.status_or_code and i.sheet == "Financials"]
    assert any(i.severity == ref.warning_rule and i.message and
               (field == "bad_header" or i.row_key == "SIM_B-2025") for i in issues), result.errors


@pytest.fixture(scope="module")
def sim_results(checked):
    records = checked.sheets["Financials"]
    return _run_all_modules(
        records[records.company_id == "SIM_B"].copy(),
        transport_df=checked.sheets["Transport_Operations"].copy(),
        apply_unit_multiplier=True, target_years=[2025],
        cagr_base_year=2021, cagr_end_year=2025,
    )[0]


def _compare(actual, ref):
    assert actual.status == ref.status, (ref.metric, actual.warning)
    assert pd.notna(actual.source) and str(actual.source).strip()
    assert actual.unit in ({"VND", "money"} if ref.unit == "money" else {ref.unit})
    assert math.isfinite(actual.value)
    assert actual.value == pytest.approx(ref.expected, abs=ref.abs_tol, rel=ref.rel_tol)


@pytest.mark.parametrize("number", [*range(1, 50), *range(55, 64)], ids=lambda n: f"F{n:02}")
def test_formula63_core(number, sim_results):
    ref = _sheet(EXPECTED, "Formula63").iloc[number-1]
    row = _get_metric(sim_results, ref.output_metric, company_id="SIM_B")
    _compare(row, ref)


@pytest.mark.parametrize("case", ["E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E15", "E16"])
def test_formula_edges(case):
    df = _data()
    field, val = _mutation(case)
    ref = _sheet(EXPECTED, "Cases").set_index("id").loc[case]
    if case == "E01":
        df = df[df.year == 2025].copy()
    if field == "drop_year":
        df = df[df.year != val]
    else:
        df.loc[df.year == 2025, field] = val
    out = _run_all_modules(df, target_years=[2025])[0]
    row = _get_metric(out, ref.metric, company_id="SIM_B")
    assert row.status == ref.status_or_code, row.warning
    if pd.isna(ref.expected):
        assert pd.isna(row.value)
        assert pd.notna(row.warning) and str(row.warning).strip()
    else:
        assert row.value == pytest.approx(ref.expected, rel=1e-10, abs=1e-9)


def test_missing_net_debt_before_ebitda():
    df = _data()
    df.loc[df.year == 2025, ["total_debt", "cash", "short_term_debt", "long_term_debt"]] = np.nan
    df.loc[df.year == 2025, "ebitda"] = -20e9
    row = _get_metric(calculate_financial_ratios(df), "net_debt_to_ebitda", company_id="SIM_B")
    assert row.status == STATUS_MISSING and pd.isna(row.value) and row.warning


def test_report_from_validated_values(sim_results, tmp_path):
    selected = sim_results.loc[sim_results.metric.isin(["ROA", "ROE", "FCF"])].copy()
    assert len(selected) == 3
    records = selected.astype(object).where(selected.notna(), None).to_dict("records")
    path = _module("generate_report").generate_report(records, tmp_path / "SIM.md")
    text = path.read_text(encoding="utf-8")
    assert "TMS" not in text and "N/A" in text and "| nan |" not in text.lower()
    for r in records:
        assert f"| {r['metric']} | {r['value']} |" in text
        assert r["source"].replace("|", r"\|") in text


def test_report_limits(tmp_path):
    rows = [dict(company_id="SIM_B", year=2025, metric="ROA", value=float("nan"),
                 source="SIM_B", status="missing_input", warning="Thiếu tài sản đầu kỳ")]
    report = _module("generate_report").generate_report(rows, tmp_path / "na.md").read_text("utf8")
    assert "missing_input" in report and rows[0]["warning"] in report and "| nan |" not in report.lower(), report




def test_horizontal_analysis():
    run = _module("horizontal_analysis").run_horizontal_analysis
    df = _data()
    result = run(df, items=["revenue"], base_year=2021)
    assert list(result.columns) == RATIO_RESULTS_COLUMNS
    for i in (50, 51, 52):
        ref = _sheet(EXPECTED, "Formula63").iloc[i-1]
        _compare(_get_metric(result, ref.output_metric, company_id="SIM_B"), ref)
    for value, status in [(0, "zero_denominator"), (-20e9, "invalid_denominator"), (None, "missing_input")]:
        bad = df.copy()
        bad.loc[bad.year == 2024, "revenue"] = value
        output = run(bad, items=["revenue"])
        row = _get_metric(output, "horizontal_growth_revenue")
        assert row.status == status and pd.isna(row.value) and row.warning
        if value is not None:
            assert _get_metric(output, "horizontal_change_revenue").value == pytest.approx(1200e9 - value)
    df.loc[df.year == 2024, "statement_scope"] = "separate"
    row = _get_metric(run(df, items=["revenue"]), "horizontal_growth_revenue")
    assert row.status == "not_comparable" and pd.isna(row.value)


def test_vertical_analysis():
    run = _module("vertical_analysis").run_vertical_analysis
    df = _data()
    result = run(df, is_items=["cogs"], bs_items=["current_assets"])
    assert list(result.columns) == RATIO_RESULTS_COLUMNS
    for i in (53, 54):
        ref = _sheet(EXPECTED, "Formula63").iloc[i-1]
        _compare(_get_metric(result, ref.output_metric, company_id="SIM_B"), ref)
    df.loc[df.year == 2025, ["revenue", "assets_end"]] = 0
    result = run(df, is_items=["cogs"], bs_items=["current_assets"])
    for key in ("vertical_is_cogs", "vertical_bs_current_assets"):
        row = _get_metric(result, key)
        assert row.status == STATUS_ZERO_DENOM and pd.isna(row.value) and row.warning


def test_benchmark_quantiles():
    mod = _module("industry_benchmark")
    for ref in _sheet(EXPECTED, "Benchmark").itertuples(index=False):
        n = ref.peer_count
        stats = mod.compute_peer_stats([.04, .08, .12, .16, .20][:n])
        assert stats["peer_count"] == n and stats["status"] == ref.status
        for key in ("median", "q1", "q3"):
            actual, goal = stats["industry_" + key], getattr(ref, key)
            if pd.isna(goal):
                assert pd.isna(actual)
            else:
                assert actual == pytest.approx(goal, abs=1e-10)
        if n < 5:
            assert stats["warning"]


def test_benchmark_isolation():
    mod = _module("industry_benchmark")
    # Năm mã là khóa cố định của hàm. Số mô phỏng chỉ tồn tại trong bộ nhớ.
    rows = [dict(company_id=cid, year=2025, metric="ROE", unit="ratio", value=v,
                 status="ok", warning="", source="SIM_BENCH | scope=consolidated",
                 statement_scope="consolidated", industry_icb_l3=None)
            for cid, v in zip(["GMD", "VSC", "TMS", "PVT", "HAH", "SIM_OUT"],
                              [.04, .08, .20, .12, .16, 9.0])]
    tables = mod.run_group5_vs_group4_benchmark(pd.DataFrame(rows))
    for name, count, median, gap in [("ratio_results_5dn", 5, .12, .08),
                                      ("ratio_results_4dn_ex_target", 4, .10, .10)]:
        table = tables[name]
        assert list(table.columns) == RATIO_RESULTS_COLUMNS
        target = _get_metric(table, "ROE", company_id="TMS")
        assert target.peer_count == count and target.industry_median == pytest.approx(median)
        assert target.gap == pytest.approx(gap) and target.status == "ok"
        assert pd.isna(_get_metric(table, "ROE", company_id="SIM_OUT").industry_median)
    assert list(tables["benchmark_combined"].columns) == list(_sheet(SAMPLE, "Industry_Benchmark"))
    assert tables["benchmark_combined"].peer_set_id.nunique() == 2
    out, _ = mod.run_industry_benchmark(pd.DataFrame([rows[-1]]))
    single = out.iloc[0]
    assert single.status == "ok" and pd.isna(single.industry_median) and pd.isna(single.gap)
    assert single.warning and single.value == 9.0


def test_integration_entrypoint():
    """Check packaging only. Full CLI execution needs the group leader's interface."""
    module = _module("run_analysis")
    assert any(callable(getattr(module, name, None)) for name in ("run_analysis", "main")), (
        "Đối chiếu lại điểm vào với SKILL.md và bổ sung ca chạy đầu cuối."
    )


def test_validated_cash_flow(checked):
    data = checked.sheets["Financials"]
    data = data[(data.company_id == "SIM_B") & (data.year == 2025)]
    cf = analyze_cash_flow(data, target_years=[2025])["ratios"]
    assert _get_metric(cf, "FCF").value == -60_000_000_000
    assert _get_metric(cf, "ocf_to_net_income").value == pytest.approx(1.5)


def test_validated_dupont(checked):
    data = checked.sheets["Financials"]
    data = data[(data.company_id == "SIM_B") & (data.year == 2025)]
    result = analyze_dupont(data, ratios_df=calculate_financial_ratios(data), target_years=[2025])
    assert bool(result["summary"].iloc[0]["recon_ok"])
    assert _get_metric(result["ratios"], "ROE_DUPONT").value == pytest.approx(.20, abs=1e-10)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
