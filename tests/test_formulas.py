"""
tests/test_formulas.py

Bộ kiểm thử tự động cho 58 công thức tài chính:
- financial_ratios.py (51 mã chỉ tiêu)
- cash_flow_analysis.py (5 mã chỉ tiêu dòng tiền)
- dupont_analysis.py (2 mã chỉ tiêu DuPont)

Gồm:
- 12 bài kiểm thử chuẩn theo danh mục kiểm tra (đã sửa dữ liệu EBITDA âm và siết đối chiếu Excel)
- 3 bài kiểm thử hồi quy cho Lỗi 1–4 (financial_ratios.py) và Lỗi chung 1–2 (cả 3 script)

Chạy bằng pytest:
    pytest tests/test_formulas.py -v
Hoặc chạy trực tiếp khi máy chưa cài pytest:
    python tests/test_formulas.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

try:
    import pytest
except ImportError:  # Bộ chạy thay thế khi môi trường chưa cài pytest
    class _Approx:
        def __init__(self, expected: float, rel: float = 1e-6, abs: float = 1e-12) -> None:
            self.expected = float(expected)
            self.rel = rel
            self.abs = abs

        def __eq__(self, actual: object) -> bool:
            try:
                return math.isclose(float(actual), self.expected, rel_tol=self.rel, abs_tol=self.abs)
            except (TypeError, ValueError):
                return False

        def __repr__(self) -> str:
            return f"approx({self.expected}, rel={self.rel}, abs={self.abs})"

    class _PytestStub:
        @staticmethod
        def approx(expected: float, rel: float = 1e-6, abs: float = 1e-12) -> _Approx:
            return _Approx(expected, rel=rel, abs=abs)

        @staticmethod
        def skip(reason: str = "") -> None:
            raise RuntimeError(f"SKIPPED: {reason}")

    pytest = _PytestStub()  # type: ignore[assignment]


# =============================================================================
# THIẾT LẬP ĐƯỜNG DẪN IMPORT LINH HOẠT THEO CẤU TRÚC REPO
# =============================================================================

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent

for _cand in (
    REPO_ROOT / "financial-analysis-skill" / "scripts",
    THIS_DIR.parent / "scripts",
    REPO_ROOT / "scripts",
):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

from financial_ratios import (  # noqa: E402
    DEFAULT_ANALYSIS_YEARS,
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
from cash_flow_analysis import analyze_cash_flow  # noqa: E402
from dupont_analysis import analyze_dupont  # noqa: E402


# =============================================================================
# HÀM HỖ TRỢ DÙNG CHUNG
# =============================================================================

def _extract_ratios_df(res: Any) -> pd.DataFrame:
    if isinstance(res, dict) and "ratios" in res:
        return res["ratios"]
    if isinstance(res, pd.DataFrame):
        return res
    raise TypeError(f"Không nhận diện được kiểu kết quả trả về: {type(res)!r}")


def _get_metric(
    df: pd.DataFrame,
    metric: str,
    *,
    year: Optional[int] = None,
    company_id: Optional[str] = None,
) -> pd.Series:
    mask = df["metric"].astype(str) == metric
    if year is not None:
        mask &= df["year"].astype(int) == int(year)
    if company_id is not None:
        mask &= df["company_id"].astype(str).str.strip().str.upper() == str(company_id).strip().upper()
    sub = df.loc[mask]
    assert len(sub) == 1, (
        f"Kỳ vọng đúng 1 dòng cho metric={metric!r}, year={year}, company_id={company_id}, "
        f"nhưng tìm thấy {len(sub)} dòng."
    )
    return sub.iloc[0]


def _find_data_file(filename: str) -> Optional[Path]:
    candidates = [
        THIS_DIR / filename,
        REPO_ROOT / "tests" / filename,
        REPO_ROOT / "financial-analysis-skill" / "tests" / filename,
        REPO_ROOT / "data" / filename,
        REPO_ROOT / filename,
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def _build_standard_dataset() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Bộ dữ liệu chuẩn 2 năm (2024–2025) cho 1 doanh nghiệp vận tải đầy đủ 58 chỉ tiêu:
      - assets_end (1300) = total_liabilities (750) + equity_end (550)
      - gross_profit (400) = revenue (1000) - cogs (600)
      - ebitda (250) = ebit (200) + D&A (50)
      - total_debt (400) = short_term_debt (150) + long_term_debt (250)
      - cash_end (100) = cash_begin (40) + net_cash_flow (60) + fx_effect_on_cash (0)
      - ROE (20%) = ROS (10%) * ATO (0.8) * EM (2.5)
    """
    fin_df = pd.DataFrame([
        {
            "company_id": "STD_CO",
            "industry_icb_l3": "502060",
            "year": 2024,
            "period_start": "2024-01-01",
            "period_end": "2024-12-31",
            "price_date": "2024-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_STD_2024",
            "revenue": 800.0,
            "credit_sales": 640.0,
            "cogs": 480.0,
            "purchases": 400.0,
            "gross_profit": 320.0,
            "ebit": 160.0,
            "depreciation_amortization": 40.0,
            "ebitda": 200.0,
            "profit_before_tax": 144.0,
            "interest_expense": 16.0,
            "net_income": 80.0,
            "net_income_parent": 72.0,
            "assets_begin": 1100.0,
            "assets_end": 1200.0,
            "current_assets": 440.0,
            "cash": 40.0,
            "inventory_begin": 80.0,
            "inventory_end": 90.0,
            "receivables_begin": 70.0,
            "receivables_end": 80.0,
            "payables_begin": 45.0,
            "payables_end": 50.0,
            "net_ppe_begin": 360.0,
            "net_ppe_end": 380.0,
            "current_liabilities": 220.0,
            "total_liabilities": 750.0,
            "short_term_debt": 140.0,
            "long_term_debt": 220.0,
            "total_debt": 360.0,
            "equity_begin": 410.0,
            "equity_end": 450.0,
            "equity_parent_begin": 360.0,
            "equity_parent_end": 400.0,
            "operating_cash_flow": 128.0,
            "investing_cash_flow": -48.0,
            "financing_cash_flow": -50.0,
            "capex": 48.0,
            "net_cash_flow": 30.0,
            "cash_begin": 10.0,
            "cash_end": 40.0,
            "fx_effect_on_cash": 0.0,
            "stock_price": 16.0,
            "shares_outstanding": 50,
            "eps": 1.6,
        },
        {
            "company_id": "STD_CO",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_start": "2025-01-01",
            "period_end": "2025-12-31",
            "price_date": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_STD_2025",
            "revenue": 1000.0,
            "credit_sales": 800.0,
            "cogs": 600.0,
            "purchases": 500.0,
            "gross_profit": 400.0,
            "ebit": 200.0,
            "depreciation_amortization": 50.0,
            "ebitda": 250.0,
            "profit_before_tax": 180.0,
            "interest_expense": 20.0,
            "net_income": 100.0,
            "net_income_parent": 90.0,
            "assets_begin": 1200.0,
            "assets_end": 1300.0,
            "current_assets": 500.0,
            "cash": 100.0,
            "inventory_begin": 90.0,
            "inventory_end": 110.0,
            "receivables_begin": 80.0,
            "receivables_end": 120.0,
            "payables_begin": 50.0,
            "payables_end": 70.0,
            "net_ppe_begin": 380.0,
            "net_ppe_end": 420.0,
            "current_liabilities": 250.0,
            "total_liabilities": 750.0,
            "short_term_debt": 150.0,
            "long_term_debt": 250.0,
            "total_debt": 400.0,
            "equity_begin": 450.0,
            "equity_end": 550.0,
            "equity_parent_begin": 400.0,
            "equity_parent_end": 500.0,
            "operating_cash_flow": 160.0,
            "investing_cash_flow": -60.0,
            "financing_cash_flow": -40.0,
            "capex": 60.0,
            "net_cash_flow": 60.0,
            "cash_begin": 40.0,
            "cash_end": 100.0,
            "fx_effect_on_cash": 0.0,
            "stock_price": 20.0,
            "shares_outstanding": 50,
            "eps": 2.0,
        },
    ])

    transport_df = pd.DataFrame([
        {
            "company_id": "STD_CO",
            "industry_icb_l3": "502060",
            "year": 2025,
            "segment_id": "ALL",
            "segment_name": "Container & Port Operations",
            "is_container_fleet": True,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "BCTN_STD_2025",
            "segment_revenue": 500.0,
            "segment_profit": 100.0,
            "fuel_expense": 75.0,
            "port_throughput_teu": 800.0,
            "port_capacity_teu": 1000.0,
            "shipping_volume_teu": 250.0,
            "cargo_volume_ton": 2000.0,
            "fleet_vessels": 5,
            "fleet_capacity_dwt": 50000.0,
            "fleet_capacity_teu": 2500.0,
        }
    ])
    return fin_df, transport_df


