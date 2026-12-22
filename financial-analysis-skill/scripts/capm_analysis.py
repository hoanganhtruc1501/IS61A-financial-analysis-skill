"""Phân tích hồi quy CAPM và chi phí vốn chủ sở hữu (CAPM Analysis — IS61A).

Triển khai đúng đặc tả tại:
- references/regression_guidelines.md
- references/data_dictionary.md (sheet Market_Monthly)
- QUY TRÌNH PHÂN CÔNG VÀ TRIỂN KHAI FINANCIAL ANALYSIS SKILL

Đầu vào:
- `market_monthly_df` (pandas.DataFrame từ ValidationResult.sheets["Market_Monthly"] hoặc tương đương).

Đầu ra (tách bảng riêng, tuyệt đối KHÔNG chèn vào Ratio_Results hay 63 mã Formula_Index):
Đối tượng `CAPMResult` gồm đủ 7 bảng chuẩn + nhật ký loại dòng + metadata tái lập:
1. `capm_input`          (CAPM_Input)
2. `capm_descriptive`    (CAPM_Descriptive)
3. `capm_correlation`    (CAPM_Correlation)
4. `capm_regression`     (CAPM_Regression)
5. `capm_diagnostics`    (CAPM_Diagnostics)
6. `capm_comparison`     (CAPM_Comparison)
7. `capm_cost_of_equity` (CAPM_Cost_of_Equity)
+ `exclusion_log`        (CAPM_Exclusion_Log)
+ `model_metadata`       (CAPM_Metadata — gồm F-stat, F-p-value, VIF, phiên bản thư viện, cấu hình)
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import statsmodels
import statsmodels.api as sm
from statsmodels.stats.diagnostic import (
    acorr_breusch_godfrey,
    acorr_ljungbox,
    het_breuschpagan,
)
from statsmodels.stats.stattools import durbin_watson

PERIOD_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
DEFAULT_GROUP_5_TICKERS: Tuple[str, ...] = ("GMD", "VSC", "TMS", "PVT", "HAH")
DEFAULT_PEER_SET_ID = "GROUP_5_LOGISTICS"
EXCLUSIVE_PEER_SET_ID = "GROUP_4_LOGISTICS_EX_TMS"

CAPM_INPUT_COLS = [
    "company_id", "period_month", "stock_return", "market_return",
    "risk_free_rate", "stock_excess", "market_excess", "source",
]
CAPM_DESCRIPTIVE_COLS = [
    "company_id", "variable", "n", "mean", "std", "min", "max", "median",
]
CAPM_CORRELATION_COLS = [
    "company_id", "variable_1", "variable_2", "correlation", "n",
]
CAPM_REGRESSION_COLS = [
    "company_id", "term", "coefficient", "std_error", "t_stat", "p_value",
    "ci_low", "ci_high", "covariance", "r_squared", "adj_r_squared",
    "n_obs", "start_month", "end_month", "status", "warning",
]
CAPM_DIAGNOSTICS_COLS = [
    "company_id", "test", "statistic", "p_value", "lag",
    "null_hypothesis", "conclusion", "status",
]
CAPM_COMPARISON_COLS = [
    "company_id", "beta", "ci_low", "ci_high", "n_obs",
    "peer_set_id", "sample_start", "sample_end", "r_squared", "status",
]
CAPM_KE_COLS = [
    "company_id", "beta", "risk_free_rate_annual", "equity_risk_premium_annual",
    "cost_of_equity", "valuation_date", "source", "status", "warning",
]
CAPM_EXCLUSION_COLS = [
    "company_id", "period_month", "reason", "raw_detail",
]
CAPM_METADATA_COLS = [
    "company_id", "n_before_filter", "n_after_filter", "start_month", "end_month",
    "f_stat", "f_pvalue", "vif", "selected_covariance", "rf_conversion",
    "hac_maxlags", "alpha_sig", "status", "warning",
]


@dataclass
class CAPMResult:
    """Đóng gói toàn bộ 7 bảng chuẩn CAPM, nhật ký loại dòng và metadata tái lập."""

    capm_input: pd.DataFrame
    capm_descriptive: pd.DataFrame
    capm_correlation: pd.DataFrame
    capm_regression: pd.DataFrame
    capm_diagnostics: pd.DataFrame
    capm_comparison: pd.DataFrame
    capm_cost_of_equity: pd.DataFrame
    exclusion_log: pd.DataFrame
    model_metadata: pd.DataFrame
    config: Dict[str, Any] = field(default_factory=dict)
    comparison_summary: Dict[str, Any] = field(default_factory=dict)

    def to_sheet_dict(self) -> Dict[str, pd.DataFrame]:
        return {
            "CAPM_Input": self.capm_input,
            "CAPM_Descriptive": self.capm_descriptive,
            "CAPM_Correlation": self.capm_correlation,
            "CAPM_Regression": self.capm_regression,
            "CAPM_Diagnostics": self.capm_diagnostics,
            "CAPM_Comparison": self.capm_comparison,
            "CAPM_Cost_of_Equity": self.capm_cost_of_equity,
            "CAPM_Exclusion_Log": self.exclusion_log,
            "CAPM_Metadata": self.model_metadata,
        }

    def export_to_excel(self, output_path: str | Path) -> Path:
        """Xuất toàn bộ các bảng kết quả CAPM ra file Excel riêng (không sửa workbook nguồn)."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            for sheet_name, df in self.to_sheet_dict().items():
                df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
        return out


