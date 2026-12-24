# Kiểm thử nghiệm thu IS61A

## 1. Cách chạy

Phiên bản kiểm thử [6095bad](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/6095bade0046941a76f63c7b208f4627b41fd7c3) trên nhánh `work/tests`. Dùng Python 3.12 và chạy từ thư mục gốc. Lệnh cuối ghi ra một thư mục riêng cho bộ mô phỏng.

```bash
python -m pip install -r requirements.txt
python -m compileall financial-analysis-skill/scripts
python -m pytest tests/ --collect-only -q
python -m pytest tests/ -v --tb=short -rsf
python tests/test_formulas.py
python financial-analysis-skill/scripts/run_analysis.py tests/sample_data.xlsx --output-dir outputs/acceptance --target-company SIM_B --peers SIM_A,SIM_B --data-mode simulated
```

Đối chiếu [báo cáo nghiệm thu](test_report.md) và [nhật ký](test_log.txt). Lệnh chạy trực tiếp chỉ thực thi nhóm công thức, đã nằm trong lượt pytest toàn bộ.

## 2. Phạm vi nghiệm thu

| STT | Tình huống | Ca kiểm thử hoặc mã đối chiếu | Điều kiện đạt |
|---:|---|---|---|
| 1 | Workbook hợp lệ | test_dictionary_and_excel_headers, test_exported_formula | Khớp từ điển và 63 mã sau khi xuất |
| 2 | Thiếu đầu kỳ hoặc cuối kỳ | E01, test_excel_input_boundary | ROA trống, missing_input |
| 3 | Mẫu số 0 | E02 | Không ghi 0 thay kết quả |
| 4 | Lợi nhuận âm | E04 | ROS âm vẫn hợp lệ |
| 5 | Vốn chủ sở hữu âm hoặc đổi dấu | test_edge_zero_negative_equity_scope_and_proxy_credit | Phân biệt invalid_denominator và not_comparable |
| 6 | Doanh thu 0 hoặc âm | test_excel_input_boundary, test_negative_revenue_and_component_balance_invalid_input | Chặn đúng tỷ số, giữ chỉ tiêu độc lập |
| 7 | Văn bản trong ô tiền mặt | test_excel_input_boundary | INVALID_NUMERIC_INPUT, ảnh hưởng cash_ratio, ROE giữ nguyên |
| 8 | Trùng khóa | E09 | DUPLICATE_KEY |
| 9 | Đơn vị và tiền tệ | E10, test_invalid_currency_rejected_in_financials_and_transport_ops | Phát hiện sai đơn vị hoặc mã tiền tệ |
| 10 | Khác phạm vi | E05 | Không so sánh tăng trưởng |
| 11 | Kỳ 6 và 12 tháng | test_period_length_6m_vs_12m_blocked | Chặn so sánh kỳ khác nhau |
| 12 | Mẫu đối chứng nhỏ | B01–B02 | Tách trạng thái chỉ tiêu và mức độ đủ mẫu |
| 13 | Không khai thác hoạt động đặc thù | test_09_industry_specific_transport_ratios | not_applicable |
| 14 | Trùng phân khúc | test_17_transport_segment_keys_and_duplicates, test_transport_all_and_total_segment_no_suffix | Loại khóa trùng khỏi benchmark, không nhân đôi kết quả |
| 15 | 35 tháng | C01, C12 | Không ước lượng hoặc so sánh khi thiếu tháng |
| 16 | Thị trường không biến động | C08 | Không trả beta giả |
| 17 | Beta âm | C04 | Bảo toàn dấu và kiểm tra Ke |
| 18 | Tháng thiếu hoặc thị trường mâu thuẫn | C09, test_inconsistent_market_data_and_price_date_enforcement | Không nối qua tháng thiếu hoặc trộn chuỗi mâu thuẫn |
| 19 | Mẫu trống | test_template_mode_passes_empty_template, test_empty_workbook_rejected_in_data_mode | Chỉ chấp nhận trong chế độ template |
| 20 | Nhầm dữ liệu mô phỏng thành dữ liệu thật | test_real_mode_rejects_synthetic_5co_demo_workbook, test_data_modes_auto_real_simulated_and_no_sim_in_real_benchmark | Không đưa dữ liệu mô phỏng vào đối chứng thật |

## 3. Dữ liệu thử và hợp đồng đầu ra

