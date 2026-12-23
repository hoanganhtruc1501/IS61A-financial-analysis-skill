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


if __name__ == "__main__":
    unittest.main()