# =============================================================================
# BÀI 1: ĐỐI CHIẾU DỮ LIỆU MẪU LUMEN
# =============================================================================

def test_01_lumen_sample_sim_a():
    """Đối chiếu dữ liệu mẫu giả định SIM_A (financial_formulas.md / profitability_ratios.md)."""
    df = pd.DataFrame([
        {
            "company_id": "SIM_A",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_start": "2025-01-01",
            "period_end": "2025-12-31",
            "price_date": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "SIM_A_Lumen",
            "revenue": 1200.0,
            "cogs": 720.0,
            "gross_profit": 480.0,
            "ebit": 175.0,
            "depreciation_amortization": 50.0,
            "ebitda": 225.0,
            "net_income": 120.0,
            "net_income_parent": 100.0,
            "assets_begin": 1400.0,
            "assets_end": 1600.0,
            "equity_begin": 550.0,
            "equity_end": 650.0,
            "equity_parent_begin": 500.0,
            "equity_parent_end": 600.0,
        }
    ])

    ratios = calculate_financial_ratios(df)
    dp = _extract_ratios_df(analyze_dupont(df, ratios_df=ratios))

    assert _get_metric(ratios, "gross_margin", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.40, abs=1e-10)
    assert _get_metric(ratios, "ebit_margin", year=2025, company_id="SIM_A")["value"] == pytest.approx(175.0 / 1200.0, abs=1e-10)
    assert _get_metric(ratios, "ebitda_margin", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.1875, abs=1e-10)
    assert _get_metric(ratios, "ROS", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.10, abs=1e-10)
    assert _get_metric(ratios, "ROA", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.08, abs=1e-10)
    assert _get_metric(ratios, "ROE", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.20, abs=1e-10)
    assert _get_metric(ratios, "ROE_PARENT", year=2025, company_id="SIM_A")["value"] == pytest.approx(100.0 / 550.0, abs=1e-10)
    assert _get_metric(dp, "EM", year=2025, company_id="SIM_A")["value"] == pytest.approx(2.50, abs=1e-10)
    assert _get_metric(dp, "ROE_DUPONT", year=2025, company_id="SIM_A")["value"] == pytest.approx(0.20, abs=1e-10)


# =============================================================================
# BÀI 2: ĐỐI CHIẾU sample_data.xlsx VÀ expected_results.xlsx (MỤC V: KHÔNG BỎ QUA THIẾU)
# =============================================================================