- `sample_data.xlsx` giữ hai quan sát Lumen SIM_A bằng USD và bổ sung SIM_B theo ví dụ A.2, quy đổi sang VND với hệ số 1. Mẫu có 9 sheet đúng thứ tự và 74 trường Financials. Mục ghi chú cũ và 16 biến đổi được lưu ở cuối Source. Sources lưu dấu vết doanh thu mô phỏng. Ô trống là dữ liệu thiếu. SIM_B không có mã ICB có thật.
- `expected_results.xlsx` giữ 5 kết quả Lumen tại Expected. Formula63 chứa giá trị tính độc lập, phép thế số, đơn vị, sai số và căn cứ. Cases chứa mã lỗi và cảnh báo. Benchmark và CAPM kiểm tra riêng. Không đọc đầu ra sản xuất để đặt kỳ vọng.
- V01 · `validate_data.validate_workbook` và `test_workbook_schema_and_trace` kiểm tra số cột, thứ tự, mã duy nhất, khóa, bản ghi mô phỏng, kết quả trống, nguồn, nội dung tệp không bị sửa. Kỳ vọng workbook hợp lệ với cảnh báo SIM, thiếu ICB và kỳ hỗ trợ. Lượng kiểm tra chéo. **Đạt**.
- R01 kiểm tra ROA, ROE, FCF sau khi xuất báo cáo. R02 kiểm tra N/A, cảnh báo và trạng thái của giá trị thiếu. Cả hai được đối chiếu thêm ở `test_integration.py`.
- Ratio_Results có 15 cột và khóa company_id, year, metric duy nhất. Trước benchmark, trường so sánh để trống. Industry_Benchmark có 12 cột. CAPM luôn ở bảng riêng. So sánh số chưa làm tròn, sai số tuyệt đối 1e-9, tương đối 1e-10 cho Formula63. Loại money chấp nhận nhãn VND sau chuẩn hóa. Chênh lệch 0,08 giữa hai tỷ lệ là 8 điểm phần trăm.

## 4. Ma trận 63 công thức

Đầu vào SIM_B năm 2025, cùng phạm vi hợp nhất. Dữ liệu 2024 dùng cho tăng trưởng, 2021 làm gốc xu hướng và CAGR. Tỷ số lưu thập phân. Mỗi ca yêu cầu status ok, nguồn không rỗng và đơn vị đúng. Cảnh báo không chặn được giữ nguyên. Mã F50–F54 thuộc Trung, các mã khác thuộc Công. Mỗi dòng F01–F63 có một ca `test_exported_formula` tương ứng.

