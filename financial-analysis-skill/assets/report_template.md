# Báo cáo phân tích tình hình tài chính doanh nghiệp (Mẫu chuẩn IS61A)

> **Lưu ý sử dụng mẫu:** Tệp này là **khung báo cáo (template)** dùng cho `scripts/generate_report.py` và biên soạn báo cáo IS61A (giai đoạn `{{analysis_period}}`, năm hỗ trợ tài chính `{{support_year}}`, mốc giá CAPM `{{capm_anchor_month}}`). Mọi giá trị động dùng placeholder (`{{...}}`). Khi thiếu dữ liệu hoặc phép tính không hợp lệ, hiển thị **`N/A`** kèm mã `status` chuẩn (`ok`, `missing_input`, `zero_denominator`, `invalid_denominator`, `invalid_input`, `not_comparable`, `not_applicable`) và `warning` — **không** thay ô thiếu bằng `0`, **không** trộn dữ liệu mô phỏng (`SIM_*`) vào báo cáo thật, **không** chèn số liệu `TMS` thật chưa được xác minh.

---

## 1. Tổng quan doanh nghiệp và phạm vi phân tích

- **Doanh nghiệp mục tiêu (`company_id`):** `{{company_id}}` — `{{company_name}}`
- **Nhóm ngành (ICB L3):** `{{industry_icb_l3}}` (mã gốc: `{{industry_icb_l3_raw}}`, phiên bản: `{{icb_version}}`, nguồn: `{{classification_source}}`; nếu chưa xác minh thì ghi `N/A` và gắn cảnh báo mẫu cố định)
- **Mẫu so sánh của nhóm (`peer_set_id`):** `{{peer_set_id}}` (mặc định `GROUP_5_LOGISTICS`: `GMD`, `VSC`, `TMS`, `PVT`, `HAH`; quy ước bao gồm mục tiêu: `{{peer_inclusion_policy}}`, `peer_count = {{peer_count}}`)
- **Giai đoạn phân tích:** `{{analysis_period}}` (năm hỗ trợ tài chính: `{{support_year}}`; kỳ ước lượng CAPM riêng: `{{capm_start_month}}` – `{{capm_end_month}}`, mốc giá `{{capm_anchor_month}}`)
- **Phạm vi BCTC & kiểm toán:** `{{statement_scope}}` (`consolidated` / `separate`), kiểm toán: `{{audited}}`, ý kiến kiểm toán: `{{audit_opinion}}`, trình bày lại: `{{restated}}`
- **Tiền tệ & đơn vị lưu chuẩn:** `{{currency}}` (lưu máy `money` theo quy ước đã chốt, hiển thị báo cáo theo `{{display_unit}}`, ví dụ `triệu VND` hoặc `tỷ VND`)
- **Nguồn tham chiếu / commit / ngày lập:** `{{run_timestamp}}` | `{{source_commit_sha}}` | `{{validator_status}}`

| Chỉ tiêu tóm tắt ({{latest_year}}) | Giá trị | Đơn vị hiển thị | So với kỳ trước | Benchmark (`peer_count={{peer_count}}`) | `status` | `warning` |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Doanh thu thuần (`revenue`) | `{{revenue_2025}}` | `{{display_unit}}` | `{{revenue_growth_2025}}` | `{{benchmark_revenue_2025}}` | `{{status_revenue}}` | `{{warning_revenue}}` |
| LNST toàn DN (`net_income`) | `{{net_income_2025}}` | `{{display_unit}}` | `{{net_income_growth_2025}}` | `{{benchmark_net_income_2025}}` | `{{status_ni}}` | `{{warning_ni}}` |
| Dòng tiền HĐKD (`operating_cash_flow`) | `{{ocf_2025}}` | `{{display_unit}}` | `{{ocf_growth_2025}}` | `{{benchmark_ocf_2025}}` | `{{status_ocf}}` | `{{warning_ocf}}` |
| `ROS` / `ROA` / `ROE` | `{{ros_2025}}` / `{{roa_2025}}` / `{{roe_2025}}` | `%` (đpt khi so sánh) | `{{delta_ros_2025}}` | `{{median_roe_2025}}` | `{{status_roe}}` | `{{warning_roe}}` |
| `CCC` (proxy) | `{{ccc_2025}}` | `ngày` | `{{delta_ccc_2025}}` | `{{median_ccc_2025}}` | `{{status_ccc}}` | `{{warning_ccc}}` |

