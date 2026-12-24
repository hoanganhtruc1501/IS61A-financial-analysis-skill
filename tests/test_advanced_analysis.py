"""Bộ kiểm thử tập trung cho 4 mô-đun phân tích nâng cao (Thành viên 3 — IS61A).

Bao phủ đầy đủ 4 phần công việc trên nhánh `work/advanced-analysis`:
1. `scripts/horizontal_analysis.py` (TestHorizontalAnalysis)
2. `scripts/vertical_analysis.py`   (TestVerticalAnalysis)
3. `scripts/industry_benchmark.py`  (TestIndustryBenchmark)
4. `scripts/capm_analysis.py`       (TestCAPMAnalysis)

Hướng dẫn chạy kiểm thử (sau khi cài đầy đủ thư viện từ requirements.txt):
- unittest: `python -m unittest discover -s tests -p test_advanced_analysis.py -v`
- pytest  : `python -m pytest tests/test_advanced_analysis.py -v`
- chạy trực tiếp: `python tests/test_advanced_analysis.py`

Không sử dụng đường dẫn tuyệt đối trên máy cá nhân; toàn bộ dữ liệu kiểm thử là số liệu
mô phỏng độc lập (SIM_* hoặc giả định kiểm thử), không phải BCTC thực tế của 5 doanh nghiệp.
"""

from __future__ import annotations

import math
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

# Tự động định vị thư mục chứa 4 script (hoạt động cả khi chạy từ tests/, repo root, hoặc cùng thư mục)
_THIS_DIR = Path(__file__).resolve().parent
_CANDIDATE_SCRIPT_DIRS = [
    _THIS_DIR.parent / "financial-analysis-skill" / "scripts",
    _THIS_DIR / "financial-analysis-skill" / "scripts",
    _THIS_DIR.parent,
    _THIS_DIR,
]
for _script_dir in _CANDIDATE_SCRIPT_DIRS:
    if (_script_dir / "horizontal_analysis.py").exists():
        if str(_script_dir) not in sys.path:
            sys.path.insert(0, str(_script_dir))
        break

import capm_analysis as ca
import horizontal_analysis as ha
import industry_benchmark as ib
import vertical_analysis as va


def _get_metric_row(df: pd.DataFrame, company_id: str, year: int, metric: str) -> pd.Series:
    sub = df[
        (df["company_id"] == company_id)
        & (df["year"] == year)
        & (df["metric"] == metric)
    ]
    assert len(sub) == 1, f"Kỳ vọng đúng 1 dòng cho ({company_id}, {year}, {metric}), nhận {len(sub)}"
    return sub.iloc[0]


