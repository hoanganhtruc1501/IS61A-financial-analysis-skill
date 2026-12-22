"""
Kiểm thử đơn vị cho scripts/dupont_analysis.py, scripts/cash_flow_analysis.py
và scripts/financial_ratios.py (khớp 100% Formula_Index và sample_data.xlsx / expected_results.xlsx).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "financial-analysis-skill" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cash_flow_analysis import compute_cash_flow_for_row  # noqa: E402
from dupont_analysis import compute_dupont_for_row  # noqa: E402
from financial_ratios import compute_ratios_for_row, merge_ratio_results  # noqa: E402


def _by_metric(rows):
    return {r["metric"]: r for r in rows}


def test_lumen_sim_a_matches_expected():
    sim_2024 = {
        "company_id": "SIM_A", "year": 2024, "industry_icb_l3": "DEMO",
        "revenue": 20_000_000, "net_income": 2_220_000, "operating_cash_flow": 2_100_000,
    }
    sim_2025 = {
        "company_id": "SIM_A", "year": 2025, "industry_icb_l3": "DEMO",
        "revenue": 24_000_000, "net_income": 2_400_000, "operating_cash_flow": 200_000,
    }
    m24 = _by_metric(compute_ratios_for_row(sim_2024))
    m25 = _by_metric(compute_ratios_for_row(sim_2025, prev_record=sim_2024))
    assert math.isclose(m24["ROS"]["value"], 0.111, rel_tol=1e-10)
    assert math.isclose(m25["ROS"]["value"], 0.10, rel_tol=1e-10)
    assert math.isclose(m25["revenue_growth"]["value"], 0.20, rel_tol=1e-10)
    assert math.isclose(m25["ocf_growth"]["value"], -0.9047619047619048, rel_tol=1e-10)
    assert m25["ROA"]["status"] == "missing_input" and m25["ROA"]["value"] == ""


def test_dupont_sim_full_and_sign_flip():
    rec = {
        "company_id": "SIM_DUPONT_FULL", "year": 2025, "industry_icb_l3": "DEMO",
        "revenue": 1200, "net_income": 120,
        "assets_begin": 1400, "assets_end": 1600,
        "equity_begin": 550, "equity_end": 650,
    }
    m = _by_metric(compute_dupont_for_row(rec))
    assert math.isclose(m["ROS"]["value"], 0.10, rel_tol=1e-10)
    assert math.isclose(m["ATO"]["value"], 0.80, rel_tol=1e-10)
    assert math.isclose(m["EM"]["value"], 2.50, rel_tol=1e-10)
    assert math.isclose(m["ROA"]["value"], 0.08, rel_tol=1e-10)
    assert math.isclose(m["ROE_DUPONT"]["value"], 0.20, rel_tol=1e-10)

    rec_flip = {**rec, "company_id": "SIM_FLIP", "equity_begin": -200, "equity_end": 1400}
    mf = _by_metric(compute_dupont_for_row(rec_flip))
    assert mf["EM"]["status"] == "not_comparable" and mf["EM"]["value"] == ""
    assert mf["ROE"]["status"] == "not_comparable" and mf["ROE"]["value"] == ""
    assert mf["ROE_DUPONT"]["status"] == "not_comparable" and mf["ROE_DUPONT"]["value"] == ""


def test_cash_flow_all_5_metrics():
    rec = {
        "company_id": "SIM_CF_FULL", "year": 2025, "industry_icb_l3": "DEMO",
        "money_unit": "money", "revenue": 1200, "net_income": 120, "total_debt": 500,
        "operating_cash_flow": 180, "investing_cash_flow": -250, "financing_cash_flow": 100,
        "capex": 240, "cash_begin": 120, "cash_end": 150, "fx_effect_on_cash": 0,
    }
    m = _by_metric(compute_cash_flow_for_row(rec))
    assert math.isclose(m["ocf_margin"]["value"], 0.15, rel_tol=1e-10)
    assert math.isclose(m["ocf_to_net_income"]["value"], 1.50, rel_tol=1e-10)
    assert math.isclose(m["ocf_to_debt"]["value"], 0.36, rel_tol=1e-10)
    assert math.isclose(m["FCF"]["value"], -60.0, rel_tol=1e-10)
    assert math.isclose(m["capex_to_revenue"]["value"], 0.20, rel_tol=1e-10)


def test_merge_no_duplicate_keys():
    rec = {
        "company_id": "SIM_MKT", "year": 2025, "industry_icb_l3": "DEMO",
        "revenue": 1200, "cogs": 720, "net_income": 120, "ebit": 175, "ebitda": 225,
        "assets_begin": 1400, "assets_end": 1600, "equity_begin": 550, "equity_end": 650,
        "operating_cash_flow": 180, "capex": 240, "total_debt": 500,
    }
    merged = merge_ratio_results(
        merge_ratio_results(compute_ratios_for_row(rec), compute_cash_flow_for_row(rec)),
        compute_dupont_for_row(rec),
    )
    keys = [(r["company_id"], r["year"], r["metric"]) for r in merged]
    assert len(keys) == len(set(keys))
    assert all(r["industry_median"] == "" for r in merged)


if __name__ == "__main__":
    test_lumen_sim_a_matches_expected()
    test_dupont_sim_full_and_sign_flip()
    test_cash_flow_all_5_metrics()
    test_merge_no_duplicate_keys()
    print("ALL TESTS PASSED")