---

## 2. Chất lượng dữ liệu và kiểm soát đầu vào (`validate_data.py`)

- **Tổng quan kiểm tra workbook:** `{{validation_is_valid}}` | Lỗi chặn (`ERROR`): `{{validation_error_count}}` | Cảnh báo (`WARNING`): `{{validation_warning_count}}` | Nhật ký: `{{validation_log_path}}`
- **Số dòng đã nạp:** `Financials`: `{{rows_financials}}` | `Market_Monthly`: `{{rows_market_monthly}}` | `Transport_Operations`: `{{rows_transport_ops}}` | `Sources`: `{{rows_sources}}`
- **Quy tắc xử lý thiếu & ngoại lệ:** Ô trống không thay bằng `0`; `N/A` để trống `value` trong `Ratio_Results`; hệ số `unit` nhân đúng 1 lần; không tự sửa số liệu gốc khi lệch đối chiếu.

| Hạng mục kiểm tra | Trạng thái | Chi tiết / Chênh lệch (`{{tie_out_diff}}`) | Xử lý / Ghi chú |
| :--- | :---: | :--- | :--- |
| Sheet & header (9 sheet, 74 cột `Financials`, 63 `Formula_Index`) | `{{check_headers_status}}` | `{{check_headers_detail}}` | `{{check_headers_action}}` |
| Khóa trùng & kỳ (`{{data_span}}`, mốc CAPM `{{capm_anchor_month}}`) | `{{check_keys_status}}` | `{{check_keys_detail}}` | `{{check_keys_action}}` |
| Phạm vi BCTC (`consolidated`/`separate`) & tiền tệ | `{{check_scope_fx_status}}` | `{{check_scope_fx_detail}}` | `{{check_scope_fx_action}}` |
| Đối chiếu BCĐKT (`assets_end = liab + equity_end`) | `{{check_bs_tieout_status}}` | `{{check_bs_tieout_diff}}` | `{{check_bs_tieout_action}}` |
| Đối chiếu LCTT (`NCF = CFO+CFI+CFF`, `cash_end`) | `{{check_cf_tieout_status}}` | `{{check_cf_tieout_diff}}` | `{{check_cf_tieout_action}}` |
| Truy vết nguồn (`Sources`) | `{{check_sources_status}}` | `{{check_sources_detail}}` | `{{check_sources_action}}` |

---

## 3. Hệ thống chỉ tiêu tài chính ({{analysis_period}})

> Quy ước: không cộng hoặc lấy trung bình cộng giản đơn các tỷ lệ biên/vòng quay/số ngày theo kỳ ngắn hơn; biến thể `*_CREDIT` tách riêng với proxy `revenue`/`cogs`.

