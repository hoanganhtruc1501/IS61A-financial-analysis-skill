import pandas as pd
import numpy as np

def compute_industry_benchmark(df_ratios, peer_set_id="GROUP_5_LOGISTICS", exclude_simulated=True):
    """
    Tính trung vị ngành / mẫu so sánh (industry_median), tứ phân vị (Q1, Q3),
    số lượng doanh nghiệp hợp lệ (peer_count) và độ chênh lệch (gap)
    cho từng chỉ tiêu và từng năm theo chuẩn financial_formulas.md.
    """
    df = df_ratios.copy()

    # 1. Loại bỏ dữ liệu giả định/mô phỏng (SIM_*) khỏi tập tính trung vị ngành thật
    if exclude_simulated:
        is_real = ~df["company_id"].astype(str).str.startswith("SIM_")
    else:
        is_real = pd.Series(True, index=df.index)

    # 2. Chỉ đưa vào tập tính trung vị các quan sát có status == 'ok' và giá trị hữu hạn
    valid_mask = is_real & (df["status"] == "ok") & np.isfinite(df["value"])
    df_valid = df[valid_mask].copy()

    if df_valid.empty:
        # Trả về nguyên bảng với các cột benchmark để trống nếu chưa có dữ liệu thật hợp lệ
        for col in ["industry_median", "industry_q1", "industry_q3", "gap"]:
            df[col] = np.nan
        df["peer_count"] = 0
        df["peer_set_id"] = peer_set_id
        mask_ok = df["status"] == "ok"
        df.loc[mask_ok, "warning"] = (
            df.loc[mask_ok, "warning"].fillna("").astype(str).str.strip()
            + " | Thiếu dữ liệu nhóm so sánh (peer_count = 0)"
        ).str.lstrip(" | ")
        return df

    # 3. Tính các thống kê phân vị trên số liệu chưa làm tròn
    # Phương pháp interpolation="linear" khớp hoàn toàn với QUARTILE.INC trong Excel
    bench = (
        df_valid.groupby(["industry_icb_l3", "year", "metric"], as_index=False)
        .agg(
            industry_median=("value", "median"),
            industry_q1=("value", lambda s: s.quantile(0.25, interpolation="linear")),
            industry_q3=("value", lambda s: s.quantile(0.75, interpolation="linear")),
            peer_count=("company_id", "nunique"),
        )
    )
    bench["peer_set_id"] = peer_set_id

    # 4. Ghép kết quả benchmark trở lại bảng Ratio_Results ban đầu
    df_merged = pd.merge(
        df,
        bench,
        on=["industry_icb_l3", "year", "metric"],
        how="left"
    )

    df_merged["peer_count"] = df_merged["peer_count"].fillna(0).astype(int)
    df_merged["peer_set_id"] = df_merged["peer_set_id"].fillna(peer_set_id)

    # 5. Tính độ chênh lệch: gap = value - industry_median (chỉ tính khi chỉ tiêu hợp lệ và có trung vị)
    can_gap = (df_merged["status"] == "ok") & df_merged["industry_median"].notna()
    df_merged["gap"] = np.where(
        can_gap,
        df_merged["value"] - df_merged["industry_median"],
        np.nan
    )

    # 6. Ghi cảnh báo nếu chỉ tiêu hợp lệ nhưng thiếu nhóm so sánh hoặc cỡ mẫu nhỏ (< 5)
    no_peer = (df_merged["status"] == "ok") & (df_merged["peer_count"] == 0)
    df_merged.loc[no_peer, "warning"] = (
        df_merged.loc[no_peer, "warning"].fillna("").astype(str).str.strip()
        + " | Thiếu dữ liệu nhóm so sánh"
    ).str.lstrip(" | ")

    small_peer = (df_merged["status"] == "ok") & (df_merged["peer_count"] > 0) & (df_merged["peer_count"] < 5)
    df_merged.loc[small_peer, "warning"] = (
        df_merged.loc[small_peer, "warning"].fillna("").astype(str).str.strip()
        + " | Cỡ mẫu so sánh nhỏ (peer_count < 5)"
    ).str.lstrip(" | ")

    # Sắp xếp đúng thứ tự cột chuẩn của bảng Ratio_Results trong data_dictionary.md
    standard_cols = [
        "company_id", "year", "industry_icb_l3", "metric", "value", "unit",
        "industry_median", "industry_q1", "industry_q3", "peer_count",
        "peer_set_id", "gap", "status", "warning", "source"
    ]
    return df_merged[standard_cols]

if __name__ == "__main__":
    from validate_data import validate_and_normalize
    from financial_ratios import compute_financial_ratios

    df_clean, _ = validate_and_normalize("assets/input_template_v2.xlsx")
    df_ratios = compute_financial_ratios(df_clean)
    df_final = compute_industry_benchmark(df_ratios)
    print(df_final.head(15).to_string(index=False))
