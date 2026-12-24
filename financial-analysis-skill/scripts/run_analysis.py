"""End-to-end analysis pipeline orchestrator for IS61A Financial Analysis Skill.

Reads a standardized 9-sheet IS61A Excel workbook (.xlsx), validates it with
`validate_data.py` without modifying the source file, separates blocking errors
from warnings, excludes simulated (`SIM_*`) records in real mode, invokes each
specialist analysis module without duplicating financial formulas, computes
industry/peer benchmarks and optional CAPM analysis in separate sheets, and
exports:
  - Output Excel workbook (9 standard sheets + summary & optional CAPM sheets)
  - Validation log (CSV)
  - Execution metadata JSON (`run_metadata.json`)
  - Markdown analytical report generated from `assets/report_template.md`

Exit codes (CLI):
  0 - Success (all requested analyses completed)
  1 - Blocking validation ERROR or runtime failure
  2 - Invalid CLI arguments or missing input workbook
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

# Ensure script directory is importable regardless of how run_analysis.py is launched
_SCRIPT_DIR = Path(__file__).resolve().parent
_SKILL_DIR = _SCRIPT_DIR.parent
_REPO_ROOT = _SKILL_DIR.parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

try:
    from scripts.capm_analysis import CAPMResult, run_capm_analysis
    from scripts.cash_flow_analysis import analyze_cash_flow
    from scripts.dupont_analysis import analyze_dupont
    from scripts.financial_ratios import RATIO_RESULTS_COLUMNS, calculate_financial_ratios
    from scripts.generate_report import generate_full_report
    from scripts.horizontal_analysis import run_horizontal_analysis
    from scripts.industry_benchmark import (
        DEFAULT_GROUP_5_TICKERS,
        DEFAULT_PEER_SET_ID,
        INDUSTRY_BENCHMARK_COLUMNS,
        run_group5_vs_group4_benchmark,
        run_industry_benchmark,
    )
    from scripts.validate_data import (
        EXPECTED_SHEETS,
        ValidationResult,
        export_validation_log,
        validate_workbook,
    )
    from scripts.vertical_analysis import (
        check_common_size_composition,
        run_vertical_analysis,
    )
except ImportError:
    from capm_analysis import CAPMResult, run_capm_analysis  # type: ignore[no-redef]
    from cash_flow_analysis import analyze_cash_flow  # type: ignore[no-redef]
    from dupont_analysis import analyze_dupont  # type: ignore[no-redef]
    from financial_ratios import RATIO_RESULTS_COLUMNS, calculate_financial_ratios  # type: ignore[no-redef]
    from generate_report import generate_full_report  # type: ignore[no-redef]
    from horizontal_analysis import run_horizontal_analysis  # type: ignore[no-redef]
    from industry_benchmark import (  # type: ignore[no-redef]
        DEFAULT_GROUP_5_TICKERS,
        DEFAULT_PEER_SET_ID,
        INDUSTRY_BENCHMARK_COLUMNS,
        run_group5_vs_group4_benchmark,
        run_industry_benchmark,
    )
    from validate_data import (  # type: ignore[no-redef]
        EXPECTED_SHEETS,
        ValidationResult,
        export_validation_log,
        validate_workbook,
    )
    from vertical_analysis import (  # type: ignore[no-redef]
        check_common_size_composition,
        run_vertical_analysis,
    )

DEFAULT_ANALYSIS_YEARS: Tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)
DEFAULT_TARGET_COMPANY = "TMS"
DEFAULT_REPORT_TEMPLATE = _SKILL_DIR / "assets" / "report_template.md"


class PipelineError(RuntimeError):
    """Raised when the analysis pipeline hits a blocking error."""


def _is_simulated_company(val: Any) -> bool:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return False
    cid = str(val).strip().upper()
    return cid == "SIM" or cid.startswith("SIM_")


def _filter_simulated_rows(
    df: Optional[pd.DataFrame],
    sheet_name: str,
) -> Tuple[pd.DataFrame, List[str]]:
    """Filter out SIM_* rows from an input sheet and return excluded record labels."""
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy(), []
    if "company_id" not in df.columns:
        return df.copy(), []

    mask = df["company_id"].apply(_is_simulated_company)
    if not mask.any():
        return df.copy(), []

    excluded: List[str] = []
    for _, row in df[mask].iterrows():
        cid = str(row.get("company_id", "")).strip().upper()
        if sheet_name == "Market_Monthly":
            key = f"{cid}-{row.get('period_month', '')}"
        elif sheet_name == "Transport_Operations":
            key = f"{cid}-{row.get('year', '')}-{row.get('segment_id', '')}"
        else:
            key = f"{cid}-{row.get('year', '')}"
        excluded.append(key)

    return df[~mask].copy().reset_index(drop=True), excluded


def _filter_simulated_sources(
    sources_df: Optional[pd.DataFrame],
    excluded_keys: Dict[str, List[str]],
) -> Tuple[pd.DataFrame, List[str]]:
    """Drop Sources rows pointing to SIM_* or excluded simulated record keys."""
    if sources_df is None or sources_df.empty:
        return pd.DataFrame() if sources_df is None else sources_df.copy(), []
    if "record_key" not in sources_df.columns:
        return sources_df.copy(), []

    excluded_set = {
        k.strip().upper()
        for keys in excluded_keys.values()
        for k in keys
        if k
    }

    def _is_sim_source_row(val: Any) -> bool:
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return False
        rk = str(val).strip().upper()
        if rk in excluded_set:
            return True
        return rk.startswith("SIM_") or rk.startswith("SIM-") or rk == "SIM"

    mask = sources_df["record_key"].apply(_is_sim_source_row)
    if not mask.any():
        return sources_df.copy(), []

    removed = [str(v).strip().upper() for v in sources_df.loc[mask, "record_key"].tolist()]
    return sources_df[~mask].copy().reset_index(drop=True), removed


def _detect_simulated_indicators(
    input_path: Path,
    fin_df: pd.DataFrame,
    to_df: pd.DataFrame,
    mkt_df: pd.DataFrame,
    sources_df: pd.DataFrame,
) -> List[str]:
    """Always scan workbook metadata and content for simulated/synthetic/demo markers."""
    reasons: List[str] = []

    fname_lower = input_path.name.lower()
    for token in ("synthetic", "sample", "demo", "mock", "sim_", "test_"):
        if token in fname_lower:
            reasons.append(f"tên file chứa '{token}'")
            break

    for df, label in (
        (fin_df, "Financials"),
        (to_df, "Transport_Operations"),
        (mkt_df, "Market_Monthly"),
    ):
        if df is not None and not df.empty and "company_id" in df.columns:
            if df["company_id"].apply(_is_simulated_company).any():
                reasons.append(f"{label} có mã SIM_*")

    text_markers = (
        "test_source_",
        "test_ops_",
        "test_mkt_",
        "sim_",
        "example.org",
        "synthetic",
        "mô phỏng",
        "giả định",
        "test corp",
    )

    def _scan_col(df: pd.DataFrame, col: str, label: str) -> None:
        if df is None or df.empty or col not in df.columns:
            return
        vals = df[col].dropna().astype(str).str.lower()
        for v in vals.head(200):
            for mk in text_markers:
                if mk in v:
                    reason = f"{label}.{col} chứa dấu hiệu '{mk}'"
                    if reason not in reasons:
                        reasons.append(reason)
                    return

    _scan_col(fin_df, "source", "Financials")
    _scan_col(fin_df, "company_name", "Financials")
    _scan_col(to_df, "source", "Transport_Operations")
    _scan_col(mkt_df, "source", "Market_Monthly")
    _scan_col(sources_df, "source_url", "Sources")
    _scan_col(sources_df, "note", "Sources")

    return reasons


def _resolve_data_classification(
    input_path: Path,
    fin_df: pd.DataFrame,
    to_df: pd.DataFrame,
    mkt_df: pd.DataFrame,
    sources_df: pd.DataFrame,
    allow_simulated: bool,
    data_mode: str,
) -> Tuple[bool, List[str]]:
    """Determine simulated status and reasons; NEVER ignore synthetic indicators in real mode."""
    mode = str(data_mode or "auto").strip().lower()
    detected = _detect_simulated_indicators(input_path, fin_df, to_df, mkt_df, sources_df)

    if mode == "simulated":
        reasons = ["data_mode=simulated được truyền rõ ràng"] + detected
        return True, reasons
    if allow_simulated:
        reasons = ["allow_simulated=True (chế độ mô phỏng/demo)"] + detected
        return True, reasons
    if mode == "real":
        # Strict check: return detected reasons so caller can reject simulated workbooks
        return bool(detected), detected
    return bool(detected), detected


def _has_non_blank_market_data(df: Optional[pd.DataFrame]) -> bool:
    if df is None or df.empty:
        return False
    data_cols = [c for c in ("adjusted_close", "stock_return", "market_return") if c in df.columns]
    if not data_cols:
        return False
    return bool(df[data_cols].notna().any().any())


def _get_git_commit_sha() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(_REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_years(raw: Optional[str]) -> Tuple[int, ...]:
    if not raw:
        return DEFAULT_ANALYSIS_YEARS
    years: List[int] = []
    for part in raw.split(","):
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            bounds = p.split("-", 1)
            start_y, end_y = int(bounds[0].strip()), int(bounds[1].strip())
            if end_y < start_y:
                raise ValueError(f"Invalid year range: {p}")
            years.extend(range(start_y, end_y + 1))
        else:
            years.append(int(p))
    if not years:
        raise ValueError("Empty analysis years specification.")
    return tuple(sorted(set(years)))


def _parse_peer_companies(raw: Optional[str]) -> Tuple[str, ...]:
    if not raw:
        return DEFAULT_GROUP_5_TICKERS
    peers = tuple(dict.fromkeys(p.strip().upper() for p in raw.split(",") if p.strip()))
    if not peers:
        raise ValueError("Empty peer companies list.")
    return peers


def _check_duplicate_ratio_keys(df: pd.DataFrame) -> None:
    if df.empty:
        return
    key_cols = ["company_id", "year", "metric"]
    dup_mask = df.duplicated(subset=key_cols, keep=False)
    if dup_mask.any():
        sample = (
            df.loc[dup_mask, key_cols]
            .drop_duplicates()
            .head(10)
            .to_dict(orient="records")
        )
        raise PipelineError(
            f"Duplicate (company_id, year, metric) keys detected in Ratio_Results: {sample}"
        )


def _strip_internal_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Drop validator helper columns starting with '_' when writing clean standard sheets."""
    keep_cols = [c for c in df.columns if not str(c).startswith("_")]
    return df[keep_cols].copy()