| Nhóm chỉ tiêu | Mã chỉ tiêu (`metric`) | 2021 | 2022 | 2023 | 2024 | 2025 | Đơn vị | `status` | `warning` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Sinh lời | `gross_margin`, `ebit_margin`, `ebitda_margin`, `ROS`, `ROA`, `ROE`, `ROE_PARENT` | `{{prof_21}}` | `{{prof_22}}` | `{{prof_23}}` | `{{prof_24}}` | `{{prof_25}}` | `ratio` | `{{prof_status}}` | `{{prof_warning}}` |
| Thanh khoản | `current_ratio`, `quick_ratio`, `cash_ratio`, `working_capital` | `{{liq_21}}` | `{{liq_22}}` | `{{liq_23}}` | `{{liq_24}}` | `{{liq_25}}` | `times` / `money` | `{{liq_status}}` | `{{liq_warning}}` |
| Hiệu quả HĐ | `ATO`, `fixed_asset_turnover`, `inventory_turnover`, `receivables_turnover`, `payables_turnover` | `{{eff_21}}` | `{{eff_22}}` | `{{eff_23}}` | `{{eff_24}}` | `{{eff_25}}` | `times` | `{{eff_status}}` | `{{eff_warning}}` |
| Cơ cấu vốn & trả nợ | `liabilities_to_assets`, `liabilities_to_equity`, `debt_to_assets`, `debt_to_equity`, `interest_coverage`, `net_debt`, `net_debt_to_ebitda` | `{{sol_21}}` | `{{sol_22}}` | `{{sol_23}}` | `{{sol_24}}` | `{{sol_25}}` | `ratio` / `times` / `money` | `{{sol_status}}` | `{{sol_warning}}` |
| Tăng trưởng | `revenue_growth`, `net_income_growth`, `asset_growth`, `equity_growth`, `ocf_growth`, `revenue_cagr` | `{{gr_21}}` | `{{gr_22}}` | `{{gr_23}}` | `{{gr_24}}` | `{{gr_25}}` | `ratio` | `{{gr_status}}` | `{{gr_warning}}` |
| Dòng tiền | `ocf_margin`, `ocf_to_net_income`, `ocf_to_debt`, `FCF`, `capex_to_revenue` | `{{cf_21}}` | `{{cf_22}}` | `{{cf_23}}` | `{{cf_24}}` | `{{cf_25}}` | `ratio` / `times` / `money` | `{{cf_status}}` | `{{cf_warning}}` |
| Vốn lưu động & CCC | `DSO`, `DIO`, `DPO`, `CCC` (+ biến thể `*_CREDIT` tách riêng) | `{{wc_21}}` | `{{wc_22}}` | `{{wc_23}}` | `{{wc_24}}` | `{{wc_25}}` | `days` / `times` | `{{wc_status}}` | `{{wc_warning}}` |
| Thị trường | `EPS`, `market_cap`, `PE`, `PB` (`price_date`: `{{price_date}}`, phương pháp: `{{valuation_method}}`) | `{{mkt_21}}` | `{{mkt_22}}` | `{{mkt_23}}` | `{{mkt_24}}` | `{{mkt_25}}` | `VND/share` / `VND` / `times` | `{{mkt_status}}` | `{{mkt_warning}}` |
| Đặc thù vận tải | `port_utilization`, `port_revenue_per_teu`, `shipping_revenue_per_teu`, `revenue_per_ton`, `fuel_cost_ratio`, `segment_margin`, `fixed_asset_intensity`, `fleet_dwt_per_vessel`, `fleet_teu_per_vessel` | `{{ops_21}}` | `{{ops_22}}` | `{{ops_23}}` | `{{ops_24}}` | `{{ops_25}}` | theo phân khúc | `{{ops_status}}` | `{{ops_warning}}` |

---

## 4. Phân tích chiều ngang và chiều dọc ({{analysis_period}})

- **Chiều ngang (năm gốc `{{base_year}} = 100` điểm):** `trend_index_revenue` = `{{trend_rev_2025}}`, `trend_index_assets_end` = `{{trend_assets_2025}}`, `trend_index_operating_cash_flow` = `{{trend_ocf_2025}}`. Không nối giả qua năm thiếu dữ liệu; khi kỳ trước âm/0 thì `horizontal_growth` = `N/A` (vẫn nêu chênh lệch tuyệt đối nếu đủ điều kiện).
- **Chiều dọc (common-size):** Tỷ trọng KQKD theo `revenue` (`vertical_is_cogs`: `{{vis_cogs_2025}}`, `vertical_is_net_income`: `{{vis_ni_2025}}`); tỷ trọng BCĐKT theo `assets_end` (`vertical_bs_net_ppe_end`: `{{vbs_ppe_2025}}`, `vertical_bs_total_liabilities`: `{{vbs_liab_2025}}`, `vertical_bs_equity_end`: `{{vbs_eq_2025}}`). Không cộng trùng tỷ trọng lồng nhau.
- **Ghi chú diễn giải:** `{{horizontal_vertical_narrative}}` (trạng thái: `{{hv_status}}`, cảnh báo: `{{hv_warning}}`).

---

## 5. Phân tích DuPont 3 yếu tố (toàn doanh nghiệp)

- **Đẳng thức:** `ROE_DUPONT = ROS * ATO * EM` (đối chiếu `ROE` trực tiếp trên số chưa làm tròn; nếu VCSH đầu/cuối đổi dấu thì gắn `not_comparable` cho benchmark).
- **Phân rã thay thế liên hoàn (thứ tự `ROS -> ATO -> EM`):** `ΔROE` = `{{delta_roe_total}}` đpt (`ΔROS`: `{{contrib_ros}}`, `ΔATO`: `{{contrib_ato}}`, `ΔEM`: `{{contrib_em}}`).