def test_02_excel_sample_matches_expected_results():
    """
    Đối chiếu trực tiếp sample_data.xlsx với expected_results.xlsx.
    Sửa theo mục V: KHÔNG bỏ qua chỉ tiêu không tìm thấy — bài test bắt buộc FAIL
    nếu thiếu hoặc trùng bất kỳ chỉ tiêu kỳ vọng nào.
    """
    sample_path = _find_data_file("sample_data.xlsx")
    expected_path = _find_data_file("expected_results.xlsx")
    if sample_path is None or expected_path is None:
        pytest.skip("Không tìm thấy sample_data.xlsx hoặc expected_results.xlsx trong repo")

    xl_sample = pd.ExcelFile(sample_path)
    fin_sheet = "Financials" if "Financials" in xl_sample.sheet_names else xl_sample.sheet_names[0]
    fin_df = pd.read_excel(sample_path, sheet_name=fin_sheet)
    to_df = (
        pd.read_excel(sample_path, sheet_name="Transport_Operations")
        if "Transport_Operations" in xl_sample.sheet_names
        else None
    )

    xl_exp = pd.ExcelFile(expected_path)
    exp_sheet = "Expected_Results" if "Expected_Results" in xl_exp.sheet_names else xl_exp.sheet_names[0]
    exp_df = pd.read_excel(expected_path, sheet_name=exp_sheet)
    exp_df = exp_df.dropna(subset=["company_id", "year", "metric"])
    assert not exp_df.empty, "expected_results.xlsx không có dòng kỳ vọng nào để đối chiếu."

    exp_years = sorted({int(y) for y in exp_df["year"].unique()})
    target_years = list(DEFAULT_ANALYSIS_YEARS) if set(exp_years).issubset(set(DEFAULT_ANALYSIS_YEARS)) else exp_years

    r_main = calculate_financial_ratios(fin_df, transport_df=to_df, target_years=target_years)
    r_cf = _extract_ratios_df(analyze_cash_flow(fin_df, target_years=target_years))
    r_dp = _extract_ratios_df(analyze_dupont(fin_df, ratios_df=r_main, target_years=target_years))
    combined = pd.concat([r_main, r_cf, r_dp], ignore_index=True)

    val_col = "expected_value" if "expected_value" in exp_df.columns else "value"
    status_col = (
        "expected_status"
        if "expected_status" in exp_df.columns
        else ("status" if "status" in exp_df.columns else None)
    )

    checked_count = 0
    for _, erow in exp_df.iterrows():
        cid = str(erow["company_id"]).strip().upper()
        year = int(erow["year"])
        metric = str(erow["metric"]).strip()

        mask = (
            (combined["company_id"].astype(str).str.strip().str.upper() == cid)
            & (combined["year"].astype(int) == year)
            & (combined["metric"].astype(str).str.strip() == metric)
        )
        # Bắt buộc khớp đúng 1 dòng — tuyệt đối không skip/continue nếu thiếu
        assert int(mask.sum()) == 1, (
            f"Thiếu hoặc trùng chỉ tiêu kỳ vọng trong kết quả tính toán: "
            f"({cid}, {year}, {metric}) — tìm thấy {int(mask.sum())} dòng."
        )

        actual = combined.loc[mask].iloc[0]

        if status_col is not None and pd.notna(erow.get(status_col)):
            exp_status = str(erow[status_col]).strip()
            assert actual["status"] == exp_status, (
                f"Sai trạng thái ở ({cid}, {year}, {metric}): "
                f"thực tế={actual['status']!r}, kỳ vọng={exp_status!r}"
            )

        if val_col in exp_df.columns and pd.notna(erow.get(val_col)):
            exp_val = float(erow[val_col])
            tol = float(erow["tolerance"]) if ("tolerance" in exp_df.columns and pd.notna(erow.get("tolerance"))) else 1e-4
            assert actual["status"] == STATUS_OK, (
                f"Kỳ vọng giá trị số {exp_val} cho ({cid}, {year}, {metric}) "
                f"nhưng status={actual['status']!r} ({actual['warning']})"
            )
            assert float(actual["value"]) == pytest.approx(exp_val, rel=tol, abs=1e-6), (
                f"Sai giá trị ở ({cid}, {year}, {metric}): thực tế={actual['value']}, kỳ vọng={exp_val}"
            )

        checked_count += 1

    assert checked_count == len(exp_df), "Số chỉ tiêu được kiểm tra phải bằng 100% số dòng trong expected_results.xlsx"


# =============================================================================
# BÀI 3: SCHEMA 15 CỘT VÀ 7 MÃ TRẠNG THÁI
# =============================================================================

def test_03_schema_15_columns_and_7_statuses():
    """Cả 3 script xuất đúng schema 15 cột và chỉ dùng 7 mã trạng thái chuẩn."""
    fin_df, transport_df = _build_standard_dataset()
    r_main = calculate_financial_ratios(fin_df, transport_df=transport_df)
    r_cf = _extract_ratios_df(analyze_cash_flow(fin_df))
    r_dp = _extract_ratios_df(analyze_dupont(fin_df, ratios_df=r_main))

    assert len(RATIO_RESULTS_COLUMNS) == 15
    assert len(VALID_STATUSES) == 7

    for name, df_part in (("financial_ratios", r_main), ("cash_flow", r_cf), ("dupont", r_dp)):
        assert list(df_part.columns) == RATIO_RESULTS_COLUMNS, f"{name} sai schema 15 cột"
        assert set(df_part["status"].unique()).issubset(set(VALID_STATUSES)), f"{name} có mã trạng thái lạ"
        non_ok = df_part[df_part["status"] != STATUS_OK]
        assert non_ok["value"].isna().all(), f"{name} có dòng khác 'ok' nhưng vẫn gán giá trị số"


# =============================================================================
# BÀI 4: TÍNH CHÍNH XÁC 58 CÔNG THỨC TRÊN DỮ LIỆU CHUẨN
# =============================================================================

