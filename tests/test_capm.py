"""Kiểm thử độc lập CAPM. Dữ liệu và đáp án cố định chỉ dành cho SIM."""
from pathlib import Path
import importlib
import sys

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "financial-analysis-skill" / "scripts"


@pytest.fixture(scope="module")
def capm():
    path = SCRIPTS / "capm_analysis.py"
    if not path.exists() or not path.read_bytes().strip():
        pytest.skip("Chưa bàn giao scripts/capm_analysis.py trên nhánh đang chạy")
    sys.path.insert(0, str(SCRIPTS))
    try:
        module = importlib.import_module("capm_analysis")
        assert Path(module.__file__).resolve() == path
        return module
    finally:
        sys.path.pop(0)


@pytest.fixture(scope="module")
def prices():
    data = pd.read_excel(HERE / "sample_data.xlsx", sheet_name="Market_Monthly")
    assert data.company_id.str.startswith("SIM_").all()
    assert not data.duplicated(["company_id", "period_month"]).any()
    return data


@pytest.fixture(scope="module")
def expected():
    return pd.read_excel(HERE / "expected_results.xlsx", sheet_name="CAPM", index_col="id")


@pytest.fixture(scope="module")
def models(capm, prices):
    return capm.run_capm_analysis(
        prices.copy(), target_company="SIM_60", peer_companies=["SIM_60", "SIM_36", "SIM_NEG"],
        peer_set_id="SIM_ONLY", rf_annual_for_ke=.04, erp_annual_for_ke=.06,
        valuation_date="2025-12-31", ke_source="SIM | 4% + beta × 6%",
    )


def _ols(model, cid):
    df = model.capm_regression
    rows = df[(df.company_id == cid) & (df.covariance == "OLS")]
    assert len(rows) == 2 and set(rows.term) == {"alpha", "beta"}
    return rows.set_index("term")


@pytest.mark.parametrize("cid", ["SIM_35", "SIM_36", "SIM_60", "SIM_NEG"])
def test_capm_ols_and_ke(models, expected, cid):
    ref = expected.loc[cid]
    rows = _ols(models, cid)
    assert rows.n_obs.eq(ref.n_obs).all()
    assert rows.status.eq(ref.status).all()
    ke = models.capm_cost_of_equity.set_index("company_id").loc[cid]
    if ref.status != "ok":
        assert rows.coefficient.isna().all() and rows.warning.fillna("").str.strip().ne("").all()
        assert pd.isna(ke.cost_of_equity) and ke.status != "ok"
        return
    for term in ["alpha", "beta"]:
        r = rows.loc[term]
        assert r.coefficient == pytest.approx(ref[term], abs=ref.abs_tol)
        assert 0 <= r.p_value <= 1 and 0 < r.std_error
        assert r.ci_low < r.coefficient < r.ci_high and 0 < r.r_squared < 1
    assert ke.status == "ok" and ke.cost_of_equity == pytest.approx(ref.Ke, abs=ref.abs_tol)
    assert "SIM" in ke.source


def test_capm_windows_and_diagnostics(models):
    inp = models.capm_input.query("company_id == 'SIM_60'")
    assert list(inp.period_month) == list(pd.period_range("2021-01", "2025-12", freq="M").astype(str))
    assert inp.source.str.contains("SIM").all()
    np.testing.assert_allclose(inp.market_excess, np.tile([-.02, -.01, .01, .02], 15), atol=1e-11)
    np.testing.assert_allclose(inp.risk_free_rate, .002, atol=1e-11)
    assert not models.capm_descriptive.empty and not models.capm_correlation.empty
    diag = models.capm_diagnostics.query("company_id == 'SIM_60'")
    assert {"VIF", "F-test", "Breusch-Pagan", "Breusch-Godfrey"} <= set(diag.test)
    meta = models.model_metadata.set_index("company_id").loc["SIM_60"]
    assert meta.vif == 1 and meta.selected_covariance and meta.f_stat > 0
    comp = models.capm_comparison
    assert set(comp.company_id) == {"SIM_60", "SIM_36", "SIM_NEG"}
    assert comp.n_obs.eq(36).all() and comp.status.eq("ok").all()
    assert "Ratio_Results" not in models.to_sheet_dict()


@pytest.mark.parametrize("rf,erp,key", [(None, .06, "NO_RF"), (.04, None, "NO_ERP")])
def test_ke_missing_input(capm, expected, rf, erp, key):
    row = capm.compute_cost_of_equity({"SIM_60": (1.2, "ok")}, rf_annual=rf, erp_annual=erp).iloc[0]
    assert row.status == expected.loc[key, "status"] and pd.isna(row.cost_of_equity)
    assert pd.notna(row.warning) and str(row.warning).strip()


def test_no_market_variation(capm, prices, expected):
    data = prices[prices.company_id == "SIM_60"].copy()
    data["market_return"] = data.risk_free_rate
    model = capm.run_capm_analysis(data, target_company="SIM_60", peer_companies=["SIM_60"])
    row = _ols(model, "SIM_60").loc["beta"]
    assert row.status == expected.loc["FLAT", "status"] and pd.isna(row.coefficient)
    assert pd.notna(row.warning) and row.warning.strip()


def test_missing_month_no_bridge(capm, prices):
    data = prices[(prices.company_id == "SIM_60") & (prices.period_month != "2023-06")].copy()
    data["stock_return"] = np.nan  # Chỉ còn chuỗi giá, không có lợi suất thay thế.
    keep, log, _, _ = capm.preprocess_market_monthly(data)
    assert len(keep) == 58
    assert not {"2023-06", "2023-07"}.intersection(keep.period_month)
    assert "2023-07" in set(log.period_month)



@pytest.mark.parametrize("beta", [0.0, 1.0])
def test_capm_zero_and_unit_beta(capm, prices, beta):
    data = prices[prices.company_id == "SIM_60"].copy()
    # E(sum) = E(x * error) = 0 over every full block of four months.
    returns = .003 + beta * np.tile([-.02, -.01, .01, .02], 15) + np.tile([.001, -.001, -.001, .001], 15)
    data["adjusted_close"] = np.r_[100., 100. * np.cumprod(1. + returns)]
    data["stock_return"] = np.r_[np.nan, returns]
    result = capm.run_capm_analysis(data, target_company="SIM_60", peer_companies=["SIM_60"])
    row = _ols(result, "SIM_60").loc["beta"]
    assert row.status == "ok" and row.coefficient == pytest.approx(beta, abs=1e-9)


def test_capm_short_common_window(capm, prices):
    subset = prices[prices.company_id.isin(["SIM_60", "SIM_35"])].copy()
    result = capm.run_capm_analysis(subset, target_company="SIM_60",
                                    peer_companies=["SIM_60", "SIM_35"], peer_set_id="SIM_ONLY")
    assert _ols(result, "SIM_60").loc["beta", "status"] == "ok"
    comp = result.capm_comparison
    assert len(comp) == 2 and comp.status.eq("not_comparable").all()
    assert comp.n_obs.eq(35).all() and comp.beta.isna().all() and result.comparison_summary["warning"]