def _is_blank(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    try:
        if pd.isna(val):
            return True
    except (TypeError, ValueError):
        pass
    if isinstance(val, str) and val.strip() == "":
        return True
    return False


def _parse_rate_or_number(val: Any, *, allow_percent_str: bool = True) -> Tuple[Optional[float], str]:
    """Đọc số thực hoặc chuỗi phần trăm ('5%' -> 0.05) mà không chia 100 hai lần."""
    if _is_blank(val):
        return None, "missing_input"
    if isinstance(val, bool):
        return None, "invalid_input"
    if isinstance(val, (int, float, np.number)):
        fval = float(val)
        return (fval, "ok") if math.isfinite(fval) else (None, "invalid_input")
    if isinstance(val, str):
        s = val.strip().replace(",", "")
        is_pct = False
        if allow_percent_str and s.endswith("%"):
            is_pct = True
            s = s[:-1].strip()
        try:
            fval = float(s)
        except ValueError:
            return None, "invalid_input"
        if not math.isfinite(fval):
            return None, "invalid_input"
        return (fval / 100.0 if is_pct else fval), "ok"
    return None, "invalid_input"


def _prev_calendar_month(ym: str) -> Optional[str]:
    m = PERIOD_MONTH_RE.match(ym)
    if not m:
        return None
    y, mo = int(m.group(1)), int(m.group(2))
    if mo == 1:
        return f"{y - 1:04d}-12"
    return f"{y:04d}-{mo - 1:02d}"


def _quantile_linear(values: Sequence[float], q: float) -> float:
    s = sorted(float(v) for v in values)
    n = len(s)
    if n == 1:
        return s[0]
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    return s[lo] + (pos - lo) * (s[hi] - s[lo])


def convert_annual_rf_to_monthly(
    rf_annual: float,
    *,
    method: str = "effective",
) -> Tuple[Optional[float], str]:
    """Chuyển đổi lãi suất phi rủi ro năm (thập phân) sang tháng.
    - 'effective' (mặc định): (1 + rf_annual)^(1/12) - 1 (yêu cầu 1 + rf_annual > 0).
    - 'nominal': rf_annual / 12.
    Giữ lãi suất âm nếu hợp lệ theo quy ước, không tự gán 0.
    """
    if method == "effective":
        if 1.0 + rf_annual <= 0:
            return None, "invalid_input"
        return (1.0 + rf_annual) ** (1.0 / 12.0) - 1.0, "ok"
    if method == "nominal":
        return rf_annual / 12.0, "ok"
    raise ValueError(f"rf_conversion không hợp lệ: {method!r}. Chỉ nhận 'effective' hoặc 'nominal'.")


def preprocess_market_monthly(
    market_monthly_df: pd.DataFrame,
    *,
    rf_conversion: str = "effective",
    anchor_month: str = "2020-12",
    start_month: str = "2021-01",
    end_month: str = "2025-12",
    recompute_return_from_price: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
    """Tiền xử lý bảng `Market_Monthly` theo đúng Mục 3 của `regression_guidelines.md`.

    Quy tắc:
    1. Sắp xếp theo (company_id, period_month); chặn trùng khóa, tháng sai định dạng, giá <= 0.
    2. Tính lợi suất đơn `Ri_t = P_t / P_(t-1) - 1` CHỈ khi tháng liền trước `t-1` tồn tại và hợp lệ;
       không forward-fill qua tháng thiếu.
    3. Loại mốc `anchor_month` (`2020-12`) khỏi mẫu hồi quy (chỉ dùng làm giá mốc tính `2021-01`).
    4. Quy đổi `risk_free_rate_annual` sang `risk_free_rate` theo một phương pháp duy nhất.
    5. Kiểm tra xung đột `market_return` / `risk_free_rate` giữa các mã trong cùng một tháng.
    6. Ghép nội (inner join) các tháng đủ cả 3 tỷ suất hợp lệ, ghi nhật ký toàn bộ dòng bị loại.
    """
    exclusions: List[Dict[str, Any]] = []
    global_warnings: List[str] = []

    if market_monthly_df is None or market_monthly_df.empty:
        return pd.DataFrame(columns=CAPM_INPUT_COLS), pd.DataFrame(columns=CAPM_EXCLUSION_COLS), global_warnings

    df = market_monthly_df.copy()
    valid_records: List[Dict[str, Any]] = []
    seen_keys: set = set()

    # Bước 1: Kiểm tra khóa, định dạng tháng, trùng khóa và parse số liệu
    for idx, row in df.iterrows():
        cid = "" if _is_blank(row.get("company_id")) else str(row["company_id"]).strip().upper()
        pm = "" if _is_blank(row.get("period_month")) else str(row["period_month"]).strip()

        if not cid or not pm:
            exclusions.append({
                "company_id": cid or f"row_{idx+2}",
                "period_month": pm or "NA",
                "reason": "missing_key",
                "raw_detail": "Thiếu company_id hoặc period_month",
            })
            continue

        if not PERIOD_MONTH_RE.match(pm):
            exclusions.append({
                "company_id": cid,
                "period_month": pm,
                "reason": "invalid_period_month",
                "raw_detail": f"period_month sai định dạng YYYY-MM: {pm!r}",
            })
            continue

        if (cid, pm) in seen_keys:
            exclusions.append({
                "company_id": cid,
                "period_month": pm,
                "reason": "duplicate_key",
                "raw_detail": f"Trùng khóa ({cid}, {pm}); loại bản ghi lặp",
            })
            continue
        seen_keys.add((cid, pm))

        adj_val, adj_st = _parse_rate_or_number(row.get("adjusted_close"), allow_percent_str=False)
        if adj_st == "ok" and adj_val is not None and adj_val <= 0:
            adj_val, adj_st = None, "invalid_input"

        sr_val, sr_st = _parse_rate_or_number(row.get("stock_return"), allow_percent_str=True)
        mr_val, mr_st = _parse_rate_or_number(row.get("market_return"), allow_percent_str=True)
        rfa_val, rfa_st = _parse_rate_or_number(row.get("risk_free_rate_annual"), allow_percent_str=True)
        rf_val, rf_st = _parse_rate_or_number(row.get("risk_free_rate"), allow_percent_str=True)

        # Nếu thiếu rf tháng nhưng có rf năm hợp lệ -> chuyển đổi theo phương pháp đã chốt
        if rf_st == "missing_input" and rfa_st == "ok" and rfa_val is not None:
            rf_conv, conv_st = convert_annual_rf_to_monthly(rfa_val, method=rf_conversion)
            rf_val, rf_st = rf_conv, conv_st

        src = "" if _is_blank(row.get("source")) else str(row["source"]).strip()
        mkt_id = "" if _is_blank(row.get("market_index_id")) else str(row["market_index_id"]).strip()

        valid_records.append({
            "company_id": cid,
            "period_month": pm,
            "adjusted_close": adj_val,
            "adj_status": adj_st,
            "stock_return_raw": sr_val,
            "sr_status": sr_st,
            "market_index_id": mkt_id,
            "market_return": mr_val,
            "mr_status": mr_st,
            "risk_free_rate_annual": rfa_val,
            "risk_free_rate": rf_val,
            "rf_status": rf_st,
            "source": src,
        })

    if not valid_records:
        return pd.DataFrame(columns=CAPM_INPUT_COLS), pd.DataFrame(exclusions, columns=CAPM_EXCLUSION_COLS), global_warnings

    clean_df = pd.DataFrame(valid_records).sort_values(["company_id", "period_month"]).reset_index(drop=True)

    # Kiểm tra xung đột market_return / risk_free_rate giữa các DN trong cùng một tháng
    for pm, grp in clean_df.groupby("period_month"):
        mrs = [v for v in grp["market_return"].dropna().unique()]
        if len(mrs) > 1 and (max(mrs) - min(mrs)) > 1e-6:
            global_warnings.append(f"Tháng {pm}: xung đột market_return giữa các mã ({min(mrs):.6f} vs {max(mrs):.6f})")
        rfs = [v for v in grp["risk_free_rate"].dropna().unique()]
        if len(rfs) > 1 and (max(rfs) - min(rfs)) > 1e-6:
            global_warnings.append(f"Tháng {pm}: xung đột risk_free_rate giữa các mã ({min(rfs):.6f} vs {max(rfs):.6f})")
        idxs = [x for x in grp["market_index_id"].unique() if x]
        if len(idxs) > 1:
            global_warnings.append(f"Tháng {pm}: sử dụng nhiều market_index_id khác nhau ({idxs})")

    # Bước 2: Tính lợi suất đơn từ giá liền tháng, loại anchor_month và inner join đủ 3 tỷ suất
    input_rows: List[Dict[str, Any]] = []

    for cid, grp in clean_df.groupby("company_id", sort=True):
        price_by_month = {
            str(r["period_month"]): (r["adjusted_close"], r["adj_status"])
            for _, r in grp.iterrows()
        }

        for _, r in grp.iterrows():
            pm = str(r["period_month"])

            # Loại tháng mốc (ví dụ 2020-12) hoặc ngoài cửa sổ phân tích
            if pm == anchor_month:
                exclusions.append({
                    "company_id": cid,
                    "period_month": pm,
                    "reason": "anchor_month_excluded",
                    "raw_detail": "Tháng mốc tính lợi suất kỳ đầu, không đưa vào mẫu hồi quy",
                })
                continue

            if pm < start_month or pm > end_month:
                exclusions.append({
                    "company_id": cid,
                    "period_month": pm,
                    "reason": "out_of_sample_window",
                    "raw_detail": f"Ngoài phạm vi {start_month}..{end_month}",
                })
                continue

            # Xác định stock_return (ưu tiên tính lại từ giá liền tháng nếu có theo mục 2 & 3)
            sr_final: Optional[float] = None
            sr_err_reason: Optional[str] = None
            prev_pm = _prev_calendar_month(pm)

            p_curr, p_curr_st = price_by_month.get(pm, (None, "missing_input"))
            p_prev, p_prev_st = price_by_month.get(prev_pm, (None, "missing_input")) if prev_pm else (None, "missing_input")

            if recompute_return_from_price and p_curr_st == "ok" and p_prev_st == "ok" and p_curr is not None and p_prev is not None:
                sr_final = (p_curr / p_prev) - 1.0
                if r["sr_status"] == "ok" and r["stock_return_raw"] is not None:
                    if abs(sr_final - float(r["stock_return_raw"])) > 1e-4:
                        global_warnings.append(
                            f"{cid} {pm}: lợi suất tính lại từ adjusted_close ({sr_final:.6f}) khác stock_return gốc ({float(r['stock_return_raw']):.6f})"
                        )
            elif r["sr_status"] == "ok" and r["stock_return_raw"] is not None:
                # Chỉ chấp nhận stock_return có sẵn nếu không bị lỗi giá <= 0 ở chính tháng đó
                if p_curr_st == "invalid_input":
                    sr_err_reason = "invalid_adjusted_close"
                else:
                    sr_final = float(r["stock_return_raw"])
            else:
                if p_curr_st == "invalid_input" or p_prev_st == "invalid_input":
                    sr_err_reason = "invalid_adjusted_close"
                elif r["sr_status"] == "invalid_input":
                    sr_err_reason = "invalid_stock_return"
                else:
                    sr_err_reason = "missing_stock_return_or_prev_month_price"

            if sr_final is None or not math.isfinite(sr_final):
                exclusions.append({
                    "company_id": cid,
                    "period_month": pm,
                    "reason": sr_err_reason or "missing_stock_return",
                    "raw_detail": f"Không có lợi suất cổ phiếu hợp lệ (prev_month={prev_pm})",
                })
                continue

            mr_val = r["market_return"]
            rf_val = r["risk_free_rate"]
            if r["mr_status"] != "ok" or mr_val is None or not math.isfinite(float(mr_val)):
                exclusions.append({
                    "company_id": cid,
                    "period_month": pm,
                    "reason": "missing_or_invalid_market_return",
                    "raw_detail": f"mr_status={r['mr_status']}",
                })
                continue

            if r["rf_status"] != "ok" or rf_val is None or not math.isfinite(float(rf_val)):
                exclusions.append({
                    "company_id": cid,
                    "period_month": pm,
                    "reason": "missing_or_invalid_risk_free_rate",
                    "raw_detail": f"rf_status={r['rf_status']}",
                })
                continue

            mr_f = float(mr_val)
            rf_f = float(rf_val)
            input_rows.append({
                "company_id": cid,
                "period_month": pm,
                "stock_return": sr_final,
                "market_return": mr_f,
                "risk_free_rate": rf_f,
                "stock_excess": sr_final - rf_f,
                "market_excess": mr_f - rf_f,
                "source": r["source"],
            })

    df_input = pd.DataFrame(input_rows, columns=CAPM_INPUT_COLS)
    df_excl = pd.DataFrame(exclusions, columns=CAPM_EXCLUSION_COLS)
    return df_input, df_excl, global_warnings


def _fit_single_company_capm(
    cid: str,
    df_c: pd.DataFrame,
    *,
    min_obs: int = 36,
    alpha_sig: float = 0.05,
    hac_maxlags: int = 3,
    n_before: int = 0,
    rf_conversion: str = "effective",
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any], Optional[Dict[str, Any]]]:
    """Ước lượng OLS có intercept, chạy kiểm định giả định và chọn covariance vững cho 1 công ty."""
    n = len(df_c)
    start_m = str(df_c["period_month"].min()) if n > 0 else ""
    end_m = str(df_c["period_month"].max()) if n > 0 else ""

    def _na_rows(status: str, warning: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any], None]:
        reg_rows = [
            {
                "company_id": cid, "term": term, "coefficient": np.nan, "std_error": np.nan,
                "t_stat": np.nan, "p_value": np.nan, "ci_low": np.nan, "ci_high": np.nan,
                "covariance": "OLS", "r_squared": np.nan, "adj_r_squared": np.nan,
                "n_obs": n, "start_month": start_m, "end_month": end_m,
                "status": status, "warning": warning,
            }
            for term in ("alpha", "beta")
        ]
        diag_rows = [
            {
                "company_id": cid, "test": "Model_Estimation", "statistic": np.nan,
                "p_value": np.nan, "lag": pd.NA, "null_hypothesis": "N/A",
                "conclusion": warning, "status": status,
            }
        ]
        meta = {
            "company_id": cid, "n_before_filter": n_before, "n_after_filter": n,
            "start_month": start_m, "end_month": end_m, "f_stat": np.nan, "f_pvalue": np.nan,
            "vif": np.nan, "selected_covariance": "", "rf_conversion": rf_conversion,
            "hac_maxlags": hac_maxlags, "alpha_sig": alpha_sig, "status": status, "warning": warning,
        }
        return reg_rows, diag_rows, meta, None

    if n < min_obs:
        return _na_rows("missing_input", f"Không đủ cỡ mẫu tối thiểu (n={n} < {min_obs})")

    y = df_c["stock_excess"].astype(float).to_numpy()
    x = df_c["market_excess"].astype(float).to_numpy()

    if np.var(x, ddof=1) == 0.0 or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        return _na_rows("invalid_input", "Biến thị trường (market_excess) không có phương sai hoặc dữ liệu không hữu hạn")

    X = sm.add_constant(pd.Series(x, name="market_excess"), has_constant="add")
    if np.linalg.matrix_rank(X.to_numpy()) < 2:
        return _na_rows("invalid_input", "Ma trận thiết kế không đủ hạng (rank < 2)")

    ols_fit = sm.OLS(pd.Series(y, name="stock_excess"), X).fit()

    # 1. Chạy các kiểm định giả định
    diag_rows: List[Dict[str, Any]] = []
    warns: List[str] = []
    if n < 60:
        warns.append(f"Cỡ mẫu đạt ngưỡng tối thiểu nhưng nhỏ hơn 60 tháng ưu tiên (n={n})")

    # VIF (quy ước bằng 1 cho mô hình hồi quy đơn 1 biến độc lập)
    diag_rows.append({
        "company_id": cid, "test": "VIF", "statistic": 1.0, "p_value": np.nan,
        "lag": pd.NA, "null_hypothesis": "Mô hình CAPM đơn biến (1 biến giải thích)",
        "conclusion": "VIF = 1.0 theo quy ước; không phát sinh đa cộng tuyến giữa nhiều biến độc lập",
        "status": "ok",
    })

    # F-test chung
    f_stat = float(ols_fit.fvalue) if np.isfinite(ols_fit.fvalue) else np.nan
    f_pval = float(ols_fit.f_pvalue) if np.isfinite(ols_fit.f_pvalue) else np.nan
    diag_rows.append({
        "company_id": cid, "test": "F-test", "statistic": f_stat, "p_value": f_pval,
        "lag": pd.NA, "null_hypothesis": "H0: beta = 0 (mô hình không có ý nghĩa chung)",
        "conclusion": (
            f"Bác bỏ H0 ở mức {alpha_sig:.0%} (p < {alpha_sig})"
            if (np.isfinite(f_pval) and f_pval < alpha_sig)
            else f"Không đủ bằng chứng bác bỏ H0 ở mức {alpha_sig:.0%}"
        ),
        "status": "ok" if np.isfinite(f_pval) else "invalid_input",
    })

    # Breusch–Pagan (phương sai sai số thay đổi)
    het_detected = False
    try:
        bp_lm, bp_pval, _, _ = het_breuschpagan(ols_fit.resid, ols_fit.model.exog)
        if not (math.isfinite(float(bp_lm)) and math.isfinite(float(bp_pval))):
            raise ValueError("Non-finite BP result")
        bp_lm, bp_pval = float(bp_lm), float(bp_pval)
        het_detected = bp_pval < alpha_sig
        bp_concl = (
            f"Bác bỏ H0 ở mức {alpha_sig:.0%}: có dấu hiệu phương sai sai số thay đổi"
            if het_detected
            else f"Không đủ bằng chứng bác bỏ H0 ở mức {alpha_sig:.0%}: chưa thấy phương sai thay đổi"
        )
        diag_rows.append({
            "company_id": cid, "test": "Breusch-Pagan", "statistic": bp_lm,
            "p_value": bp_pval, "lag": pd.NA, "null_hypothesis": "H0: Phương sai sai số không đổi (Homoskedasticity)",
            "conclusion": bp_concl, "status": "ok",
        })
    except Exception as exc:
        diag_rows.append({
            "company_id": cid, "test": "Breusch-Pagan", "statistic": np.nan,
            "p_value": np.nan, "lag": pd.NA, "null_hypothesis": "H0: Phương sai sai số không đổi",
            "conclusion": f"Không thực hiện được kiểm định: {exc}", "status": "invalid_input",
        })

    # Breusch–Godfrey lag 1 (tự tương quan)
    ac_detected = False
    try:
        bg_lm, bg_pval, _, _ = acorr_breusch_godfrey(ols_fit, nlags=1)
        if not (math.isfinite(float(bg_lm)) and math.isfinite(float(bg_pval))):
            raise ValueError("Non-finite BG result")
        bg_lm, bg_pval = float(bg_lm), float(bg_pval)
        ac_detected = bg_pval < alpha_sig
        bg_concl = (
            f"Bác bỏ H0 ở mức {alpha_sig:.0%}: có dấu hiệu tự tương quan bậc 1"
            if ac_detected
            else f"Không đủ bằng chứng bác bỏ H0 ở mức {alpha_sig:.0%}: chưa thấy tự tương quan bậc 1"
        )
        diag_rows.append({
            "company_id": cid, "test": "Breusch-Godfrey", "statistic": bg_lm,
            "p_value": bg_pval, "lag": 1, "null_hypothesis": "H0: Không có tự tương quan đến bậc 1",
            "conclusion": bg_concl, "status": "ok",
        })
    except Exception as exc:
        diag_rows.append({
            "company_id": cid, "test": "Breusch-Godfrey", "statistic": np.nan,
            "p_value": np.nan, "lag": 1, "null_hypothesis": "H0: Không có tự tương quan đến bậc 1",
            "conclusion": f"Không thực hiện được kiểm định: {exc}", "status": "invalid_input",
        })

    # Ljung-Box lag 1 (thông tin bổ sung)
    try:
        lb_df = acorr_ljungbox(ols_fit.resid, lags=[1], return_df=True)
        lb_stat = float(lb_df["lb_stat"].iloc[0])
        lb_pval = float(lb_df["lb_pvalue"].iloc[0])
        diag_rows.append({
            "company_id": cid, "test": "Ljung-Box", "statistic": lb_stat,
            "p_value": lb_pval, "lag": 1, "null_hypothesis": "H0: Không có tự tương quan bậc 1 (bổ sung)",
            "conclusion": (
                f"p = {lb_pval:.4f} < {alpha_sig} (có dấu hiệu tự tương quan)"
                if lb_pval < alpha_sig else f"p = {lb_pval:.4f} >= {alpha_sig}"
            ),
            "status": "ok",
        })
    except Exception as exc:
        diag_rows.append({
            "company_id": cid, "test": "Ljung-Box", "statistic": np.nan,
            "p_value": np.nan, "lag": 1, "null_hypothesis": "H0: Không có tự tương quan bậc 1 (bổ sung)",
            "conclusion": f"Không thực hiện được kiểm định: {exc}", "status": "invalid_input",
        })

    # Durbin–Watson (chỉ là thông tin bổ sung)
    try:
        dw_stat = float(durbin_watson(ols_fit.resid))
        diag_rows.append({
            "company_id": cid, "test": "Durbin-Watson", "statistic": dw_stat,
            "p_value": np.nan, "lag": 1, "null_hypothesis": "Thông tin bổ sung (DW ≈ 2 gợi ý không tự tương quan bậc 1)",
            "conclusion": f"DW = {dw_stat:.4f} (thông tin bổ sung)", "status": "ok",
        })
    except Exception as exc:
        diag_rows.append({
            "company_id": cid, "test": "Durbin-Watson", "statistic": np.nan,
            "p_value": np.nan, "lag": 1, "null_hypothesis": "Thông tin bổ sung",
            "conclusion": f"Không tính được DW: {exc}", "status": "invalid_input",
        })

    # 2. Luôn xuất OLS gốc; bổ sung HC3 hoặc HAC/Newey-West nếu phát hiện vi phạm giả định (không pha trộn SE)
    fits_to_report: List[Tuple[str, Any]] = [("OLS", ols_fit)]
    selected_cov = "OLS"
    if ac_detected:
        hac_name = f"HAC_NW_lag{hac_maxlags}"
        hac_fit = ols_fit.get_robustcov_results(cov_type="HAC", maxlags=hac_maxlags)
        fits_to_report.append((hac_name, hac_fit))
        selected_cov = hac_name
        warns.append(f"Phát hiện tự tương quan (BG p < {alpha_sig}); báo thêm sai số chuẩn {hac_name}")
    elif het_detected:
        hc3_fit = ols_fit.get_robustcov_results(cov_type="HC3")
        fits_to_report.append(("HC3", hc3_fit))
        selected_cov = "HC3"
        warns.append(f"Phát hiện phương sai thay đổi (BP p < {alpha_sig}); báo thêm sai số chuẩn HC3")

    warn_str = "; ".join(warns)
    reg_rows: List[Dict[str, Any]] = []
    primary_beta_info: Optional[Dict[str, Any]] = None

    for cov_label, fit_obj in fits_to_report:
        params = np.asarray(fit_obj.params, dtype=float)
        bse = np.asarray(fit_obj.bse, dtype=float)
        tvals = np.asarray(fit_obj.tvalues, dtype=float)
        pvals = np.asarray(fit_obj.pvalues, dtype=float)
        ci = np.asarray(fit_obj.conf_int(alpha=alpha_sig), dtype=float)

        for idx_term, term_name in enumerate(("alpha", "beta")):
            reg_rows.append({
                "company_id": cid,
                "term": term_name,
                "coefficient": float(params[idx_term]),
                "std_error": float(bse[idx_term]),
                "t_stat": float(tvals[idx_term]),
                "p_value": float(pvals[idx_term]),
                "ci_low": float(ci[idx_term, 0]),
                "ci_high": float(ci[idx_term, 1]),
                "covariance": cov_label,
                "r_squared": float(ols_fit.rsquared),
                "adj_r_squared": float(ols_fit.rsquared_adj),
                "n_obs": int(n),
                "start_month": start_m,
                "end_month": end_m,
                "status": "ok",
                "warning": warn_str,
            })

        if cov_label == selected_cov:
            primary_beta_info = {
                "beta": float(params[1]),
                "ci_low": float(ci[1, 0]),
                "ci_high": float(ci[1, 1]),
                "r_squared": float(ols_fit.rsquared),
                "n_obs": int(n),
                "start_month": start_m,
                "end_month": end_m,
                "covariance": cov_label,
            }

    meta = {
        "company_id": cid,
        "n_before_filter": int(n_before),
        "n_after_filter": int(n),
        "start_month": start_m,
        "end_month": end_m,
        "f_stat": f_stat,
        "f_pvalue": f_pval,
        "vif": 1.0,
        "selected_covariance": selected_cov,
        "rf_conversion": rf_conversion,
        "hac_maxlags": hac_maxlags,
        "alpha_sig": alpha_sig,
        "status": "ok",
        "warning": warn_str,
    }
    return reg_rows, diag_rows, meta, primary_beta_info