| Năm | `ROS` | `ATO` (lần) | `EM` (lần) | `ROA` (đối chiếu `ROS*ATO`) | `ROE_DUPONT` | `ROE` trực tiếp | Chênh lệch đối chiếu | `status` / `warning` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 2021 | `{{ros_21}}` | `{{ato_21}}` | `{{em_21}}` | `{{roa_21}}` | `{{roe_dp_21}}` | `{{roe_21}}` | `{{dupont_diff_21}}` | `{{dupont_warn_21}}` |
| 2022 | `{{ros_22}}` | `{{ato_22}}` | `{{em_22}}` | `{{roa_22}}` | `{{roe_dp_22}}` | `{{roe_22}}` | `{{dupont_diff_22}}` | `{{dupont_warn_22}}` |
| 2023 | `{{ros_23}}` | `{{ato_23}}` | `{{em_23}}` | `{{roa_23}}` | `{{roe_dp_23}}` | `{{roe_23}}` | `{{dupont_diff_23}}` | `{{dupont_warn_23}}` |
| 2024 | `{{ros_24}}` | `{{ato_24}}` | `{{em_24}}` | `{{roa_24}}` | `{{roe_dp_24}}` | `{{roe_24}}` | `{{dupont_diff_24}}` | `{{dupont_warn_24}}` |
| 2025 | `{{ros_25}}` | `{{ato_25}}` | `{{em_25}}` | `{{roa_25}}` | `{{roe_dp_25}}` | `{{roe_25}}` | `{{dupont_diff_25}}` | `{{dupont_warn_25}}` |

---

## 6. So sánh trung vị và tứ phân vị (Benchmarking)

- **Nhãn bắt buộc:** Khi chỉ dùng mẫu 5 doanh nghiệp (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), gọi là **trung vị mẫu so sánh** (`peer_set_id = {{peer_set_id}}`), không gọi là trung vị toàn ngành.
- **Quy ước tính:** `MEDIAN` / `QUARTILE.INC` (Excel) tương đương `median()` / `quantile(interpolation="linear")` (Pandas) trên số chưa làm tròn; nếu `peer_count = 0` thì giữ `value` hợp lệ, để trống `industry_median`/`industry_q1`/`industry_q3`/`gap` và ghi `warning`.

| Chỉ tiêu | `value` ({{latest_year}}) | `industry_q1` | `industry_median` | `industry_q3` | `gap` (`value - median`) | `peer_count` | Vùng phân vị / Ghi chú |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `ROS` | `{{ros_25}}` | `{{q1_ros_25}}` | `{{med_ros_25}}` | `{{q3_ros_25}}` | `{{gap_ros_25}}` | `{{n_ros_25}}` | `{{pos_ros_25}}` |
| `ROE` | `{{roe_25}}` | `{{q1_roe_25}}` | `{{med_roe_25}}` | `{{q3_roe_25}}` | `{{gap_roe_25}}` | `{{n_roe_25}}` | `{{pos_roe_25}}` |
| `ATO` | `{{ato_25}}` | `{{q1_ato_25}}` | `{{med_ato_25}}` | `{{q3_ato_25}}` | `{{gap_ato_25}}` | `{{n_ato_25}}` | `{{pos_ato_25}}` |
| `current_ratio` | `{{cr_25}}` | `{{q1_cr_25}}` | `{{med_cr_25}}` | `{{q3_cr_25}}` | `{{gap_cr_25}}` | `{{n_cr_25}}` | `{{pos_cr_25}}` |
| `debt_to_equity` | `{{dte_25}}` | `{{q1_dte_25}}` | `{{med_dte_25}}` | `{{q3_dte_25}}` | `{{gap_dte_25}}` | `{{n_dte_25}}` | `{{pos_dte_25}}` |
| `ocf_margin` | `{{ocfm_25}}` | `{{q1_ocfm_25}}` | `{{med_ocfm_25}}` | `{{q3_ocfm_25}}` | `{{gap_ocfm_25}}` | `{{n_ocfm_25}}` | `{{pos_ocfm_25}}` |
| `CCC` | `{{ccc_25}}` | `{{q1_ccc_25}}` | `{{med_ccc_25}}` | `{{q3_ccc_25}}` | `{{gap_ccc_25}}` | `{{n_ccc_25}}` | `{{pos_ccc_25}}` |