def _write_output_workbook(
    output_path: Path,
    sheets: Dict[str, pd.DataFrame],
    ratio_results_df: pd.DataFrame,
    benchmark_df: pd.DataFrame,
    cash_flow_summary_df: pd.DataFrame,
    dupont_summary_df: pd.DataFrame,
    dupont_decomp_df: pd.DataFrame,
    vertical_comp_df: pd.DataFrame,
    validation_issues_df: pd.DataFrame,
    metadata: Dict[str, Any],
    capm_result: Optional[CAPMResult],
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    meta_rows = [{"key": k, "value": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}
                 for k, v in metadata.items()]
    meta_df = pd.DataFrame(meta_rows, columns=["key", "value"])

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        # 1. Write the 9 standardized IS61A sheets in canonical order
        for sheet_name in EXPECTED_SHEETS:
            if sheet_name == "Ratio_Results":
                df_to_write = ratio_results_df.reindex(columns=RATIO_RESULTS_COLUMNS)
            elif sheet_name == "Industry_Benchmark":
                df_to_write = benchmark_df.reindex(columns=INDUSTRY_BENCHMARK_COLUMNS)
            else:
                raw_df = sheets.get(sheet_name, pd.DataFrame())
                df_to_write = _strip_internal_columns(raw_df) if not raw_df.empty else raw_df
            df_to_write.to_excel(writer, sheet_name=sheet_name[:31], index=False)

        # 2. Additional analytical summary sheets (kept separate from the 9-sheet core schema)
        extra_sheets = [
            ("Cash_Flow_Summary", cash_flow_summary_df),
            ("DuPont_Summary", dupont_summary_df),
            ("DuPont_Decomposition", dupont_decomp_df),
            ("Vertical_Composition", vertical_comp_df),
            ("Validation_Log", validation_issues_df),
            ("Run_Metadata", meta_df),
        ]
        for s_name, df in extra_sheets:
            df_out = df if df is not None else pd.DataFrame()
            df_out.to_excel(writer, sheet_name=s_name[:31], index=False)

        # 3. Separate CAPM sheets (never mixed into Ratio_Results)
        if capm_result is not None:
            for s_name, df in capm_result.to_sheet_dict().items():
                df.to_excel(writer, sheet_name=s_name[:31], index=False)

    return output_path


def run_pipeline(
    workbook_path: str | Path,
    output_dir: str | Path,
    *,
    target_company: str = DEFAULT_TARGET_COMPANY,
    peer_companies: Optional[Sequence[str]] = None,
    peer_set_id: str = DEFAULT_PEER_SET_ID,
    analysis_years: Sequence[int] = DEFAULT_ANALYSIS_YEARS,
    base_year: int = 2021,
    allow_simulated: bool = False,
    data_mode: str = "auto",
    strict_required_sheets: bool = True,
    fx_rates_to_vnd: Optional[Dict[Any, float]] = None,
    display_unit: str = "triệu VND",
    rf_annual_for_ke: Optional[float] = None,
    erp_annual_for_ke: Optional[float] = None,
    valuation_date: str = "",
    run_capm: bool = True,
    template_path: Optional[str | Path] = None,
    report_filename: str = "analysis_report.md",
    output_workbook_filename: str = "analysis_results.xlsx",
    validation_log_filename: str = "validation_log.csv",
    metadata_filename: str = "run_metadata.json",
    include_timestamp: bool = True,
) -> Dict[str, Any]:
    """Execute the full IS61A financial analysis pipeline and return artifacts & metadata.

    Never modifies the input workbook. Raises PipelineError on blocking validation
    errors or duplicate result keys.
    """
    input_path = Path(workbook_path).resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Input workbook not found: {input_path}")

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    output_workbook_path = (out_dir / output_workbook_filename).resolve()
    if output_workbook_path == input_path:
        raise PipelineError("Refusing to overwrite the source input workbook.")

    validation_log_path = (out_dir / validation_log_filename).resolve()
    report_path = (out_dir / report_filename).resolve()
    metadata_path = (out_dir / metadata_filename).resolve()
    tpl_path = Path(template_path).resolve() if template_path else DEFAULT_REPORT_TEMPLATE.resolve()

    input_sha256 = _sha256_file(input_path)
    target_upper = str(target_company).strip().upper()
    peers_tuple = tuple(str(p).strip().upper() for p in (peer_companies or DEFAULT_GROUP_5_TICKERS))
    years_tuple = tuple(sorted({int(y) for y in analysis_years}))
    run_ts = datetime.now(timezone.utc).isoformat() if include_timestamp else "deterministic"
    commit_sha = _get_git_commit_sha()

    data_mode_norm = str(data_mode or "auto").strip().lower()
    if data_mode_norm not in {"auto", "real", "simulated"}:
        raise ValueError(f"Invalid data_mode: {data_mode!r}. Expected 'auto', 'real', or 'simulated'.")
    effective_allow_sim = bool(allow_simulated) or data_mode_norm == "simulated"

    # Step 1: Validate workbook (validator multiplies monetary fields by `unit` once)
    validation: ValidationResult = validate_workbook(
        input_path,
        strict_required_sheets=strict_required_sheets,
        mode="data",
    )
    export_validation_log(validation, validation_log_path)

    errors = validation.errors
    warnings = validation.warnings

    metadata: Dict[str, Any] = {
        "pipeline_version": "1.0.2",
        "source_workbook": str(input_path),
        "source_workbook_sha256": input_sha256,
        "source_commit_sha": commit_sha,
        "run_timestamp": run_ts,
        "target_company": target_upper,
        "peer_companies": list(peers_tuple),
        "peer_set_id": peer_set_id,
        "analysis_years": list(years_tuple),
        "base_year": int(base_year),
        "allow_simulated": effective_allow_sim,
        "data_mode": data_mode_norm,
        "display_unit": display_unit,
        "validation_is_valid": bool(validation.is_valid),
        "validation_error_count": len(errors),
        "validation_warning_count": len(warnings),
        "validation_log_path": str(validation_log_path),
    }

    if not validation.is_valid or errors:
        metadata["pipeline_status"] = "failed_validation"
        metadata["fatal_errors"] = [e.to_dict() for e in errors[:25]]
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        err_preview = "; ".join(f"[{e.code}] {e.sheet}/{e.row_key}: {e.message}" for e in errors[:5])
        raise PipelineError(
            f"Validation failed with {len(errors)} blocking ERROR(s). See {validation_log_path}. Details: {err_preview}"
        )

    # Step 2: Prepare input DataFrames and enforce SIM_* separation in real mode
    fin_df = validation.sheets.get("Financials", pd.DataFrame()).copy()
    to_df = validation.sheets.get("Transport_Operations", pd.DataFrame()).copy()
    mkt_df = validation.sheets.get("Market_Monthly", pd.DataFrame()).copy()
    sources_df = validation.sheets.get("Sources", pd.DataFrame()).copy()

    excluded_sim: Dict[str, List[str]] = {}
    if not effective_allow_sim:
        fin_df, ex_fin = _filter_simulated_rows(fin_df, "Financials")
        to_df, ex_to = _filter_simulated_rows(to_df, "Transport_Operations")
        mkt_df, ex_mkt = _filter_simulated_rows(mkt_df, "Market_Monthly")
        if ex_fin:
            excluded_sim["Financials"] = ex_fin
        if ex_to:
            excluded_sim["Transport_Operations"] = ex_to
        if ex_mkt:
            excluded_sim["Market_Monthly"] = ex_mkt
        sources_df, ex_src = _filter_simulated_sources(sources_df, excluded_sim)
        if ex_src:
            excluded_sim["Sources"] = ex_src

    is_sim_dataset, sim_reasons = _resolve_data_classification(
        input_path=input_path,
        fin_df=fin_df,
        to_df=to_df,
        mkt_df=mkt_df,
        sources_df=sources_df,
        allow_simulated=effective_allow_sim,
        data_mode=data_mode_norm,
    )
    data_label = (
        "DỮ LIỆU MÔ PHỎNG / KIỂM THỬ (KHÔNG PHẢI BCTC THỰC TẾ)"
        if is_sim_dataset
        else "Dữ liệu thực tế (đã lọc tách SIM_*)"
    )

    metadata["is_simulated_dataset"] = bool(is_sim_dataset)
    metadata["data_label"] = data_label
    metadata["simulated_detection_reasons"] = sim_reasons
    metadata["excluded_simulated_records"] = excluded_sim
    metadata["rows_financials"] = int(len(fin_df))
    metadata["rows_transport_ops"] = int(len(to_df))
    metadata["rows_market_monthly"] = int(len(mkt_df))
    metadata["rows_sources"] = int(len(sources_df))

    if data_mode_norm == "real" and is_sim_dataset:
        metadata["pipeline_status"] = "failed_simulated_in_real_mode"
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        raise PipelineError(
            "Refusing to run in --data-mode real on simulated/synthetic workbook "
            f"({'; '.join(sim_reasons)}). Re-run with --data-mode simulated for testing/demo."
        )

    if fin_df.empty and to_df.empty:
        metadata["pipeline_status"] = "failed_no_real_data"
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        raise PipelineError(
            "No eligible records remain in Financials/Transport_Operations after filtering. "
            "If this is a simulated test workbook (SIM_*), re-run with --allow-simulated or --data-mode simulated."
        )

    # Validate target company existence before running calculations
    available_companies = set()
    for _df in (fin_df, to_df):
        if _df is not None and not _df.empty and "company_id" in _df.columns:
            for val in _df["company_id"].dropna():
                cid = str(val).strip().upper()
                if cid:
                    available_companies.add(cid)

    if target_upper not in available_companies:
        metadata["pipeline_status"] = "failed_target_not_found"
        metadata["available_companies"] = sorted(available_companies)
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        raise PipelineError(
            f"Target company '{target_upper}' not found in eligible input records. "
            f"Available companies: {sorted(available_companies)}"
        )

    # Clean sheets dict so output workbook never retains excluded SIM_* rows
    clean_sheets: Dict[str, pd.DataFrame] = dict(validation.sheets)
    clean_sheets["Financials"] = fin_df
    clean_sheets["Transport_Operations"] = to_df
    clean_sheets["Market_Monthly"] = mkt_df
    clean_sheets["Sources"] = sources_df

    # Step 3: Core financial ratios (51 standard + transport metrics)
    # apply_unit_multiplier=False because validate_workbook() already scaled money fields by `unit`.
    ratios_core = calculate_financial_ratios(
        fin_df,
        transport_df=to_df if not to_df.empty else None,
        validation_issues=validation.issues,
        apply_unit_multiplier=False,
        target_years=years_tuple,
        fx_rates_to_vnd=fx_rates_to_vnd,
    )

    # Step 4: Cash flow analysis (5 standard metrics + reconciliation summary)
    cf_res = analyze_cash_flow(
        fin_df,
        validation_issues=validation.issues,
        apply_unit_multiplier=False,
        target_years=years_tuple,
        fx_rates_to_vnd=fx_rates_to_vnd,
    )
    cf_ratios = cf_res["ratios"]
    cf_summary = cf_res["summary"]

    # Step 5: DuPont 3-factor analysis (2 standard metrics + summary + decomposition)
    dupont_res = analyze_dupont(
        fin_df,
        ratios_df=ratios_core,
        validation_issues=validation.issues,
        apply_unit_multiplier=False,
        target_years=years_tuple,
    )
    dupont_ratios = dupont_res["ratios"]
    dupont_summary = dupont_res["summary"]
    dupont_decomp = dupont_res["decomposition"]

    # Step 6: Horizontal & Vertical analysis
    horizontal_df = run_horizontal_analysis(
        fin_df,
        base_year=base_year,
        analysis_years=years_tuple,
        include_base_year_row=True,
        fx_rates=fx_rates_to_vnd,
    )
    vertical_df = run_vertical_analysis(
        fin_df,
        analysis_years=years_tuple,
    )
    vertical_comp_df = check_common_size_composition(
        fin_df,
        analysis_years=years_tuple,
    )

    # Step 7: Combine into unified 15-column Ratio_Results and assert no duplicate keys
    frames_to_concat = [
        df for df in (ratios_core, cf_ratios, dupont_ratios, horizontal_df, vertical_df)
        if df is not None and not df.empty
    ]
    if frames_to_concat:
        ratio_results_raw = pd.concat(frames_to_concat, ignore_index=True)
        ratio_results_raw = ratio_results_raw.reindex(columns=RATIO_RESULTS_COLUMNS)
    else:
        ratio_results_raw = pd.DataFrame(columns=RATIO_RESULTS_COLUMNS)

    _check_duplicate_ratio_keys(ratio_results_raw)

    # Sort deterministically for reproducible runs
    if not ratio_results_raw.empty:
        ratio_results_raw = ratio_results_raw.sort_values(
            by=["company_id", "year", "metric"], kind="mergesort"
        ).reset_index(drop=True)

    # Step 8: Industry / peer benchmark (never mix simulated data into real benchmark)
    is_standard_group5 = (
        not is_sim_dataset
        and set(peers_tuple) == set(DEFAULT_GROUP_5_TICKERS)
        and target_upper in DEFAULT_GROUP_5_TICKERS
    )
    if is_standard_group5:
        bench_bundle = run_group5_vs_group4_benchmark(
            ratio_results_raw,
            target_company=target_upper,
            peer_tickers=peers_tuple,
            financials_df=fin_df,
        )
        ratio_results_df = bench_bundle["ratio_results_5dn"]
        benchmark_df = bench_bundle["benchmark_combined"]
        metadata["benchmark_mode"] = "group5_vs_group4"
    else:
        ratio_results_df, benchmark_df = run_industry_benchmark(
            ratio_results_raw,
            peer_set_id=peer_set_id,
            peer_companies=peers_tuple,
            inclusive=True,
            financials_df=fin_df,
        )
        metadata["benchmark_mode"] = "simulated_peer_set" if is_sim_dataset else "single_peer_set"

    if not ratio_results_df.empty:
        ratio_results_df = ratio_results_df.sort_values(
            by=["company_id", "year", "metric"], kind="mergesort"
        ).reset_index(drop=True)
    if not benchmark_df.empty:
        benchmark_df = benchmark_df.sort_values(
            by=["year", "peer_set_id", "metric", "industry_icb_l3"], kind="mergesort", na_position="last"
        ).reset_index(drop=True)

    metadata["ratio_result_rows"] = int(len(ratio_results_df))
    metadata["unique_metrics_computed"] = int(ratio_results_df["metric"].nunique()) if not ratio_results_df.empty else 0
    metadata["benchmark_rows"] = int(len(benchmark_df))

    # Step 9: Optional CAPM analysis (kept in separate sheets, never in Ratio_Results)
    capm_result: Optional[CAPMResult] = None
    capm_status = "skipped_disabled"
    capm_note = ""
    if run_capm:
        if not _has_non_blank_market_data(mkt_df):
            capm_status = "skipped_no_data"
            capm_note = "Market_Monthly has no non-blank return/price observations."
        else:
            try:
                capm_result = run_capm_analysis(
                    mkt_df,
                    target_company=target_upper,
                    peer_companies=peers_tuple,
                    peer_set_id=peer_set_id,
                    rf_annual_for_ke=rf_annual_for_ke,
                    erp_annual_for_ke=erp_annual_for_ke,
                    valuation_date=valuation_date,
                )
                capm_status = "completed"
                capm_note = f"CAPM completed with {len(capm_result.capm_input)} clean monthly observation(s)."
            except ModuleNotFoundError as exc:
                capm_status = "skipped_missing_dependency"
                capm_note = str(exc)
            except Exception as exc:
                capm_status = "failed"
                capm_note = f"{type(exc).__name__}: {exc}"

    metadata["capm_status"] = capm_status
    metadata["capm_note"] = capm_note
    metadata["pipeline_status"] = "completed"

    # Step 10: Write output Excel workbook (using cleaned sheets without excluded SIM_* rows)
    _write_output_workbook(
        output_path=output_workbook_path,
        sheets=clean_sheets,
        ratio_results_df=ratio_results_df,
        benchmark_df=benchmark_df,
        cash_flow_summary_df=cf_summary,
        dupont_summary_df=dupont_summary,
        dupont_decomp_df=dupont_decomp,
        vertical_comp_df=vertical_comp_df,
        validation_issues_df=validation.issues_df(),
        metadata=metadata,
        capm_result=capm_result,
    )

    # Step 11: Generate Markdown report from assets/report_template.md
    generate_full_report(
        ratio_results_df=ratio_results_df,
        benchmark_df=benchmark_df,
        financials_df=fin_df,
        market_monthly_df=mkt_df,
        cash_flow_summary_df=cf_summary,
        dupont_summary_df=dupont_summary,
        dupont_decomp_df=dupont_decomp,
        vertical_comp_df=vertical_comp_df,
        validation_result=validation,
        capm_result=capm_result,
        metadata=metadata,
        output_path=report_path,
        template_path=tpl_path,
    )

    # Step 12: Persist execution metadata JSON
    metadata["output_workbook_path"] = str(output_workbook_path)
    metadata["report_path"] = str(report_path)
    metadata["metadata_path"] = str(metadata_path)
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "metadata": metadata,
        "validation": validation,
        "ratio_results": ratio_results_df,
        "industry_benchmark": benchmark_df,
        "cash_flow_summary": cf_summary,
        "dupont_summary": dupont_summary,
        "dupont_decomposition": dupont_decomp,
        "vertical_composition": vertical_comp_df,
        "capm_result": capm_result,
        "output_workbook_path": output_workbook_path,
        "report_path": report_path,
        "validation_log_path": validation_log_path,
        "metadata_path": metadata_path,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the end-to-end IS61A Financial Analysis Skill pipeline."
    )
    parser.add_argument("workbook", help="Path to the input 9-sheet Excel workbook (.xlsx).")
    parser.add_argument(
        "--output-dir",
        default="outputs/analysis_run",
        help="Directory for generated workbook, report, validation log, and metadata (default: outputs/analysis_run).",
    )
    parser.add_argument(
        "--target-company",
        default=DEFAULT_TARGET_COMPANY,
        help=f"Target company ticker (default: {DEFAULT_TARGET_COMPANY}).",
    )
    parser.add_argument(
        "--peers",
        default=None,
        help="Comma-separated peer ticker list (default: GMD,VSC,TMS,PVT,HAH).",
    )
    parser.add_argument(
        "--peer-set-id",
        default=DEFAULT_PEER_SET_ID,
        help=f"Peer set identifier (default: {DEFAULT_PEER_SET_ID}).",
    )
    parser.add_argument(
        "--years",
        default="2021-2025",
        help="Analysis years (e.g. '2021-2025' or '2023,2024,2025'; default: 2021-2025).",
    )
    parser.add_argument(
        "--base-year",
        type=int,
        default=2021,
        help="Base year for horizontal trend index (default: 2021).",
    )
    parser.add_argument(
        "--display-unit",
        default="triệu VND",
        choices=["VND", "triệu VND", "tỷ VND"],
        help="Monetary display unit for Markdown report (default: triệu VND).",
    )
    parser.add_argument(
        "--allow-simulated",
        action="store_true",
        help="Allow SIM_* rows for demo/test runs (excluded by default in real mode).",
    )
    parser.add_argument(
        "--data-mode",
        default="auto",
        choices=["auto", "real", "simulated"],
        help="Dataset label mode: auto-detect synthetic markers (default), real, or simulated.",
    )
    parser.add_argument(
        "--skip-capm",
        action="store_true",
        help="Skip CAPM regression even if Market_Monthly has data.",
    )
    parser.add_argument(
        "--rf-annual",
        type=float,
        default=None,
        help="Annual risk-free rate (decimal) for Ke calculation in CAPM.",
    )
    parser.add_argument(
        "--erp-annual",
        type=float,
        default=None,
        help="Annual equity risk premium (decimal) for Ke calculation in CAPM.",
    )
    parser.add_argument(
        "--valuation-date",
        default="",
        help="Optional valuation date (YYYY-MM-DD) for CAPM Ke metadata.",
    )
    parser.add_argument(
        "--template",
        default=None,
        help="Optional custom report_template.md path.",
    )
    parser.add_argument(
        "--deterministic-timestamp",
        action="store_true",
        help="Use a fixed timestamp label for reproducible output comparison.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_arg_parser()
    try:
        args = parser.parse_args(argv)
        years = _parse_years(args.years)
        peers = _parse_peer_companies(args.peers)
    except (SystemExit, ValueError) as exc:
        if isinstance(exc, SystemExit):
            return int(exc.code) if exc.code is not None else 2
        print(f"ERROR: Invalid argument: {exc}", file=sys.stderr)
        return 2

    input_path = Path(args.workbook)
    if not input_path.is_file():
        print(f"ERROR: Input workbook not found: {input_path}", file=sys.stderr)
        return 2

    try:
        result = run_pipeline(
            workbook_path=input_path,
            output_dir=args.output_dir,
            target_company=args.target_company,
            peer_companies=peers,
            peer_set_id=args.peer_set_id,
            analysis_years=years,
            base_year=args.base_year,
            allow_simulated=args.allow_simulated,
            data_mode=args.data_mode,
            display_unit=args.display_unit,
            rf_annual_for_ke=args.rf_annual,
            erp_annual_for_ke=args.erp_annual,
            valuation_date=args.valuation_date,
            run_capm=not args.skip_capm,
            template_path=args.template,
            include_timestamp=not args.deterministic_timestamp,
        )
    except PipelineError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR: Unexpected failure: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    meta = result["metadata"]
    print(f"OK: Pipeline completed for {meta['target_company']} ({meta['analysis_years']}).")
    print(f"  Workbook : {result['output_workbook_path']}")
    print(f"  Report   : {result['report_path']}")
    print(f"  Log      : {result['validation_log_path']}")
    print(f"  Metadata : {result['metadata_path']}")
    print(
        f"  Stats    : ratios={meta['ratio_result_rows']}, "
        f"unique_metrics={meta['unique_metrics_computed']}, "
        f"benchmarks={meta['benchmark_rows']}, capm={meta['capm_status']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
