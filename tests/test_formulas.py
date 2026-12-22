"""
tests/test_formulas.py

Bộ kiểm thử công thức chuẩn theo references/financial_formulas.md (v1.0)
và references/data_dictionary.md (v1.0) cho:
  - scripts/financial_ratios.py (51 mã)
  - scripts/cash_flow_analysis.py (5 mã + đối chiếu tiền)
  - scripts/dupont_analysis.py (2 mã + đối chiếu ROE <= 1e-10)

Chạy kiểm thử:
  pytest tests/test_formulas.py -v
  hoặc: python tests/test_formulas.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

# Tự động nhận diện thư mục scripts/ dù chạy từ root repo hay từ financial-analysis-skill/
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
        STATUS_MISSING,
        STATUS_NOT_APPLICABLE,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        calculate_financial_ratios,
    )
    from scripts.cash_flow_analysis import analyze_cash_flow
    from scripts.dupont_analysis import DUPONT_RECON_ABS_TOL, analyze_dupont
except ImportError:
    from financial_ratios import (  # type: ignore[no-redef]
        RATIO_RESULTS_COLUMNS,
        STATUS_INVALID_DENOM,
        STATUS_MISSING,
        STATUS_NOT_APPLICABLE,
        STATUS_NOT_COMPARABLE,
        STATUS_OK,
        STATUS_ZERO_DENOM,
        calculate_financial_ratios,
    )
    from cash_flow_analysis import analyze_cash_flow  # type: ignore[no-redef]
    from dupont_analysis import DUPONT_RECON_ABS_TOL, analyze_dupont  # type: ignore[no-redef]

VALID_STATUSES = {
    STATUS_OK,
    STATUS_MISSING,
    STATUS_ZERO_DENOM,
    STATUS_INVALID_DENOM,
    STATUS_NOT_COMPARABLE,
    STATUS_NOT_APPLICABLE,
}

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
    apply_unit_multiplier: bool = False,
    money_unit_to_vnd: float = 1.0,
    target_years: list[int] | None = None,
    cagr_base_year: int | None = None,
    cagr_end_year: int | None = None,
) -> tuple[pd.DataFrame, dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    ratios_main = calculate_financial_ratios(
        financials_df,
        transport_df=transport_df,
        apply_unit_multiplier=apply_unit_multiplier,
        money_unit_to_vnd=money_unit_to_vnd,
        target_years=target_years,
        cagr_base_year=cagr_base_year,
        cagr_end_year=cagr_end_year,
    )
    cf_out = analyze_cash_flow(
        financials_df,
        apply_unit_multiplier=apply_unit_multiplier,
        target_years=target_years,
    )
    dp_out = analyze_dupont(
        financials_df,
        ratios_df=ratios_main,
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
    """Bộ số giả định Mục A.2 của financial_formulas.md (đơn vị: tỷ VND)."""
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
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "financial_formulas.md A.2",
            # KQKD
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
            # Tài sản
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
            # Nguồn vốn
            "current_liabilities": 400.0,
            "total_liabilities": 950.0,
            "payables_begin": 70.0,
            "payables_end": 90.0,
            "total_debt": 500.0,
            "equity_begin": 550.0,
            "equity_end": 650.0,
            "equity_parent_begin": 500.0,
            "equity_parent_end": 600.0,
            # Dòng tiền
            "operating_cash_flow": 180.0,
            "investing_cash_flow": -250.0,
            "financing_cash_flow": 100.0,
            "capex": 240.0,
            "net_cash_flow": 30.0,
            "cash_begin": 120.0,
            "cash_end": 150.0,
            "fx_effect_on_cash": 0.0,
            # Thị trường
            "price_date": "2025-12-31",
            "stock_price": 24000.0,
            "shares_outstanding": 50_000_000,
            "eps": 2000.0,
        },
    ])


@pytest.fixture
def standard_transport_df() -> pd.DataFrame:
    """Bộ phân khúc vận tải giả định Mục A.2 (độc lập theo phân khúc, tiền tính bằng tỷ VND)."""
    return pd.DataFrame([
        {
            "company_id": "SIM_STD",
            "industry_icb_l3": "502060",
            "year": 2025,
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
            "segment_id": "BULK",
            "segment_name": "Vận tải hàng rời",
            "segment_revenue": 360.0,
            "cargo_volume_ton": 900_000.0,
            "source": "financial_formulas.md A.2",
        },
    ])


@pytest.fixture
def lumen_df() -> pd.DataFrame:
    """Dữ liệu mô phỏng Lumen SIM_A (Mục D.2 financial_formulas.md & Mục 11 data_dictionary.md)."""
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
# 1. ĐỐI CHIẾU TRỰC TIẾP VỚI tests/sample_data.xlsx & tests/expected_results.xlsx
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
    """Đọc trực tiếp tests/sample_data.xlsx và đối chiếu từng dòng với tests/expected_results.xlsx."""
    sample_path = TESTS_DIR / "sample_data.xlsx"
    expected_path = TESTS_DIR / "expected_results.xlsx"
    if not (sample_path.exists() and expected_path.exists()):
        pytest.skip("Thiếu tests/sample_data.xlsx hoặc tests/expected_results.xlsx")

    sample_df = _read_excel_sheet(sample_path, ("Financials", "Data", "Sheet1"))
    expected_df = _read_excel_sheet(expected_path, ("Ratio_Results", "Expected", "Sheet1"))

    combined, _, _ = _run_all_modules(sample_df, apply_unit_multiplier=True)

    # Chuẩn hóa tên cột để đối chiếu an toàn
    exp = expected_df.dropna(subset=["metric", "year"]).copy()
    for _, row in exp.iterrows():
        metric = str(row["metric"]).strip()
        year = int(row["year"])
        cid = str(row["company_id"]).strip() if ("company_id" in exp.columns and pd.notna(row["company_id"])) else None

        # Bỏ qua nếu expected_results có chỉ tiêu không thuộc 58 mã (VD: Nhóm 10 ngang/dọc)
        mask = (combined["metric"] == metric) & (combined["year"] == year)
        if cid is not None:
            mask &= combined["company_id"] == cid
        if mask.sum() == 0:
            continue

        actual = combined[mask].iloc[0]
        exp_val = row.get("value", np.nan)
        exp_status = str(row["status"]).strip() if ("status" in exp.columns and pd.notna(row["status"])) else None

        if pd.isna(exp_val) or str(exp_val).strip().upper() == "N/A":
            assert pd.isna(actual["value"]), f"{cid}-{year}-{metric}: kỳ vọng N/A nhưng ra {actual['value']}"
            if exp_status:
                assert actual["status"] == exp_status
        else:
            assert actual["status"] == STATUS_OK, f"{cid}-{year}-{metric}: status={actual['status']} ({actual['warning']})"
            assert float(actual["value"]) == pytest.approx(float(exp_val), rel=1e-6, abs=1e-6)


# =============================================================================
# 2. KIỂM TRA ĐỦ 58/58 MÃ CHỈ TIÊU TRÊN BỘ GIẢ ĐỊNH A.2 & SCHEMA 15 CỘT
# =============================================================================

def test_schema_15_columns_and_6_statuses(standard_financials_df, standard_transport_df):
    combined, _, _ = _run_all_modules(
        standard_financials_df,
        transport_df=standard_transport_df,
        money_unit_to_vnd=1e9,
        target_years=[2025],
        cagr_base_year=2021,
        cagr_end_year=2025,
    )

    assert list(combined.columns) == RATIO_RESULTS_COLUMNS
    assert set(combined["status"].unique()).issubset(VALID_STATUSES)

    for col in BENCHMARK_COLUMNS:
        assert combined[col].isna().all(), f"Cột benchmark '{col}' phải để trống trước industry_benchmark.py"

    ok_rows = combined[combined["status"] == STATUS_OK]
    assert ok_rows["value"].notna().all()
    assert np.isfinite(ok_rows["value"].astype(float)).all()

    non_ok_rows = combined[combined["status"] != STATUS_OK]
    assert non_ok_rows["value"].isna().all()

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
        # Nhóm 1: Sinh lời (7)
        "gross_margin": 0.40,
        "ebit_margin": 175 / 1200,
        "ebitda_margin": 0.1875,
        "ROS": 0.10,
        "ROA": 0.08,
        "ROE": 0.20,
        "ROE_PARENT": 100 / 550,
        # Nhóm 2: Thanh toán (4)
        "current_ratio": 1.375,
        "quick_ratio": 1.10,
        "cash_ratio": 0.375,
        "working_capital": 150.0,
        # Nhóm 3: Hiệu quả (5)
        "ATO": 0.80,
        "fixed_asset_turnover": 1200 / 900,
        "inventory_turnover": 7.20,
        "receivables_turnover": 1200 / 180,
        "payables_turnover": 9.00,
        # Nhóm 4: Cơ cấu vốn (7)
        "liabilities_to_assets": 0.59375,
        "liabilities_to_equity": 950 / 650,
        "debt_to_assets": 0.3125,
        "debt_to_equity": 500 / 650,
        "interest_coverage": 7.00,
        "net_debt": 350.0,
        "net_debt_to_ebitda": 350 / 225,
        # Nhóm 5: Tăng trưởng (6)
        "revenue_growth": 0.20,
        "net_income_growth": 0.20,
        "asset_growth": 200 / 1400,
        "equity_growth": 100 / 550,
        "ocf_growth": 0.20,
        "revenue_cagr": (1200 / 800) ** 0.25 - 1,
        # Nhóm 6: Dòng tiền (5)
        "ocf_margin": 0.15,
        "ocf_to_net_income": 1.50,
        "ocf_to_debt": 0.36,
        "FCF": -60.0,
        "capex_to_revenue": 0.20,
        # Nhóm 7: Vốn lưu động (9)
        "DSO": 54.75,
        "DIO": 100 / 720 * 365,
        "DPO": 80 / 720 * 365,
        "CCC": (180 / 1200 + 100 / 720 - 80 / 720) * 365,
        "DSO_CREDIT": 73.0,
        "DPO_CREDIT": 80 / 600 * 365,
        "CCC_CREDIT": (180 / 900 + 100 / 720 - 80 / 600) * 365,
        "receivables_turnover_credit": 5.0,
        "payables_turnover_credit": 7.5,
        # Nhóm 8: DuPont (2)
        "EM": 2.50,
        "ROE_DUPONT": 0.20,
        # Nhóm 9: Thị trường (4)
        "EPS": 2000.0,
        "market_cap": 1_200_000_000_000.0,
        "PE": 12.0,
        "PB": 2.0,
        # Nhóm 11: Đặc thù (9)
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


# =============================================================================
# 3. KIỂM TRA LIÊN KẾT CÔNG THỨC (MỤC D.4)
# =============================================================================

def test_cross_formula_identities(standard_financials_df):
    combined, cf_out, dp_out = _run_all_modules(standard_financials_df, target_years=[2025])

    # DuPont ROE khớp ROE trực tiếp trong ngưỡng 1e-10
    roe_direct = _get_metric(combined, "ROE")["value"]
    roe_dupont = _get_metric(combined, "ROE_DUPONT")["value"]
    assert abs(roe_dupont - roe_direct) <= DUPONT_RECON_ABS_TOL
    assert bool(dp_out["summary"].iloc[0]["recon_ok"]) is True

    # Liên kết số ngày = 365 / vòng quay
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

    # Đối chiếu dòng tiền & biến động tiền
    cf_row = cf_out["summary"].iloc[0]
    assert bool(cf_row["ncf_reconciled"]) is True
    assert bool(cf_row["cash_reconciled"]) is True
    assert cf_row["bs_cash_diff"] == pytest.approx(0.0, abs=1e-9)


# =============================================================================
# 4. TOÀN BỘ TRƯỜNG HỢP BIÊN BẮT BUỘC (MỤC D.3)
# =============================================================================

def test_edge_zero_denominator_and_missing_begin():
    df = pd.DataFrame([{
        "company_id": "EDGE_ZERO",
        "industry_icb_l3": "502060",
        "year": 2025,
        "statement_scope": "consolidated",
        "currency": "VND",
        "unit": 1,
        "revenue": 0.0,
        "net_income": 50.0,
        "assets_end": 1000.0,           # cố ý thiếu assets_begin
        "current_assets": 200.0,
        "current_liabilities": 0.0,
        "ebit": 100.0,
        "interest_expense": 0.0,
        "ebitda": 0.0,
        "total_debt": 100.0,
        "cash": 20.0,
        "stock_price": 10000.0,
        "eps": 0.0,
    }])
    combined, _, _ = _run_all_modules(df)

    assert _get_metric(combined, "ROS")["status"] == STATUS_ZERO_DENOM
    assert _get_metric(combined, "current_ratio")["status"] == STATUS_ZERO_DENOM
    assert _get_metric(combined, "interest_coverage")["status"] == STATUS_ZERO_DENOM
    assert _get_metric(combined, "net_debt_to_ebitda")["status"] == STATUS_ZERO_DENOM
    assert _get_metric(combined, "PE")["status"] == STATUS_ZERO_DENOM
    assert _get_metric(combined, "ROA")["status"] == STATUS_MISSING
    assert _get_metric(combined, "working_capital")["value"] == pytest.approx(200.0)


def test_edge_negative_equity_negative_income_and_sign_change():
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
            "total_debt": 500.0,
            "cash": 50.0,
            "ebitda": -20.0,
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
    ])
    combined, _, _ = _run_all_modules(df)

    # LNST âm, avg_assets dương -> ROA & ROS âm hợp lệ
    assert _get_metric(combined, "ROA", company_id="NEG_EQ")["value"] == pytest.approx(-0.04)
    assert _get_metric(combined, "ROS", company_id="NEG_EQ")["value"] == pytest.approx(-0.08)

    # VCSH âm, EBITDA âm, EPS âm -> invalid_denominator
    for m in ("ROE", "debt_to_equity", "EM", "ROE_DUPONT", "net_debt_to_ebitda", "PE"):
        assert _get_metric(combined, m, company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM

    # VCSH đầu/cuối đổi dấu dù bình quân dương -> not_comparable
    for m in ("ROE", "EM", "ROE_DUPONT"):
        assert _get_metric(combined, m, company_id="FLIP_EQ")["status"] == STATUS_NOT_COMPARABLE


def test_edge_cash_flow_missing_and_negative_capex():
    df = pd.DataFrame([
        {
            "company_id": "CF_MISS",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": -50.0,
            "operating_cash_flow": -30.0,
            "capex": np.nan,
        },
        {
            "company_id": "CF_NEG",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": 100.0,
            "operating_cash_flow": 180.0,
            "capex": -240.0,
        },
    ])
    cf_ratios = analyze_cash_flow(df)["ratios"]

    assert _get_metric(cf_ratios, "ocf_margin", company_id="CF_MISS")["value"] == pytest.approx(-0.03)
    assert _get_metric(cf_ratios, "ocf_to_net_income", company_id="CF_MISS")["status"] == STATUS_INVALID_DENOM
    assert _get_metric(cf_ratios, "FCF", company_id="CF_MISS")["status"] == STATUS_MISSING

    assert _get_metric(cf_ratios, "FCF", company_id="CF_NEG")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(cf_ratios, "capex_to_revenue", company_id="CF_NEG")["status"] == STATUS_NOT_COMPARABLE


def test_edge_growth_missing_2020_negative_base_and_scope_mismatch():
    df = pd.DataFrame([
        {
            "company_id": "NO_2020",
            "industry_icb_l3": "502060",
            "year": 2021,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
        },
        {
            "company_id": "NEG_BASE",
            "industry_icb_l3": "502060",
            "year": 2024,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": -50.0,
        },
        {
            "company_id": "NEG_BASE",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1200.0,
            "net_income": 80.0,
        },
        {
            "company_id": "SCOPE_DIFF",
            "industry_icb_l3": "502060",
            "year": 2024,
            "statement_scope": "separate",
            "currency": "VND",
            "unit": 1,
            "revenue": 500.0,
        },
        {
            "company_id": "SCOPE_DIFF",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
        },
    ])
    ratios = calculate_financial_ratios(df)

    # Thiếu năm 2020 -> tăng trưởng YoY 2021 phải missing_input
    assert _get_metric(ratios, "revenue_growth", year=2021, company_id="NO_2020")["status"] == STATUS_MISSING

    # Kỳ gốc LNST âm -> invalid_denominator kèm chênh lệch tuyệt đối
    ni_g = _get_metric(ratios, "net_income_growth", year=2025, company_id="NEG_BASE")
    assert ni_g["status"] == STATUS_INVALID_DENOM
    assert "+130" in (ni_g["warning"] or "")

    # Lệch phạm vi separate vs consolidated -> not_comparable
    assert _get_metric(ratios, "revenue_growth", year=2025, company_id="SCOPE_DIFF")["status"] == STATUS_NOT_COMPARABLE


def test_edge_proxy_not_mixed_with_credit_and_no_inventory():
    df = pd.DataFrame([
        {
            "company_id": "NO_PURCH",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "revenue": 1200.0,
            "cogs": 720.0,
            "credit_sales": 900.0,
            "receivables_begin": 160.0,
            "receivables_end": 200.0,
            "inventory_begin": 90.0,
            "inventory_end": 110.0,
            "payables_begin": 70.0,
            "payables_end": 90.0,
        },
        {
            "company_id": "NO_INV",
            "industry_icb_l3": "502060",
            "year": 2025,
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "cogs": 600.0,
            "inventory_applicable": False,
        },
    ])
    ratios = calculate_financial_ratios(df)

    assert _get_metric(ratios, "CCC", company_id="NO_PURCH")["status"] == STATUS_OK
    assert _get_metric(ratios, "DSO_CREDIT", company_id="NO_PURCH")["status"] == STATUS_OK
    assert _get_metric(ratios, "DPO_CREDIT", company_id="NO_PURCH")["status"] == STATUS_MISSING
    assert _get_metric(ratios, "CCC_CREDIT", company_id="NO_PURCH")["status"] == STATUS_MISSING

    for m in ("inventory_turnover", "DIO", "CCC"):
        assert _get_metric(ratios, m, company_id="NO_INV")["status"] == STATUS_NOT_APPLICABLE


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