---

## 7. Mô hình hồi quy và CAPM (bảng riêng ngoài `Ratio_Results`)

- **Kỳ dữ liệu tháng (`Market_Monthly`):** `{{capm_start_month}}` – `{{capm_end_month}}` (mốc giá `{{capm_anchor_month}}` chỉ dùng làm giá tham chiếu đầu kỳ ước lượng CAPM; tách biệt với giai đoạn BCTC `{{analysis_period}}`; `n_obs = {{capm_n_obs}}`, tối thiểu `36`, khuyến nghị `60`).
- **Chỉ số tham chiếu & Rf:** `{{market_index_id}}` | `Rf_annual` = `{{rf_annual}}` | Quy đổi tháng: `{{rf_monthly_method}}` | Covariance: `{{capm_covariance_type}}` (`OLS` / `HC3` / `HAC`).
- **Ước lượng chi phí vốn chủ sở hữu:** `Ke = Rf_annual + beta * ERP_annual` = `{{cost_of_equity}}` (giả định `ERP_annual`: `{{erp_annual}}`, ngày định giá: `{{valuation_date}}`, `status`: `{{capm_status}}`).

| Hạng mục CAPM | Giá trị | Sai số chuẩn / CI 95% | `t-stat` / `p-value` | Ghi chú / `warning` |
| :--- | :---: | :---: | :---: | :--- |
| `alpha` (tháng) | `{{capm_alpha}}` | `{{capm_alpha_se}}` (`{{capm_alpha_ci}}`) | `{{capm_alpha_t}}` / `{{capm_alpha_p}}` | `{{capm_alpha_note}}` |
| `beta` | `{{capm_beta}}` | `{{capm_beta_se}}` (`{{capm_beta_ci}}`) | `{{capm_beta_t}}` / `{{capm_beta_p}}` | Không diễn giải là nhân quả hay toàn bộ rủi ro |
| `R²` / `Adj. R²` / `F-stat` | `{{capm_r2}}` / `{{capm_adj_r2}}` | `VIF = {{capm_vif}}` | `F = {{capm_f_stat}}` (`p = {{capm_f_p}}`) | `{{capm_model_note}}` |
| Chẩn đoán (Breusch–Pagan / Breusch–Godfrey lag 1) | `{{diag_bp_stat}}` / `{{diag_bg_stat}}` | `lag = {{diag_bg_lag}}` | `p = {{diag_bp_p}}` / `{{diag_bg_p}}` | `{{diag_conclusion}}` |

### 7.1. Thống kê mô tả các biến hồi quy

| Biến hồi quy | `n_obs` | Trung bình (`mean`) | Độ lệch chuẩn (`std`) | Nhỏ nhất (`min`) | Trung vị (`p50`) | Lớn nhất (`max`) | `status` | `warning` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Lợi suất vượt trội cổ phiếu (`R_i - Rf`) | `{{capm_desc_ri_n}}` | `{{capm_desc_ri_mean}}` | `{{capm_desc_ri_std}}` | `{{capm_desc_ri_min}}` | `{{capm_desc_ri_p50}}` | `{{capm_desc_ri_max}}` | `{{capm_desc_ri_status}}` | `{{capm_desc_ri_warn}}` |
| Lợi suất vượt trội thị trường (`R_m - Rf`) | `{{capm_desc_rm_n}}` | `{{capm_desc_rm_mean}}` | `{{capm_desc_rm_std}}` | `{{capm_desc_rm_min}}` | `{{capm_desc_rm_p50}}` | `{{capm_desc_rm_max}}` | `{{capm_desc_rm_status}}` | `{{capm_desc_rm_warn}}` |
| Lợi suất phi rủi ro tháng (`risk_free_rate`) | `{{capm_desc_rf_n}}` | `{{capm_desc_rf_mean}}` | `{{capm_desc_rf_std}}` | `{{capm_desc_rf_min}}` | `{{capm_desc_rf_p50}}` | `{{capm_desc_rf_max}}` | `{{capm_desc_rf_status}}` | `{{capm_desc_rf_warn}}` |

