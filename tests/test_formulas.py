"""
Kiểm thử đơn vị cho scripts/dupont_analysis.py, scripts/cash_flow_analysis.py
và scripts/financial_ratios.py.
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


def test_dupont_sim_full_and_cross_check():
    rec = {
        "company_id": "SIM_DUPONT_FULL",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": 1200,
        "net_income": 120,
        "assets_begin": 1400,
        "assets_end": 1600,
        "equity_begin": 550,
        "equity_end": 650,
        "source": "SIM_DUPONT_FULL",
    }
    m = _by_metric(compute_dupont_for_row(rec))
    assert m["ROS"]["status"] == "ok" and math.isclose(m["ROS"]["value"], 0.10, rel_tol=1e-10)
    assert m["ATO"]["status"] == "ok" and math.isclose(m["ATO"]["value"], 0.80, rel_tol=1e-10)
    assert m["EM"]["status"] == "ok" and math.isclose(m["EM"]["value"], 2.50, rel_tol=1e-10)
    assert m["ROA"]["status"] == "ok" and math.isclose(m["ROA"]["value"], 0.08, rel_tol=1e-10)
    assert m["ROE_DUPONT"]["status"] == "ok" and math.isclose(m["ROE_DUPONT"]["value"], 0.20, rel_tol=1e-10)
    assert math.isclose(m["ROE"]["value"], m["ROE_DUPONT"]["value"], rel_tol=1e-10)


def test_dupont_negative_revenue_keeps_roa_independent():
    rec = {
        "company_id": "SIM_DUPONT_NEG_REV",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": -1200,
        "net_income": -120,
        "assets_begin": 1400,
        "assets_end": 1600,
        "equity_begin": 550,
        "equity_end": 650,
    }
    m = _by_metric(compute_dupont_for_row(rec))
    assert m["ROS"]["status"] == "invalid_denominator" and m["ROS"]["value"] == ""
    assert m["ATO"]["status"] == "invalid_input" and m["ATO"]["value"] == ""
    assert m["ROE_DUPONT"]["value"] == ""
    assert m["ROA"]["status"] == "ok" and math.isclose(m["ROA"]["value"], -0.08, rel_tol=1e-10)
    assert m["ROE"]["status"] == "ok" and math.isclose(m["ROE"]["value"], -0.20, rel_tol=1e-10)


def test_dupont_equity_sign_flip_warning():
    rec = {
        "company_id": "SIM_FLIP",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": 1200,
        "net_income": 120,
        "assets_begin": 1400,
        "assets_end": 1600,
        "equity_begin": -200,
        "equity_end": 1400,
    }
    m = _by_metric(compute_dupont_for_row(rec))
    assert "not_comparable" in m["EM"]["warning"]
    assert "not_comparable" in m["ROE"]["warning"]
    assert "not_comparable" in m["ROE_DUPONT"]["warning"]


def test_cash_flow_fcf_and_negative_capex_guard():
    rec = {
        "company_id": "SIM_CF",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "currency_unit": "VND",
        "cfo": 300,
        "cfi": -150,
        "cff": -80,
        "capex": -120,
        "net_income": 200,
    }
    m = _by_metric(compute_cash_flow_for_row(rec))
    assert m["FCF"]["status"] == "invalid_input" and m["FCF"]["value"] == ""

    rec["capex_signed"] = True
    m2 = _by_metric(compute_cash_flow_for_row(rec))
    assert m2["FCF"]["status"] == "ok" and math.isclose(m2["FCF"]["value"], 180.0, rel_tol=1e-10)


def test_market_edge_cases_and_merge_dedup():
    base = {
        "company_id": "SIM_MKT",
        "year": 2025,
        "industry_icb_l3": "DEMO",
        "revenue": 1200,
        "cogs": 720,
        "net_income": 120,
        "assets_begin": 1400,
        "assets_end": 1600,
        "equity_begin": 550,
        "equity_end": 650,
        "stock_price": 24000,
        "shares_outstanding": 50_000_000.5,
        "price_date": "2025-12-31",
        "eps": 2000,
        "bv_equity": 600_000_000_000,
    }
    m = _by_metric(compute_ratios_for_row(base))
    assert m["market_cap"]["status"] == "invalid_input"

    # Kiểm tra merge không trùng khóa (company_id, year, metric)
    dup_rows = compute_dupont_for_row(base)
    merged = merge_ratio_results(m.values().__class__(m.values()), dup_rows)
    keys = [(r["company_id"], r["year"], r["metric"]) for r in merged]
    assert len(keys) == len(set(keys))
    assert all(r["industry_median"] == "" for r in merged)


if __name__ == "__main__":
    test_dupont_sim_full_and_cross_check()
    test_dupont_negative_revenue_keeps_roa_independent()
    test_dupont_equity_sign_flip_warning()
    test_cash_flow_fcf_and_negative_capex_guard()
    test_market_edge_cases_and_merge_dedup()
    print("ALL TESTS PASSED")
