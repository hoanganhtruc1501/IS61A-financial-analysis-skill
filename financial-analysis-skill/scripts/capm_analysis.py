"""Phân tích hồi quy CAPM và chi phí vốn chủ sở hữu (CAPM Analysis — IS61A).

Triển khai đúng đặc tả tại:
- references/regression_guidelines.md
- references/data_dictionary.md (sheet Market_Monthly)
- QUY TRÌNH PHÂN CÔNG VÀ TRIỂN KHAI FINANCIAL ANALYSIS SKILL

Thư viện bắt buộc (đồng bộ với requirements.txt do nhóm trưởng quản lý):
- Runtime: pandas, numpy, scipy, statsmodels, openpyxl
- Kiểm thử tập trung: pytest
Cài đặt đồng bộ toàn nhóm:
    pip install -r requirements.txt
Hoặc cài trực tiếp:
    pip install pandas numpy scipy statsmodels openpyxl pytest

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

Cập nhật theo review kỹ thuật:
1. Khai báo rõ danh sách thư viện bắt buộc (`REQUIRED_PACKAGES`) và kiểm tra phụ thuộc tường minh
   (`statsmodels`, `scipy`, `pandas`, `numpy`, `openpyxl`) kèm hướng dẫn cài đặt rõ ràng khi thiếu.
2. Xử lý triệt để dữ liệu thị trường không nhất quán giữa các doanh nghiệp trong cùng tháng
   (`market_return`, `risk_free_rate`, `market_index_id`): không đưa tháng xung đột vào hồi quy,
   ghi nhật ký chi tiết nguồn xung đột để xác minh và mặc định đánh dấu `not_comparable` đối với
   các doanh nghiệp/so sánh bị ảnh hưởng cho tới khi xung đột được giải quyết.
3. Bắt buộc xác minh `price_date` theo mặc định (`require_price_date=True`): kiểm tra trực tiếp
   `price_date` không trống, hợp lệ và khớp `YYYY-MM` với `period_month` trước khi dùng
   `adjusted_close` tính lợi suất. Khi tắt `require_price_date=False`, BẮT BUỘC phải truyền
   `price_date_exception_reason` khác rỗng (nếu để trống sẽ ném `ValueError` thay vì chỉ cảnh báo)
   và luôn ghi rõ ngoại lệ cùng lý do vào `warning` và `config`.
4. Tích hợp bộ tự kiểm thử đầy đủ (`run_self_tests()`) bao phủ toàn bộ 8 ca bắt buộc (35/36/60
   quan sát, beta âm, phương sai thị trường = 0, thiếu ERP/Rf, tập tháng chung < 36, Ke = 11,2%)
   cùng các ca xung đột thị trường, lệch `price_date`, và bắt buộc xác minh/ngoại lệ `price_date`.
"""

from __future__ import annotations

import importlib.util
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

REQUIRED_PACKAGES: Tuple[str, ...] = (
    "pandas",
    "numpy",
    "scipy",
    "statsmodels",
    "openpyxl",
)
TEST_PACKAGES: Tuple[str, ...] = ("pytest",)

try:
    import statsmodels
    import statsmodels.api as sm
    from statsmodels.stats.diagnostic import (
        acorr_breusch_godfrey,
        acorr_ljungbox,
        het_breuschpagan,
    )
    from statsmodels.stats.stattools import durbin_watson
except ModuleNotFoundError as _exc:  # pragma: no cover
    _missing_mod = getattr(_exc, "name", "statsmodels")
    raise ModuleNotFoundError(
        f"Thiếu thư viện bắt buộc '{_missing_mod}' để chạy scripts/capm_analysis.py. "
        f"Vui lòng cài đặt đầy đủ phụ thuộc: pip install {' '.join(REQUIRED_PACKAGES)} "
        "(hoặc pip install -r requirements.txt sau khi nhóm trưởng cập nhật requirements.txt)."
    ) from _exc

PERIOD_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
DEFAULT_GROUP_5_TICKERS: Tuple[str, ...] = ("GMD", "VSC", "TMS", "PVT", "HAH")
DEFAULT_PEER_SET_ID = "GROUP_5_LOGISTICS"
EXCLUSIVE_PEER_SET_ID = "GROUP_4_LOGISTICS_EX_TMS"
VALID_CONFLICT_POLICIES = {"not_comparable", "exclude_month"}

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


def check_required_dependencies() -> Dict[str, str]:
    """Kiểm tra trạng thái các thư viện bắt buộc cho CAPM và xuất Excel."""
    versions: Dict[str, str] = {}
    missing: List[str] = []
    for pkg in REQUIRED_PACKAGES:
        if importlib.util.find_spec(pkg) is None:
            missing.append(pkg)
        else:
            mod = __import__(pkg)
            versions[pkg] = str(getattr(mod, "__version__", "installed"))
    if missing:
        raise ModuleNotFoundError(
            f"Thiếu thư viện bắt buộc: {', '.join(missing)}. "
            f"Cài đặt bằng lệnh: pip install {' '.join(REQUIRED_PACKAGES)}"
        )
    return versions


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