| ID | Mã kết quả | Hàm | Tính độc lập | Kỳ vọng | Đơn vị | Kết quả |
|---|---|---|---|---:|---|---|
| F01 | `gross_margin` | calculate_financial_ratios | `480/1200` | 0.4 | ratio | Đạt |
| F02 | `ebit_margin` | calculate_financial_ratios | `175/1200` | 0.145833333333 | ratio | Đạt |
| F03 | `ebitda_margin` | calculate_financial_ratios | `225/1200` | 0.1875 | ratio | Đạt |
| F04 | `ROS` | calculate_financial_ratios | `120/1200` | 0.1 | ratio | Đạt |
| F05 | `ROA` | calculate_financial_ratios | `120/1500` | 0.08 | ratio | Đạt |
| F06 | `ROE` | calculate_financial_ratios | `120/600` | 0.2 | ratio | Đạt |
| F07 | `ROE_PARENT` | calculate_financial_ratios | `100/550` | 0.181818181818 | ratio | Đạt |
| F08 | `current_ratio` | calculate_financial_ratios | `550/400` | 1.375 | times | Đạt |
| F09 | `quick_ratio` | calculate_financial_ratios | `(550-110)/400` | 1.1 | times | Đạt |
| F10 | `cash_ratio` | calculate_financial_ratios | `150/400` | 0.375 | times | Đạt |
| F11 | `working_capital` | calculate_financial_ratios | `150e9` | 150000000000 | money | Đạt |
| F12 | `ATO` | calculate_financial_ratios | `1200/1500` | 0.8 | times | Đạt |
| F13 | `fixed_asset_turnover` | calculate_financial_ratios | `1200/900` | 1.33333333333 | times | Đạt |
| F14 | `inventory_turnover` | calculate_financial_ratios | `720/100` | 7.2 | times | Đạt |
| F15 | `receivables_turnover` | calculate_financial_ratios | `1200/180` | 6.66666666667 | times | Đạt |
| F16 | `payables_turnover` | calculate_financial_ratios | `720/80` | 9 | times | Đạt |
| F17 | `liabilities_to_assets` | calculate_financial_ratios | `950/1600` | 0.59375 | ratio | Đạt |
| F18 | `liabilities_to_equity` | calculate_financial_ratios | `950/650` | 1.46153846154 | times | Đạt |
| F19 | `debt_to_assets` | calculate_financial_ratios | `500/1600` | 0.3125 | ratio | Đạt |
| F20 | `debt_to_equity` | calculate_financial_ratios | `500/650` | 0.769230769231 | times | Đạt |
| F21 | `interest_coverage` | calculate_financial_ratios | `175/25` | 7 | times | Đạt |
| F22 | `net_debt` | calculate_financial_ratios | `350e9` | 350000000000 | money | Đạt |
| F23 | `net_debt_to_ebitda` | calculate_financial_ratios | `350/225` | 1.55555555556 | times | Đạt |
| F24 | `revenue_growth` | calculate_financial_ratios | `200/1000` | 0.2 | ratio | Đạt |
| F25 | `net_income_growth` | calculate_financial_ratios | `20/100` | 0.2 | ratio | Đạt |
| F26 | `asset_growth` | calculate_financial_ratios | `200/1400` | 0.142857142857 | ratio | Đạt |
| F27 | `equity_growth` | calculate_financial_ratios | `100/550` | 0.181818181818 | ratio | Đạt |
| F28 | `ocf_growth` | calculate_financial_ratios | `30/150` | 0.2 | ratio | Đạt |
| F29 | `revenue_cagr` | calculate_financial_ratios | `(1200/800)**0.25-1` | 0.1066819197 | ratio | Đạt |
| F30 | `ocf_margin` | analyze_cash_flow | `180/1200` | 0.15 | ratio | Đạt |
| F31 | `ocf_to_net_income` | analyze_cash_flow | `180/120` | 1.5 | times | Đạt |
| F32 | `ocf_to_debt` | analyze_cash_flow | `180/500` | 0.36 | ratio | Đạt |
| F33 | `FCF` | analyze_cash_flow | `(180-240)*1e9` | -60000000000 | money | Đạt |
| F34 | `capex_to_revenue` | analyze_cash_flow | `240/1200` | 0.2 | ratio | Đạt |
| F35 | `DSO` | calculate_financial_ratios | `180/1200*365` | 54.75 | days | Đạt |
| F36 | `DIO` | calculate_financial_ratios | `100/720*365` | 50.6944444444 | days | Đạt |
| F37 | `DPO` | calculate_financial_ratios | `80/720*365` | 40.5555555556 | days | Đạt |
| F38 | `CCC` | calculate_financial_ratios | `(180/1200+100/720-80/720)*365` | 64.8888888889 | days | Đạt |
| F39 | `DSO_CREDIT` | calculate_financial_ratios | `180/900*365` | 73 | days | Đạt |
| F40 | `DPO_CREDIT` | calculate_financial_ratios | `80/600*365` | 48.6666666667 | days | Đạt |
| F41 | `CCC_CREDIT` | calculate_financial_ratios | `(180/900+100/720-80/600)*365` | 75.0277777778 | days | Đạt |
| F42 | `receivables_turnover_credit` | calculate_financial_ratios | `900/180` | 5 | times | Đạt |
| F43 | `payables_turnover_credit` | calculate_financial_ratios | `600/80` | 7.5 | times | Đạt |
| F44 | `EM` | analyze_dupont | `1500/600` | 2.5 | times | Đạt |
| F45 | `ROE_DUPONT` | analyze_dupont | `0.1*0.8*2.5` | 0.2 | ratio | Đạt |
| F46 | `EPS` | calculate_financial_ratios | `2000` | 2000 | VND/share | Đạt |
| F47 | `market_cap` | calculate_financial_ratios | `24000*50000000` | 1200000000000 | VND | Đạt |
| F48 | `PE` | calculate_financial_ratios | `24000/2000` | 12 | times | Đạt |
| F49 | `PB` | calculate_financial_ratios | `1200/600` | 2 | times | Đạt |
| F50 | `horizontal_change_revenue` | run_horizontal_analysis | `(1200-1000)*1e9` | 200000000000 | money | Đạt |
| F51 | `horizontal_growth_revenue` | run_horizontal_analysis | `200/1000` | 0.2 | ratio | Đạt |
| F52 | `trend_index_revenue` | run_horizontal_analysis | `1200/800*100` | 150 | index | Đạt |
| F53 | `vertical_is_cogs` | run_vertical_analysis | `720/1200` | 0.6 | ratio | Đạt |
| F54 | `vertical_bs_current_assets` | run_vertical_analysis | `550/1600` | 0.34375 | ratio | Đạt |
| F55 | `port_utilization__PORT` | calculate_financial_ratios | `180000/240000` | 0.75 | ratio | Đạt |
| F56 | `port_revenue_per_teu__PORT` | calculate_financial_ratios | `360e9/180000` | 2000000 | VND/TEU | Đạt |
| F57 | `shipping_revenue_per_teu__SHIP_CONT` | calculate_financial_ratios | `360e9/120000` | 3000000 | VND/TEU | Đạt |
| F58 | `revenue_per_ton__BULK` | calculate_financial_ratios | `360e9/900000` | 400000 | VND/ton | Đạt |
| F59 | `fuel_cost_ratio__SHIP_CONT` | calculate_financial_ratios | `60/360` | 0.166666666667 | ratio | Đạt |
| F60 | `segment_margin__PORT` | calculate_financial_ratios | `54/360` | 0.15 | ratio | Đạt |
| F61 | `fixed_asset_intensity` | calculate_financial_ratios | `1000/1600` | 0.625 | ratio | Đạt |
| F62 | `fleet_dwt_per_vessel__SHIP_CONT` | calculate_financial_ratios | `500000/10` | 50000 | DWT/vessel | Đạt |
| F63 | `fleet_teu_per_vessel__SHIP_CONT` | calculate_financial_ratios | `14000/10` | 1400 | TEU/vessel | Đạt |