def test_04_all_58_formulas_on_standard_data():
    """Kiểm tra đủ 51 + 5 + 2 = 58 công thức và đối chiếu giá trị chính xác trên STD_CO (2025)."""
    fin_df, transport_df = _build_standard_dataset()
    r_main = calculate_financial_ratios(fin_df, transport_df=transport_df)
    r_cf = _extract_ratios_df(analyze_cash_flow(fin_df))
    r_dp = _extract_ratios_df(analyze_dupont(fin_df, ratios_df=r_main))

    m2025 = r_main[r_main["year"] == 2025]
    cf2025 = r_cf[r_cf["year"] == 2025]
    dp2025 = r_dp[r_dp["year"] == 2025]

    assert m2025["metric"].nunique() == 51
    assert cf2025["metric"].nunique() == 5
    assert dp2025["metric"].nunique() == 2
    assert m2025["metric"].nunique() + cf2025["metric"].nunique() + dp2025["metric"].nunique() == 58

    expected_main: Dict[str, float] = {
        # Nhóm 1: Khả năng sinh lời (7)
        "gross_margin": 0.40,
        "ebit_margin": 0.20,
        "ebitda_margin": 0.25,
        "ROS": 0.10,
        "ROA": 100.0 / 1250.0,
        "ROE": 100.0 / 500.0,
        "ROE_PARENT": 90.0 / 450.0,
        # Nhóm 2: Thanh khoản (4)
        "current_ratio": 2.0,
        "quick_ratio": 390.0 / 250.0,
        "cash_ratio": 100.0 / 250.0,
        "working_capital": 250.0,
        # Nhóm 3: Hiệu quả hoạt động (5)
        "ATO": 1000.0 / 1250.0,
        "fixed_asset_turnover": 1000.0 / 400.0,
        "inventory_turnover": 600.0 / 100.0,
        "receivables_turnover": 1000.0 / 100.0,
        "payables_turnover": 600.0 / 60.0,
        # Nhóm 4: Cơ cấu vốn & khả năng trả nợ (7)
        "liabilities_to_assets": 750.0 / 1300.0,
        "liabilities_to_equity": 750.0 / 550.0,
        "debt_to_assets": 400.0 / 1300.0,
        "debt_to_equity": 400.0 / 550.0,
        "interest_coverage": 200.0 / 20.0,
        "net_debt": 300.0,
        "net_debt_to_ebitda": 300.0 / 250.0,
        # Nhóm 5: Tăng trưởng (6)
        "revenue_growth": 0.25,
        "net_income_growth": 0.25,
        "asset_growth": 100.0 / 1200.0,
        "equity_growth": 100.0 / 450.0,
        "ocf_growth": 0.25,
        "revenue_cagr": 0.25,
        # Nhóm 7: Vốn lưu động (9)
        "DSO": 36.5,
        "DIO": 100.0 / 600.0 * 365.0,
        "DPO": 36.5,
        "CCC": 100.0 / 600.0 * 365.0,
        "receivables_turnover_credit": 8.0,
        "DSO_CREDIT": 100.0 / 800.0 * 365.0,
        "payables_turnover_credit": 500.0 / 60.0,
        "DPO_CREDIT": 60.0 / 500.0 * 365.0,
        "CCC_CREDIT": (100.0 / 800.0 + 100.0 / 600.0 - 60.0 / 500.0) * 365.0,
        # Nhóm 9: Thị trường (4)
        "EPS": 2.0,
        "market_cap": 1000.0,
        "PE": 10.0,
        "PB": 2.0,
        # Nhóm 11: Đặc thù ngành vận tải (9)
        "fixed_asset_intensity": 420.0 / 1300.0,
        "port_utilization": 0.80,
        "port_revenue_per_teu": 500.0 / 800.0,
        "segment_margin": 0.20,
        "shipping_revenue_per_teu": 500.0 / 250.0,
        "fuel_cost_ratio": 75.0 / 500.0,
        "fleet_dwt_per_vessel": 10000.0,
        "fleet_teu_per_vessel": 500.0,
        "revenue_per_ton": 500.0 / 2000.0,
    }
    assert len(expected_main) == 51
    for metric, exp_val in expected_main.items():
        row = _get_metric(m2025, metric)
        assert row["status"] == STATUS_OK, f"{metric} lỗi: {row['status']} ({row['warning']})"
        assert row["value"] == pytest.approx(exp_val, abs=1e-9), f"Sai giá trị {metric}"

    # 2 chỉ tiêu DuPont
    assert _get_metric(dp2025, "EM")["value"] == pytest.approx(2.5, abs=1e-10)
    assert _get_metric(dp2025, "ROE_DUPONT")["value"] == pytest.approx(0.20, abs=1e-10)

    # 5 chỉ tiêu dòng tiền
    assert (cf2025["status"] == STATUS_OK).all()
    cf_expected_map: Dict[str, float] = {
        "FCF": 100.0,
        "ocf_to_debt": 160.0 / 400.0,
        "ocf_to_net_income": 160.0 / 100.0,
        "ocf_to_revenue": 160.0 / 1000.0,
        "capex_to_ocf": 60.0 / 160.0,
        "capex_to_revenue": 60.0 / 1000.0,
        "fcf_margin": 100.0 / 1000.0,
        "fcf_to_net_income": 100.0 / 100.0,
        "fcf_to_ocf": 100.0 / 160.0,
        "cash_conversion_ratio": 160.0 / 100.0,
    }
    for _, cf_row in cf2025.iterrows():
        m = cf_row["metric"]
        if m in cf_expected_map:
            assert cf_row["value"] == pytest.approx(cf_expected_map[m], abs=1e-9), f"Sai giá trị {m}"


# =============================================================================
# BÀI 5: KIỂM TRA LIÊN KẾT GIỮA CÁC CÔNG THỨC
# =============================================================================

def test_05_cross_formula_identities():
    """Kiểm tra đồng nhất thức giữa vòng quay/số ngày, thanh khoản và DuPont."""
    fin_df, transport_df = _build_standard_dataset()
    r_main = calculate_financial_ratios(fin_df, transport_df=transport_df)
    r_dp = _extract_ratios_df(analyze_dupont(fin_df, ratios_df=r_main))

    v = lambda m: float(_get_metric(r_main, m, year=2025)["value"])
    v_dp = lambda m: float(_get_metric(r_dp, m, year=2025)["value"])

    assert v("DSO") == pytest.approx(365.0 / v("receivables_turnover"), abs=1e-10)
    assert v("DIO") == pytest.approx(365.0 / v("inventory_turnover"), abs=1e-10)
    assert v("DPO") == pytest.approx(365.0 / v("payables_turnover"), abs=1e-10)
    assert v("CCC") == pytest.approx(v("DSO") + v("DIO") - v("DPO"), abs=1e-10)
    assert v("DSO_CREDIT") == pytest.approx(365.0 / v("receivables_turnover_credit"), abs=1e-10)
    assert v("DPO_CREDIT") == pytest.approx(365.0 / v("payables_turnover_credit"), abs=1e-10)
    assert v("CCC_CREDIT") == pytest.approx(v("DSO_CREDIT") + v("DIO") - v("DPO_CREDIT"), abs=1e-10)

    assert v("ROA") == pytest.approx(v("ROS") * v("ATO"), abs=1e-10)
    assert v_dp("ROE_DUPONT") == pytest.approx(v("ROS") * v("ATO") * v_dp("EM"), abs=1e-10)
    assert abs(v_dp("ROE_DUPONT") - v("ROE")) < 1e-10


# =============================================================================
# BÀI 6: XỬ LÝ DOANH THU ÂM VÀ SỐ DƯ BẤT THƯỜNG
# =============================================================================

def test_06_negative_revenue_and_abnormal_balances():
    """Chặn revenue âm, cogs âm, inventory_end > current_assets và số dư đầu kỳ âm bất thường."""
    df = pd.DataFrame([
        {
            "company_id": "ABN_CO",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": -50.0,
            "cogs": -20.0,
            "gross_profit": -30.0,
            "net_income": -40.0,
            "current_assets": 100.0,
            "inventory_begin": -10.0,
            "inventory_end": 120.0,  # > current_assets và inventory_begin âm
            "current_liabilities": 80.0,
            "receivables_begin": -5.0,
            "receivables_end": 20.0,
            "assets_begin": -100.0,
            "assets_end": 200.0,
        }
    ])

    ratios = calculate_financial_ratios(df)
    for m in (
        "gross_margin",
        "ROS",
        "ATO",
        "quick_ratio",
        "inventory_turnover",
        "receivables_turnover",
        "DSO",
        "DIO",
        "ROA",
    ):
        assert _get_metric(ratios, m, year=2025, company_id="ABN_CO")["status"] == STATUS_INVALID_INPUT


# =============================================================================
# BÀI 7: TÍCH HỢP CÓ CHỌN LỌC VỚI validate_data.py
# =============================================================================

