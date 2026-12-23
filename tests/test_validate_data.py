import importlib.util
import tempfile
import unittest
from pathlib import Path

import openpyxl


def _load_validate_module():
    target = Path("financial-analysis-skill/scripts/validate_data.py")
    spec = importlib.util.spec_from_file_location("validate_data", target)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


VD = _load_validate_module()


def _make_workbook(path: Path) -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for sh in VD.EXPECTED_SHEETS:
        ws = wb.create_sheet(title=sh)
        ws.append(VD.EXPECTED_HEADERS[sh])
    wb.save(path)
    return wb


class TestValidateData(unittest.TestCase):
    def test_template_mode_passes_empty_template(self) -> None:
        tpl = Path("financial-analysis-skill/assets/input_template.xlsx")
        if not tpl.exists():
            self.skipTest("input_template.xlsx not present")
        res = VD.validate_workbook(tpl, mode="template")
        self.assertTrue(res.is_valid)
        self.assertEqual(len(res.errors), 0)

    def test_empty_workbook_rejected_in_data_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "empty.xlsx"
            _make_workbook(p)
            res = VD.validate_workbook(p, mode="data")
            self.assertFalse(res.is_valid)
            self.assertTrue(any(i.code == "EMPTY_FINANCIALS_DATA" for i in res.errors))

    def test_metadata_only_rejected_in_data_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "meta_only.xlsx"
            wb = _make_workbook(p)
            hdr = VD.EXPECTED_HEADERS["Financials"]
            row = {k: None for k in hdr}
            row.update({
                "company_id": "HAH",
                "year": 2025,
                "currency": "VND",
                "unit": 1000000000,
                "statement_scope": "consolidated",
                "period_start": "2025-01-01",
                "period_end": "2025-12-31",
                "source": "BCTC",
            })
            wb["Financials"].append([row[k] for k in hdr])
            wb.save(p)

            res = VD.validate_workbook(p, mode="data")
            self.assertFalse(res.is_valid)
            self.assertTrue(any(i.code == "NO_FINANCIAL_FIGURES_DATA" for i in res.errors))

    def test_duplicate_header_and_export_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dup_hdr.xlsx"
            wb = _make_workbook(p)
            ws = wb["Financials"]
            ws.cell(row=1, column=ws.max_column + 1, value="revenue")
            wb.save(p)

            res = VD.validate_workbook(p, mode="data")
            self.assertFalse(res.is_valid)
            self.assertTrue(any(i.code == "DUPLICATE_HEADER" for i in res.errors))

            log_path = Path(tmp) / "out" / "log.csv"
            VD.export_validation_log(res, log_path)
            self.assertTrue(log_path.exists())

    def test_sources_unknown_field_and_orphan_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sources_check.xlsx"
            wb = _make_workbook(p)
            hdr = VD.EXPECTED_HEADERS["Financials"]
            row = {k: None for k in hdr}
            row.update({
                "company_id": "GMD",
                "year": 2025,
                "currency": "VND",
                "unit": 1000000000,
                "statement_scope": "consolidated",
                "period_start": "2025-01-01",
                "period_end": "2025-12-31",
                "revenue": 1000.0,
                "source": "BCTC",
            })
            wb["Financials"].append([row[k] for k in hdr])
            wb["Sources"].append([
                "Financials", "TMS-2025", "not_a_field",
                "https://example.com", "1", "2026-12-23", None, None, None, None,
            ])
            wb.save(p)

            res = VD.validate_workbook(p, mode="data")
            codes = {i.code for i in res.warnings}
            self.assertIn("UNKNOWN_SOURCE_FIELD", codes)
            self.assertIn("ORPHAN_SOURCE_RECORD", codes)

    def test_non_annual_period_flagged_non_comparable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "half_year.xlsx"
            wb = _make_workbook(p)
            hdr = VD.EXPECTED_HEADERS["Financials"]
            row = {k: None for k in hdr}
            row.update({
                "company_id": "PVT",
                "year": 2025,
                "currency": "VND",
                "unit": 1000000000,
                "statement_scope": "consolidated",
                "period_start": "2025-01-01",
                "period_end": "2025-06-30",
                "revenue": 500.0,
                "source": "BCTC 6T",
            })
            wb["Financials"].append([row[k] for k in hdr])
            wb.save(p)

            res = VD.validate_workbook(p, mode="data")
            self.assertTrue(
                any(i.code == "NON_ANNUAL_PERIOD_LENGTH" and i.non_comparable for i in res.warnings)
            )



    def test_invalid_currency_rejected_in_financials_and_transport_ops(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid_currency_all.xlsx"
            wb = _make_workbook(path)

            fin_hdr = VD.EXPECTED_HEADERS["Financials"]
            for yr, ccy in [(2024, "123"), (2025, "ABC")]:
                row = {k: None for k in fin_hdr}
                row.update({
                    "company_id": "HAH",
                    "industry_icb_l3": "2777",
                    "year": yr,
                    "currency": ccy,
                    "unit": 1000000000,
                    "statement_scope": "consolidated",
                    "period_start": f"{yr}-01-01",
                    "period_end": f"{yr}-12-31",
                    "revenue": 1000.0,
                    "source": "BCTC",
                })
                wb["Financials"].append([row[k] for k in fin_hdr])

            ops_hdr = VD.EXPECTED_HEADERS["Transport_Operations"]
            for seg, ccy in [("SEG1", "123"), ("SEG2", "ABC")]:
                row = {k: None for k in ops_hdr}
                row.update({
                    "company_id": "HAH",
                    "year": 2025,
                    "period_end": "2025-12-31",
                    "statement_scope": "consolidated",
                    "currency": ccy,
                    "unit": 1000000000,
                    "segment_id": seg,
                    "source": "BCTC",
                })
                wb["Transport_Operations"].append([row[k] for k in ops_hdr])

            wb.save(path)
            res = VD.validate_workbook(path, mode="data")
            self.assertFalse(res.is_valid)

            err_codes = {(i.sheet, i.code) for i in res.errors}
            self.assertIn(("Financials", "INVALID_CURRENCY_FORMAT"), err_codes)
            self.assertIn(("Financials", "INVALID_CURRENCY_CODE"), err_codes)
            self.assertIn(("Transport_Operations", "INVALID_CURRENCY_FORMAT"), err_codes)
            self.assertIn(("Transport_Operations", "INVALID_CURRENCY_CODE"), err_codes)

    def test_valid_foreign_currency_warns_fx_rate_without_format_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "usd_ccy.xlsx"
            wb = _make_workbook(path)
            fin_hdr = VD.EXPECTED_HEADERS["Financials"]
            row = {k: None for k in fin_hdr}
            row.update({
                "company_id": "HAH",
                "industry_icb_l3": "2777",
                "year": 2025,
                "currency": " usd ",
                "unit": 1000000000,
                "statement_scope": "consolidated",
                "period_start": "2025-01-01",
                "period_end": "2025-12-31",
                "revenue": 1000.0,
                "source": "BCTC",
            })
            wb["Financials"].append([row[k] for k in fin_hdr])
            wb.save(path)
            res = VD.validate_workbook(path, mode="data")
            self.assertTrue(res.is_valid)
            self.assertEqual(len(res.errors), 0)

            fx_issues = []
            VD._validate_currency_value(fx_issues, "Financials", "HAH_2025", " eur ")
            self.assertTrue(any(i.code == "FX_RATE_REQUIRED" and i.severity == "WARNING" for i in fx_issues))


    def test_simulated_company_id_warns_in_all_three_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sim_all.xlsx"
            wb = _make_workbook(path)

            fin_hdr = VD.EXPECTED_HEADERS["Financials"]
            fin_row = {k: None for k in fin_hdr}
            fin_row.update({
                "company_id": "SIM_HAH",
                "industry_icb_l3": "2777",
                "year": 2025,
                "currency": "VND",
                "unit": 1000000000,
                "statement_scope": "consolidated",
                "period_start": "2025-01-01",
                "period_end": "2025-12-31",
                "revenue": 1000.0,
                "source": "BCTC",
            })
            wb["Financials"].append([fin_row[k] for k in fin_hdr])

            mkt_hdr = VD.EXPECTED_HEADERS["Market_Monthly"]
            mkt_row = {k: None for k in mkt_hdr}
            mkt_row.update({
                "company_id": "SIM_HAH",
                "period_month": "2025-12",
                "source": "SIM",
            })
            wb["Market_Monthly"].append([mkt_row[k] for k in mkt_hdr])

            ops_hdr = VD.EXPECTED_HEADERS["Transport_Operations"]
            ops_row = {k: None for k in ops_hdr}
            ops_row.update({
                "company_id": "SIM_HAH",
                "year": 2025,
                "period_end": "2025-12-31",
                "statement_scope": "consolidated",
                "currency": "VND",
                "unit": 1000000000,
                "segment_id": "SEG1",
                "source": "SIM",
            })
            wb["Transport_Operations"].append([ops_row[k] for k in ops_hdr])
            wb.save(path)

            res = VD.validate_workbook(path, mode="data")
            sim_sheets = {i.sheet for i in res.warnings if i.code == "SIMULATED_DATA_IN_REAL_SHEET"}
            self.assertEqual(sim_sheets, {"Financials", "Market_Monthly", "Transport_Operations"})


if __name__ == "__main__":
    unittest.main()
