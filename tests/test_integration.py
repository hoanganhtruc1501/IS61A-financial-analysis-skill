"""Acceptance checks against the independent Formula63 workbook, after Excel export."""
from pathlib import Path
import sys
import re

import pandas as pd
import pytest
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
SCRIPTS = ROOT / "financial-analysis-skill" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from run_analysis import run_pipeline
from generate_report import generate_report
from financial_ratios import calculate_financial_ratios
from validate_data import ValidationIssue, validate_workbook


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    sample = TESTS / "sample_data.xlsx"
    answers = TESTS / "expected_results.xlsx"
    before = {p: p.read_bytes() for p in (sample, answers)}
    expected = pd.read_excel(answers, sheet_name="Formula63").set_index("id", verify_integrity=True)
    assert set(expected.index) == {f"F{i:02}" for i in range(1, 64)}
    assert expected.output_metric.is_unique
    result = run_pipeline(
        sample, tmp_path_factory.mktemp("acceptance"), target_company="SIM_B",
        peer_companies=["SIM_A", "SIM_B"], data_mode="simulated", include_timestamp=False,
    )
    assert all(p.read_bytes() == data for p, data in before.items())
    with pd.ExcelFile(result["output_workbook_path"]) as book:
        ratios = book.parse("Ratio_Results")
        assert not ratios.duplicated(["company_id", "year", "metric"]).any()
        assert not book.parse("CAPM_Regression").empty
    selected = ratios.loc[(ratios.company_id == "SIM_B") & (ratios.year == 2025)]
    return expected, selected.set_index("metric", verify_integrity=True), result


@pytest.mark.parametrize("case", [f"F{i:02}" for i in range(1, 64)])
def test_exported_formula(case, exported):
    expected, rows, _ = exported
    ref = expected.loc[case]
    row = rows.loc[ref.output_metric]
    assert row.status == ref.status == "ok"
    assert pd.notna(row.source) and str(row.source).strip()
    # SIM_B amounts are VND, unit multiplier 1. Horizontal deltas use 'money'.
    assert row.unit in ({"VND", "money"} if ref.unit == "money" else {ref.unit})
    assert row.value == pytest.approx(ref.expected, abs=ref.abs_tol, rel=ref.rel_tol)


def test_simulated_report_and_metadata(exported):
    _, _, result = exported
    meta = result["metadata"]
    assert meta["pipeline_status"] == meta["capm_status"] == "completed"
    assert meta["benchmark_mode"] == "simulated_peer_set"
    report = result["report_path"].read_text(encoding="utf-8")
    assert "mô phỏng" in report.lower() and "{{" not in report
    assert "`10.00%` / `8.00%` / `20.00%`" in report  # ROS, ROA, ROE
    assert "FCF=-60,000.00" in report  # (180 - 240) billion VND in millions


def test_manual_verification_is_scoped():
    rows = pd.DataFrame([
        dict(company_id="SIM_X", year=year, currency="VND", unit=1,
             statement_scope="consolidated", price_date=f"{year}-12-31",
             stock_price=20_000, shares_outstanding=1_000, eps=2_000,
             inventory_begin=5, inventory_end=5, cogs=50)
        for year in (2024, 2025)
    ])
    issues = [
        ValidationIssue("WARNING", "SHARES_REFERENCE_MISMATCH", "Financials",
                        "SIM_X-2025", "shares_outstanding", "Ngày giá và số cổ phiếu khác nhau"),
        ValidationIssue("WARNING", "NO_INVENTORY_CONFIRMED", "Financials",
                        "SIM_X-2025", "inventory_begin", "Xác nhận mâu thuẫn với số dư"),
    ]
    out = calculate_financial_ratios(rows, validation_issues=issues).set_index(["year", "metric"])
    assert out.at[(2024, "market_cap"), "value"] == 20_000_000
    assert out.at[(2024, "DIO"), "value"] == pytest.approx(36.5)
    assert out.at[(2025, "PE"), "value"] == 10
    assert out.at[(2025, "DIO"), "status"] == "invalid_input"
    for key in ("market_cap", "PB"):
        assert out.at[(2025, key), "status"] == "not_comparable"
        assert pd.isna(out.at[(2025, key), "value"])


def test_report_suppresses_unusable_values(tmp_path):
    rows = [dict(metric="ROA", value=v, status="missing_input", warning="A|B\nC")
            for v in (None, float("nan"), pd.NA, 999)]
    report = generate_report(rows, tmp_path / "missing.md").read_text(encoding="utf-8")
    assert report.count("| ROA | N/A |") == 4
    assert report.count(r"missing_input | A\|B C |") == 4


def test_dictionary_and_excel_headers():
    """Check both workbooks against the reference, so matching typos cannot pass."""
    skill = ROOT / "financial-analysis-skill"
    doc = (skill / "references" / "data_dictionary.md").read_text(encoding="utf-8")
    section = doc.split("**Financials — 74 cột", 1)[1]
    groups = re.findall(r"^- [0-9]+–[0-9]+: (.+)\.$", section, flags=re.M)
    headers = {"Financials": ", ".join(groups).split(", "), "Source": ["field", "note"]}
    for name, fields in re.findall(r"^- ([A-Za-z_]+): (.+)\.$", section, flags=re.M):
        headers[name] = fields.split(", ")
    assert len(headers) == 9 and len(headers["Financials"]) == 74
    for file in (skill / "assets/input_template.xlsx", TESTS / "sample_data.xlsx"):
        with pd.ExcelFile(file) as book:
            assert set(book.sheet_names) == set(headers)
            for name, fields in headers.items():
                assert list(book.parse(name, nrows=0)) == fields, (file.name, name)
            dictionary = book.parse("Field_Dictionary")
            assert not dictionary.duplicated(["sheet", "field"]).any()
            assert dictionary.data_type.notna().all()
            for sheet, group in dictionary.groupby("sheet"):
                assert set(group.field) == set(headers[sheet]), sheet


@pytest.mark.parametrize("field,raw,metric,status", [
    ("cash", "not-a-number", "cash_ratio", "invalid_input"),
    ("assets_end", None, "ROA", "missing_input"),
    ("revenue", 0, "ROS", "zero_denominator"),
])
def test_excel_input_boundary(tmp_path, field, raw, metric, status):
    """Exercise parsing and propagation rather than injecting a prebuilt error."""
    book = load_workbook(TESTS / "sample_data.xlsx")
    path = tmp_path / "boundary.xlsx"
    try:
        sheet = book["Financials"]
        headers = list(next(sheet.values))
        pos = next(i for i, row in enumerate(sheet.values, 1)
                   if row[0] == "SIM_B" and row[2] == 2025)
        sheet.cell(pos, headers.index(field) + 1).value = raw
        book.save(path)
    finally:
        book.close()
    original = path.read_bytes()
    checked = validate_workbook(path)
    assert path.read_bytes() == original
    if field == "cash":
        assert any(i.code == "INVALID_NUMERIC_INPUT" and i.field == field
                   and i.row_key == "SIM_B-2025" for i in checked.warnings)
    ratios = calculate_financial_ratios(checked.sheets["Financials"], validation_result=checked)
    target = ratios.loc[(ratios.company_id == "SIM_B") & (ratios.year == 2025)].set_index(
        "metric", verify_integrity=True)
    assert target.at[metric, "status"] == status
    assert pd.isna(target.at[metric, "value"]) and target.at[metric, "warning"]
    assert target.at["ROE", "value"] == pytest.approx(0.20)