### 7.2. Ma trận tương quan các biến hồi quy

| Biến | `R_i - Rf` | `R_m - Rf` | `risk_free_rate` | Ghi chú / `warning` |
| :--- | :---: | :---: | :---: | :--- |
| `R_i - Rf` | `1.00` | `{{corr_ri_rm}}` | `{{corr_ri_rf}}` | `{{corr_ri_note}}` |
| `R_m - Rf` | `{{corr_rm_ri}}` | `1.00` | `{{corr_rm_rf}}` | `{{corr_rm_note}}` |
| `risk_free_rate` | `{{corr_rf_ri}}` | `{{corr_rf_rm}}` | `1.00` | `{{corr_rf_note}}` |

### 7.3. So sánh Beta của TMS với GMD, VSC, PVT và HAH

| Mã DN | Kỳ ước lượng (`n_obs`) | `beta` | Sai số chuẩn / CI 95% | `R²` | Chênh lệch `beta` so với `TMS` | `status` | `warning` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `TMS` (mục tiêu) | `{{beta_tms_n}}` | `{{beta_tms}}` | `{{beta_tms_se}}` (`{{beta_tms_ci}}`) | `{{beta_tms_r2}}` | `0.00` | `{{beta_tms_status}}` | `{{beta_tms_warn}}` |
| `GMD` | `{{beta_gmd_n}}` | `{{beta_gmd}}` | `{{beta_gmd_se}}` (`{{beta_gmd_ci}}`) | `{{beta_gmd_r2}}` | `{{beta_diff_gmd_tms}}` | `{{beta_gmd_status}}` | `{{beta_gmd_warn}}` |
| `VSC` | `{{beta_vsc_n}}` | `{{beta_vsc}}` | `{{beta_vsc_se}}` (`{{beta_vsc_ci}}`) | `{{beta_vsc_r2}}` | `{{beta_diff_vsc_tms}}` | `{{beta_vsc_status}}` | `{{beta_vsc_warn}}` |
| `PVT` | `{{beta_pvt_n}}` | `{{beta_pvt}}` | `{{beta_pvt_se}}` (`{{beta_pvt_ci}}`) | `{{beta_pvt_r2}}` | `{{beta_diff_pvt_tms}}` | `{{beta_pvt_status}}` | `{{beta_pvt_warn}}` |
| `HAH` | `{{beta_hah_n}}` | `{{beta_hah}}` | `{{beta_hah_se}}` (`{{beta_hah_ci}}`) | `{{beta_hah_r2}}` | `{{beta_diff_hah_tms}}` | `{{beta_hah_status}}` | `{{beta_hah_warn}}` |

### 7.4. Giải thích sự khác biệt về rủi ro thị trường giữa các doanh nghiệp

- **Tóm tắt so sánh rủi ro hệ thống:** `{{beta_comparison_summary}}`
- **Các yếu tố giải thích khác biệt (mô hình kinh doanh cảng/tàu/logistics, đòn bẩy tài chính, thanh khoản cổ phiếu, quy mô):** `{{beta_risk_drivers}}`
- **Cảnh báo diễn giải (`status` / `warning`):** `{{beta_comparison_warning}}` (không diễn giải `beta` là quan hệ nhân quả hay toàn bộ rủi ro của doanh nghiệp).

---

## 8. Nhận định tổng hợp (`WHAT -> WHY -> SO WHAT -> WHAT NEXT`)