def _parse_date_str(val: Any) -> Tuple[Optional[str], str]:
    """Chuẩn hóa `price_date` sang 'YYYY-MM-DD' (đồng bộ với scripts/validate_data.py)."""
    if _is_blank(val):
        return None, "missing_input"
    if isinstance(val, bool):
        return None, "invalid_input"
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return None, "invalid_input"
    return ts.strftime("%Y-%m-%d"), "ok"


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
    require_price_date: bool = True,
    price_date_exception_reason: str = "",
    market_consistency_tol: float = 1e-6,
    conflict_policy: str = "not_comparable",
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str], Dict[str, Any]]:
    """Tiền xử lý bảng `Market_Monthly` theo đúng Mục 2 & 3 của `regression_guidelines.md`.

    Quy tắc bắt buộc:
    1. Chặn trùng khóa `(company_id, period_month)` chưa được giải quyết (loại toàn bộ bản ghi trùng,
       không tự chọn bản ghi đầu tiên).
    2. Kiểm tra trực tiếp `price_date` hợp lệ và khớp tháng `YYYY-MM` với `period_month` trước khi
       sử dụng `adjusted_close` tính lợi suất cho kỳ hiện tại hoặc kỳ kế tiếp (`t+1`).
    3. Tính lợi suất đơn `Ri_t = P_t / P_(t-1) - 1` CHỈ khi tháng liền trước `t-1` tồn tại và hợp lệ;
       không forward-fill qua tháng trống. Loại mốc `anchor_month` (`2020-12`) khỏi mẫu hồi quy.
    4. Kiểm tra nhất quán dữ liệu thị trường theo từng `period_month` giữa các doanh nghiệp:
       `market_return`, `risk_free_rate` (và `risk_free_rate_annual`) và `market_index_id`.
       - Mọi tháng có xung đột thị trường đều bị loại khỏi `CAPM_Input` và ghi đầy đủ nguồn xung đột
         trong `CAPM_Exclusion_Log`.
       - Với `conflict_policy="not_comparable"` (mặc định): đánh dấu `not_comparable` cho toàn bộ
         doanh nghiệp bị ảnh hưởng bởi xung đột thị trường chưa giải quyết để không hồi quy trên dữ liệu mâu thuẫn.
       - Với `conflict_policy="exclude_month"`: chỉ loại các tháng xung đột và hồi quy trên các tháng sạch còn lại.
    5. Kiểm tra nhất quán `market_index_id` trên toàn mẫu so sánh (nếu khác chỉ số thị trường giữa các DN ->
       đánh dấu `CAPM_Comparison` là `not_comparable`).
    """
    if conflict_policy not in VALID_CONFLICT_POLICIES:
        raise ValueError(f"conflict_policy không hợp lệ: {conflict_policy!r}. Chỉ nhận {VALID_CONFLICT_POLICIES}.")

    exclusions: List[Dict[str, Any]] = []
    global_warnings: List[str] = []
    exception_reason_clean = "" if _is_blank(price_date_exception_reason) else str(price_date_exception_reason).strip()
    if not require_price_date and not exception_reason_clean:
        raise ValueError(
            "Khi tắt xác minh ngày giá (require_price_date=False), bắt buộc phải nhập lý do ngoại lệ "
            "qua tham số `price_date_exception_reason` (không được để trống)."
        )
    quality_info: Dict[str, Any] = {
        "conflicting_months": {},          # period_month -> list of conflict descriptions
        "company_conflict_reasons": {},    # company_id -> list of conflict messages
        "company_index_ids": {},           # company_id -> sorted list of market_index_id
        "sample_index_ids": [],            # sorted unique market_index_id across sample
        "conflict_policy": conflict_policy,
        "require_price_date": bool(require_price_date),
        "price_date_exception_reason": exception_reason_clean,
        "missing_price_date_counts": {},   # company_id -> count of rows accepted without price_date
    }

    if market_monthly_df is None or market_monthly_df.empty:
        return (
            pd.DataFrame(columns=CAPM_INPUT_COLS),
            pd.DataFrame(columns=CAPM_EXCLUSION_COLS),
            global_warnings,
            quality_info,
        )

    df = market_monthly_df.copy()

    # Bước 1: Kiểm tra định dạng khóa và phát hiện khóa trùng (CHẶN toàn bộ bản ghi trùng)
    prelim_rows: List[Dict[str, Any]] = []
    key_counts: Dict[Tuple[str, str], int] = {}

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

        key_counts[(cid, pm)] = key_counts.get((cid, pm), 0) + 1
        prelim_rows.append({"_idx": idx, "_cid": cid, "_pm": pm, "_row": row})

    dup_keys = {k for k, cnt in key_counts.items() if cnt > 1}
    valid_records: List[Dict[str, Any]] = []

    for item in prelim_rows:
        cid = item["_cid"]
        pm = item["_pm"]
        row = item["_row"]
        src = "" if _is_blank(row.get("source")) else str(row["source"]).strip()

        if (cid, pm) in dup_keys:
            exclusions.append({
                "company_id": cid,
                "period_month": pm,
                "reason": "duplicate_key",
                "raw_detail": (
                    f"Trùng khóa chưa giải quyết ({cid}, {pm}) ({key_counts[(cid, pm)]} bản ghi, "
                    f"source={src or 'N/A'}); chặn sử dụng thay vì tự chọn bản ghi đầu tiên"
                ),
            })
            continue

        # Kiểm tra trực tiếp price_date khớp với period_month (Lỗi 3)
        raw_pdate = row.get("price_date") if "price_date" in row.index else None
        pdate_norm, pdate_st = _parse_date_str(raw_pdate)
        pdate_issue: Optional[str] = None
        pdate_detail = ""

        if pdate_st == "invalid_input":
            pdate_issue = "invalid_price_date"
            pdate_detail = f"price_date không hợp lệ: {raw_pdate!r} (kỳ vọng YYYY-MM-DD thuộc tháng {pm})"
        elif pdate_st == "ok" and pdate_norm is not None:
            if not pdate_norm.startswith(pm):
                pdate_issue = "price_date_month_mismatch"
                pdate_detail = (
                    f"price_date={pdate_norm} không khớp tháng period_month={pm}; "
                    "chặn dùng giá cổ phiếu này để tính lợi suất"
                )
        elif pdate_st == "missing_input":
            if require_price_date:
                pdate_issue = "missing_price_date"
                pdate_detail = (
                    f"Thiếu price_date bắt buộc để xác minh ngày giá thuộc đúng kỳ {pm}; "
                    "chặn sử dụng cho dữ liệu chính thức (chỉ bỏ qua khi bật ngoại lệ require_price_date=False có ghi lý do)"
                )
            else:
                quality_info["missing_price_date_counts"][cid] = (
                    quality_info["missing_price_date_counts"].get(cid, 0) + 1
                )

        adj_val, adj_st = _parse_rate_or_number(row.get("adjusted_close"), allow_percent_str=False)
        if adj_st == "ok" and adj_val is not None and adj_val <= 0:
            adj_val, adj_st = None, "invalid_input"

        # Nếu price_date thiếu (khi bắt buộc), lỗi định dạng hoặc lệch tháng -> vô hiệu hóa adjusted_close
        if pdate_issue is not None:
            exclusions.append({
                "company_id": cid,
                "period_month": pm,
                "reason": pdate_issue,
                "raw_detail": pdate_detail,
            })
            if pm == anchor_month:
                global_warnings.append(f"{cid} {pm} (mốc): {pdate_detail}")
            continue

        if not require_price_date and pdate_st == "missing_input":
            global_warnings.append(
                f"{cid} {pm}: chấp nhận dòng thiếu price_date theo ngoại lệ require_price_date=False "
                f"(lý do ngoại lệ: {exception_reason_clean})"
            )

        sr_val, sr_st = _parse_rate_or_number(row.get("stock_return"), allow_percent_str=True)
        mr_val, mr_st = _parse_rate_or_number(row.get("market_return"), allow_percent_str=True)
        rfa_val, rfa_st = _parse_rate_or_number(row.get("risk_free_rate_annual"), allow_percent_str=True)
        rf_val, rf_st = _parse_rate_or_number(row.get("risk_free_rate"), allow_percent_str=True)

        if rf_st == "missing_input" and rfa_st == "ok" and rfa_val is not None:
            rf_conv, conv_st = convert_annual_rf_to_monthly(rfa_val, method=rf_conversion)
            rf_val, rf_st = rf_conv, conv_st

        mkt_id = "" if _is_blank(row.get("market_index_id")) else str(row["market_index_id"]).strip()

        valid_records.append({
            "company_id": cid,
            "period_month": pm,
            "price_date": pdate_norm or "",
            "adjusted_close": adj_val,
            "adj_status": adj_st,
            "stock_return_raw": sr_val,
            "sr_status": sr_st,
            "market_index_id": mkt_id,
            "market_return": mr_val,
            "mr_status": mr_st,
            "risk_free_rate_annual": rfa_val,
            "rfa_status": rfa_st,
            "risk_free_rate": rf_val,
            "rf_status": rf_st,
            "source": src,
        })

    if not valid_records:
        return (
            pd.DataFrame(columns=CAPM_INPUT_COLS),
            pd.DataFrame(exclusions, columns=CAPM_EXCLUSION_COLS),
            global_warnings,
            quality_info,
        )

    clean_df = pd.DataFrame(valid_records).sort_values(["company_id", "period_month"]).reset_index(drop=True)

    # Bước 2: Kiểm tra nhất quán dữ liệu thị trường giữa các doanh nghiệp trong cùng tháng (Lỗi 2)
    in_window_df = clean_df[(clean_df["period_month"] >= start_month) & (clean_df["period_month"] <= end_month)]
    conflicting_months: Dict[str, List[str]] = {}
    company_conflict_reasons: Dict[str, List[str]] = {}

    for pm, grp in in_window_df.groupby("period_month"):
        month_conflicts: List[str] = []

        # 2a. Xung đột market_return trong cùng tháng
        mr_valid = grp[grp["mr_status"] == "ok"]
        if not mr_valid.empty:
            mr_vals = mr_valid["market_return"].astype(float).tolist()
            if (max(mr_vals) - min(mr_vals)) > market_consistency_tol:
                detail_pairs = [
                    f"{r['company_id']}={float(r['market_return']):.6f} (src={r['source'] or 'N/A'})"
                    for _, r in mr_valid.iterrows()
                ]
                month_conflicts.append(
                    f"Xung đột market_return tại {pm}: {', '.join(detail_pairs)}"
                )

        # 2b. Xung đột risk_free_rate trong cùng tháng
        rf_valid = grp[grp["rf_status"] == "ok"]
        if not rf_valid.empty:
            rf_vals = rf_valid["risk_free_rate"].astype(float).tolist()
            if (max(rf_vals) - min(rf_vals)) > market_consistency_tol:
                detail_pairs = [
                    f"{r['company_id']}={float(r['risk_free_rate']):.6f} (src={r['source'] or 'N/A'})"
                    for _, r in rf_valid.iterrows()
                ]
                month_conflicts.append(
                    f"Xung đột risk_free_rate tại {pm}: {', '.join(detail_pairs)}"
                )

        # 2c. Xung đột market_index_id trong cùng tháng (so sánh không phân biệt hoa thường)
        idx_map: Dict[str, str] = {}
        for _, r in grp.iterrows():
            raw_idx = str(r["market_index_id"]).strip()
            if raw_idx:
                idx_map[raw_idx.upper()] = raw_idx
        if len(idx_map) > 1:
            detail_pairs = [
                f"{r['company_id']}={r['market_index_id']} (src={r['source'] or 'N/A'})"
                for _, r in grp.iterrows()
                if str(r["market_index_id"]).strip()
            ]
            month_conflicts.append(
                f"Xung đột market_index_id tại {pm}: {', '.join(detail_pairs)}"
            )

        if month_conflicts:
            conflicting_months[str(pm)] = month_conflicts
            for msg in month_conflicts:
                global_warnings.append(msg)
            for c_aff in grp["company_id"].unique():
                company_conflict_reasons.setdefault(str(c_aff), []).extend(month_conflicts)

    # Ghi nhận market_index_id theo từng công ty trên toàn cửa sổ mẫu để kiểm tra tính so sánh chéo
    company_index_ids: Dict[str, List[str]] = {}
    all_sample_indices: set = set()
    for cid, grp in in_window_df.groupby("company_id", sort=True):
        c_idxs = sorted({str(v).strip().upper() for v in grp["market_index_id"].tolist() if str(v).strip()})
        company_index_ids[str(cid)] = c_idxs
        all_sample_indices.update(c_idxs)
        if len(c_idxs) > 1:
            msg = f"{cid}: sử dụng nhiều market_index_id khác nhau qua các tháng ({', '.join(c_idxs)})"
            global_warnings.append(msg)
            company_conflict_reasons.setdefault(str(cid), []).append(msg)

    quality_info["conflicting_months"] = conflicting_months
    quality_info["company_conflict_reasons"] = company_conflict_reasons
    quality_info["company_index_ids"] = company_index_ids
    quality_info["sample_index_ids"] = sorted(all_sample_indices)

    # Bước 3: Tính lợi suất đơn từ giá liền tháng, loại anchor_month & tháng xung đột, inner join đủ 3 tỷ suất
    input_rows: List[Dict[str, Any]] = []

    for cid, grp in clean_df.groupby("company_id", sort=True):
        price_by_month = {
            str(r["period_month"]): (r["adjusted_close"], r["adj_status"])
            for _, r in grp.iterrows()
        }

        for _, r in grp.iterrows():
            pm = str(r["period_month"])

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

            # Chặn mọi tháng có xung đột dữ liệu thị trường giữa các doanh nghiệp (Lỗi 2)
            if pm in conflicting_months:
                exclusions.append({
                    "company_id": cid,
                    "period_month": pm,
                    "reason": "inconsistent_market_data",
                    "raw_detail": "; ".join(conflicting_months[pm]),
                })
                continue

            sr_final: Optional[float] = None
            sr_err_reason: Optional[str] = None
            prev_pm = _prev_calendar_month(pm)

            p_curr, p_curr_st = price_by_month.get(pm, (None, "missing_input"))
            p_prev, p_prev_st = (
                price_by_month.get(prev_pm, (None, "missing_input"))
                if prev_pm else (None, "missing_input")
            )

            if recompute_return_from_price and p_curr_st == "ok" and p_prev_st == "ok" and p_curr is not None and p_prev is not None:
                sr_final = (p_curr / p_prev) - 1.0
                if r["sr_status"] == "ok" and r["stock_return_raw"] is not None:
                    if abs(sr_final - float(r["stock_return_raw"])) > 1e-4:
                        global_warnings.append(
                            f"{cid} {pm}: lợi suất tính lại từ adjusted_close ({sr_final:.6f}) khác stock_return gốc ({float(r['stock_return_raw']):.6f})"
                        )
            elif r["sr_status"] == "ok" and r["stock_return_raw"] is not None:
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
    return df_input, df_excl, global_warnings, quality_info


