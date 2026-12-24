"""End-to-end integration tests for IS61A Financial Analysis Skill pipeline.

Covers:
1. Full 5-company workbook (2020–2025 + Transport_Operations + 60-month Market_Monthly)
   running through run_analysis.py -> output workbook + benchmark + CAPM sheets + Markdown report.
2. Conditional missing data (no 2020, no Market_Monthly, sparse fields) -> graceful N/A + status.
3. Invalid workbook (blocking ERROR) -> PipelineError / non-zero CLI exit code + validation_log.csv.
4. Source workbook immutability (SHA-256 unchanged).
5. SIM_* separation in real mode vs explicit --allow-simulated demo mode.
6. Re-run determinism (identical Ratio_Results and report text).
7. Report reconciliation (values in Markdown report match Ratio_Results).
"""

from __future__ import annotations

import hashlib
import re
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

import numpy as np
import openpyxl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "financial-analysis-skill" / "scripts"
TEMPLATE_PATH = REPO_ROOT / "financial-analysis-skill" / "assets" / "input_template.xlsx"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import generate_report as gr  # noqa: E402
import run_analysis as ra  # noqa: E402
import validate_data as vd  # noqa: E402

PLACEHOLDER_RE = re.compile(r"\{\{[a-zA-Z0-9_]+\}\}")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _build_full_test_workbook(
    dest_path: Path,
    *,
    companies: List[str],
    years: List[int],
    include_market: bool = True,
    include_transport: bool = True,
    include_sim_row: bool = False,
    sparse_missing: bool = False,
    corrupt_currency: bool = False,
    realistic_metadata: bool = False,
) -> Path:
    """Create a 9-sheet test workbook cloned from input_template.xlsx headers."""
    wb = openpyxl.load_workbook(TEMPLATE_PATH)

    # Clear template placeholder rows while preserving exact header rows
    for sh_name in ("Financials", "Market_Monthly", "Transport_Operations", "Sources"):
        ws = wb[sh_name]
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)

    fin_hdr = vd.EXPECTED_HEADERS["Financials"]
    ws_fin = wb["Financials"]
    all_fin_companies = list(companies) + (["SIM_LEAK"] if include_sim_row else [])
    for c_idx, cid in enumerate(all_fin_companies):
        scale = 1.0 + c_idx * 0.15
        for y in years:
            src_label = f"BCTC_KT_{cid}_{y}" if realistic_metadata else f"TEST_SOURCE_{cid}_{y}"
            comp_label = f"CTCP {cid}" if realistic_metadata else f"Test Corp {cid}"
            row_map: Dict[str, object] = {
                "company_id": cid,
                "industry_icb_l3": "502060",
                "year": y,
                "currency": "123" if (corrupt_currency and cid == companies[0] and y == years[-1]) else "VND",
                "unit": 1_000_000,
                "source": src_label,
                "company_name": comp_label,
                "industry_name": "Industrial Transportation",
                "industry_icb_l3_raw": "502060",
                "icb_version": "ICB v5.2",
                "classification_source": "FTSE Russell",
                "period_start": f"{y}-01-01",
                "period_end": f"{y}-12-31",
                "statement_scope": "consolidated",
                "audited": True,
                "audit_opinion": "Unqualified",
                "restated": False,
            }
            if not sparse_missing:
                rev = round((1000 + (y - 2020) * 120) * scale, 2)
                cogs = round(rev * 0.65, 2)
                gp = round(rev - cogs, 2)
                da = round(rev * 0.05, 2)
                ebit = round(rev * 0.18, 2)
                ebitda = round(ebit + da, 2)
                interest = round(rev * 0.02, 2)
                pbt = round(ebit - interest, 2)
                tax = round(pbt * 0.2, 2)
                ni = round(pbt - tax, 2)
                assets_b = round(2000 * scale + (y - 2020) * 100, 2)
                assets_e = round(assets_b + 100, 2)
                eq_b = round(assets_b * 0.5, 2)
                eq_e = round(assets_e * 0.5, 2)
                liab = round(assets_e - eq_e, 2)
                curr_a = round(assets_e * 0.4, 2)
                non_curr_a = round(assets_e - curr_a, 2)
                curr_l = round(liab * 0.5, 2)
                non_curr_l = round(liab - curr_l, 2)
                st_debt = round(curr_l * 0.4, 2)
                lt_debt = round(non_curr_l * 0.7, 2)
                total_debt = round(st_debt + lt_debt, 2)
                cash_b = round(150 * scale, 2)
                ocf = round(ni + da, 2)
                capex = round(80 * scale, 2)
                icf = -capex
                fcf_fin = round(-20 * scale, 2)
                ncf = round(ocf + icf + fcf_fin, 2)
                cash_e = round(cash_b + ncf, 2)

                row_map.update({
                    "revenue": rev,
                    "cogs": cogs,
                    "gross_profit": gp,
                    "selling_expenses": round(rev * 0.05, 2),
                    "admin_expenses": round(rev * 0.07, 2),
                    "interest_expense": interest,
                    "profit_before_tax": pbt,
                    "income_tax": tax,
                    "net_income": ni,
                    "net_income_parent": round(ni * 0.95, 2),
                    "ebit": ebit,
                    "depreciation_amortization": da,
                    "ebitda": ebitda,
                    "assets_begin": assets_b,
                    "assets_end": assets_e,
                    "current_assets": curr_a,
                    "non_current_assets": non_curr_a,
                    "cash": cash_e,
                    "short_term_investments": round(20 * scale, 2),
                    "inventory_begin": round(80 * scale, 2),
                    "inventory_end": round(90 * scale, 2),
                    "receivables_begin": round(120 * scale, 2),
                    "receivables_end": round(130 * scale, 2),
                    "payables_begin": round(70 * scale, 2),
                    "payables_end": round(75 * scale, 2),
                    "net_ppe_begin": round(assets_b * 0.45, 2),
                    "net_ppe_end": round(assets_e * 0.45, 2),
                    "total_liabilities": liab,
                    "current_liabilities": curr_l,
                    "non_current_liabilities": non_curr_l,
                    "short_term_debt": st_debt,
                    "long_term_debt": lt_debt,
                    "total_debt": total_debt,
                    "equity_begin": eq_b,
                    "equity_end": eq_e,
                    "equity_parent_begin": round(eq_b * 0.95, 2),
                    "equity_parent_end": round(eq_e * 0.95, 2),
                    "operating_cash_flow": ocf,
                    "investing_cash_flow": icf,
                    "financing_cash_flow": fcf_fin,
                    "capex": capex,
                    "dividends_paid": round(10 * scale, 2),
                    "net_cash_flow": ncf,
                    "cash_begin": cash_b,
                    "cash_end": cash_e,
                    "fx_effect_on_cash": 0,
                    "price_date": f"{y}-12-31",
                    "stock_price": 25000 + c_idx * 1000,
                    "shares_outstanding": 50_000_000,
                    "weighted_average_shares": 50_000_000,
                    "eps": round((ni * 1_000_000) / 50_000_000, 2),
                })
            else:
                row_map.update({
                    "revenue": round(1000 * scale, 2),
                    "net_income": round(100 * scale, 2),
                })
            ws_fin.append([row_map.get(col) for col in fin_hdr])

    if include_transport and not sparse_missing:
        to_hdr = vd.EXPECTED_HEADERS["Transport_Operations"]
        ws_to = wb["Transport_Operations"]
        for c_idx, cid in enumerate(companies):
            for y in years:
                if y < 2021:
                    continue
                t_map = {
                    "company_id": cid,
                    "year": y,
                    "period_end": f"{y}-12-31",
                    "statement_scope": "consolidated",
                    "currency": "VND",
                    "unit": 1_000_000,
                    "segment_id": "PORT",
                    "segment_name": "Port Operations",
                    "segment_revenue": 500 + c_idx * 50,
                    "segment_profit": 100 + c_idx * 10,
                    "port_throughput_teu": 400_000,
                    "port_capacity_teu": 500_000,
                    "shipping_volume_teu": 150_000,
                    "cargo_volume_ton": 2_000_000,
                    "fleet_vessels": 10,
                    "fleet_capacity_dwt": 120_000,
                    "fleet_capacity_teu": 12_000,
                    "fuel_expense": 80,
                    "warehouse_area_m2": 50_000,
                    "source": f"BCTN_OPS_{cid}_{y}" if realistic_metadata else f"TEST_OPS_{cid}_{y}",
                }
                ws_to.append([t_map.get(col) for col in to_hdr])

    if include_market:
        mkt_hdr = vd.EXPECTED_HEADERS["Market_Monthly"]
        ws_mkt = wb["Market_Monthly"]
        rng = np.random.default_rng(42)
        periods = pd.period_range("2020-12", "2025-12", freq="M")
        mkt_rets = rng.normal(0.01, 0.05, size=len(periods))
        rf_annual = 0.04
        rf_monthly = (1.0 + rf_annual) ** (1.0 / 12.0) - 1.0
        for c_idx, cid in enumerate(companies):
            beta_true = 0.85 + c_idx * 0.12
            price = 20_000.0 + c_idx * 1000.0
            for i, p in enumerate(periods):
                pm = str(p)
                p_date = p.to_timestamp(how="end").strftime("%Y-%m-%d")
                if i == 0:
                    s_ret = None
                    m_ret = None
                else:
                    m_ret = float(mkt_rets[i])
                    s_ret = float(rf_monthly + beta_true * (m_ret - rf_monthly) + rng.normal(0, 0.015))
                    price = price * (1.0 + s_ret)
                m_map = {
                    "company_id": cid,
                    "period_month": pm,
                    "price_date": p_date,
                    "adjusted_close": round(price, 2),
                    "stock_return": None if s_ret is None else round(s_ret, 6),
                    "market_index_id": "VN-Index",
                    "market_return": None if m_ret is None else round(m_ret, 6),
                    "risk_free_rate_annual": rf_annual,
                    "risk_free_rate": round(rf_monthly, 6),
                    "source": f"HOSE_MKT_{cid}_{pm}" if realistic_metadata else f"TEST_MKT_{cid}_{pm}",
                }
                ws_mkt.append([m_map.get(col) for col in mkt_hdr])

    ws_src = wb["Sources"]
    src_hdr = vd.EXPECTED_HEADERS["Sources"]
    ws_src.append([
        {
            "dataset": "Financials",
            "record_key": f"{companies[0]}-{years[-1]}",
            "field_name": "revenue",
            "source_url": "https://transimex.com.vn/bctc" if realistic_metadata else "https://example.org/test-filing",
            "source_page": "p.10",
            "access_date": "2026-12-24",
            "original_value": 1000,
            "original_unit": "million VND",
            "transformation": "unit*1000000",
            "note": "BCTC kiểm toán" if realistic_metadata else "Synthetic integration test record",
        }.get(c)
        for c in src_hdr
    ])
    if include_sim_row:
        ws_src.append([
            {
                "dataset": "Financials",
                "record_key": f"SIM_LEAK-{years[-1]}",
                "field_name": "revenue",
                "source_url": "https://example.org/sim-filing",
                "source_page": "p.1",
                "access_date": "2026-12-24",
                "original_value": 1000,
                "original_unit": "million VND",
                "transformation": "unit*1000000",
                "note": "Simulated leak test record",
            }.get(c)
            for c in src_hdr
        ])

    wb.save(dest_path)
    return dest_path