def compute_cost_of_equity(
    beta_by_company: Dict[str, Tuple[Optional[float], str]],
    *,
    rf_annual: Optional[float] = None,
    erp_annual: Optional[float] = None,
    expected_market_return_annual: Optional[float] = None,
    capm_input_df: Optional[pd.DataFrame] = None,
    erp_method: str = "explicit",
    valuation_date: str = "",
    source: str = "",
) -> pd.DataFrame:
    """Tính chi phí vốn chủ sở hữu theo năm: `Ke = Rf_annual + beta * ERP_annual`.

    Quy tắc bắt buộc (regression_guidelines.md Mục 6):
    - Không nhân beta với 12; không tự động cộng alpha vào Ke.
    - Nếu truyền `expected_market_return_annual` và `rf_annual` cùng cơ sở năm: `ERP_annual = E(Rm) - Rf`.
    - Chỉ tính ERP lịch sử (`12 * mean(market_excess)`) khi truyền rõ `erp_method="historical_arithmetic"`.
    - Nếu thiếu `rf_annual` hoặc `erp_annual` hợp lệ -> `cost_of_equity = NaN` (`missing_input`), không thay bằng tỷ lệ ngành.
    """
    rows: List[Dict[str, Any]] = []

    rf_val, rf_st = _parse_rate_or_number(rf_annual, allow_percent_str=True)
    erp_val, erp_st = _parse_rate_or_number(erp_annual, allow_percent_str=True)
    erm_val, erm_st = _parse_rate_or_number(expected_market_return_annual, allow_percent_str=True)

    erp_note = ""
    if erp_st == "missing_input" and erm_st == "ok" and rf_st == "ok" and erm_val is not None and rf_val is not None:
        erp_val = erm_val - rf_val
        erp_st = "ok"
        erp_note = "ERP_annual = E(Rm)_annual - Rf_annual"

    for cid, (beta_val, beta_st) in sorted(beta_by_company.items()):
        c_erp = erp_val
        c_erp_st = erp_st
        c_note = erp_note

        if c_erp_st == "missing_input" and erp_method == "historical_arithmetic" and capm_input_df is not None:
            sub = capm_input_df[capm_input_df["company_id"] == cid]
            if not sub.empty and sub["market_excess"].notna().any():
                c_erp = 12.0 * float(sub["market_excess"].mean())
                c_erp_st = "ok"
                c_note = "ERP_annual = 12 * mean(market_excess) (ước lượng lịch sử số học, không phải dự báo chắc chắn)"

        if beta_st != "ok" or beta_val is None or not math.isfinite(beta_val):
            rows.append({
                "company_id": cid, "beta": np.nan,
                "risk_free_rate_annual": np.nan if rf_val is None else rf_val,
                "equity_risk_premium_annual": np.nan if c_erp is None else c_erp,
                "cost_of_equity": np.nan, "valuation_date": valuation_date,
                "source": source, "status": beta_st if beta_st != "ok" else "missing_input",
                "warning": f"Không tính được Ke do beta không hợp lệ ({beta_st})",
            })
            continue

        if rf_st == "missing_input" or c_erp_st == "missing_input":
            miss = []
            if rf_st == "missing_input":
                miss.append("risk_free_rate_annual")
            if c_erp_st == "missing_input":
                miss.append("equity_risk_premium_annual")
            rows.append({
                "company_id": cid, "beta": beta_val,
                "risk_free_rate_annual": np.nan if rf_val is None else rf_val,
                "equity_risk_premium_annual": np.nan if c_erp is None else c_erp,
                "cost_of_equity": np.nan, "valuation_date": valuation_date,
                "source": source, "status": "missing_input",
                "warning": f"Thiếu đầu vào bắt buộc cho Ke: {', '.join(miss)} (không tự thay bằng tỷ lệ ngành)",
            })
            continue

        if rf_st == "invalid_input" or c_erp_st == "invalid_input" or rf_val is None or c_erp is None:
            rows.append({
                "company_id": cid, "beta": beta_val,
                "risk_free_rate_annual": np.nan, "equity_risk_premium_annual": np.nan,
                "cost_of_equity": np.nan, "valuation_date": valuation_date,
                "source": source, "status": "invalid_input",
                "warning": "Rf_annual hoặc ERP_annual không hợp lệ",
            })
            continue

        ke = rf_val + beta_val * c_erp
        rows.append({
            "company_id": cid, "beta": beta_val,
            "risk_free_rate_annual": rf_val,
            "equity_risk_premium_annual": c_erp,
            "cost_of_equity": ke,
            "valuation_date": valuation_date,
            "source": source,
            "status": "ok",
            "warning": c_note,
        })

    return pd.DataFrame(rows, columns=CAPM_KE_COLS)