def _make_capm_series(
    rng: np.random.Generator,
    months_61: Sequence[str],
    mkt_ret_60: Sequence[float],
    cid: str,
    start_idx: int,
    count: int,
    true_beta: float,
    *,
    mkt_override: Optional[Sequence[float]] = None,
    rf_ann: float = 0.04,
    market_index_id: str = "VN-Index",
    source: str = "SIM_CAPM",
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    p = 10_000.0
    anchor_pm = months_61[start_idx]
    rows.append({
        "company_id": cid,
        "period_month": anchor_pm,
        "price_date": f"{anchor_pm}-28",
        "adjusted_close": p,
        "stock_return": np.nan,
        "market_index_id": market_index_id,
        "market_return": np.nan,
        "risk_free_rate_annual": rf_ann,
        "risk_free_rate": np.nan,
        "source": source,
    })
    eps = rng.normal(0.0, 0.015, size=count)
    for k in range(count):
        m_idx = start_idx + k
        pm = months_61[m_idx + 1]
        mr = float(mkt_override[k]) if mkt_override is not None else float(mkt_ret_60[m_idx])
        rfm = (1.0 + rf_ann) ** (1.0 / 12.0) - 1.0
        sr = rfm + 0.001 + true_beta * (mr - rfm) + float(eps[k])
        p = p * (1.0 + sr)
        rows.append({
            "company_id": cid,
            "period_month": pm,
            "price_date": f"{pm}-28",
            "adjusted_close": p,
            "stock_return": np.nan,
            "market_index_id": market_index_id,
            "market_return": mr,
            "risk_free_rate_annual": rf_ann,
            "risk_free_rate": np.nan,
            "source": source,
        })
    return rows


# ==============================================================================
# 1. KIỂM THỬ PHÂN TÍCH CHIỀU NGANG (horizontal_analysis.py)
# ==============================================================================
class TestHorizontalAnalysis(unittest.TestCase):
    def test_sim_hor_full_standard_and_negative_current(self) -> None:
        df = pd.DataFrame([
            {
                "company_id": "SIM_HOR_FULL", "year": 2021, "industry_icb_l3": "DEMO",
                "period_start": "2021-01-01", "period_end": "2021-12-31",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated",
                "source": "SIM_2021", "revenue": 800, "net_income": 100,
            },
            {
                "company_id": "SIM_HOR_FULL", "year": 2024, "industry_icb_l3": "DEMO",
                "period_start": "2024-01-01", "period_end": "2024-12-31",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated",
                "source": "SIM_2024", "revenue": 1000, "assets_end": 1400,
                "operating_cash_flow": 150, "net_income": 100,
            },
            {
                "company_id": "SIM_HOR_FULL", "year": 2025, "industry_icb_l3": "DEMO",
                "period_start": "2025-01-01", "period_end": "2025-12-31",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated",
                "source": "SIM_2025", "revenue": 1200, "assets_end": 1600,
                "operating_cash_flow": 180, "net_income": -20,
            },
        ])
        out = ha.run_horizontal_analysis(
            df, items=["revenue", "assets_end", "operating_cash_flow", "net_income"], base_year=2021
        )
        self.assertEqual(list(out.columns), ha.RATIO_RESULT_COLUMNS)

        r_chg = _get_metric_row(out, "SIM_HOR_FULL", 2025, "horizontal_change_revenue")
        r_grw = _get_metric_row(out, "SIM_HOR_FULL", 2025, "horizontal_growth_revenue")
        r_trd = _get_metric_row(out, "SIM_HOR_FULL", 2025, "trend_index_revenue")
        self.assertEqual(r_chg["status"], "ok")
        self.assertTrue(math.isclose(r_chg["value"], 200e9, rel_tol=1e-9))
        self.assertEqual(r_grw["status"], "ok")
        self.assertTrue(math.isclose(r_grw["value"], 0.20, rel_tol=1e-9))
        self.assertEqual(r_trd["status"], "ok")
        self.assertTrue(math.isclose(r_trd["value"], 150.0, rel_tol=1e-9))

        # Truy vết đầy đủ nguồn hiện tại, kỳ trước và năm gốc
        for s in (r_chg["source"], r_grw["source"], r_trd["source"]):
            self.assertIn("current(2025)=SIM_2025", s)
            self.assertIn("prev(2024)=SIM_2024", s)
            self.assertIn("base(2021)=SIM_2021", s)

        # Thiếu 2023 -> YoY 2024 missing_input nhưng trend_index 2024 vẫn tính = 125
        self.assertEqual(_get_metric_row(out, "SIM_HOR_FULL", 2024, "horizontal_growth_revenue")["status"], "missing_input")
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_HOR_FULL", 2024, "trend_index_revenue")["value"], 125.0))

        # Kỳ hiện tại âm (LNST = -20, trước = 100, gốc = 100) vẫn giữ dấu và ok
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_HOR_FULL", 2025, "horizontal_growth_net_income")["value"], -1.20))
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_HOR_FULL", 2025, "trend_index_net_income")["value"], -20.0))

    def test_period_length_6m_vs_12m_blocked(self) -> None:
        df = pd.DataFrame([
            {
                "company_id": "SIM_P", "year": 2024, "period_start": "2024-01-01", "period_end": "2024-12-31",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "S24", "revenue": 1000,
            },
            {
                "company_id": "SIM_P", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-06-30",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "S6M25", "revenue": 1200,
            },
        ])
        out = ha.run_horizontal_analysis(df, items=["revenue"], base_year=2024)
        for m in ("horizontal_change_revenue", "horizontal_growth_revenue", "trend_index_revenue"):
            r = _get_metric_row(out, "SIM_P", 2025, m)
            self.assertEqual(r["status"], "not_comparable")
            self.assertTrue(pd.isna(r["value"]))

    def test_zero_and_negative_base_and_duplicate_key_blocked(self) -> None:
        df = pd.DataFrame([
            {
                "company_id": "SIM_E", "year": 2021, "period_start": "2021-01-01", "period_end": "2021-12-31",
                "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "S21",
                "revenue": 0, "operating_cash_flow": -20,
            },
            {
                "company_id": "SIM_E", "year": 2022, "period_start": "2022-01-01", "period_end": "2022-12-31",
                "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "S22",
                "revenue": 50, "operating_cash_flow": 10,
            },
            # Trùng khóa 2023 cho SIM_DUP
            {
                "company_id": "SIM_DUP", "year": 2023, "period_start": "2023-01-01", "period_end": "2023-12-31",
                "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "D1", "revenue": 100,
            },
            {
                "company_id": "SIM_DUP", "year": 2023, "period_start": "2023-01-01", "period_end": "2023-12-31",
                "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "D2", "revenue": 110,
            },
            {
                "company_id": "SIM_DUP", "year": 2024, "period_start": "2024-01-01", "period_end": "2024-12-31",
                "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "D24", "revenue": 120,
            },
        ])
        out = ha.run_horizontal_analysis(df, items=["revenue", "operating_cash_flow"], base_year=2021)
        self.assertEqual(_get_metric_row(out, "SIM_E", 2022, "horizontal_growth_revenue")["status"], "zero_denominator")
        self.assertEqual(_get_metric_row(out, "SIM_E", 2022, "horizontal_change_revenue")["value"], 50.0)
        self.assertEqual(_get_metric_row(out, "SIM_E", 2022, "horizontal_growth_operating_cash_flow")["status"], "invalid_denominator")
        self.assertEqual(_get_metric_row(out, "SIM_E", 2022, "horizontal_change_operating_cash_flow")["value"], 30.0)
        self.assertEqual(_get_metric_row(out, "SIM_DUP", 2024, "horizontal_growth_revenue")["status"], "invalid_input")
        self.assertTrue(pd.isna(_get_metric_row(out, "SIM_DUP", 2024, "horizontal_growth_revenue")["value"]))

    def test_strict_scope_currency_and_default_years_2021_2025(self) -> None:
        df = pd.DataFrame([
            # Thiếu cả 2 scope -> not_comparable
            {"company_id": "C_NS", "year": 2024, "period_start": "2024-01-01", "period_end": "2024-12-31", "currency": "VND", "unit": 1, "statement_scope": np.nan, "source": "S", "revenue": 100},
            {"company_id": "C_NS", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "VND", "unit": 1, "statement_scope": "", "source": "S", "revenue": 120},
            # Thiếu cả 2 currency -> not_comparable
            {"company_id": "C_NC", "year": 2024, "period_start": "2024-01-01", "period_end": "2024-12-31", "currency": np.nan, "unit": 1, "statement_scope": "consolidated", "source": "S", "revenue": 100},
            {"company_id": "C_NC", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "", "unit": 1, "statement_scope": "consolidated", "source": "S", "revenue": 120},
            # Scope sai quy định cả 2 năm -> invalid_input
            {"company_id": "C_IS", "year": 2024, "period_start": "2024-01-01", "period_end": "2024-12-31", "currency": "VND", "unit": 1, "statement_scope": "internal", "source": "S", "revenue": 100},
            {"company_id": "C_IS", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "VND", "unit": 1, "statement_scope": "internal", "source": "S", "revenue": 120},
        ] + [
            {"company_id": "C_SPAN", "year": yr, "period_start": f"{yr}-01-01", "period_end": f"{yr}-12-31", "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": f"S{yr}", "revenue": 100 + (yr - 2020) * 10}
            for yr in (2020, 2021, 2022, 2023, 2024, 2025, 2026)
        ])
        out = ha.run_horizontal_analysis(df, items=["revenue"], base_year=2021)
        self.assertEqual(_get_metric_row(out, "C_NS", 2025, "horizontal_growth_revenue")["status"], "not_comparable")
        self.assertEqual(_get_metric_row(out, "C_NC", 2025, "horizontal_growth_revenue")["status"], "not_comparable")
        self.assertEqual(_get_metric_row(out, "C_IS", 2025, "horizontal_growth_revenue")["status"], "invalid_input")

        span_years = sorted(out[out["company_id"] == "C_SPAN"]["year"].unique().tolist())
        self.assertEqual(span_years, [2021, 2022, 2023, 2024, 2025])
        # Năm 2020 hỗ trợ tính YoY 2021 = (110 - 100) / 100 = 10%
        self.assertTrue(math.isclose(_get_metric_row(out, "C_SPAN", 2021, "horizontal_growth_revenue")["value"], 0.10))

        # Mở rộng tường minh sang 2026
        out_26 = ha.run_horizontal_analysis(df[df["company_id"] == "C_SPAN"], items=["revenue"], base_year=2021, analysis_years=[2025, 2026])
        self.assertEqual(sorted(out_26["year"].unique().tolist()), [2025, 2026])


# ==============================================================================
# 2. KIỂM THỬ PHÂN TÍCH CHIỀU DỌC (vertical_analysis.py)
# ==============================================================================
class TestVerticalAnalysis(unittest.TestCase):
    def test_sim_vert_full_and_edge_denominators(self) -> None:
        df = pd.DataFrame([
            {
                "company_id": "SIM_VERT_FULL", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "SIM",
                "revenue": 1200, "cogs": 720, "gross_profit": 480, "ebit": 175, "interest_expense": 25, "net_income": 120,
                "assets_end": 1600, "current_assets": 550, "non_current_assets": 1050, "net_ppe_end": 1000,
                "cash": 150, "inventory_end": 110, "total_liabilities": 950, "current_liabilities": 400,
                "non_current_liabilities": 550, "equity_end": 650,
            },
            {
                "company_id": "SIM_V_ZERO", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31",
                "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "SIM",
                "revenue": 0, "cogs": 10, "assets_end": 0, "equity_end": 0,
            },
            {
                "company_id": "SIM_V_NEG", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31",
                "currency": "VND", "unit": 1_000_000_000, "statement_scope": "consolidated", "source": "SIM",
                "revenue": 1200, "net_income": -120, "assets_end": 1600, "total_liabilities": 1650,
                "equity_end": -50, "net_ppe_end": np.nan,
            },
        ])
        out = va.run_vertical_analysis(df)
        self.assertEqual(list(out.columns), va.RATIO_RESULT_COLUMNS)
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_VERT_FULL", 2025, "vertical_is_cogs")["value"], 0.60))
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_VERT_FULL", 2025, "vertical_bs_net_ppe_end")["value"], 0.625))
        self.assertEqual(_get_metric_row(out, "SIM_V_ZERO", 2025, "vertical_is_cogs")["status"], "zero_denominator")
        self.assertEqual(_get_metric_row(out, "SIM_V_ZERO", 2025, "vertical_bs_equity_end")["status"], "zero_denominator")
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_V_NEG", 2025, "vertical_is_net_income")["value"], -0.10))
        self.assertTrue(math.isclose(_get_metric_row(out, "SIM_V_NEG", 2025, "vertical_bs_total_liabilities")["value"], 1.03125))
        self.assertEqual(_get_metric_row(out, "SIM_V_NEG", 2025, "vertical_bs_net_ppe_end")["status"], "missing_input")

    def test_period_scope_duplicate_and_default_years_2021_2025(self) -> None:
        df = pd.DataFrame([
            # 6 tháng -> not_comparable
            {"company_id": "V_6M", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-06-30", "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "S", "revenue": 100, "cogs": 60, "assets_end": 200, "equity_end": 100},
            # Thiếu scope -> not_comparable
            {"company_id": "V_NS", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "VND", "unit": 1, "statement_scope": np.nan, "source": "S", "revenue": 100, "cogs": 60, "assets_end": 200, "equity_end": 100},
            # Scope sai quy định -> invalid_input
            {"company_id": "V_IS", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "VND", "unit": 1, "statement_scope": "bad", "source": "S", "revenue": 100, "cogs": 60, "assets_end": 200, "equity_end": 100},
            # Trùng khóa -> invalid_input
            {"company_id": "V_DUP", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "D1", "revenue": 100, "cogs": 60, "assets_end": 200, "equity_end": 100},
            {"company_id": "V_DUP", "year": 2025, "period_start": "2025-01-01", "period_end": "2025-12-31", "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "D2", "revenue": 120, "cogs": 70, "assets_end": 200, "equity_end": 100},
            # Năm 2020 bị loại mặc định
            {"company_id": "V_2020", "year": 2020, "period_start": "2020-01-01", "period_end": "2020-12-31", "currency": "VND", "unit": 1, "statement_scope": "consolidated", "source": "S20", "revenue": 100, "cogs": 60, "assets_end": 200, "equity_end": 100},
        ])
        out = va.run_vertical_analysis(df, is_items=["cogs"], bs_items=["equity_end"])
        self.assertEqual(_get_metric_row(out, "V_6M", 2025, "vertical_is_cogs")["status"], "not_comparable")
        self.assertEqual(_get_metric_row(out, "V_NS", 2025, "vertical_is_cogs")["status"], "not_comparable")
        self.assertEqual(_get_metric_row(out, "V_IS", 2025, "vertical_is_cogs")["status"], "invalid_input")
        self.assertEqual(_get_metric_row(out, "V_DUP", 2025, "vertical_is_cogs")["status"], "invalid_input")
        self.assertNotIn(2020, out["year"].unique().tolist())

        ok_grp, conflicts = va.validate_non_overlapping_group(["total_liabilities", "current_liabilities", "equity_end"])
        self.assertFalse(ok_grp)
        self.assertGreaterEqual(len(conflicts), 1)


# ==============================================================================
# 3. KIỂM THỬ SO SÁNH TRUNG VỊ MẪU / NGÀNH (industry_benchmark.py)
# ==============================================================================
class TestIndustryBenchmark(unittest.TestCase):
    def setUp(self) -> None:
        self.df_5 = pd.DataFrame([
            {"company_id": "GMD", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.08, "unit": "ratio", "status": "ok", "warning": "", "source": "TEST; scope=consolidated"},
            {"company_id": "VSC", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.10, "unit": "ratio", "status": "ok", "warning": "", "source": "TEST; scope=consolidated"},
            {"company_id": "TMS", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.12, "unit": "ratio", "status": "ok", "warning": "", "source": "TEST; scope=consolidated"},
            {"company_id": "PVT", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.15, "unit": "ratio", "status": "ok", "warning": "", "source": "TEST; scope=consolidated"},
            {"company_id": "HAH", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.20, "unit": "ratio", "status": "ok", "warning": "", "source": "TEST; scope=consolidated"},
        ])

    def test_fixed_5dn_vs_fixed_4dn_and_leave_one_out(self) -> None:
        bundle = ib.run_group5_vs_group4_benchmark(self.df_5, target_company="TMS")
        r5 = bundle["ratio_results_5dn"]
        r4 = bundle["ratio_results_4dn_ex_target"]
        self.assertTrue((r5["peer_count"] == 5).all())
        self.assertTrue((r4["peer_count"] == 4).all())
        self.assertTrue((r4["peer_set_id"] == "GROUP_4_LOGISTICS_EX_TMS").all())
        self.assertTrue(all(math.isclose(m, 0.125) for m in r4["industry_median"]))

        r_loo, b_loo = ib.run_industry_benchmark(self.df_5, inclusive=False)
        self.assertEqual(r_loo["peer_set_id"].nunique(), 5)
        self.assertFalse(b_loo.duplicated(subset=["year", "industry_icb_l3", "metric", "peer_set_id"]).any())

    def test_mixed_scopes_unique_keys_and_missing_scope_blocked(self) -> None:
        df_ms = self.df_5.copy()
        df_ms.loc[df_ms["company_id"].isin(["PVT", "HAH"]), "source"] = "TEST; scope=separate"
        _, b_ms = ib.run_industry_benchmark(df_ms)
        self.assertEqual(len(b_ms), 2)
        self.assertFalse(b_ms.duplicated(subset=["year", "industry_icb_l3", "metric", "peer_set_id"]).any())

        df_ns = self.df_5.copy()
        df_ns["source"] = "NO_SCOPE_INFO"
        r_ns, b_ns = ib.run_industry_benchmark(df_ns)
        self.assertTrue((r_ns["status"] == "ok").all())
        self.assertTrue((r_ns["peer_count"] == 0).all())
        self.assertEqual(b_ns.iloc[0]["status"], "not_comparable")

    def test_group5_restriction_duplicates_and_boolean_flags(self) -> None:
        # Chặn doanh nghiệp ngoài nhóm 5 DN trong GROUP_5_LOGISTICS
        df_6 = pd.concat([
            self.df_5,
            pd.DataFrame([{"company_id": "HPG", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.99, "unit": "ratio", "status": "ok", "warning": "", "source": "OUT; scope=consolidated"}]),
        ], ignore_index=True)
        _, b_6 = ib.run_industry_benchmark(df_6)
        self.assertEqual(int(b_6.iloc[0]["peer_count"]), 5)
        self.assertNotIn("HPG", b_6.iloc[0]["source"])

        # Trùng khóa hoàn toàn -> loại trùng còn 1 dòng; trùng khóa xung đột -> 1 dòng chặn, gap=NaN
        df_exact = pd.concat([self.df_5, self.df_5[self.df_5["company_id"] == "TMS"]], ignore_index=True)
        r_ex, b_ex = ib.run_industry_benchmark(df_exact)
        self.assertEqual(len(r_ex), 5)
        self.assertFalse(r_ex.duplicated(subset=["company_id", "year", "metric"]).any())
        self.assertEqual(int(b_ex.iloc[0]["peer_count"]), 5)

        df_conf = pd.concat([
            self.df_5,
            pd.DataFrame([{"company_id": "TMS", "year": 2025, "industry_icb_l3": "502060", "metric": "ROE", "value": 0.99, "unit": "ratio", "status": "ok", "warning": "", "source": "ALT; scope=consolidated"}]),
        ], ignore_index=True)
        r_cf, b_cf = ib.run_industry_benchmark(df_conf)
        self.assertEqual(len(r_cf), 5)
        tms_cf = r_cf[r_cf["company_id"] == "TMS"].iloc[0]
        self.assertEqual(tms_cf["status"], "invalid_input")
        self.assertTrue(pd.isna(tms_cf["value"]))
        self.assertTrue(pd.isna(tms_cf["gap"]))
        self.assertEqual(int(b_cf.iloc[0]["peer_count"]), 4)

        # Chuẩn hóa cờ boolean: "false" / NaN không được hiểu nhầm là True
        df_fl = self.df_5.copy()
        df_fl["is_simulated"] = ["false", "False", np.nan, None, "0"]
        df_fl["exclude_from_benchmark"] = [np.nan, "false", "0", False, "no"]
        _, b_fl = ib.run_industry_benchmark(df_fl)
        self.assertEqual(int(b_fl.iloc[0]["peer_count"]), 5)

    def test_peer_count_thresholds_0_to_5(self) -> None:
        for n_p in range(6):
            st = ib.compute_peer_stats([0.05 * (i + 1) for i in range(n_p)])
            self.assertEqual(st["peer_count"], n_p)
            if n_p == 0:
                self.assertTrue(pd.isna(st["industry_median"]))
            elif n_p in (1, 2):
                self.assertTrue(pd.notna(st["industry_median"]))
                self.assertTrue(pd.isna(st["industry_q1"]))
                self.assertTrue(pd.isna(st["industry_q3"]))
            else:
                self.assertTrue(pd.notna(st["industry_q1"]))
                self.assertTrue(pd.notna(st["industry_q3"]))


# ==============================================================================
# 4. KIỂM THỬ HỒI QUY CAPM VÀ CHI PHÍ VỐN Ke (capm_analysis.py)
# ==============================================================================
class TestCAPMAnalysis(unittest.TestCase):
    def setUp(self) -> None:
        self.rng = np.random.default_rng(2025)
        self.months_61 = ["2020-12"] + [
            f"{y:04d}-{m:02d}" for y in range(2021, 2026) for m in range(1, 13)
        ]
        self.mkt_ret_60 = self.rng.normal(0.01, 0.05, size=60)

    def _beta_row(self, res: ca.CAPMResult, cid: str) -> pd.Series:
        sub = res.capm_regression[
            (res.capm_regression["company_id"] == cid)
            & (res.capm_regression["term"] == "beta")
            & (res.capm_regression["covariance"] == "OLS")
        ]
        self.assertEqual(len(sub), 1)
        return sub.iloc[0]

    def test_35_36_60_obs_negative_beta_and_zero_variance(self) -> None:
        df = pd.DataFrame(
            _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_60", 0, 60, 1.20)
            + _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_36", 0, 36, 1.05)
            + _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_35", 0, 35, 1.10)
            + _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_NEG", 0, 60, -0.75)
        )
        res = ca.run_capm_analysis(df, target_company="SIM_60", peer_companies=["SIM_60", "SIM_36", "SIM_NEG"])
        self.assertEqual((res.capm_input["period_month"] == "2020-12").sum(), 0)

        b35 = self._beta_row(res, "SIM_35")
        self.assertEqual(b35["status"], "missing_input")
        self.assertTrue(pd.isna(b35["coefficient"]))

        b36 = self._beta_row(res, "SIM_36")
        self.assertEqual(b36["status"], "ok")
        self.assertEqual(int(b36["n_obs"]), 36)

        b60 = self._beta_row(res, "SIM_60")
        self.assertEqual(b60["status"], "ok")
        self.assertEqual(int(b60["n_obs"]), 60)

        bneg = self._beta_row(res, "SIM_NEG")
        self.assertEqual(bneg["status"], "ok")
        self.assertLess(float(bneg["coefficient"]), 0.0)

        df_zv = pd.DataFrame(
            _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_ZV", 0, 60, 1.0, mkt_override=[0.01] * 60)
        )
        res_zv = ca.run_capm_analysis(df_zv, target_company="SIM_ZV", peer_companies=["SIM_ZV"])
        bzv = self._beta_row(res_zv, "SIM_ZV")
        self.assertEqual(bzv["status"], "invalid_input")
        self.assertTrue(pd.isna(bzv["coefficient"]))

    def test_cost_of_equity_and_common_months_below_36(self) -> None:
        ke_112 = ca.compute_cost_of_equity({"SIM_112": (1.20, "ok")}, rf_annual=0.04, erp_annual=0.06)
        self.assertEqual(ke_112.iloc[0]["status"], "ok")
        self.assertTrue(math.isclose(float(ke_112.iloc[0]["cost_of_equity"]), 0.112, rel_tol=1e-12))

        ke_no_erp = ca.compute_cost_of_equity({"SIM_112": (1.20, "ok")}, rf_annual=0.04, erp_annual=None)
        ke_no_rf = ca.compute_cost_of_equity({"SIM_112": (1.20, "ok")}, rf_annual=None, erp_annual=0.06)
        self.assertEqual(ke_no_erp.iloc[0]["status"], "missing_input")
        self.assertEqual(ke_no_rf.iloc[0]["status"], "missing_input")
        self.assertTrue(pd.isna(ke_no_erp.iloc[0]["cost_of_equity"]))
        self.assertTrue(pd.isna(ke_no_rf.iloc[0]["cost_of_equity"]))

        # Tập tháng chung chỉ có 20 < 36 -> không xếp hạng trực tiếp Beta
        df_dis = pd.DataFrame(
            _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_EARLY", 0, 40, 1.10)
            + _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_LATE", 20, 40, 0.90)
        )
        res_dis = ca.run_capm_analysis(df_dis, target_company="SIM_EARLY", peer_companies=["SIM_EARLY", "SIM_LATE"])
        self.assertEqual(res_dis.comparison_summary["common_months_count"], 20)
        self.assertTrue((res_dis.capm_comparison["status"] == "not_comparable").all())
        self.assertTrue(res_dis.capm_comparison["beta"].isna().all())

    def test_inconsistent_market_data_and_price_date_enforcement(self) -> None:
        # 1. Xung đột market_return cùng tháng -> chặn hồi quy (not_comparable)
        df_conf = pd.DataFrame(
            _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "TMS", 0, 60, 1.15, source="SRC_TMS")
            + _make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "GMD", 0, 60, 0.95, source="SRC_GMD")
        )
        df_conf.loc[(df_conf["company_id"] == "GMD") & (df_conf["period_month"] == "2023-06"), "market_return"] += 0.05
        res_conf = ca.run_capm_analysis(df_conf, target_company="TMS", peer_companies=["TMS", "GMD"])
        self.assertTrue((res_conf.capm_regression["status"] == "not_comparable").all())
        self.assertTrue((res_conf.capm_comparison["status"] == "not_comparable").all())
        self.assertEqual((res_conf.capm_input["period_month"] == "2023-06").sum(), 0)

        # 2. Lệch price_date so với period_month -> loại tháng đó & kỳ kế tiếp
        df_pd = pd.DataFrame(_make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_PD", 0, 40, 1.0))
        df_pd.loc[df_pd["period_month"] == "2022-05", "price_date"] = "2022-06-01"
        res_pd = ca.run_capm_analysis(df_pd, target_company="SIM_PD", peer_companies=["SIM_PD"])
        self.assertEqual(int(self._beta_row(res_pd, "SIM_PD")["n_obs"]), 38)
        self.assertEqual((res_pd.exclusion_log["reason"] == "price_date_month_mismatch").sum(), 1)

        # 3. Mặc định require_price_date=True chặn bản ghi thiếu price_date
        df_mpd = pd.DataFrame(_make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_MPD", 0, 40, 1.0))
        df_mpd.loc[df_mpd["period_month"] == "2022-07", "price_date"] = np.nan
        res_mpd = ca.run_capm_analysis(df_mpd, target_company="SIM_MPD", peer_companies=["SIM_MPD"])
        self.assertEqual(int(self._beta_row(res_mpd, "SIM_MPD")["n_obs"]), 38)
        self.assertEqual((res_mpd.exclusion_log["reason"] == "missing_price_date").sum(), 1)

        # 4. Tắt require_price_date=False mà thiếu lý do ngoại lệ -> bắt buộc ném ValueError
        with self.assertRaises(ValueError):
            ca.run_capm_analysis(
                df_mpd,
                target_company="SIM_MPD",
                peer_companies=["SIM_MPD"],
                require_price_date=False,
            )
        with self.assertRaises(ValueError):
            ca.run_capm_analysis(
                df_mpd,
                target_company="SIM_MPD",
                peer_companies=["SIM_MPD"],
                require_price_date=False,
                price_date_exception_reason="   ",
            )

        # 5. Ngoại lệ require_price_date=False có lý do hợp lệ -> ghi rõ ngoại lệ & lý do vào warning & config
        res_exc = ca.run_capm_analysis(
            df_mpd,
            target_company="SIM_MPD",
            peer_companies=["SIM_MPD"],
            require_price_date=False,
            price_date_exception_reason="Dữ liệu mô phỏng thử nghiệm chưa có ngày giao dịch",
        )
        b_exc = self._beta_row(res_exc, "SIM_MPD")
        self.assertEqual(int(b_exc["n_obs"]), 40)
        self.assertEqual(b_exc["status"], "ok")
        self.assertIn("Ngoại lệ require_price_date=False", str(b_exc["warning"]))
        self.assertIn("Dữ liệu mô phỏng thử nghiệm", str(b_exc["warning"]))
        self.assertEqual(
            res_exc.config["price_date_exception_reason"],
            "Dữ liệu mô phỏng thử nghiệm chưa có ngày giao dịch",
        )

    def test_capm_builtin_self_tests_and_excel_export(self) -> None:
        summary_df = ca.run_self_tests(verbose=False)
        self.assertGreaterEqual(len(summary_df), 13)
        self.assertTrue(summary_df["passed"].all())

        df_60 = pd.DataFrame(_make_capm_series(self.rng, self.months_61, self.mkt_ret_60, "SIM_EX", 0, 60, 1.1))
        res_60 = ca.run_capm_analysis(df_60, target_company="SIM_EX", peer_companies=["SIM_EX"])
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = res_60.export_to_excel(Path(tmpdir) / "capm_out.xlsx")
            self.assertTrue(out_path.exists())
            with pd.ExcelFile(out_path) as xls:
                self.assertEqual(len(xls.sheet_names), 9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