## 5. Ca biên tách riêng

Mỗi biến đổi áp dụng duy nhất trên bản sao SIM_B 2025. Các lỗi validator dùng validate_workbook trên tệp tạm. Các ca còn lại gọi calculate_financial_ratios cùng các module dòng tiền và DuPont. NULL biểu thị thiếu. Nếu kết quả không tính được thì kiểm tra cả giá trị trống và cảnh báo.

| ID | Thay đổi | Trường kiểm tra | Giá trị | Status hoặc mã | Cảnh báo | Phụ trách | Kết quả |
|---|---|---|---|---|---|---|---|
| E01 | assets_begin=NULL · Thiếu đầu kỳ, bỏ cả 2024 | ROA | N/A | missing_input | Bắt buộc | Công | Đạt |
| E02 | current_liabilities=0 · Nợ ngắn hạn bằng 0 | current_ratio | N/A | zero_denominator | Bắt buộc | Công | Đạt |
| E03 | ebitda=-20000000000 · Nợ ròng dương, EBITDA âm | net_debt_to_ebitda | N/A | invalid_denominator | Bắt buộc | Công | Đạt |
| E04 | net_income=-120000000000 · Lỗ hợp lệ | ROS | -0.1 | ok | Không chặn | Công | Đạt |
| E05 | statement_scope=separate · Khác phạm vi 2024 | revenue_growth | N/A | not_comparable | Bắt buộc | Công | Đạt |
| E06 | drop_year=2024 · Thiếu năm liền trước | revenue_growth | N/A | missing_input | Bắt buộc | Công | Đạt |
| E07 | credit_sales=NULL · Không thay bằng proxy | DSO_CREDIT | N/A | missing_input | Bắt buộc | Công | Đạt |
| E08 | credit_sales=NULL · Proxy vẫn hợp lệ | DSO | 54.75 | ok | Không chặn | Công | Đạt |
| E09 | duplicate=2025 · Nhân đôi khóa | Financials | N/A | DUPLICATE_KEY | ERROR | Lượng | Đạt |
| E10 | unit=7 · Hệ số ngoài danh mục | Financials | N/A | INVALID_UNIT | ERROR | Lượng | Đạt |
| E11 | industry_icb_l3=NULL · Chưa xác minh mã | Financials | N/A | MISSING_ICB_L3 | WARNING | Lượng | Đạt |
| E12 | source=NULL · Thiếu nguồn | Financials | N/A | MISSING_SOURCE | WARNING | Lượng | Đạt |
| E13 | bad_header=revenu · Đổi tiêu đề revenue | Financials | N/A | HEADER_MISMATCH | ERROR | Lượng | Đạt |
| E14 | statement_scope=wrong · Sai phạm vi | Financials | N/A | INVALID_SCOPE | ERROR | Lượng | Đạt |
| E15 | eps=-50 · EPS âm | PE | N/A | invalid_denominator | Bắt buộc | Công | Đạt |
| E16 | current_assets=300000000000 · Vốn lưu động âm hợp lệ | working_capital | -100000000000 | ok | Không chặn | Công | Đạt |