def test_07_selective_integration_with_validation_issues():
    """Chỉ chặn chỉ tiêu chịu ảnh hưởng bởi issue từ validate_data.py, giữ nguyên chỉ tiêu độc lập."""
    fin_df, _ = _build_standard_dataset()
    fin_2025 = fin_df[fin_df["year"] == 2025].copy()
    fin_2025["_period_months"] = 6

    issues = [
        {
            "sheet": "Financials",
            "row_key": "STD_CO-2025",
            "code": "INVALID_NUMERIC_INPUT",
            "field": "cash",
            "affected_metrics": "cash_ratio,net_debt",
            "message": "cash chứa giá trị không hợp lệ từ validate_data",
        },
        {
            "sheet": "Financials",
            "row_key": "STD_CO-2025",
            "code": "NON_ANNUAL_PERIOD_LENGTH",
            "field": "period_end",
            "affected_metrics": "ROA,ROE,ATO",
            "message": "Kỳ báo cáo chỉ có 6 tháng",
        },
    ]

    ratios = calculate_financial_ratios(fin_2025, validation_issues=issues)

    assert _get_metric(ratios, "cash_ratio")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(ratios, "net_debt")["status"] == STATUS_INVALID_INPUT
    assert _get_metric(ratios, "current_ratio")["status"] == STATUS_OK
    assert _get_metric(ratios, "ROA")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(ratios, "ROE")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(ratios, "ATO")["status"] == STATUS_NOT_COMPARABLE


# =============================================================================
# BÀI 8: CHỈ TIÊU THỊ TRƯỜNG VÀ QUY ĐỔI NGOẠI TỆ
# =============================================================================

def test_08_market_ratios_and_fx_conversion():
    """Kiểm tra market_cap, PE, PB với ngoại tệ USD có tỷ giá và thiếu tỷ giá."""
    df = pd.DataFrame([
        {
            "company_id": "FX_OK",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "price_date": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "fx_rate_to_vnd": 25_000.0,
            "equity_parent_end": 100.0,
            "stock_price": 2.0,
            "shares_outstanding": 100,
            "eps": 0.25,
        },
        {
            "company_id": "FX_MISS",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "price_date": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "equity_parent_end": 100.0,
            "stock_price": 2.0,
            "shares_outstanding": 100,
            "eps": 0.25,
        },
    ])

    ratios = calculate_financial_ratios(df)

    assert _get_metric(ratios, "market_cap", company_id="FX_OK")["value"] == pytest.approx(5_000_000.0, abs=1e-6)
    assert _get_metric(ratios, "PE", company_id="FX_OK")["value"] == pytest.approx(8.0, abs=1e-9)
    assert _get_metric(ratios, "PB", company_id="FX_OK")["value"] == pytest.approx(2.0, abs=1e-9)

    assert _get_metric(ratios, "market_cap", company_id="FX_MISS")["status"] == STATUS_NOT_COMPARABLE
    assert _get_metric(ratios, "PB", company_id="FX_MISS")["status"] == STATUS_NOT_COMPARABLE


# =============================================================================
# BÀI 9: CHỈ TIÊU ĐẶC THÙ NGÀNH VẬN TẢI
# =============================================================================

def test_09_transport_specific_ratios():
    """Kiểm tra tách phân khúc, quy đổi ngoại tệ phân khúc và chặn fleet_teu_per_vessel khi không phải tàu container."""
    fin_df, _ = _build_standard_dataset()
    to_df = pd.DataFrame([
        {
            "company_id": "STD_CO",
            "industry_icb_l3": "502060",
            "year": 2025,
            "segment_id": "BULK",
            "segment_name": "Bulk Cargo Fleet",
            "is_container_fleet": False,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "fx_rate_to_vnd": 25_000.0,
            "segment_revenue": 100.0,
            "segment_profit": 25.0,
            "fuel_expense": 20.0,
            "cargo_volume_ton": 500.0,
            "fleet_vessels": 2,
            "fleet_capacity_dwt": 20_000.0,
            "fleet_capacity_teu": 1_000.0,
        }
    ])

    ratios = calculate_financial_ratios(fin_df[fin_df["year"] == 2025], transport_df=to_df)
    assert _get_metric(ratios, "segment_margin__BULK")["value"] == pytest.approx(0.25, abs=1e-9)
    assert _get_metric(ratios, "fuel_cost_ratio__BULK")["value"] == pytest.approx(0.20, abs=1e-9)
    assert _get_metric(ratios, "fleet_dwt_per_vessel__BULK")["value"] == pytest.approx(10_000.0, abs=1e-9)
    assert _get_metric(ratios, "revenue_per_ton__BULK")["value"] == pytest.approx((100.0 * 25_000.0) / 500.0, abs=1e-6)
    assert _get_metric(ratios, "fleet_teu_per_vessel__BULK")["status"] == STATUS_NOT_APPLICABLE


# =============================================================================
# BÀI 10: DÒNG TIỀN, CAPEX, FCF, TỶ GIÁ VÀ ĐỐI CHIẾU BIẾN ĐỘNG TIỀN MẶT
# =============================================================================