def _build_na_company_outputs(
    cid: str,
    n_obs: int,
    n_before: int,
    start_m: str,
    end_m: str,
    status: str,
    warning: str,
    *,
    rf_conversion: str,
    hac_maxlags: int,
    alpha_sig: float,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any], None]:
    reg_rows = [
        {
            "company_id": cid, "term": term, "coefficient": np.nan, "std_error": np.nan,
            "t_stat": np.nan, "p_value": np.nan, "ci_low": np.nan, "ci_high": np.nan,
            "covariance": "OLS", "r_squared": np.nan, "adj_r_squared": np.nan,
            "n_obs": int(n_obs), "start_month": start_m, "end_month": end_m,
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
        "company_id": cid, "n_before_filter": int(n_before), "n_after_filter": int(n_obs),
        "start_month": start_m, "end_month": end_m, "f_stat": np.nan, "f_pvalue": np.nan,
        "vif": np.nan, "selected_covariance": "", "rf_conversion": rf_conversion,
        "hac_maxlags": hac_maxlags, "alpha_sig": alpha_sig, "status": status, "warning": warning,
    }
    return reg_rows, diag_rows, meta, None


def _fit_single_company_capm(
    cid: str,
    df_c: pd.DataFrame,
    *,
    min_obs: int = 36,
    alpha_sig: float = 0.05,
    hac_maxlags: int = 3,
    n_before: int = 0,
    rf_conversion: str = "effective",
    extra_warnings: Optional[Sequence[str]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any], Optional[Dict[str, Any]]]:
    """Ước lượng OLS có intercept, chạy kiểm định giả định và chọn covariance vững cho 1 công ty."""
    n = len(df_c)
    start_m = str(df_c["period_month"].min()) if n > 0 else ""
    end_m = str(df_c["period_month"].max()) if n > 0 else ""

    if n < min_obs:
        warn = f"Không đủ cỡ mẫu tối thiểu (n={n} < {min_obs})"
        if extra_warnings:
            warn = f"{warn}; {'; '.join(extra_warnings)}"
        return _build_na_company_outputs(
            cid, n, n_before, start_m, end_m, "missing_input", warn,
            rf_conversion=rf_conversion, hac_maxlags=hac_maxlags, alpha_sig=alpha_sig,
        )

    y = df_c["stock_excess"].astype(float).to_numpy()
    x = df_c["market_excess"].astype(float).to_numpy()

    if np.var(x, ddof=1) == 0.0 or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        return _build_na_company_outputs(
            cid, n, n_before, start_m, end_m, "invalid_input",
            "Biến thị trường (market_excess) không có phương sai hoặc dữ liệu không hữu hạn",
            rf_conversion=rf_conversion, hac_maxlags=hac_maxlags, alpha_sig=alpha_sig,
        )

    X = sm.add_constant(pd.Series(x, name="market_excess"), has_constant="add")
    if np.linalg.matrix_rank(X.to_numpy()) < 2:
        return _build_na_company_outputs(
            cid, n, n_before, start_m, end_m, "invalid_input",
            "Ma trận thiết kế không đủ hạng (rank < 2)",
            rf_conversion=rf_conversion, hac_maxlags=hac_maxlags, alpha_sig=alpha_sig,
        )

    ols_fit = sm.OLS(pd.Series(y, name="stock_excess"), X).fit()

    # 1. Chạy các kiểm định giả định
    diag_rows: List[Dict[str, Any]] = []
    warns: List[str] = list(extra_warnings) if extra_warnings else []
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
    require_price_date: bool = True,
    price_date_exception_reason: str = "",
    market_consistency_tol: float = 1e-6,
    conflict_policy: str = "not_comparable",
    rf_annual_for_ke: Optional[float] = None,
    erp_annual_for_ke: Optional[float] = None,
    expected_market_return_annual: Optional[float] = None,
    erp_method: str = "explicit",
    valuation_date: str = "",
    ke_source: str = "",
) -> CAPMResult:
    """Chạy trọn bộ quy trình CAPM (tiền xử lý -> kiểm tra nhất quán thị trường & price_date
    -> mô tả -> tương quan -> OLS & kiểm định -> so sánh beta trên tập tháng chung -> chi phí vốn Ke).
    """
    dep_versions = check_required_dependencies()

    df_input, df_excl, global_warnings, quality_info = preprocess_market_monthly(
        market_monthly_df,
        rf_conversion=rf_conversion,
        anchor_month=anchor_month,
        start_month=start_month,
        end_month=end_month,
        recompute_return_from_price=recompute_return_from_price,
        require_price_date=require_price_date,
        price_date_exception_reason=price_date_exception_reason,
        market_consistency_tol=market_consistency_tol,
        conflict_policy=conflict_policy,
    )

    n_before_map: Dict[str, int] = {}
    all_companies: List[str] = []
    if market_monthly_df is not None and not market_monthly_df.empty and "company_id" in market_monthly_df.columns:
        tmp = market_monthly_df.copy()
        tmp["_cid"] = tmp["company_id"].apply(lambda x: "" if _is_blank(x) else str(x).strip().upper())
        tmp["_pm"] = tmp["period_month"].apply(lambda x: "" if _is_blank(x) else str(x).strip())
        for cid, grp in tmp[tmp["_cid"] != ""].groupby("_cid", sort=True):
            all_companies.append(str(cid))
            n_before_map[str(cid)] = int((grp["_pm"] != anchor_month).sum())

    company_conflict_reasons: Dict[str, List[str]] = quality_info["company_conflict_reasons"]
    company_index_ids: Dict[str, List[str]] = quality_info["company_index_ids"]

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
        c_conflicts = company_conflict_reasons.get(cid, [])

        # Thống kê mô tả & tương quan trên các quan sát sạch (nếu có)
        if n_c > 0:
            for v in desc_vars:
                s = df_c[v].astype(float)
                desc_rows.append({
                    "company_id": cid, "variable": v, "n": int(s.count()),
                    "mean": float(s.mean()), "std": float(s.std(ddof=1)) if n_c > 1 else np.nan,
                    "min": float(s.min()), "max": float(s.max()), "median": float(s.median()),
                })

            corr_df = df_c[desc_vars].corr()
            for v1 in desc_vars:
                for v2 in desc_vars:
                    val_c = corr_df.loc[v1, v2]
                    corr_rows.append({
                        "company_id": cid, "variable_1": v1, "variable_2": v2,
                        "correlation": float(val_c) if pd.notna(val_c) and math.isfinite(float(val_c)) else np.nan,
                        "n": int(n_c),
                    })

        # Nếu conflict_policy == "not_comparable" và doanh nghiệp dính xung đột dữ liệu thị trường -> CHẶN hồi quy
        if conflict_policy == "not_comparable" and c_conflicts:
            start_m = str(df_c["period_month"].min()) if n_c > 0 else ""
            end_m = str(df_c["period_month"].max()) if n_c > 0 else ""
            warn_c = (
                "Dữ liệu thị trường không nhất quán giữa các doanh nghiệp; cần xác minh nguồn "
                f"và giải quyết xung đột trước khi hồi quy: {'; '.join(c_conflicts[:3])}"
            )
            r_rows, d_rows, meta, beta_info = _build_na_company_outputs(
                cid, n_c, n_before_map.get(cid, n_c), start_m, end_m, "not_comparable", warn_c,
                rf_conversion=rf_conversion, hac_maxlags=hac_maxlags, alpha_sig=alpha_sig,
            )
        else:
            extra_w_list: List[str] = []
            if c_conflicts:
                extra_w_list.append(
                    f"Đã loại tháng có xung đột dữ liệu thị trường (chế độ exclude_month): {'; '.join(c_conflicts[:2])}"
                )
            if not require_price_date:
                miss_pd_cnt = quality_info["missing_price_date_counts"].get(cid, 0)
                ex_reason = quality_info["price_date_exception_reason"]
                extra_w_list.append(
                    f"Ngoại lệ require_price_date=False (lý do: {ex_reason}); "
                    f"số dòng thiếu price_date đã chấp nhận: {miss_pd_cnt}"
                )
            extra_w = extra_w_list if extra_w_list else None
            r_rows, d_rows, meta, beta_info = _fit_single_company_capm(
                cid,
                df_c,
                min_obs=min_obs,
                alpha_sig=alpha_sig,
                hac_maxlags=hac_maxlags,
                n_before=n_before_map.get(cid, n_c),
                rf_conversion=rf_conversion,
                extra_warnings=extra_w,
            )

        reg_rows.extend(r_rows)
        diag_rows.extend(d_rows)
        meta_rows.append(meta)

        if beta_info is not None:
            beta_for_ke[cid] = (beta_info["beta"], "ok")
        else:
            beta_for_ke[cid] = (None, meta["status"])

    # So sánh beta trên TẬP THÁNG CHUNG hợp lệ & CÙNG CHỈ SỐ THỊ TRƯỜNG (regression_guidelines.md Mục 3 & 6)
    comp_tickers = (
        [str(c).strip().upper() for c in peer_companies]
        if peer_companies is not None
        else [c for c in all_companies if not c.startswith("SIM_")]
    )
    if not comp_tickers:
        comp_tickers = list(all_companies)

    # Kiểm tra tính nhất quán market_index_id và xung đột thị trường trong tập so sánh
    peer_indices = set()
    peer_has_conflict = False
    for c in comp_tickers:
        peer_indices.update(company_index_ids.get(c, []))
        if conflict_policy == "not_comparable" and company_conflict_reasons.get(c):
            peer_has_conflict = True

    index_mismatch_across_peers = len(peer_indices) > 1

    months_sets = []
    for c in comp_tickers:
        mset = set(df_input[df_input["company_id"] == c]["period_month"].tolist())
        if mset:
            months_sets.append(mset)

    common_months = (
        sorted(set.intersection(*months_sets))
        if (months_sets and len(months_sets) == len(comp_tickers))
        else []
    )
    common_n = len(common_months)
    comp_rows: List[Dict[str, Any]] = []
    comparison_summary: Dict[str, Any] = {
        "peer_set_id": peer_set_id,
        "peer_tickers": comp_tickers,
        "common_months_count": common_n,
        "common_start": common_months[0] if common_n > 0 else "",
        "common_end": common_months[-1] if common_n > 0 else "",
        "market_index_ids": sorted(peer_indices),
    }

    if peer_has_conflict or index_mismatch_across_peers:
        reason_nc = (
            f"Các doanh nghiệp dùng chỉ số thị trường khác nhau ({', '.join(sorted(peer_indices))}); không thể so sánh trực tiếp beta"
            if index_mismatch_across_peers
            else "Tồn tại xung đột dữ liệu thị trường chưa được giải quyết trong tập so sánh; đánh dấu not_comparable"
        )
        for c in comp_tickers:
            comp_rows.append({
                "company_id": c, "beta": np.nan, "ci_low": np.nan, "ci_high": np.nan,
                "n_obs": common_n, "peer_set_id": peer_set_id,
                "sample_start": common_months[0] if common_n > 0 else "",
                "sample_end": common_months[-1] if common_n > 0 else "",
                "r_squared": np.nan, "status": "not_comparable",
            })
        comparison_summary["warning"] = reason_nc
    elif common_n >= min_obs:
        betas_inclusive: List[float] = []
        betas_exclusive: List[float] = []
        target_upper = str(target_company).strip().upper()

        for c in comp_tickers:
            sub_common = df_input[
                (df_input["company_id"] == c) & (df_input["period_month"].isin(common_months))
            ].sort_values("period_month")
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
        "required_packages": list(REQUIRED_PACKAGES),
        "dependency_versions": dep_versions,
        "rf_conversion": rf_conversion,
        "anchor_month": anchor_month,
        "start_month": start_month,
        "end_month": end_month,
        "min_obs": min_obs,
        "alpha_sig": alpha_sig,
        "hac_maxlags": hac_maxlags,
        "require_price_date": require_price_date,
        "price_date_exception_reason": quality_info["price_date_exception_reason"],
        "missing_price_date_counts": dict(quality_info["missing_price_date_counts"]),
        "market_consistency_tol": market_consistency_tol,
        "conflict_policy": conflict_policy,
        "conflicting_months_count": len(quality_info["conflicting_months"]),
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