## 6. Phân tích nâng cao và CAPM

H01, V02, B01 và B02 chạy trên mã đã tích hợp từ main. Các ca C01–C12 dùng bộ dữ liệu CAPM độc lập.

| ID | Module và điều kiện | Kỳ vọng, trạng thái và cảnh báo | Kết quả |
|---|---|---|---|
| H01 | horizontal_analysis.run_horizontal_analysis, gốc 0, âm, thiếu, khác phạm vi | Lần lượt zero_denominator, invalid_denominator, missing_input, not_comparable. Giữ chênh lệch tuyệt đối khi đủ dữ liệu. | Đạt |
| V02 | vertical_analysis.run_vertical_analysis, doanh thu và tổng tài sản bằng 0 | Hai tỷ trọng trống kèm zero_denominator và cảnh báo | Đạt |
| B01 | industry_benchmark.compute_peer_stats, lấy 0 đến 5 phần tử đầu dãy 4%, 8%, 12%, 16%, 20% | Không có mẫu trả missing_input. Mẫu 1–2 chỉ có median. Từ 3 có Q1, Q3 nội suy. Dưới 5 có cảnh báo. Xem Benchmark trong Excel. | Đạt |
| B02 | run_group5_vs_group4_benchmark và run_industry_benchmark, ROE mô phỏng 20% | Mẫu 5 và 4 cho median 12% và 10%, gap 8 và 10 điểm phần trăm. Loại SIM_OUT, không điền 0, giữ status ok và cảnh báo khi thiếu benchmark. | Đạt |
| C01 | run_capm_analysis, SIM_35 | 35 tháng, missing_input và cảnh báo, beta và Ke trống | Đạt |
| C02 | SIM_36 | 36 tháng, alpha 0,001, beta 1,2, Ke 11,2%, ok | Đạt |
| C03 | SIM_60 | 60 tháng, cùng đáp án C02, sai số tuyệt đối 1e-9 | Đạt |
| C04 | SIM_NEG | 60 tháng, beta −0,6, Ke 0,4%, ok | Đạt |
| C05 | Cửa sổ và kiểm định | Giá mốc 12/2020, lợi suất 01/2021–12/2025. Rf tháng 0,2%, VIF 1, có thống kê, tương quan, F, BP, BG, SE, p, CI, R² và covariance. So sánh trên 36 tháng chung. | Đạt |
| C06–07 | compute_cost_of_equity, lần lượt thiếu Rf hoặc ERP | missing_input, Ke trống kèm cảnh báo | Đạt |
| C08 | Biến thị trường không đổi | invalid_input, hệ số trống và cảnh báo | Đạt |
| C09 | preprocess_market_monthly, bỏ giá 06/2023 và lợi suất nhập sẵn | 58 quan sát, không nối qua tháng thiếu, ghi tháng 07/2023 vào log | Đạt |
| C10–11 | Chuỗi giá có beta 0 hoặc 1 | Hệ số OLS tương ứng, ok | Đạt |
| C12 | SIM_60 và SIM_35 chỉ có 35 tháng chung | Giữ ước lượng riêng hợp lệ, bảng so sánh not_comparable kèm cảnh báo | Đạt |

Dữ liệu CAPM mô phỏng dùng Rf tháng 0,002 và giá đầu 100. Mỗi chu kỳ bốn tháng, lợi suất thị trường vượt trội x lần lượt là −0,02, −0,01, 0,01, 0,02. Sai số e lần lượt là 0,001, −0,001, −0,001, 0,001. Vì tổng e và tổng x·e đều bằng 0, hồi quy có hệ số chặn trên 36 hoặc 60 tháng phải thu lại đúng alpha và beta. Giả định định giá riêng dùng Rf năm 4% và ERP 6%. Không lấy alpha cộng vào Ke.