def test_10_cash_flow_capex_fcf_fx_and_reconciliation():
    """Kiểm tra FCF, CAPEX âm bất thường, quy đổi FX, thiếu tỷ giá và đối chiếu biến động tiền mặt."""
    df = pd.DataFrame([
        {
            "company_id": "CF_OK",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": 100.0,
            "total_debt": 400.0,
            "operating_cash_flow": 180.0,
            "capex": 50.0,
            "investing_cash_flow": -50.0,
            "financing_cash_flow": -30.0,
            "net_cash_flow": 100.0,
            "cash_begin": 20.0,
            "cash_end": 120.0,
            "fx_effect_on_cash": 0.0,
        },
        {
            "company_id": "CF_NEG_CAPEX",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": 100.0,
            "total_debt": 400.0,
            "operating_cash_flow": 180.0,
            "capex": -50.0,
        },
        {
            "company_id": "CF_USD_FX",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "fx_rate_to_vnd": 25_000.0,
            "revenue": 100.0,
            "net_income": 10.0,
            "total_debt": 40.0,
            "operating_cash_flow": 20.0,
            "capex": 8.0,
        },
        {
            "company_id": "CF_USD_NOFX",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "USD",
            "unit": 1,
            "revenue": 100.0,
            "net_income": 10.0,
            "total_debt": 40.0,
            "operating_cash_flow": 20.0,
            "capex": 8.0,
        },
        {
            "company_id": "CF_MISMATCH",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": 100.0,
            "total_debt": 400.0,
            "operating_cash_flow": 180.0,
            "capex": 50.0,
            "investing_cash_flow": -50.0,
            "financing_cash_flow": -30.0,
            "net_cash_flow": 100.0,
            "cash_begin": 20.0,
            "cash_end": 999.0,  # Lệch đối chiếu tiền mặt (20 + 100 != 999)
            "fx_effect_on_cash": 0.0,
        },
    ])

    cf_res = analyze_cash_flow(df)
    cf_ratios = _extract_ratios_df(cf_res)

    assert _get_metric(cf_ratios, "FCF", company_id="CF_OK")["value"] == pytest.approx(130.0, abs=1e-9)
    assert _get_metric(cf_ratios, "ocf_to_debt", company_id="CF_OK")["value"] == pytest.approx(180.0 / 400.0, abs=1e-9)
    assert _get_metric(cf_ratios, "FCF", company_id="CF_NEG_CAPEX")["status"] == STATUS_INVALID_INPUT

    fcf_usd = _get_metric(cf_ratios, "FCF", company_id="CF_USD_FX")
    assert fcf_usd["status"] == STATUS_OK
    if fcf_usd["unit"] == "VND":
        assert fcf_usd["value"] == pytest.approx(12.0 * 25_000.0, abs=1e-6)
    else:
        assert fcf_usd["value"] == pytest.approx(12.0, abs=1e-9)

    fcf_nofx = _get_metric(cf_ratios, "FCF", company_id="CF_USD_NOFX")
    assert fcf_nofx["status"] in {STATUS_NOT_COMPARABLE, STATUS_MISSING}

    # Nếu kết quả trả về có bảng đối chiếu tiền mặt, kiểm tra CF_MISMATCH bị phát hiện lệch
    if isinstance(cf_res, dict):
        for recon_key in ("reconciliation", "cash_reconciliation", "diagnostics"):
            recon_df = cf_res.get(recon_key)
            if isinstance(recon_df, pd.DataFrame) and not recon_df.empty and "company_id" in recon_df.columns:
                sub = recon_df[recon_df["company_id"].astype(str).str.upper() == "CF_MISMATCH"]
                assert not sub.empty


# =============================================================================
# BÀI 11: ĐỐI CHIẾU KẾT QUẢ DUPONT (SAI LỆCH > 1e-10, VCSH ÂM & ĐỔI DẤU)
# =============================================================================

def test_11_dupont_reconciliation_tolerance_and_sign_flip():
    """
    Kiểm tra:
      - ROE_DUPONT = 10% * 0.8 * 2.5 = 20% khớp ROE trực tiếp
      - Sai lệch vượt ngưỡng 1e-10 giữa ROE_DUPONT và ROE trực tiếp bị gắn cảnh báo/đánh dấu
      - VCSH âm -> invalid_denominator, VCSH đổi dấu -> not_comparable
      - Kết quả không hợp lệ không được phép benchmark (benchmark_eligible=false)
    """
    df = pd.DataFrame([
        {
            "company_id": "DP_OK",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": 100.0,
            "assets_begin": 1200.0,
            "assets_end": 1300.0,
            "equity_begin": 450.0,
            "equity_end": 550.0,
        },
        {
            "company_id": "DP_NEG_EQ",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": -50.0,
            "assets_begin": 500.0,
            "assets_end": 500.0,
            "equity_begin": -100.0,
            "equity_end": -200.0,
        },
        {
            "company_id": "DP_FLIP_EQ",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 1000.0,
            "net_income": 50.0,
            "assets_begin": 500.0,
            "assets_end": 500.0,
            "equity_begin": -50.0,
            "equity_end": 150.0,
        },
    ])

    ratios = calculate_financial_ratios(df)
    dp_ratios = _extract_ratios_df(analyze_dupont(df, ratios_df=ratios))

    # 10% * 0.8 * 2.5 = 20%
    assert _get_metric(dp_ratios, "EM", company_id="DP_OK")["value"] == pytest.approx(2.5, abs=1e-10)
    assert _get_metric(dp_ratios, "ROE_DUPONT", company_id="DP_OK")["value"] == pytest.approx(0.20, abs=1e-10)
    assert abs(
        _get_metric(dp_ratios, "ROE_DUPONT", company_id="DP_OK")["value"]
        - _get_metric(ratios, "ROE", company_id="DP_OK")["value"]
    ) < 1e-10

    # VCSH âm -> invalid_denominator & không đủ điều kiện benchmark
    neg_em = _get_metric(dp_ratios, "EM", company_id="DP_NEG_EQ")
    neg_roe = _get_metric(dp_ratios, "ROE_DUPONT", company_id="DP_NEG_EQ")
    assert neg_em["status"] == STATUS_INVALID_DENOM
    assert neg_roe["status"] == STATUS_INVALID_DENOM
    assert "benchmark_eligible=false" in str(neg_roe["source"]).lower()

    # VCSH đổi dấu -> not_comparable & không đủ điều kiện benchmark
    flip_em = _get_metric(dp_ratios, "EM", company_id="DP_FLIP_EQ")
    flip_roe = _get_metric(dp_ratios, "ROE_DUPONT", company_id="DP_FLIP_EQ")
    assert flip_em["status"] == STATUS_NOT_COMPARABLE
    assert flip_roe["status"] == STATUS_NOT_COMPARABLE
    assert "benchmark_eligible=false" in str(flip_roe["source"]).lower()

    # Cố tình tạo sai lệch > 1e-10 ở ROE trực tiếp để kiểm tra cơ chế phát hiện sai lệch
    tampered_ratios = ratios.copy()
    roe_mask = (tampered_ratios["company_id"] == "DP_OK") & (tampered_ratios["metric"] == "ROE")
    tampered_ratios.loc[roe_mask, "value"] = 0.25  # lệch 0.05 >> 1e-10 so với 0.20
    dp_tampered_res = analyze_dupont(df[df["company_id"] == "DP_OK"], ratios_df=tampered_ratios)
    dp_tampered_df = _extract_ratios_df(dp_tampered_res)
    row_tampered = _get_metric(dp_tampered_df, "ROE_DUPONT", company_id="DP_OK")
    has_warning = pd.notna(row_tampered["warning"]) and str(row_tampered["warning"]).strip() != ""
    flagged_non_ok = row_tampered["status"] != STATUS_OK
    assert has_warning or flagged_non_ok, "Sai lệch ROE_DUPONT vs ROE > 1e-10 phải được gắn cảnh báo hoặc đánh dấu lỗi."