def run_capm_analysis(
    market_monthly_df: pd.DataFrame,
    *,
    target_company: str = "TMS",
    peer_companies: Optional[Sequence[str]] = None,
    peer_set_id: str = DEFAULT_PEER_SET_ID,
    rf_conversion: str = "effective",
    anchor_month: str = "2020-12",
    start_month: str = "2021-01",
    end_month: str = "2025-12",
    min_obs: int = 36,
    alpha_sig: float = 0.05,
    hac_maxlags: int = 3,
    recompute_return_from_price: bool = True,
    rf_annual_for_ke: Optional[float] = None,
    erp_annual_for_ke: Optional[float] = None,
    expected_market_return_annual: Optional[float] = None,
    erp_method: str = "explicit",
    valuation_date: str = "",
    ke_source: str = "",
) -> CAPMResult:
    """Chạy trọn bộ quy trình CAPM (tiền xử lý -> mô tả -> tương quan -> OLS & kiểm định
    -> so sánh beta trên tập tháng chung -> chi phí vốn Ke).
    """
    df_input, df_excl, global_warnings = preprocess_market_monthly(
        market_monthly_df,
        rf_conversion=rf_conversion,
        anchor_month=anchor_month,
        start_month=start_month,
        end_month=end_month,
        recompute_return_from_price=recompute_return_from_price,
    )

    # Đếm số dòng gốc trước lọc theo company_id (không tính anchor_month)
    n_before_map: Dict[str, int] = {}
    all_companies: List[str] = []
    if market_monthly_df is not None and not market_monthly_df.empty and "company_id" in market_monthly_df.columns:
        tmp = market_monthly_df.copy()
        tmp["_cid"] = tmp["company_id"].apply(lambda x: "" if _is_blank(x) else str(x).strip().upper())
        tmp["_pm"] = tmp["period_month"].apply(lambda x: "" if _is_blank(x) else str(x).strip())
        for cid, grp in tmp[tmp["_cid"] != ""].groupby("_cid", sort=True):
            all_companies.append(str(cid))
            n_before_map[str(cid)] = int((grp["_pm"] != anchor_month).sum())

    desc_rows: List[Dict[str, Any]] = []
    corr_rows: List[Dict[str, Any]] = []
    reg_rows: List[Dict[str, Any]] = []
    diag_rows: List[Dict[str, Any]] = []
    meta_rows: List[Dict[str, Any]] = []
    beta_for_ke: Dict[str, Tuple[Optional[float], str]] = {}

    desc_vars = ["stock_return", "market_return", "risk_free_rate", "stock_excess", "market_excess"]

    for cid in all_companies:
        df_c = df_input[df_input["company_id"] == cid].sort_values("period_month").reset_index(drop=True)
        n_c = len(df_c)

        # Thống kê mô tả trước hồi quy
        if n_c > 0:
            for v in desc_vars:
                s = df_c[v].astype(float)
                desc_rows.append({
                    "company_id": cid, "variable": v, "n": int(s.count()),
                    "mean": float(s.mean()), "std": float(s.std(ddof=1)) if n_c > 1 else np.nan,
                    "min": float(s.min()), "max": float(s.max()), "median": float(s.median()),
                })

            # Ma trận tương quan
            corr_df = df_c[desc_vars].corr()
            for v1 in desc_vars:
                for v2 in desc_vars:
                    val_c = corr_df.loc[v1, v2]
                    corr_rows.append({
                        "company_id": cid, "variable_1": v1, "variable_2": v2,
                        "correlation": float(val_c) if pd.notna(val_c) and math.isfinite(float(val_c)) else np.nan,
                        "n": int(n_c),
                    })

        r_rows, d_rows, meta, beta_info = _fit_single_company_capm(
            cid,
            df_c,
            min_obs=min_obs,
            alpha_sig=alpha_sig,
            hac_maxlags=hac_maxlags,
            n_before=n_before_map.get(cid, n_c),
            rf_conversion=rf_conversion,
        )
        reg_rows.extend(r_rows)
        diag_rows.extend(d_rows)
        meta_rows.append(meta)

        if beta_info is not None:
            beta_for_ke[cid] = (beta_info["beta"], "ok")
        else:
            beta_for_ke[cid] = (None, meta["status"])

    # So sánh beta trên TẬP THÁNG CHUNG hợp lệ (regression_guidelines.md Mục 3 & 6)
    comp_tickers = (
        [str(c).strip().upper() for c in peer_companies]
        if peer_companies is not None
        else [c for c in all_companies if not c.startswith("SIM_")]
    )
    if not comp_tickers:
        comp_tickers = list(all_companies)

    months_sets = []
    for c in comp_tickers:
        mset = set(df_input[df_input["company_id"] == c]["period_month"].tolist())
        if mset:
            months_sets.append(mset)

    common_months = sorted(set.intersection(*months_sets)) if (months_sets and len(months_sets) == len(comp_tickers)) else []
    common_n = len(common_months)
    comp_rows: List[Dict[str, Any]] = []
    comparison_summary: Dict[str, Any] = {
        "peer_set_id": peer_set_id,
        "peer_tickers": comp_tickers,
        "common_months_count": common_n,
        "common_start": common_months[0] if common_n > 0 else "",
        "common_end": common_months[-1] if common_n > 0 else "",
    }

    if common_n >= min_obs:
        betas_inclusive: List[float] = []
        betas_exclusive: List[float] = []
        target_upper = str(target_company).strip().upper()

        for c in comp_tickers:
            sub_common = df_input[(df_input["company_id"] == c) & (df_input["period_month"].isin(common_months))].sort_values("period_month")
            _, _, c_meta, c_beta_info = _fit_single_company_capm(
                c, sub_common, min_obs=min_obs, alpha_sig=alpha_sig,
                hac_maxlags=hac_maxlags, n_before=len(sub_common), rf_conversion=rf_conversion,
            )
            if c_beta_info is not None:
                comp_rows.append({
                    "company_id": c,
                    "beta": c_beta_info["beta"],
                    "ci_low": c_beta_info["ci_low"],
                    "ci_high": c_beta_info["ci_high"],
                    "n_obs": common_n,
                    "peer_set_id": peer_set_id,
                    "sample_start": common_months[0],
                    "sample_end": common_months[-1],
                    "r_squared": c_beta_info["r_squared"],
                    "status": "ok",
                })
                betas_inclusive.append(c_beta_info["beta"])
                if c != target_upper:
                    betas_exclusive.append(c_beta_info["beta"])
            else:
                comp_rows.append({
                    "company_id": c, "beta": np.nan, "ci_low": np.nan, "ci_high": np.nan,
                    "n_obs": common_n, "peer_set_id": peer_set_id,
                    "sample_start": common_months[0], "sample_end": common_months[-1],
                    "r_squared": np.nan, "status": c_meta["status"],
                })

        comparison_summary["median_beta_inclusive_sample"] = (
            _quantile_linear(betas_inclusive, 0.5) if betas_inclusive else np.nan
        )
        comparison_summary["median_beta_exclusive_target"] = (
            _quantile_linear(betas_exclusive, 0.5) if betas_exclusive else np.nan
        )
        comparison_summary["label_note"] = "Trung vị mẫu so sánh (không gọi là trung vị toàn ngành)"
    else:
        for c in comp_tickers:
            comp_rows.append({
                "company_id": c, "beta": np.nan, "ci_low": np.nan, "ci_high": np.nan,
                "n_obs": common_n, "peer_set_id": peer_set_id,
                "sample_start": common_months[0] if common_n > 0 else "",
                "sample_end": common_months[-1] if common_n > 0 else "",
                "r_squared": np.nan, "status": "not_comparable",
            })
        comparison_summary["warning"] = (
            f"Tập tháng hợp lệ chung chỉ có {common_n} < {min_obs} tháng; "
            "không xếp hạng trực tiếp beta khác kỳ (xem từng mô hình riêng trong CAPM_Regression)"
        )

    # Tính chi phí vốn chủ sở hữu Ke
    df_ke = compute_cost_of_equity(
        beta_for_ke,
        rf_annual=rf_annual_for_ke,
        erp_annual=erp_annual_for_ke,
        expected_market_return_annual=expected_market_return_annual,
        capm_input_df=df_input,
        erp_method=erp_method,
        valuation_date=valuation_date,
        source=ke_source,
    )

    config = {
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "statsmodels_version": statsmodels.__version__,
        "rf_conversion": rf_conversion,
        "anchor_month": anchor_month,
        "start_month": start_month,
        "end_month": end_month,
        "min_obs": min_obs,
        "alpha_sig": alpha_sig,
        "hac_maxlags": hac_maxlags,
        "global_warnings": global_warnings,
    }

    return CAPMResult(
        capm_input=df_input,
        capm_descriptive=pd.DataFrame(desc_rows, columns=CAPM_DESCRIPTIVE_COLS),
        capm_correlation=pd.DataFrame(corr_rows, columns=CAPM_CORRELATION_COLS),
        capm_regression=pd.DataFrame(reg_rows, columns=CAPM_REGRESSION_COLS),
        capm_diagnostics=pd.DataFrame(diag_rows, columns=CAPM_DIAGNOSTICS_COLS),
        capm_comparison=pd.DataFrame(comp_rows, columns=CAPM_COMPARISON_COLS),
        capm_cost_of_equity=df_ke,
        exclusion_log=df_excl,
        model_metadata=pd.DataFrame(meta_rows, columns=CAPM_METADATA_COLS),
        config=config,
        comparison_summary=comparison_summary,
    )


if __name__ == "__main__":
    # Tự kiểm thử nhanh: Ke giả định = 4% + 1.20 * 6% = 11.2%
    ke_demo = compute_cost_of_equity(
        {"SIM_CAPM": (1.20, "ok")},
        rf_annual=0.04,
        expected_market_return_annual=0.10,
        valuation_date="2025-12-31",
        source="SIM_EXAMPLE_REGRESSION_GUIDELINES",
    )
    print(ke_demo.to_string(index=False))