- **Phát hiện 1 (`{{finding_1_metric}}`):** `{{finding_1_what}}` — *Giả thuyết/bằng chứng:* `{{finding_1_why}}` — *Hàm ý:* `{{finding_1_so_what}}` — *Kiểm tra tiếp:* `{{finding_1_what_next}}` (`status`: `{{finding_1_status}}`, nguồn: `{{finding_1_source}}`).
- **Phát hiện 2 (`{{finding_2_metric}}`):** `{{finding_2_what}}` — *Giả thuyết/bằng chứng:* `{{finding_2_why}}` — *Hàm ý:* `{{finding_2_so_what}}` — *Kiểm tra tiếp:* `{{finding_2_what_next}}` (`status`: `{{finding_2_status}}`, nguồn: `{{finding_2_source}}`).
- **Phát hiện 3 (`{{finding_3_metric}}`):** `{{finding_3_what}}` — *Giả thuyết/bằng chứng:* `{{finding_3_why}}` — *Hàm ý:* `{{finding_3_so_what}}` — *Kiểm tra tiếp:* `{{finding_3_what_next}}` (`status`: `{{finding_3_status}}`, nguồn: `{{finding_3_source}}`).
- **Tín hiệu trái chiều & đối chiếu lợi nhuận – dòng tiền:** `{{cross_signal_note}}` (không đồng nhất tương quan với quan hệ nhân quả).

---

## 9. Đề xuất giải pháp và lộ trình ({{roadmap_period}})

> Mọi đề xuất dưới đây là tham mưu phân tích có điều kiện, không phải cam kết doanh nghiệp hay khuyến nghị đầu tư cá nhân; cần cân bằng ESG, cổ đông và khả năng trả nợ.

| Trụ cột giải pháp | Nội dung hành động | Mục tiêu định lượng & kỳ gốc | Lộ trình / Người chịu trách nhiệm | Rủi ro & KPI giám sát |
| :--- | :--- | :--- | :--- | :--- |
| Vốn lưu động & thu hồi công nợ | `{{sol_wc_action}}` | `{{sol_wc_target}}` | `{{sol_wc_timeline_owner}}` | `{{sol_wc_risk_kpi}}` |
| Khai thác tài sản & CAPEX | `{{sol_capex_action}}` | `{{sol_capex_target}}` | `{{sol_capex_timeline_owner}}` | `{{sol_capex_risk_kpi}}` |
| Cấu trúc nợ & thanh khoản | `{{sol_debt_action}}` | `{{sol_debt_target}}` | `{{sol_debt_timeline_owner}}` | `{{sol_debt_risk_kpi}}` |
| ESG, nhiên liệu & quản trị | `{{sol_esg_action}}` | `{{sol_esg_target}}` | `{{sol_esg_timeline_owner}}` | `{{sol_esg_risk_kpi}}` |

---

## 10. Hạn chế, rủi ro phương pháp và đạo đức AI

- **Hạn chế dữ liệu & mẫu:** `{{data_limitations}}` (cỡ mẫu nhỏ 5 doanh nghiệp, khác biệt mô hình cảng/tàu/giao nhận, thiếu trường `N/A` nếu chưa công bố, mã ICB L3 chưa xác minh).
- **Hạn chế mô hình & định giá:** `{{model_limitations}}` (tương quan ≠ nhân quả, độ nhạy kỳ ước lượng CAPM, giả định `ERP`, `FCF` đơn giản khác `FCFF`/`FCFE`).
- **Kiểm soát AI & bảo mật:** Không đưa thông tin cá nhân, số liệu nội bộ chưa công bố hoặc thông tin ảnh hưởng giá chứng khoán lên AI; mọi số liệu/nhận định do AI hỗ trợ phải đối chiếu nguồn gốc và kê khai Mẫu 1 (`{{ai_disclosure_ref}}`).

---

## 11. Nguồn dữ liệu và tài liệu tham chiếu

- **BCTC & công bố chính thức:** `{{primary_filings_list}}` (đối chiếu chi tiết từng ô tại sheet `Sources`).
- **Tài liệu Skill & học phần:** `data_dictionary.md`, `financial_formulas.md`, `industry_benchmark.md`, `regression_guidelines.md`, `ethics.md`, `assets/input_template.xlsx`, `scripts/validate_data.py`, `{{course_references}}`.
- **Quy ước đã xác định & ghi chú đối chiếu:** Mã trạng thái `invalid_input` và đơn vị tiền tệ lưu chuẩn `VND` đã được xác định trong `references/data_dictionary.md`; các điểm còn mở nếu có: `{{unresolved_issues_note}}` (ví dụ `ISC-02`, `ISC-06`).
- **Tích hợp `generate_report.py`:** `{{generate_report_integration_note}}` (cần phối hợp thành viên phụ trách script để đọc template và thay thế placeholder `{{...}}` đúng chuẩn).