# =============================================================================
# BÀI 12: VỐN CHỦ SỞ HỮU ÂM, EBITDA ÂM (ĐÃ SỬA LỖI DỮ LIỆU MỤC V)
# =============================================================================

def test_12_negative_equity_and_negative_ebitda():
    """
    Sửa lỗi mục V (dòng 877 bản cũ):
    - Bổ sung đủ total_debt=100, cash=10, ebitda=-20 cho NEG_EQ để net_debt=90 (ok)
      và net_debt_to_ebitda trả đúng invalid_denominator (không bị missing_input).
    - Kiểm tra VCSH âm, EPS âm, BCTC riêng (ROE_PARENT=not_applicable), mẫu số 0 (zero_denominator).
    """
    df = pd.DataFrame([
        {
            "company_id": "NEG_EQ",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "price_date": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "revenue": 500.0,
            "net_income": -50.0,
            "assets_begin": 400.0,
            "assets_end": 420.0,
            "total_liabilities": 620.0,
            "equity_begin": -100.0,
            "equity_end": -200.0,
            "equity_parent_end": -200.0,
            "total_debt": 100.0,   # Bổ sung đúng theo mục V
            "cash": 10.0,          # Bổ sung đúng theo mục V
            "ebitda": -20.0,       # EBITDA âm
            "stock_price": 15_000.0,
            "shares_outstanding": 100,
            "eps": -800.0,
        },
        {
            "company_id": "SEP_CO",
            "industry_icb_l3": "502060",
            "year": 2025,
            "statement_scope": "separate",
            "currency": "VND",
            "unit": 1,
            "revenue": 200.0,
            "net_income": 20.0,
            "assets_begin": 100.0,
            "assets_end": 100.0,
            "equity_begin": 50.0,
            "equity_end": 50.0,
            "current_assets": 50.0,
            "current_liabilities": 0.0,
        },
    ])

    ratios = calculate_financial_ratios(df)

    assert _get_metric(ratios, "ROE", company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM
    assert _get_metric(ratios, "liabilities_to_equity", company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM
    assert _get_metric(ratios, "debt_to_equity", company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM
    assert _get_metric(ratios, "net_debt", company_id="NEG_EQ")["status"] == STATUS_OK
    assert _get_metric(ratios, "net_debt", company_id="NEG_EQ")["value"] == pytest.approx(90.0, abs=1e-9)
    assert _get_metric(ratios, "net_debt_to_ebitda", company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM
    assert _get_metric(ratios, "PE", company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM
    assert _get_metric(ratios, "PB", company_id="NEG_EQ")["status"] == STATUS_INVALID_DENOM

    assert _get_metric(ratios, "ROE_PARENT", company_id="SEP_CO")["status"] == STATUS_NOT_APPLICABLE
    assert _get_metric(ratios, "current_ratio", company_id="SEP_CO")["status"] == STATUS_ZERO_DENOM


# =============================================================================
# BÀI 13: LỖI 1, 2, 3 (MỤC III.1) — price_date & shares_outstanding
# =============================================================================

def test_13_market_price_date_and_integer_shares():
    """
    - Lỗi 1: Thiếu price_date (mặc định require_price_date=True) -> market_cap, PE, PB trả missing_input
    - Lỗi 2: price_date = 2026-01-05 > period_end = 2025-12-31 -> market_cap, PE, PB trả not_comparable
    - Lỗi 3: stock_price = 24.000, shares_outstanding = 50.5 -> market_cap, PB trả invalid_input
    """
    df = pd.DataFrame([
        {
            "company_id": "MKT_NO_PD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "equity_parent_end": 600_000_000_000.0,
            "stock_price": 24_000.0,
            "shares_outstanding": 50_000_000,
            "eps": 2_000.0,
        },
        {
            "company_id": "MKT_LATE_PD",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "price_date": "2026-01-05",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "equity_parent_end": 600_000_000_000.0,
            "stock_price": 24_000.0,
            "shares_outstanding": 50_000_000,
            "eps": 2_000.0,
        },
        {
            "company_id": "MKT_FRAC_SH",
            "industry_icb_l3": "502060",
            "year": 2025,
            "period_end": "2025-12-31",
            "price_date": "2025-12-31",
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "equity_parent_end": 600_000.0,
            "stock_price": 24_000.0,
            "shares_outstanding": 50.5,
            "eps": 2_000.0,
        },
    ])

    ratios = calculate_financial_ratios(df)

    # Lỗi 1
    for m in ("market_cap", "PE", "PB"):
        assert _get_metric(ratios, m, company_id="MKT_NO_PD")["status"] == STATUS_MISSING

    # Lỗi 2
    for m in ("market_cap", "PE", "PB"):
        assert _get_metric(ratios, m, company_id="MKT_LATE_PD")["status"] == STATUS_NOT_COMPARABLE

    # Lỗi 3
    for m in ("market_cap", "PB"):
        row = _get_metric(ratios, m, company_id="MKT_FRAC_SH")
        assert row["status"] == STATUS_INVALID_INPUT
        assert pd.isna(row["value"])
    assert _get_metric(ratios, "PE", company_id="MKT_FRAC_SH")["status"] == STATUS_OK


# =============================================================================
# BÀI 14: LỖI 4 (MỤC III.1) — ĐIỀU KIỆN SO SÁNH TĂNG TRƯỞNG YoY & CAGR
# =============================================================================

def test_14_growth_comparability_yoy_and_cagr():
    """
    Chặn đủ 4 trường hợp trên cả YoY và CAGR khi gọi trực tiếp script:
      1. Thiếu đơn vị tiền tệ (currency)
      2. Thiếu phạm vi BCTC (statement_scope)
      3. Phạm vi BCTC không hợp lệ (vd: 'combined')
      4. So sánh kỳ 6 tháng với 12 tháng
    """
    rows: List[Dict[str, Any]] = []

    # 1. Thiếu đơn vị tiền tệ
    for yr, rev in ((2024, 100.0), (2025, 120.0)):
        rows.append({"company_id": "G_NO_CURR", "year": yr, "statement_scope": "consolidated", "unit": 1, "revenue": rev})

    # 2. Thiếu phạm vi BCTC
    for yr, rev in ((2024, 100.0), (2025, 120.0)):
        rows.append({"company_id": "G_NO_SCOPE", "year": yr, "currency": "VND", "unit": 1, "revenue": rev})

    # 3. Phạm vi BCTC không hợp lệ
    for yr, rev in ((2024, 100.0), (2025, 120.0)):
        rows.append({"company_id": "G_BAD_SCOPE", "year": yr, "statement_scope": "combined", "currency": "VND", "unit": 1, "revenue": rev})

    # 4. So sánh kỳ 6 tháng (2024) với 12 tháng (2025)
    rows.append({
        "company_id": "G_6M_12M",
        "year": 2024,
        "period_start": "2024-01-01",
        "period_end": "2024-06-30",
        "statement_scope": "consolidated",
        "currency": "VND",
        "unit": 1,
        "revenue": 100.0,
    })
    rows.append({
        "company_id": "G_6M_12M",
        "year": 2025,
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "statement_scope": "consolidated",
        "currency": "VND",
        "unit": 1,
        "revenue": 220.0,
    })

    ratios = calculate_financial_ratios(pd.DataFrame(rows))

    for cid in ("G_NO_CURR", "G_NO_SCOPE", "G_6M_12M"):
        assert _get_metric(ratios, "revenue_growth", year=2025, company_id=cid)["status"] == STATUS_NOT_COMPARABLE
        assert _get_metric(ratios, "revenue_cagr", year=2025, company_id=cid)["status"] == STATUS_NOT_COMPARABLE

    for m in ("revenue_growth", "revenue_cagr"):
        assert _get_metric(ratios, m, year=2025, company_id="G_BAD_SCOPE")["status"] == STATUS_INVALID_INPUT


# =============================================================================
# BÀI 15: LỖI CHUNG 1 & 2 (MỤC IV) — MẶC ĐỊNH 2021–2025 & METADATA BENCHMARK
# =============================================================================

def test_15_default_years_2021_2025_and_benchmark_metadata():
    """
    - Lỗi chung 1: Input 2020–2026 không truyền target_years -> cả 3 script mặc định chỉ xuất 2021–2025;
      năm 2020 vẫn hỗ trợ tính YoY 2021; năm 2026 chỉ xuất khi chủ động truyền target_years.
    - Lỗi chung 2: Giữ nguyên schema 15 cột và trường source chứa đủ 5 khóa truy vết benchmark:
      source, scope, method, proxy, benchmark_eligible.
    """
    df = pd.DataFrame([
        {
            "company_id": "YR_SPAN",
            "industry_icb_l3": "502060",
            "year": yr,
            "statement_scope": "consolidated",
            "currency": "VND",
            "unit": 1,
            "source": "BCTC_test",
            "revenue": 100.0 * (1.1 ** (yr - 2020)),
            "cogs": 60.0 * (1.1 ** (yr - 2020)),
            "net_income": 10.0 * (1.1 ** (yr - 2020)),
            "assets_begin": 200.0,
            "assets_end": 220.0,
            "equity_begin": 100.0,
            "equity_end": 110.0,
            "receivables_begin": 20.0,
            "receivables_end": 20.0,
            "payables_begin": 15.0,
            "payables_end": 15.0,
            "credit_sales": 90.0,
            "purchases": 50.0,
            "operating_cash_flow": 15.0,
            "capex": 5.0,
        }
        for yr in range(2020, 2027)
    ])

    r_main = calculate_financial_ratios(df)
    r_cf = _extract_ratios_df(analyze_cash_flow(df))
    r_dp = _extract_ratios_df(analyze_dupont(df, ratios_df=r_main))

    # Mặc định xuất đúng 2021–2025
    expected_years = set(DEFAULT_ANALYSIS_YEARS)
    assert expected_years == {2021, 2022, 2023, 2024, 2025}
    assert set(r_main["year"].unique()) == expected_years
    assert set(r_cf["year"].unique()) == expected_years
    assert set(r_dp["year"].unique()) == expected_years

    # 2020 vẫn hỗ trợ tính YoY 2021
    rg_2021 = _get_metric(r_main, "revenue_growth", year=2021, company_id="YR_SPAN")
    assert rg_2021["status"] == STATUS_OK
    assert rg_2021["value"] == pytest.approx(0.10, abs=1e-9)

    # CAGR mặc định tính trong 2021–2025
    cagr_2025 = _get_metric(r_main, "revenue_cagr", year=2025, company_id="YR_SPAN")
    assert cagr_2025["status"] == STATUS_OK
    assert cagr_2025["value"] == pytest.approx(0.10, abs=1e-9)

    # Kiểm tra giữ nguyên 15 cột và đủ 5 khóa metadata truy vết trên cả 3 script
    for df_part in (r_main, r_cf, r_dp):
        assert list(df_part.columns) == RATIO_RESULTS_COLUMNS
        src_series = df_part["source"].astype(str)
        for token in ("source=", "scope=", "method=", "proxy=", "benchmark_eligible="):
            assert src_series.str.contains(token, regex=False).all()

    assert "proxy=revenue_proxy" in _get_metric(r_main, "DSO", year=2025, company_id="YR_SPAN")["source"]
    assert "proxy=cogs_proxy" in _get_metric(r_main, "DPO", year=2025, company_id="YR_SPAN")["source"]
    assert "proxy=credit_sales_exact" in _get_metric(r_main, "DSO_CREDIT", year=2025, company_id="YR_SPAN")["source"]
    assert "proxy=purchases_exact" in _get_metric(r_main, "DPO_CREDIT", year=2025, company_id="YR_SPAN")["source"]
    assert "benchmark_eligible=true" in rg_2021["source"]

    # Khi chủ động mở rộng giai đoạn sang 2026
    r_ext = calculate_financial_ratios(df, target_years=[2021, 2022, 2023, 2024, 2025, 2026])
    assert 2026 in set(r_ext["year"].unique())


# =============================================================================
# CHẠY TRỰC TIẾP KHI KHÔNG CÓ PYTEST
# =============================================================================

if __name__ == "__main__":
    test_funcs = [
        (name, obj)
        for name, obj in list(globals().items())
        if name.startswith("test_") and callable(obj)
    ]
    passed = 0
    skipped = 0
    failed = 0
    for name, fn in test_funcs:
        try:
            fn()
            print(f"[PASS] {name}")
            passed += 1
        except RuntimeError as exc:
            if str(exc).startswith("SKIPPED:"):
                print(f"[SKIP] {name} — {exc}")
                skipped += 1
            else:
                print(f"[FAIL] {name} — {exc}")
                failed += 1
        except Exception as exc:
            print(f"[FAIL] {name} — {type(exc).__name__}: {exc}")
            failed += 1

    print(f"\nTổng kết: {passed} passed, {skipped} skipped, {failed} failed / {len(test_funcs)} tests")
    sys.exit(1 if failed else 0)