class TestIntegrationPipeline(unittest.TestCase):
    def test_full_5_company_pipeline_and_determinism(self) -> None:
        companies = ["GMD", "VSC", "TMS", "PVT", "HAH"]
        years = [2020, 2021, 2022, 2023, 2024, 2025]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "full_5co.xlsx",
                companies=companies,
                years=years,
                include_market=True,
                include_transport=True,
                include_sim_row=True,  # Must be excluded in real mode
            )
            hash_before = _sha256(wb_path)

            res1 = ra.run_pipeline(
                wb_path,
                tmp_dir / "run1",
                target_company="TMS",
                peer_companies=companies,
                allow_simulated=False,
                rf_annual_for_ke=0.04,
                erp_annual_for_ke=0.07,
                valuation_date="2025-12-31",
                include_timestamp=False,
            )
            res2 = ra.run_pipeline(
                wb_path,
                tmp_dir / "run2",
                target_company="TMS",
                peer_companies=companies,
                allow_simulated=False,
                rf_annual_for_ke=0.04,
                erp_annual_for_ke=0.07,
                valuation_date="2025-12-31",
                include_timestamp=False,
            )

            # 1. Source workbook immutability
            self.assertEqual(hash_before, _sha256(wb_path))

            # 2. SIM_* excluded from real results and benchmark
            rr = res1["ratio_results"]
            bench = res1["industry_benchmark"]
            self.assertFalse((rr["company_id"] == "SIM_LEAK").any())
            self.assertIn("Financials", res1["metadata"]["excluded_simulated_records"])

            # 3. No duplicate (company_id, year, metric) keys
            self.assertFalse(rr.duplicated(subset=["company_id", "year", "metric"]).any())

            # 4. Benchmark generated (synthetic test workbook is auto-detected as simulated -> single_peer_set)
            self.assertTrue(res1["metadata"]["is_simulated_dataset"])
            self.assertIn("GROUP_5_LOGISTICS", set(bench["peer_set_id"].dropna().unique()))

            # 5. CAPM executed cleanly in separate sheets (not inside Ratio_Results)
            self.assertEqual(res1["metadata"]["capm_status"], "completed")
            self.assertFalse(rr["metric"].isin(["alpha", "beta", "cost_of_equity"]).any())
            with pd.ExcelFile(res1["output_workbook_path"]) as xls:
                sheet_names = set(xls.sheet_names)
            for req in (
                "Financials", "Ratio_Results", "Industry_Benchmark",
                "Cash_Flow_Summary", "DuPont_Summary", "CAPM_Regression", "CAPM_Comparison",
            ):
                self.assertIn(req, sheet_names)

            # 6. Markdown report has zero unresolved placeholders and mentions peer median label
            report_text = res1["report_path"].read_text(encoding="utf-8")
            self.assertEqual(PLACEHOLDER_RE.findall(report_text), [])
            self.assertIn("trung vị mẫu so sánh", report_text)

            # 7. Reconcile ROS 2025 value between report and Ratio_Results
            ros_row = rr[(rr["company_id"] == "TMS") & (rr["year"] == 2025) & (rr["metric"] == "ROS")].iloc[0]
            expected_ros_str = f"{float(ros_row['value']) * 100:,.2f}%"
            self.assertIn(expected_ros_str, report_text)

            # 8. Windows may resolve a short TEMP alias into a long path.
            # Check both real log destinations before normalizing only those paths.
            for result, folder in ((res1, "run1"), (res2, "run2")):
                log = result["validation_log_path"]
                self.assertTrue(log.samefile(tmp_dir / folder / "validation_log.csv"))
                self.assertIn(str(log), result["report_path"].read_text(encoding="utf-8"))
            pd.testing.assert_frame_equal(
                res1["ratio_results"].reset_index(drop=True),
                res2["ratio_results"].reset_index(drop=True),
            )
            r1_txt = res1["report_path"].read_text(encoding="utf-8").replace(str(res1["validation_log_path"]), "<OUT>/validation_log.csv")
            r2_txt = res2["report_path"].read_text(encoding="utf-8").replace(str(res2["validation_log_path"]), "<OUT>/validation_log.csv")
            self.assertEqual(r1_txt, r2_txt)

    def test_conditional_missing_data_graceful_na(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "sparse.xlsx",
                companies=["TMS"],
                years=[2024, 2025],
                include_market=False,
                include_transport=False,
                sparse_missing=True,
            )
            res = ra.run_pipeline(
                wb_path,
                tmp_dir / "out",
                target_company="TMS",
                peer_companies=["TMS"],
                analysis_years=[2024, 2025],
            )
            self.assertEqual(res["metadata"]["capm_status"], "skipped_no_data")
            rr = res["ratio_results"]
            roa_row = rr[(rr["company_id"] == "TMS") & (rr["year"] == 2025) & (rr["metric"] == "ROA")].iloc[0]
            self.assertTrue(pd.isna(roa_row["value"]))
            self.assertEqual(roa_row["status"], "missing_input")
            report_text = res["report_path"].read_text(encoding="utf-8")
            self.assertEqual(PLACEHOLDER_RE.findall(report_text), [])
            self.assertIn("N/A", report_text)

    def test_invalid_workbook_blocked_with_nonzero_exit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "invalid.xlsx",
                companies=["TMS"],
                years=[2025],
                include_market=False,
                include_transport=False,
                corrupt_currency=True,
            )
            out_dir = tmp_dir / "bad_out"
            rc = ra.main([str(wb_path), "--output-dir", str(out_dir), "--target-company", "TMS"])
            self.assertEqual(rc, 1)
            self.assertTrue((out_dir / "validation_log.csv").is_file())
            self.assertFalse((out_dir / "analysis_results.xlsx").exists())

    def test_issue1_simulated_data_labeling_real_and_sim_tickers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Case A: Real tickers inside a synthetic workbook (auto-detect must flag simulated)
            wb_real_tickers = _build_full_test_workbook(
                tmp_dir / "real_tickers_demo.xlsx",
                companies=["TMS", "GMD"],
                years=[2024, 2025],
                include_market=False,
                include_transport=False,
            )
            res_a = ra.run_pipeline(
                wb_real_tickers,
                tmp_dir / "out_a",
                target_company="TMS",
                peer_companies=["TMS", "GMD"],
                analysis_years=[2024, 2025],
                base_year=2024,
            )
            self.assertTrue(res_a["metadata"]["is_simulated_dataset"])
            rep_a = res_a["report_path"].read_text(encoding="utf-8")
            self.assertIn("CẢNH BÁO DỮ LIỆU MÔ PHỎNG", rep_a)
            self.assertNotIn("Dữ liệu thực tế (đã lọc tách SIM_*)", rep_a)

            # Case B: Explicit SIM_* ticker with --data-mode simulated
            wb_sim = _build_full_test_workbook(
                tmp_dir / "sim_tickers.xlsx",
                companies=["SIM_TMS"],
                years=[2024, 2025],
                include_market=False,
                include_transport=False,
            )
            res_b = ra.run_pipeline(
                wb_sim,
                tmp_dir / "out_b",
                target_company="SIM_TMS",
                peer_companies=["SIM_TMS"],
                analysis_years=[2024, 2025],
                base_year=2024,
                data_mode="simulated",
            )
            self.assertTrue(res_b["metadata"]["is_simulated_dataset"])
            rep_b = res_b["report_path"].read_text(encoding="utf-8")
            self.assertIn("CẢNH BÁO DỮ LIỆU MÔ PHỎNG", rep_b)

    def test_issue2_and_3_capm_mapping_and_lossless_regeneration(self) -> None:
        companies = ["GMD", "VSC", "TMS", "PVT", "HAH"]
        years = [2020, 2021, 2022, 2023, 2024, 2025]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "capm_5co.xlsx",
                companies=companies,
                years=years,
                include_market=True,
                include_transport=True,
            )
            res = ra.run_pipeline(
                wb_path,
                tmp_dir / "out",
                target_company="TMS",
                peer_companies=companies,
                data_mode="simulated",
                rf_annual_for_ke=0.04,
                erp_annual_for_ke=0.07,
                valuation_date="2025-12-31",
                include_timestamp=False,
            )
            rep_orig = res["report_path"].read_text(encoding="utf-8")
            self.assertEqual(PLACEHOLDER_RE.findall(rep_orig), [])

            # Reconcile exact CAPM values from workbook sheets into Markdown report
            with pd.ExcelFile(res["output_workbook_path"]) as xls:
                reg_df = pd.read_excel(xls, "CAPM_Regression")
                meta_df = pd.read_excel(xls, "CAPM_Metadata")
                diag_df = pd.read_excel(xls, "CAPM_Diagnostics")
                ke_df = pd.read_excel(xls, "CAPM_Cost_of_Equity")
                comp_df = pd.read_excel(xls, "CAPM_Comparison")

            t_alpha = reg_df[(reg_df["company_id"] == "TMS") & (reg_df["term"] == "alpha")].iloc[0]
            t_beta = reg_df[(reg_df["company_id"] == "TMS") & (reg_df["term"] == "beta")].iloc[0]
            t_meta = meta_df[meta_df["company_id"] == "TMS"].iloc[0]
            t_bp = diag_df[(diag_df["company_id"] == "TMS") & (diag_df["test"] == "Breusch-Pagan")].iloc[0]
            t_bg = diag_df[(diag_df["company_id"] == "TMS") & (diag_df["test"] == "Breusch-Godfrey")].iloc[0]
            t_ke = ke_df[ke_df["company_id"] == "TMS"].iloc[0]

            self.assertIn("VN-Index", rep_orig)
            self.assertIn(f"{float(t_alpha['coefficient']):,.6f}", rep_orig)
            self.assertIn(f"{float(t_beta['coefficient']):,.4f}", rep_orig)
            self.assertIn(f"{float(t_beta['std_error']):,.4f}", rep_orig)
            self.assertIn(f"{float(t_beta['t_stat']):,.3f}", rep_orig)
            self.assertIn(f"{float(t_beta['r_squared']):,.4f}", rep_orig)
            self.assertIn(f"{float(t_meta['f_stat']):,.3f}", rep_orig)
            self.assertIn(f"{float(t_meta['vif']):,.2f}", rep_orig)
            self.assertIn(f"{float(t_bp['statistic']):,.3f}", rep_orig)
            self.assertIn(f"{float(t_bg['statistic']):,.3f}", rep_orig)
            self.assertIn(f"{float(t_ke['risk_free_rate_annual']) * 100:,.2f}%", rep_orig)
            self.assertIn(f"{float(t_ke['equity_risk_premium_annual']) * 100:,.2f}%", rep_orig)
            self.assertIn(f"{float(t_ke['cost_of_equity']) * 100:,.2f}%", rep_orig)
            for _, crow in comp_df.iterrows():
                self.assertIn(f"{float(crow['beta']):,.4f}", rep_orig)

            # Issue #3: regenerate from workbook WITHOUT --metadata and WITH --metadata
            regen_no_meta = tmp_dir / "regen_no_meta.md"
            regen_with_meta = tmp_dir / "regen_with_meta.md"
            self.assertEqual(
                gr.main([str(res["output_workbook_path"]), "--output", str(regen_no_meta)]),
                0,
            )
            self.assertEqual(
                gr.main([
                    str(res["output_workbook_path"]),
                    "--output", str(regen_with_meta),
                    "--metadata", str(res["metadata_path"]),
                ]),
                0,
            )
            txt_no_meta = regen_no_meta.read_text(encoding="utf-8")
            txt_with_meta = regen_with_meta.read_text(encoding="utf-8")
            self.assertEqual(PLACEHOLDER_RE.findall(txt_no_meta), [])
            self.assertEqual(txt_no_meta, rep_orig)
            self.assertEqual(txt_with_meta, rep_orig)

    def test_issue4_transport_segment_suffix_metrics_in_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "ops_seg.xlsx",
                companies=["TMS"],
                years=[2024, 2025],
                include_market=False,
                include_transport=True,
            )
            res = ra.run_pipeline(
                wb_path,
                tmp_dir / "out",
                target_company="TMS",
                peer_companies=["TMS"],
                analysis_years=[2024, 2025],
                base_year=2024,
            )
            rep = res["report_path"].read_text(encoding="utf-8")
            self.assertIn("port_utilization__PORT", rep)
            self.assertIn("segment_margin__PORT", rep)

    def test_issue5_real_mode_strips_sim_from_all_output_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "audited_real_2024_2025.xlsx",
                companies=["TMS", "GMD"],
                years=[2024, 2025],
                include_market=False,
                include_transport=True,
                include_sim_row=True,
                realistic_metadata=True,
            )
            res = ra.run_pipeline(
                wb_path,
                tmp_dir / "out",
                target_company="TMS",
                peer_companies=["TMS", "GMD"],
                analysis_years=[2024, 2025],
                base_year=2024,
                allow_simulated=False,
                data_mode="real",
            )
            with pd.ExcelFile(res["output_workbook_path"]) as xls:
                for sh in ("Financials", "Transport_Operations", "Market_Monthly", "Ratio_Results"):
                    df = pd.read_excel(xls, sh)
                    if not df.empty and "company_id" in df.columns:
                        self.assertFalse(df["company_id"].astype(str).str.upper().str.startswith("SIM_").any())
                src_df = pd.read_excel(xls, "Sources")
                if not src_df.empty and "record_key" in src_df.columns:
                    self.assertFalse(src_df["record_key"].astype(str).str.upper().str.startswith("SIM_").any())

    def test_issue6_custom_analysis_years_and_base_year_headings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "custom_years.xlsx",
                companies=["TMS"],
                years=[2021, 2022, 2023, 2024],
                include_market=False,
                include_transport=False,
            )
            res = ra.run_pipeline(
                wb_path,
                tmp_dir / "out",
                target_company="TMS",
                peer_companies=["TMS"],
                analysis_years=[2022, 2023, 2024],
                base_year=2022,
            )
            rep = res["report_path"].read_text(encoding="utf-8")
            self.assertEqual(PLACEHOLDER_RE.findall(rep), [])
            self.assertIn("Chỉ tiêu tóm tắt (2024)", rep)
            self.assertIn("Hệ thống chỉ tiêu tài chính (2022–2024)", rep)
            self.assertIn("năm gốc `2022 = 100` điểm", rep)
            self.assertIn("`value` (2024)", rep)
            self.assertNotIn("Chỉ tiêu tóm tắt (2025)", rep)
            self.assertNotIn("`value` (2025)", rep)

    def test_issue7_nonexistent_target_company_fails_fast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "missing_target.xlsx",
                companies=["TMS"],
                years=[2024, 2025],
                include_market=False,
                include_transport=False,
            )
            out_dir = tmp_dir / "out"
            rc = ra.main([
                str(wb_path),
                "--output-dir", str(out_dir),
                "--target-company", "NO_SUCH_CO",
            ])
            self.assertEqual(rc, 1)
            self.assertFalse((out_dir / "analysis_results.xlsx").exists())
            self.assertFalse((out_dir / "analysis_report.md").exists())
            meta = pd.read_json(out_dir / "run_metadata.json", typ="series")
            self.assertEqual(meta["pipeline_status"], "failed_target_not_found")

    def test_real_mode_rejects_synthetic_5co_demo_workbook(self) -> None:
        demo_wb = REPO_ROOT / "outputs" / "sample_run" / "synthetic_5co_demo.xlsx"
        self.assertTrue(demo_wb.is_file(), f"Missing fixture workbook: {demo_wb}")
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "real_reject"
            rc = ra.main([
                str(demo_wb),
                "--output-dir", str(out_dir),
                "--target-company", "TMS",
                "--data-mode", "real",
            ])
            self.assertEqual(rc, 1)
            self.assertFalse((out_dir / "analysis_results.xlsx").exists())
            self.assertFalse((out_dir / "analysis_report.md").exists())
            meta = pd.read_json(out_dir / "run_metadata.json", typ="series")
            self.assertEqual(meta["pipeline_status"], "failed_simulated_in_real_mode")
            self.assertTrue(bool(meta["is_simulated_dataset"]))

    def test_data_modes_auto_real_simulated_and_no_sim_in_real_benchmark(self) -> None:
        companies = ["GMD", "VSC", "TMS", "PVT", "HAH"]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # Synthetic workbook with real tickers: auto & simulated mark as simulated, never real benchmark
            wb_syn = _build_full_test_workbook(
                tmp_dir / "synthetic_real_tickers.xlsx",
                companies=companies,
                years=[2020, 2021, 2022, 2023, 2024, 2025],
                include_market=False,
                include_transport=False,
                realistic_metadata=False,
            )
            res_auto = ra.run_pipeline(
                wb_syn, tmp_dir / "auto", target_company="TMS", peer_companies=companies, data_mode="auto"
            )
            self.assertTrue(res_auto["metadata"]["is_simulated_dataset"])
            self.assertEqual(res_auto["metadata"]["benchmark_mode"], "simulated_peer_set")

            res_sim = ra.run_pipeline(
                wb_syn, tmp_dir / "sim", target_company="TMS", peer_companies=companies, data_mode="simulated"
            )
            self.assertTrue(res_sim["metadata"]["is_simulated_dataset"])
            self.assertEqual(res_sim["metadata"]["benchmark_mode"], "simulated_peer_set")

            with self.assertRaises(ra.PipelineError):
                ra.run_pipeline(
                    wb_syn, tmp_dir / "real_fail", target_company="TMS", peer_companies=companies, data_mode="real"
                )

            # Realistic metadata workbook succeeds in real mode and runs group5_vs_group4
            wb_real = _build_full_test_workbook(
                tmp_dir / "audited_group5_2021_2025.xlsx",
                companies=companies,
                years=[2020, 2021, 2022, 2023, 2024, 2025],
                include_market=False,
                include_transport=False,
                realistic_metadata=True,
            )
            res_real = ra.run_pipeline(
                wb_real, tmp_dir / "real_ok", target_company="TMS", peer_companies=companies, data_mode="real"
            )
            self.assertFalse(res_real["metadata"]["is_simulated_dataset"])
            self.assertEqual(res_real["metadata"]["benchmark_mode"], "group5_vs_group4")

    def test_custom_period_2023_2024_base_2023_and_capm_separation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            wb_path = _build_full_test_workbook(
                tmp_dir / "period_23_24.xlsx",
                companies=["TMS", "GMD"],
                years=[2022, 2023, 2024],
                include_market=True,
                include_transport=False,
            )
            res = ra.run_pipeline(
                wb_path,
                tmp_dir / "out",
                target_company="TMS",
                peer_companies=["TMS", "GMD"],
                analysis_years=[2023, 2024],
                base_year=2023,
                data_mode="simulated",
            )
            rep = res["report_path"].read_text(encoding="utf-8")
            self.assertEqual(PLACEHOLDER_RE.findall(rep), [])
            # Financial period, support year, base year, and roadmap synced to 2023-2024
            self.assertIn("`2023–2024`", rep)
            self.assertIn("năm hỗ trợ tài chính: `2022`", rep)
            self.assertIn("Chỉ tiêu tóm tắt (2024)", rep)
            self.assertIn("Hệ thống chỉ tiêu tài chính (2023–2024)", rep)
            self.assertIn("năm gốc `2023 = 100` điểm", rep)
            self.assertIn("`value` (2024)", rep)
            self.assertIn("Đề xuất giải pháp và lộ trình (2025–2029)", rep)
            # No stray default 2021-2025 period headings
            self.assertNotIn("2021–2025", rep)
            self.assertNotIn("Chỉ tiêu tóm tắt (2025)", rep)
            # CAPM estimation period remains cleanly separated
            self.assertIn("2021-01` – `2025-12`", rep)
            self.assertIn("mốc giá `2020-12`", rep)


if __name__ == "__main__":
    unittest.main(verbosity=2)