def run_self_tests(verbose: bool = True) -> pd.DataFrame:
    """Chạy đầy đủ bộ tự kiểm thử CAPM (8 ca bắt buộc + ca xung đột thị trường + ca lệch price_date).

    Trả về DataFrame tổng hợp kết quả từng ca kiểm thử để làm minh chứng bàn giao.
    """
    rng = np.random.default_rng(2025)
    months_61 = ["2020-12"] + [f"{y:04d}-{m:02d}" for y in range(2021, 2026) for m in range(1, 13)]
    mkt_ret_60 = rng.normal(0.01, 0.05, size=60)
    rf_ann_60 = np.full(60, 0.04)

    def _build_series(
        cid: str,
        start_idx: int,
        count: int,
        true_beta: float,
        *,
        mkt_override: Optional[Sequence[float]] = None,
        rf_ann_override: Optional[float] = None,
        market_index_id: str = "VN-Index",
        source: str = "SIM_CAPM",
    ) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        p = 10_000.0
        anchor_pm = months_61[start_idx]
        rows.append({
            "company_id": cid, "period_month": anchor_pm, "price_date": f"{anchor_pm}-28",
            "adjusted_close": p, "stock_return": np.nan, "market_index_id": market_index_id,
            "market_return": np.nan, "risk_free_rate_annual": rf_ann_override if rf_ann_override is not None else 0.04,
            "risk_free_rate": np.nan, "source": source,
        })
        eps = rng.normal(0.0, 0.015, size=count)
        for k in range(count):
            m_idx = start_idx + k
            pm = months_61[m_idx + 1]
            mr = float(mkt_override[k]) if mkt_override is not None else float(mkt_ret_60[m_idx])
            rfa = float(rf_ann_override) if rf_ann_override is not None else float(rf_ann_60[m_idx])
            rfm = (1.0 + rfa) ** (1.0 / 12.0) - 1.0
            sr = rfm + 0.001 + true_beta * (mr - rfm) + float(eps[k])
            p = p * (1.0 + sr)
            rows.append({
                "company_id": cid, "period_month": pm, "price_date": f"{pm}-28",
                "adjusted_close": p, "stock_return": np.nan, "market_index_id": market_index_id,
                "market_return": mr, "risk_free_rate_annual": rfa,
                "risk_free_rate": np.nan, "source": source,
            })
        return rows

    records: List[Dict[str, Any]] = []

    def _record(case_id: str, desc: str, passed: bool, detail: str) -> None:
        records.append({"case_id": case_id, "test_case": desc, "passed": passed, "detail": detail})
        if not passed:
            raise AssertionError(f"FAILED [{case_id}] {desc}: {detail}")

    # --- Ca 1, 2, 3, 4: 35 obs (N/A), 36 obs (ok), 60 obs (ok), Beta âm (ok) ---
    df_core = pd.DataFrame(
        _build_series("SIM_60", 0, 60, true_beta=1.20)
        + _build_series("SIM_36", 0, 36, true_beta=1.05)
        + _build_series("SIM_35", 0, 35, true_beta=1.10)
        + _build_series("SIM_NEG_BETA", 0, 60, true_beta=-0.75)
    )
    res_core = run_capm_analysis(
        df_core,
        target_company="SIM_60",
        peer_companies=["SIM_60", "SIM_36", "SIM_NEG_BETA"],
        rf_annual_for_ke=0.04,
        erp_annual_for_ke=0.06,
        valuation_date="2025-12-31",
        ke_source="SIM_SELF_TEST",
    )

    def _beta_row(res: CAPMResult, cid: str) -> pd.Series:
        sub = res.capm_regression[
            (res.capm_regression["company_id"] == cid)
            & (res.capm_regression["term"] == "beta")
            & (res.capm_regression["covariance"] == "OLS")
        ]
        return sub.iloc[0]

    b35 = _beta_row(res_core, "SIM_35")
    _record(
        "TC_CAPM_01", "35 quan sát -> N/A không đủ mẫu",
        b35["status"] == "missing_input" and pd.isna(b35["coefficient"]) and int(b35["n_obs"]) == 35,
        f"status={b35['status']}, n_obs={b35['n_obs']}, beta={b35['coefficient']}",
    )

    b36 = _beta_row(res_core, "SIM_36")
    _record(
        "TC_CAPM_02", "36 quan sát -> đạt điều kiện tối thiểu (ok)",
        b36["status"] == "ok" and pd.notna(b36["coefficient"]) and int(b36["n_obs"]) == 36,
        f"status={b36['status']}, n_obs={b36['n_obs']}, beta={b36['coefficient']:.4f}",
    )

    b60 = _beta_row(res_core, "SIM_60")
    _record(
        "TC_CAPM_03", "60 quan sát -> đủ mẫu nghiên cứu (ok)",
        b60["status"] == "ok" and pd.notna(b60["coefficient"]) and int(b60["n_obs"]) == 60,
        f"status={b60['status']}, n_obs={b60['n_obs']}, beta={b60['coefficient']:.4f}, R2={b60['r_squared']:.4f}",
    )

    bneg = _beta_row(res_core, "SIM_NEG_BETA")
    _record(
        "TC_CAPM_04", "Beta âm -> giữ kết quả âm hợp lệ (ok)",
        bneg["status"] == "ok" and float(bneg["coefficient"]) < 0,
        f"status={bneg['status']}, beta={bneg['coefficient']:.4f}",
    )

    # --- Ca 5: Biến thị trường không có phương sai -> N/A ---
    df_zv = pd.DataFrame(_build_series("SIM_ZEROVAR", 0, 60, true_beta=1.0, mkt_override=[0.01] * 60))
    res_zv = run_capm_analysis(df_zv, target_company="SIM_ZEROVAR", peer_companies=["SIM_ZEROVAR"])
    bzv = _beta_row(res_zv, "SIM_ZEROVAR")
    _record(
        "TC_CAPM_05", "Biến thị trường không có phương sai -> N/A",
        bzv["status"] == "invalid_input" and pd.isna(bzv["coefficient"]),
        f"status={bzv['status']}, beta={bzv['coefficient']}",
    )

    # --- Ca 6: Thiếu ERP hoặc Rf khi tính Ke -> N/A ---
    ke_no_erp = compute_cost_of_equity({"SIM_KE": (1.20, "ok")}, rf_annual=0.04, erp_annual=None)
    ke_no_rf = compute_cost_of_equity({"SIM_KE": (1.20, "ok")}, rf_annual=None, erp_annual=0.06)
    _record(
        "TC_CAPM_06", "Thiếu ERP hoặc Rf khi tính Ke -> N/A",
        ke_no_erp.iloc[0]["status"] == "missing_input"
        and pd.isna(ke_no_erp.iloc[0]["cost_of_equity"])
        and ke_no_rf.iloc[0]["status"] == "missing_input"
        and pd.isna(ke_no_rf.iloc[0]["cost_of_equity"]),
        f"no_erp={ke_no_erp.iloc[0]['status']}, no_rf={ke_no_rf.iloc[0]['status']}",
    )

    # --- Ca 7: Tập tháng chung dưới 36 -> không xếp hạng trực tiếp Beta ---
    df_disjoint = pd.DataFrame(
        _build_series("SIM_EARLY", 0, 40, true_beta=1.10)
        + _build_series("SIM_LATE", 20, 40, true_beta=0.90)
    )
    res_dis = run_capm_analysis(df_disjoint, target_company="SIM_EARLY", peer_companies=["SIM_EARLY", "SIM_LATE"])
    common_n = res_dis.comparison_summary["common_months_count"]
    _record(
        "TC_CAPM_07", "Tập tháng chung < 36 -> không xếp hạng trực tiếp Beta (not_comparable)",
        common_n == 20
        and (res_dis.capm_comparison["status"] == "not_comparable").all()
        and res_dis.capm_comparison["beta"].isna().all()
        and _beta_row(res_dis, "SIM_EARLY")["status"] == "ok"
        and _beta_row(res_dis, "SIM_LATE")["status"] == "ok",
        f"common_months={common_n}, comparison_status={res_dis.capm_comparison['status'].unique().tolist()}",
    )

    # --- Ca 8: Beta = 1,2; Rf = 4%; ERP = 6% -> Ke = 11,2% ---
    ke_112 = compute_cost_of_equity(
        {"SIM_112": (1.20, "ok")},
        rf_annual=0.04,
        erp_annual=0.06,
        valuation_date="2025-12-31",
        source="SIM_EXAMPLE_REGRESSION_GUIDELINES",
    )
    _record(
        "TC_CAPM_08", "Beta = 1,2; Rf = 4%; ERP = 6% -> Ke = 11,2%",
        ke_112.iloc[0]["status"] == "ok" and math.isclose(float(ke_112.iloc[0]["cost_of_equity"]), 0.112, rel_tol=1e-12),
        f"Ke={float(ke_112.iloc[0]['cost_of_equity']):.6f} ({float(ke_112.iloc[0]['cost_of_equity'])*100:.2f}%)",
    )

    # --- Ca 9 (Lỗi 2): Dữ liệu thị trường không nhất quán cùng tháng -> chặn hồi quy (not_comparable) ---
    df_conf = pd.DataFrame(
        _build_series("TMS", 0, 60, true_beta=1.15, source="SRC_TMS")
        + _build_series("GMD", 0, 60, true_beta=0.95, source="SRC_GMD")
    )
    df_conf.loc[(df_conf["company_id"] == "GMD") & (df_conf["period_month"] == "2023-06"), "market_return"] += 0.05
    res_conf = run_capm_analysis(df_conf, target_company="TMS", peer_companies=["TMS", "GMD"])
    _record(
        "TC_CAPM_09", "Xung đột market_return cùng tháng -> chặn hồi quy & đánh dấu not_comparable",
        (res_conf.capm_regression["status"] == "not_comparable").all()
        and (res_conf.capm_comparison["status"] == "not_comparable").all()
        and (res_conf.capm_input["period_month"] == "2023-06").sum() == 0
        and (res_conf.exclusion_log["reason"] == "inconsistent_market_data").sum() == 2,
        f"reg_status={res_conf.capm_regression['status'].unique().tolist()}, excluded_conflict_rows={(res_conf.exclusion_log['reason'] == 'inconsistent_market_data').sum()}",
    )

    # --- Ca 10 (Lỗi 3): Lệch price_date so với period_month -> loại tháng đó & không dùng tính lợi suất kỳ sau ---
    df_pd = pd.DataFrame(_build_series("SIM_PD", 0, 40, true_beta=1.0))
    df_pd.loc[df_pd["period_month"] == "2022-05", "price_date"] = "2022-06-01"
    res_pd = run_capm_analysis(df_pd, target_company="SIM_PD", peer_companies=["SIM_PD"])
    b_pd = _beta_row(res_pd, "SIM_PD")
    _record(
        "TC_CAPM_10", "price_date lệch period_month -> loại giá sai kỳ & không tính lợi suất kỳ kế tiếp",
        int(b_pd["n_obs"]) == 38
        and (res_pd.exclusion_log["reason"] == "price_date_month_mismatch").sum() == 1
        and (res_pd.capm_input["period_month"].isin(["2022-05", "2022-06"])).sum() == 0,
        f"n_obs={b_pd['n_obs']} (expected 38), mismatch_logged={(res_pd.exclusion_log['reason'] == 'price_date_month_mismatch').sum()}",
    )

    # --- Ca 11 (Lỗi 5a): Mặc định require_price_date=True chặn bản ghi thiếu price_date ---
    df_miss_pd = pd.DataFrame(_build_series("SIM_MISS_PD", 0, 40, true_beta=1.0))
    df_miss_pd.loc[df_miss_pd["period_month"] == "2022-07", "price_date"] = np.nan
    res_miss_pd = run_capm_analysis(df_miss_pd, target_company="SIM_MISS_PD", peer_companies=["SIM_MISS_PD"])
    b_mpd = _beta_row(res_miss_pd, "SIM_MISS_PD")
    _record(
        "TC_CAPM_11", "Mặc định require_price_date=True -> chặn bản ghi thiếu price_date",
        int(b_mpd["n_obs"]) == 38
        and (res_miss_pd.exclusion_log["reason"] == "missing_price_date").sum() == 1
        and (res_miss_pd.capm_input["period_month"].isin(["2022-07", "2022-08"])).sum() == 0,
        f"n_obs={b_mpd['n_obs']} (expected 38), missing_price_date_logged={(res_miss_pd.exclusion_log['reason'] == 'missing_price_date').sum()}",
    )

    # --- Ca 12 (Lỗi 5b): Ngoại lệ tường minh require_price_date=False ghi rõ lý do vào warning & config ---
    res_exc_pd = run_capm_analysis(
        df_miss_pd,
        target_company="SIM_MISS_PD",
        peer_companies=["SIM_MISS_PD"],
        require_price_date=False,
        price_date_exception_reason="Dữ liệu mô phỏng kiểm thử không có ngày giao dịch",
    )
    b_epd = _beta_row(res_exc_pd, "SIM_MISS_PD")
    _record(
        "TC_CAPM_12", "Ngoại lệ require_price_date=False -> ghi rõ ngoại lệ & lý do vào warning/config",
        int(b_epd["n_obs"]) == 40
        and b_epd["status"] == "ok"
        and "Ngoại lệ require_price_date=False" in str(b_epd["warning"])
        and "Dữ liệu mô phỏng kiểm thử" in str(b_epd["warning"])
        and res_exc_pd.config["price_date_exception_reason"] == "Dữ liệu mô phỏng kiểm thử không có ngày giao dịch",
        f"n_obs={b_epd['n_obs']}, warning_logged=True",
    )

    # --- Ca 13 (Lỗi 5c): Tắt require_price_date=False mà không nhập lý do -> bắt buộc ném ValueError ---
    raised_empty = False
    raised_ws = False
    try:
        run_capm_analysis(df_miss_pd, target_company="SIM_MISS_PD", peer_companies=["SIM_MISS_PD"], require_price_date=False)
    except ValueError:
        raised_empty = True
    try:
        run_capm_analysis(
            df_miss_pd,
            target_company="SIM_MISS_PD",
            peer_companies=["SIM_MISS_PD"],
            require_price_date=False,
            price_date_exception_reason="   ",
        )
    except ValueError:
        raised_ws = True
    _record(
        "TC_CAPM_13", "Tắt require_price_date=False nhưng thiếu lý do ngoại lệ -> chặn bằng ValueError",
        raised_empty and raised_ws,
        f"raised_empty={raised_empty}, raised_whitespace={raised_ws}",
    )

    summary_df = pd.DataFrame(records)
    if verbose:
        print("=== CAPM SELF-TEST SUMMARY ===")
        print(summary_df.to_string(index=False))
        print(f"\nDependency versions: {check_required_dependencies()}")
        print(f"ALL {len(summary_df)}/{len(summary_df)} CAPM SELF-TESTS PASSED!")
    return summary_df


if __name__ == "__main__":
    run_self_tests(verbose=True)
