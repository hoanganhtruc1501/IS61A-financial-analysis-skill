> [!WARNING]
> **CẢNH BÁO DỮ LIỆU MÔ PHỎNG / KIỂM THỬ:** Báo cáo này được sinh từ dữ liệu mô phỏng (data_mode=simulated được truyền rõ ràng; tên file chứa 'synthetic'; Financials.source chứa dấu hiệu 'test_source_'; Financials.company_name chứa dấu hiệu 'test corp'; Transport_Operations.source chứa dấu hiệu 'test_ops_'; Market_Monthly.source chứa dấu hiệu 'test_mkt_'; Sources.source_url chứa dấu hiệu 'example.org'; Sources.note chứa dấu hiệu 'synthetic'), **KHÔNG PHẢI** báo cáo tài chính thực tế của doanh nghiệp niêm yết. Không sử dụng các số liệu này cho mục đích đầu tư hoặc nộp làm kết quả thực tế.

# Báo cáo phân tích tình hình tài chính doanh nghiệp (Mẫu chuẩn IS61A)

> **Lưu ý sử dụng mẫu:** Tệp này là **khung báo cáo (template)** dùng cho `scripts/generate_report.py` và biên soạn báo cáo IS61A (giai đoạn `2021–2025`, năm hỗ trợ tài chính `2020`, mốc giá CAPM `2020-12`). Mọi giá trị động dùng placeholder (`{{...}}`). Khi thiếu dữ liệu hoặc phép tính không hợp lệ, hiển thị **`N/A`** kèm mã `status` chuẩn (`ok`, `missing_input`, `zero_denominator`, `invalid_denominator`, `invalid_input`, `not_comparable`, `not_applicable`) và `warning` — **không** thay ô thiếu bằng `0`, **không** trộn dữ liệu mô phỏng (`SIM_*`) vào báo cáo thật, **không** chèn số liệu `TMS` thật chưa được xác minh.

---

## 1. Tổng quan doanh nghiệp và phạm vi phân tích

- **Doanh nghiệp mục tiêu (`company_id`):** `TMS` — `Test Corp TMS`
- **Nhóm ngành (ICB L3):** `502060` (mã gốc: `502060`, phiên bản: `ICB v5.2`, nguồn: `FTSE Russell`; nếu chưa xác minh thì ghi `N/A` và gắn cảnh báo mẫu cố định)
- **Mẫu so sánh của nhóm (`peer_set_id`):** `GROUP_5_LOGISTICS (GMD, VSC, TMS, PVT, HAH)` (mặc định `GROUP_5_LOGISTICS`: `GMD`, `VSC`, `TMS`, `PVT`, `HAH`; quy ước bao gồm mục tiêu: `inclusive (bao gồm DN mục tiêu khi đủ điều kiện)`, `peer_count = 5`)
- **Giai đoạn phân tích:** `2021–2025` (năm hỗ trợ tài chính: `2020`; kỳ ước lượng CAPM riêng: `2021-01` – `2025-12`, mốc giá `2020-12`)
- **Phạm vi BCTC & kiểm toán:** `consolidated` (`consolidated` / `separate`), kiểm toán: `True`, ý kiến kiểm toán: `Unqualified`, trình bày lại: `False`
- **Tiền tệ & đơn vị lưu chuẩn:** `VND` (lưu máy `money` theo quy ước đã chốt, hiển thị báo cáo theo `triệu VND`, ví dụ `triệu VND` hoặc `tỷ VND`)
- **Nguồn tham chiếu / commit / ngày lập:** `deterministic` | `be9a501` | `PASS | DỮ LIỆU MÔ PHỎNG / KIỂM THỬ (KHÔNG PHẢI BCTC THỰC TẾ)`

| Chỉ tiêu tóm tắt (2025) | Giá trị | Đơn vị hiển thị | So với kỳ trước | Benchmark (`peer_count=5`) | `status` | `warning` |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Doanh thu thuần (`revenue`) | `2,080.00` | `triệu VND` | `8.11%` | `N/A (không benchmark quy mô tuyệt đối)` | `ok` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| LNST toàn DN (`net_income`) | `266.24` | `triệu VND` | `8.11%` | `N/A (không benchmark quy mô tuyệt đối)` | `ok` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Dòng tiền HĐKD (`operating_cash_flow`) | `370.24` | `triệu VND` | `8.11%` | `N/A (không benchmark quy mô tuyệt đối)` | `ok` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| `ROS` / `ROA` / `ROE` | `12.80%` / `8.45%` / `16.90%` | `%` (đpt khi so sánh) | `+0.00 đpt` | `16.90%` | `ok` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| `CCC` (proxy) | `32.9 ngày` | `ngày` | `-2.7 ngày` | `32.9 ngày` | `ok` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |

---

## 2. Chất lượng dữ liệu và kiểm soát đầu vào (`validate_data.py`)

- **Tổng quan kiểm tra workbook:** `True (PASS)` | Lỗi chặn (`ERROR`): `0` | Cảnh báo (`WARNING`): `0` | Nhật ký: `C:\shared_folder\IS61A-financial-analysis-skill\outputs\sample_run\validation_log.csv`
- **Số dòng đã nạp:** `Financials`: `30` | `Market_Monthly`: `305` | `Transport_Operations`: `25` | `Sources`: `1`
- **Quy tắc xử lý thiếu & ngoại lệ:** Ô trống không thay bằng `0`; `N/A` để trống `value` trong `Ratio_Results`; hệ số `unit` nhân đúng 1 lần; không tự sửa số liệu gốc khi lệch đối chiếu.

| Hạng mục kiểm tra | Trạng thái | Chi tiết / Chênh lệch (`triệu VND`) | Xử lý / Ghi chú |
| :--- | :---: | :--- | :--- |
| Sheet & header (9 sheet, 74 cột `Financials`, 63 `Formula_Index`) | `PASS` | `Khớp schema chuẩn 9 sheet / 74 cột Financials / 63 Formula_Index` | `Giữ nguyên cấu trúc mẫu chuẩn` |
| Khóa trùng & kỳ (`2020–2025`, mốc CAPM `2020-12`) | `PASS` | `Không có khóa trùng chặn phân tích` | `Đối chiếu phạm vi 2020–2025` |
| Phạm vi BCTC (`consolidated`/`separate`) & tiền tệ | `PASS` | `scope=consolidated, currency=VND` | `Kiểm tra tỷ giá nếu dùng ngoại tệ; không trộn consolidated/separate` |
| Đối chiếu BCĐKT (`assets_end = liab + equity_end`) | `OK` | `0 / không phát hiện cảnh báo lệch` | `Không tự sửa số liệu gốc` |
| Đối chiếu LCTT (`NCF = CFO+CFI+CFF`, `cash_end`) | `OK` | `NCF diff=0.00; cash_end status=reconciled` | `Xem sheet Cash_Flow_Summary và validation_log.csv` |
| Truy vết nguồn (`Sources`) | `PASS` | `1 bản ghi trong sheet Sources` | `Bổ sung truy vết nguồn chi tiết khi hoàn thiện BCTC thật` |

---

## 3. Hệ thống chỉ tiêu tài chính (2021–2025)

> Quy ước: không cộng hoặc lấy trung bình cộng giản đơn các tỷ lệ biên/vòng quay/số ngày theo kỳ ngắn hơn; biến thể `*_CREDIT` tách riêng với proxy `revenue`/`cogs`.

| Nhóm chỉ tiêu | Mã chỉ tiêu (`metric`) | 2021 | 2022 | 2023 | 2024 | 2025 | Đơn vị | `status` | `warning` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Sinh lời | `gross_margin`, `ebit_margin`, `ebitda_margin`, `ROS`, `ROA`, `ROE`, `ROE_PARENT` | `gross_margin=35.00%; ebit_margin=18.00%; ebitda_margin=23.00%; ROS=12.80% (+3)` | `gross_margin=35.00%; ebit_margin=18.00%; ebitda_margin=23.00%; ROS=12.80% (+3)` | `gross_margin=35.00%; ebit_margin=18.00%; ebitda_margin=23.00%; ROS=12.80% (+3)` | `gross_margin=35.00%; ebit_margin=18.00%; ebitda_margin=23.00%; ROS=12.80% (+3)` | `gross_margin=35.00%; ebit_margin=18.00%; ebitda_margin=23.00%; ROS=12.80% (+3)` | `ratio` | `ok:7` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Thanh khoản | `current_ratio`, `quick_ratio`, `cash_ratio`, `working_capital` | `current_ratio=1.60 lần; quick_ratio=1.43 lần; cash_ratio=0.46 lần; working_capital=420.00` | `current_ratio=1.60 lần; quick_ratio=1.44 lần; cash_ratio=0.49 lần; working_capital=435.00` | `current_ratio=1.60 lần; quick_ratio=1.44 lần; cash_ratio=0.51 lần; working_capital=450.00` | `current_ratio=1.60 lần; quick_ratio=1.45 lần; cash_ratio=0.53 lần; working_capital=465.00` | `current_ratio=1.60 lần; quick_ratio=1.45 lần; cash_ratio=0.54 lần; working_capital=480.00` | `times` / `money` | `ok:4` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Hiệu quả HĐ | `ATO`, `fixed_asset_turnover`, `inventory_turnover`, `receivables_turnover`, `payables_turnover` | `ATO=0.53 lần; fixed_asset_turnover=1.18 lần; inventory_turnover=8.56 lần; receivables_turnover=8.96 lần (+1)` | `ATO=0.57 lần; fixed_asset_turnover=1.26 lần; inventory_turnover=9.48 lần; receivables_turnover=9.92 lần (+1)` | `ATO=0.60 lần; fixed_asset_turnover=1.33 lần; inventory_turnover=10.40 lần; receivables_turnover=10.88 lần (+1)` | `ATO=0.63 lần; fixed_asset_turnover=1.40 lần; inventory_turnover=11.32 lần; receivables_turnover=11.84 lần (+1)` | `ATO=0.66 lần; fixed_asset_turnover=1.47 lần; inventory_turnover=12.24 lần; receivables_turnover=12.80 lần (+1)` | `times` | `ok:5` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Cơ cấu vốn & trả nợ | `liabilities_to_assets`, `liabilities_to_equity`, `debt_to_assets`, `debt_to_equity`, `interest_coverage`, `net_debt`, `net_debt_to_ebitda` | `liabilities_to_assets=50.00%; liabilities_to_equity=1.00 lần; debt_to_assets=27.50%; debt_to_equity=0.55 lần (+3)` | `liabilities_to_assets=50.00%; liabilities_to_equity=1.00 lần; debt_to_assets=27.50%; debt_to_equity=0.55 lần (+3)` | `liabilities_to_assets=50.00%; liabilities_to_equity=1.00 lần; debt_to_assets=27.50%; debt_to_equity=0.55 lần (+3)` | `liabilities_to_assets=50.00%; liabilities_to_equity=1.00 lần; debt_to_assets=27.50%; debt_to_equity=0.55 lần (+3)` | `liabilities_to_assets=50.00%; liabilities_to_equity=1.00 lần; debt_to_assets=27.50%; debt_to_equity=0.55 lần (+3)` | `ratio` / `times` / `money` | `ok:7` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Tăng trưởng | `revenue_growth`, `net_income_growth`, `asset_growth`, `equity_growth`, `ocf_growth`, `revenue_cagr` | `revenue_growth=12.00%; net_income_growth=12.00%; asset_growth=3.70%; equity_growth=3.70% (+2)` | `revenue_growth=10.71%; net_income_growth=10.72%; asset_growth=3.57%; equity_growth=3.57% (+2)` | `revenue_growth=9.68%; net_income_growth=9.67%; asset_growth=3.45%; equity_growth=3.45% (+2)` | `revenue_growth=8.82%; net_income_growth=8.82%; asset_growth=3.33%; equity_growth=3.33% (+2)` | `revenue_growth=8.11%; net_income_growth=8.11%; asset_growth=3.23%; equity_growth=3.23% (+2)` | `ratio` | `ok:6` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Dòng tiền | `ocf_margin`, `ocf_to_net_income`, `ocf_to_debt`, `FCF`, `capex_to_revenue` | `ocf_margin=17.80%; ocf_to_net_income=1.39 lần; ocf_to_debt=33.66%; FCF=155.17 (+1)` | `ocf_margin=17.80%; ocf_to_net_income=1.39 lần; ocf_to_debt=35.98%; FCF=182.94 (+1)` | `ocf_margin=17.80%; ocf_to_net_income=1.39 lần; ocf_to_debt=38.15%; FCF=210.70 (+1)` | `ocf_margin=17.80%; ocf_to_net_income=1.39 lần; ocf_to_debt=40.17%; FCF=238.47 (+1)` | `ocf_margin=17.80%; ocf_to_net_income=1.39 lần; ocf_to_debt=42.07%; FCF=266.24 (+1)` | `ratio` / `times` / `money` | `ok:5` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Vốn lưu động & CCC | `DSO`, `DIO`, `DPO`, `CCC` (+ biến thể `*_CREDIT` tách riêng) | `DSO=40.7 ngày; DIO=42.6 ngày; DPO=36.3 ngày; CCC=47.0 ngày` | `DSO=36.8 ngày; DIO=38.5 ngày; DPO=32.8 ngày; CCC=42.5 ngày` | `DSO=33.5 ngày; DIO=35.1 ngày; DPO=29.9 ngày; CCC=38.7 ngày` | `DSO=30.8 ngày; DIO=32.3 ngày; DPO=27.5 ngày; CCC=35.6 ngày` | `DSO=28.5 ngày; DIO=29.8 ngày; DPO=25.4 ngày; CCC=32.9 ngày` | `days` / `times` | `missing_input:3, ok:4` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành); Thiếu avg_receivables hoặc credit_sales; Không có quan sát peer hợp lệ (peer_count=0)` |
| Thị trường | `EPS`, `market_cap`, `PE`, `PB` (`price_date`: `2025-12-31`, phương pháp: `Giá đóng cửa ngày tham chiếu × số CP lưu hành cùng ngày`) | `EPS=4; market_cap=1,350,000.00; PE=7,238.61 lần; PB=1,015.04 lần` | `EPS=4; market_cap=1,350,000.00; PE=6,537.53 lần; PB=980.04 lần` | `EPS=5; market_cap=1,350,000.00; PE=5,960.26 lần; PB=947.37 lần` | `EPS=5; market_cap=1,350,000.00; PE=5,476.67 lần; PB=916.81 lần` | `EPS=5; market_cap=1,350,000.00; PE=5,075.19 lần; PB=888.16 lần` | `VND/share` / `VND` / `times` | `ok:4` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |
| Đặc thù vận tải | `port_utilization`, `port_revenue_per_teu`, `shipping_revenue_per_teu`, `revenue_per_ton`, `fuel_cost_ratio`, `segment_margin`, `fixed_asset_intensity`, `fleet_dwt_per_vessel`, `fleet_teu_per_vessel` | `port_utilization__PORT=80.00%; port_revenue_per_teu__PORT=1,500; shipping_revenue_per_teu__PORT=4,000; revenue_per_ton__PORT=300 (+5)` | `port_utilization__PORT=80.00%; port_revenue_per_teu__PORT=1,500; shipping_revenue_per_teu__PORT=4,000; revenue_per_ton__PORT=300 (+5)` | `port_utilization__PORT=80.00%; port_revenue_per_teu__PORT=1,500; shipping_revenue_per_teu__PORT=4,000; revenue_per_ton__PORT=300 (+5)` | `port_utilization__PORT=80.00%; port_revenue_per_teu__PORT=1,500; shipping_revenue_per_teu__PORT=4,000; revenue_per_ton__PORT=300 (+5)` | `port_utilization__PORT=80.00%; port_revenue_per_teu__PORT=1,500; shipping_revenue_per_teu__PORT=4,000; revenue_per_ton__PORT=300 (+5)` | theo phân khúc | `ok:9` | `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)` |

---

## 4. Phân tích chiều ngang và chiều dọc (2021–2025)

- **Chiều ngang (năm gốc `2021 = 100` điểm):** `trend_index_revenue` = `142.86`, `trend_index_assets_end` = `114.29`, `trend_index_operating_cash_flow` = `142.86`. Không nối giả qua năm thiếu dữ liệu; khi kỳ trước âm/0 thì `horizontal_growth` = `N/A` (vẫn nêu chênh lệch tuyệt đối nếu đủ điều kiện).
- **Chiều dọc (common-size):** Tỷ trọng KQKD theo `revenue` (`vertical_is_cogs`: `65.00%`, `vertical_is_net_income`: `12.80%`); tỷ trọng BCĐKT theo `assets_end` (`vertical_bs_net_ppe_end`: `45.00%`, `vertical_bs_total_liabilities`: `50.00%`, `vertical_bs_equity_end`: `50.00%`). Không cộng trùng tỷ trọng lồng nhau.
- **Ghi chú diễn giải:** `Chỉ số xu hướng năm 2025 (gốc 2021=100) và cơ cấu common-size được lấy trực tiếp từ Ratio_Results. Không nối giả qua năm thiếu dữ liệu.` (trạng thái: `ok`, cảnh báo: `Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành)`).

---

## 5. Phân tích DuPont 3 yếu tố (toàn doanh nghiệp)

- **Đẳng thức:** `ROE_DUPONT = ROS * ATO * EM` (đối chiếu `ROE` trực tiếp trên số chưa làm tròn; nếu VCSH đầu/cuối đổi dấu thì gắn `not_comparable` cho benchmark).
- **Phân rã thay thế liên hoàn (thứ tự `ROS -> ATO -> EM`):** `ΔROE` = `+0.76 đpt` đpt (`ΔROS`: `+0.00 đpt`, `ΔATO`: `+0.76 đpt`, `ΔEM`: `+0.00 đpt`).

| Năm | `ROS` | `ATO` (lần) | `EM` (lần) | `ROA` (đối chiếu `ROS*ATO`) | `ROE_DUPONT` | `ROE` trực tiếp | Chênh lệch đối chiếu | `status` / `warning` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 2021 | `12.80%` | `0.53 lần` | `2.00 lần` | `6.78%` | `13.55%` | `13.55%` | `2.78e-17` | `ok (Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành))` |
| 2022 | `12.80%` | `0.57 lần` | `2.00 lần` | `7.24%` | `14.48%` | `14.48%` | `2.78e-17` | `ok (Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành))` |
| 2023 | `12.80%` | `0.60 lần` | `2.00 lần` | `7.67%` | `15.34%` | `15.34%` | `0.00e+00` | `ok (Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành))` |
| 2024 | `12.80%` | `0.63 lần` | `2.00 lần` | `8.07%` | `16.15%` | `16.15%` | `0.00e+00` | `ok (Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành))` |
| 2025 | `12.80%` | `0.66 lần` | `2.00 lần` | `8.45%` | `16.90%` | `16.90%` | `0.00e+00` | `ok (Sử dụng trung vị mẫu so sánh (không phải trung vị toàn ngành))` |

---

## 6. So sánh trung vị và tứ phân vị (Benchmarking)

- **Nhãn bắt buộc:** Khi chỉ dùng mẫu 5 doanh nghiệp (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), gọi là **trung vị mẫu so sánh** (`peer_set_id = GROUP_5_LOGISTICS (GMD, VSC, TMS, PVT, HAH)`), không gọi là trung vị toàn ngành.
- **Quy ước tính:** `MEDIAN` / `QUARTILE.INC` (Excel) tương đương `median()` / `quantile(interpolation="linear")` (Pandas) trên số chưa làm tròn; nếu `peer_count = 0` thì giữ `value` hợp lệ, để trống `industry_median`/`industry_q1`/`industry_q3`/`gap` và ghi `warning`.

| Chỉ tiêu | `value` (2025) | `industry_q1` | `industry_median` | `industry_q3` | `gap` (`value - median`) | `peer_count` | Vùng phân vị / Ghi chú |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `ROS` | `12.80%` | `12.80%` | `12.80%` | `12.80%` | `+0.00 đpt` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |
| `ROE` | `16.90%` | `16.53%` | `16.90%` | `17.22%` | `+0.00 đpt` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |
| `ATO` | `0.66 lần` | `0.65 lần` | `0.66 lần` | `0.67 lần` | `0.00 lần` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |
| `current_ratio` | `1.60 lần` | `1.60 lần` | `1.60 lần` | `1.60 lần` | `0.00 lần` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |
| `debt_to_equity` | `0.55 lần` | `0.55 lần` | `0.55 lần` | `0.55 lần` | `0.00 lần` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |
| `ocf_margin` | `17.80%` | `17.80%` | `17.80%` | `17.80%` | `+0.00 đpt` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |
| `CCC` | `32.9 ngày` | `32.9 ngày` | `32.9 ngày` | `32.9 ngày` | `0.0 ngày` | `5` | `Bằng hoặc trên trung vị (Q2–Q3)` |

---

## 7. Mô hình hồi quy và CAPM (bảng riêng ngoài `Ratio_Results`)

- **Kỳ dữ liệu tháng (`Market_Monthly`):** `2021-01` – `2025-12` (mốc giá `2020-12` chỉ dùng làm giá tham chiếu đầu kỳ ước lượng CAPM; tách biệt với giai đoạn BCTC `2021–2025`; `n_obs = 60`, tối thiểu `36`, khuyến nghị `60`).
- **Chỉ số tham chiếu & Rf:** `VN-Index` | `Rf_annual` = `4.00%` | Quy đổi tháng: `effective` | Covariance: `OLS` (`OLS` / `HC3` / `HAC`).
- **Ước lượng chi phí vốn chủ sở hữu:** `Ke = Rf_annual + beta * ERP_annual` = `11.87%` (giả định `ERP_annual`: `7.00%`, ngày định giá: `2025-12-31`, `status`: `ok`).

| Hạng mục CAPM | Giá trị | Sai số chuẩn / CI 95% | `t-stat` / `p-value` | Ghi chú / `warning` |
| :--- | :---: | :---: | :---: | :--- |
| `alpha` (tháng) | `-0.001096` | `0.001969` (`[-0.0050, 0.0028]`) | `-0.557` / `0.5800` | `Không có` |
| `beta` | `1.1241` | `0.0476` (`[1.0287, 1.2194]`) | `23.598` / `0.0000` | Không diễn giải là nhân quả hay toàn bộ rủi ro |
| `R²` / `Adj. R²` / `F-stat` | `0.9057` / `0.9040` | `VIF = 1.00` | `F = 556.885` (`p = 0.0000`) | `OLS 1 biến (không có đa cộng tuyến)` |
| Chẩn đoán (Breusch–Pagan / Breusch–Godfrey lag 1) | `0.054` / `2.002` | `lag = 1` | `p = 0.8170` / `0.1571` | `BP: Không đủ bằng chứng bác bỏ H0 ở mức 5%: chưa thấy phương sai thay đổi; BG: Không đủ bằng chứng bác bỏ H0 ở mức 5%: chưa thấy tự tương quan bậc 1` |

### 7.1. Thống kê mô tả các biến hồi quy

| Biến hồi quy | `n_obs` | Trung bình (`mean`) | Độ lệch chuẩn (`std`) | Nhỏ nhất (`min`) | Trung vị (`p50`) | Lớn nhất (`max`) | `status` | `warning` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Lợi suất vượt trội cổ phiếu (`R_i - Rf`) | `60` | `0.00827` | `0.04823` | `-0.09754` | `0.00828` | `0.13779` | `ok` | `Không có` |
| Lợi suất vượt trội thị trường (`R_m - Rf`) | `60` | `0.00833` | `0.04083` | `-0.09083` | `0.01133` | `0.11381` | `ok` | `Không có` |
| Lợi suất phi rủi ro tháng (`risk_free_rate`) | `60` | `0.00327` | `0.00000` | `0.00327` | `0.00327` | `0.00327` | `ok` | `Không có` |

### 7.2. Ma trận tương quan các biến hồi quy

| Biến | `R_i - Rf` | `R_m - Rf` | `risk_free_rate` | Ghi chú / `warning` |
| :--- | :---: | :---: | :---: | :--- |
| `R_i - Rf` | `1.00` | `0.9517` | `N/A` | `Tương quan Pearson trên các tháng sạch` |
| `R_m - Rf` | `0.9517` | `1.00` | `N/A` | `Tương quan Pearson trên các tháng sạch` |
| `risk_free_rate` | `N/A` | `N/A` | `1.00` | `N/A nếu risk_free_rate không đổi trong kỳ` |

### 7.3. So sánh Beta của TMS với GMD, VSC, PVT và HAH

| Mã DN | Kỳ ước lượng (`n_obs`) | `beta` | Sai số chuẩn / CI 95% | `R²` | Chênh lệch `beta` so với `TMS` | `status` | `warning` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `TMS` (mục tiêu) | `60` | `1.1241` | `0.0476` (`[1.0287, 1.2194]`) | `0.9057` | `0.00` | `ok` | `Không có` |
| `GMD` | `60` | `0.8442` | `0.0363` (`[0.7715, 0.9169]`) | `0.9031` | `-0.2799` | `ok` | `Không có` |
| `VSC` | `60` | `0.9570` | `0.0419` (`[0.8732, 1.0408]`) | `0.8658` | `-0.1671` | `ok` | `Phát hiện tự tương quan (BG p < 0.05); báo thêm sai số chuẩn HAC_NW_lag3` |
| `PVT` | `60` | `1.1184` | `0.0500` (`[1.0183, 1.2185]`) | `0.8962` | `-0.0057` | `ok` | `Không có` |
| `HAH` | `60` | `1.3675` | `0.0473` (`[1.2729, 1.4621]`) | `0.9352` | `+0.2434` | `ok` | `Không có` |

### 7.4. Giải thích sự khác biệt về rủi ro thị trường giữa các doanh nghiệp

- **Tóm tắt so sánh rủi ro hệ thống:** `So sánh beta trên tập tháng chung: TMS=1.1241, GMD=0.8442, VSC=0.9570, PVT=1.1184, HAH=1.3675.`
- **Các yếu tố giải thích khác biệt (mô hình kinh doanh cảng/tàu/logistics, đòn bẩy tài chính, thanh khoản cổ phiếu, quy mô):** `Cần kiểm chứng mô hình kinh doanh, đòn bẩy và thanh khoản cổ phiếu khi có đủ chuỗi giá.`
- **Cảnh báo diễn giải (`status` / `warning`):** `Đã so sánh trên tập tháng chung; không diễn giải beta là nhân quả` (không diễn giải `beta` là quan hệ nhân quả hay toàn bộ rủi ro của doanh nghiệp).

---

## 8. Nhận định tổng hợp (`WHAT -> WHY -> SO WHAT -> WHAT NEXT`)

- **Phát hiện 1 (`ROE`):** `Năm 2025, ROE (hiệu quả sinh lời trên vốn chủ sở hữu) của TMS đạt 16.90%, so với trung vị mẫu so sánh 16.90% (chênh lệch +0.00 đpt, n=5).` — *Giả thuyết/bằng chứng:* `Giá trị phản ánh trực tiếp từ bảng Ratio_Results đã kiểm chứng; cần đối chiếu thêm thuyết minh BCTC và phân tích DuPont/dòng tiền trước khi kết luận nguyên nhân cụ thể.` — *Hàm ý:* `Cần theo dõi biến động ROE qua nhiều năm liên tiếp và đặt cạnh các chỉ tiêu liên quan để đánh giá tính bền vững, không kết luận tốt/xấu chỉ từ một kỳ.` — *Kiểm tra tiếp:* `Kiểm tra chi tiết tử số/mẫu số của ROE trong BCTC kiểm toán và đối chiếu cấu trúc chi phí/vốn lưu động kỳ kế tiếp.` (`status`: `ok`, nguồn: `source=TEST_SOURCE_TMS_2025 | scope=consolidated | method=direct | proxy=none | benchmark_eligible=true`).
- **Phát hiện 2 (`ROS`):** `Năm 2025, ROS (biên lợi nhuận ròng) của TMS đạt 12.80%, so với trung vị mẫu so sánh 12.80% (chênh lệch +0.00 đpt, n=5).` — *Giả thuyết/bằng chứng:* `Giá trị phản ánh trực tiếp từ bảng Ratio_Results đã kiểm chứng; cần đối chiếu thêm thuyết minh BCTC và phân tích DuPont/dòng tiền trước khi kết luận nguyên nhân cụ thể.` — *Hàm ý:* `Cần theo dõi biến động ROS qua nhiều năm liên tiếp và đặt cạnh các chỉ tiêu liên quan để đánh giá tính bền vững, không kết luận tốt/xấu chỉ từ một kỳ.` — *Kiểm tra tiếp:* `Kiểm tra chi tiết tử số/mẫu số của ROS trong BCTC kiểm toán và đối chiếu cấu trúc chi phí/vốn lưu động kỳ kế tiếp.` (`status`: `ok`, nguồn: `source=TEST_SOURCE_TMS_2025 | scope=consolidated | method=direct | proxy=none | benchmark_eligible=true`).
- **Phát hiện 3 (`ocf_margin`):** `Năm 2025, ocf_margin (biên dòng tiền HĐKD) của TMS đạt 17.80%, so với trung vị mẫu so sánh 17.80% (chênh lệch +0.00 đpt, n=5).` — *Giả thuyết/bằng chứng:* `Giá trị phản ánh trực tiếp từ bảng Ratio_Results đã kiểm chứng; cần đối chiếu thêm thuyết minh BCTC và phân tích DuPont/dòng tiền trước khi kết luận nguyên nhân cụ thể.` — *Hàm ý:* `Cần theo dõi biến động ocf_margin qua nhiều năm liên tiếp và đặt cạnh các chỉ tiêu liên quan để đánh giá tính bền vững, không kết luận tốt/xấu chỉ từ một kỳ.` — *Kiểm tra tiếp:* `Kiểm tra chi tiết tử số/mẫu số của ocf_margin trong BCTC kiểm toán và đối chiếu cấu trúc chi phí/vốn lưu động kỳ kế tiếp.` (`status`: `ok`, nguồn: `source=TEST_SOURCE_TMS_2025 | scope=consolidated | method=cash_flow | proxy=none | benchmark_eligible=true`).
- **Tín hiệu trái chiều & đối chiếu lợi nhuận – dòng tiền:** `Đối chiếu dòng tiền HĐKD / LNST (`ocf_to_net_income`, 2025) = 1.39 lần (status: ok). Cần kết hợp thêm phân tích công nợ, tồn kho và đầu tư TSCĐ để giải thích.` (không đồng nhất tương quan với quan hệ nhân quả).

---

## 9. Đề xuất giải pháp và lộ trình (2026–2030)

> Mọi đề xuất dưới đây là tham mưu phân tích có điều kiện, không phải cam kết doanh nghiệp hay khuyến nghị đầu tư cá nhân; cần cân bằng ESG, cổ đông và khả năng trả nợ.

| Trụ cột giải pháp | Nội dung hành động | Mục tiêu định lượng & kỳ gốc | Lộ trình / Người chịu trách nhiệm | Rủi ro & KPI giám sát |
| :--- | :--- | :--- | :--- | :--- |
| Vốn lưu động & thu hồi công nợ | `Rà soát chính sách tín dụng, thu hồi phải thu và vòng quay tồn kho theo phân khúc.` | `Cần chốt mục tiêu định lượng sau khi xác minh đầy đủ BCTC thực tế 2021–2025.` | `2026–2027 / Khối Tài chính & Kinh doanh` | `KPI: DSO, DIO, DPO, CCC, ocf_to_net_income.` |
| Khai thác tài sản & CAPEX | `Đánh giá hiệu suất tài sản hiện hữu trước khi phê duyệt CAPEX mở rộng.` | `Đảm bảo FCF dương bền vững theo chu kỳ đầu tư.` | `2026–2030 / Ban Đầu tư & Vận hành` | `KPI: ATO, fixed_asset_turnover, FCF, capex_to_revenue.` |
| Cấu trúc nợ & thanh khoản | `Cân đối kỳ hạn nợ vay theo dòng tiền tạo ra và kiểm soát chi phí lãi vay.` | `Duy trì khả năng thanh toán ngắn hạn và interest_coverage an toàn.` | `2026–2028 / Giám đốc Tài chính (CFO)` | `KPI: debt_to_equity, net_debt_to_ebitda, interest_coverage.` |
| ESG, nhiên liệu & quản trị | `Theo dõi cường độ nhiên liệu, phát thải và tuân thủ chuẩn mực quản trị công bố thông tin.` | `Chuẩn hóa số liệu vận hành và nhiên liệu theo phân khúc.` | `2026–2030 / Khối Vận hành & ESG` | `KPI: fuel_cost_ratio, mức độ đầy đủ dữ liệu Transport_Operations.` |

---

## 10. Hạn chế, rủi ro phương pháp và đạo đức AI

- **Hạn chế dữ liệu & mẫu:** `Cỡ mẫu so sánh 5 doanh nghiệp không đại diện toàn ngành; một số chỉ tiêu có thể ở trạng thái N/A do thiếu đầu vào hoặc khác mô hình hoạt động.` (cỡ mẫu nhỏ 5 doanh nghiệp, khác biệt mô hình cảng/tàu/giao nhận, thiếu trường `N/A` nếu chưa công bố, mã ICB L3 chưa xác minh).
- **Hạn chế mô hình & định giá:** `Tương quan không đồng nghĩa nhân quả; hồi quy CAPM nhạy cảm với kỳ ước lượng, lãi suất phi rủi ro và giả định ERP; FCF đơn giản khác FCFF/FCFE.` (tương quan ≠ nhân quả, độ nhạy kỳ ước lượng CAPM, giả định `ERP`, `FCF` đơn giản khác `FCFF`/`FCFE`).
- **Kiểm soát AI & bảo mật:** Không đưa thông tin cá nhân, số liệu nội bộ chưa công bố hoặc thông tin ảnh hưởng giá chứng khoán lên AI; mọi số liệu/nhận định do AI hỗ trợ phải đối chiếu nguồn gốc và kê khai Mẫu 1 (`Kê khai sử dụng AI theo quy định học phần IS61A (kiểm chứng lại toàn bộ số liệu gốc).`).

---

## 11. Nguồn dữ liệu và tài liệu tham chiếu

- **BCTC & công bố chính thức:** `Xem sheet `Sources` trong workbook kết quả để truy vết chi tiết từng trường.` (đối chiếu chi tiết từng ô tại sheet `Sources`).
- **Tài liệu Skill & học phần:** `data_dictionary.md`, `financial_formulas.md`, `industry_benchmark.md`, `regression_guidelines.md`, `ethics.md`, `assets/input_template.xlsx`, `scripts/validate_data.py`, `IS61A — Tài liệu phân tích dữ liệu tài chính doanh nghiệp (2021–2025).`.
- **Quy ước đã xác định & ghi chú đối chiếu:** Mã trạng thái `invalid_input` và đơn vị tiền tệ lưu chuẩn `VND` đã được xác định trong `references/data_dictionary.md`; các điểm còn mở nếu có: `Cần xác nhận mã ICB L3 chính thức của giảng viên (502060 vs 2770) và hoàn tất nhập liệu BCTC thật đã kiểm toán cho 5 doanh nghiệp nếu đang chạy trên dữ liệu mẫu.` (ví dụ `ISC-02`, `ISC-06`).
- **Tích hợp `generate_report.py`:** `Đã tích hợp tự động trong `financial-analysis-skill/scripts/generate_report.py` và `financial-analysis-skill/scripts/run_analysis.py`.` (cần phối hợp thành viên phụ trách script để đọc template và thay thế placeholder `{{...}}` đúng chuẩn).

---

## Phụ lục: Đối chiếu đầy đủ bảng `Ratio_Results` cho `TMS`

| Mã chỉ tiêu (`metric`) | 2021 | 2022 | 2023 | 2024 | 2025 | Đơn vị | Trạng thái gần nhất |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ATO` | 0.53 lần | 0.57 lần | 0.60 lần | 0.63 lần | 0.66 lần | `times` | `ok` |
| `CCC` | 47.0 ngày | 42.5 ngày | 38.7 ngày | 35.6 ngày | 32.9 ngày | `days` | `ok` |
| `CCC_CREDIT` | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | `days` | `missing_input` |
| `DIO` | 42.6 ngày | 38.5 ngày | 35.1 ngày | 32.3 ngày | 29.8 ngày | `days` | `ok` |
| `DPO` | 36.3 ngày | 32.8 ngày | 29.9 ngày | 27.5 ngày | 25.4 ngày | `days` | `ok` |
| `DPO_CREDIT` | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | `days` | `missing_input` |
| `DSO` | 40.7 ngày | 36.8 ngày | 33.5 ngày | 30.8 ngày | 28.5 ngày | `days` | `ok` |
| `DSO_CREDIT` | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | `days` | `missing_input` |
| `EM` | 2.00 lần | 2.00 lần | 2.00 lần | 2.00 lần | 2.00 lần | `times` | `ok` |
| `EPS` | 4 | 4 | 5 | 5 | 5 | `VND/share` | `ok` |
| `FCF` | 155.17 | 182.94 | 210.70 | 238.47 | 266.24 | `VND` | `ok` |
| `PB` | 1,015.04 lần | 980.04 lần | 947.37 lần | 916.81 lần | 888.16 lần | `times` | `ok` |
| `PE` | 7,238.61 lần | 6,537.53 lần | 5,960.26 lần | 5,476.67 lần | 5,075.19 lần | `times` | `ok` |
| `ROA` | 6.78% | 7.24% | 7.67% | 8.07% | 8.45% | `ratio` | `ok` |
| `ROE` | 13.55% | 14.48% | 15.34% | 16.15% | 16.90% | `ratio` | `ok` |
| `ROE_DUPONT` | 13.55% | 14.48% | 15.34% | 16.15% | 16.90% | `ratio` | `ok` |
| `ROE_PARENT` | 13.55% | 14.48% | 15.34% | 16.15% | 16.90% | `ratio` | `ok` |
| `ROS` | 12.80% | 12.80% | 12.80% | 12.80% | 12.80% | `ratio` | `ok` |
| `asset_growth` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `capex_to_revenue` | 7.14% | 6.45% | 5.88% | 5.41% | 5.00% | `ratio` | `ok` |
| `cash_ratio` | 0.46 lần | 0.49 lần | 0.51 lần | 0.53 lần | 0.54 lần | `times` | `ok` |
| `current_ratio` | 1.60 lần | 1.60 lần | 1.60 lần | 1.60 lần | 1.60 lần | `times` | `ok` |
| `debt_to_assets` | 27.50% | 27.50% | 27.50% | 27.50% | 27.50% | `ratio` | `ok` |
| `debt_to_equity` | 0.55 lần | 0.55 lần | 0.55 lần | 0.55 lần | 0.55 lần | `times` | `ok` |
| `ebit_margin` | 18.00% | 18.00% | 18.00% | 18.00% | 18.00% | `ratio` | `ok` |
| `ebitda_margin` | 23.00% | 23.00% | 23.00% | 23.00% | 23.00% | `ratio` | `ok` |
| `equity_growth` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `fixed_asset_intensity` | 45.00% | 45.00% | 45.00% | 45.00% | 45.00% | `ratio` | `ok` |
| `fixed_asset_turnover` | 1.18 lần | 1.26 lần | 1.33 lần | 1.40 lần | 1.47 lần | `times` | `ok` |
| `fleet_dwt_per_vessel__PORT` | 12,000.00 | 12,000.00 | 12,000.00 | 12,000.00 | 12,000.00 | `DWT/vessel` | `ok` |
| `fleet_teu_per_vessel__PORT` | 1,200.00 | 1,200.00 | 1,200.00 | 1,200.00 | 1,200.00 | `TEU/vessel` | `ok` |
| `fuel_cost_ratio__PORT` | 13.33% | 13.33% | 13.33% | 13.33% | 13.33% | `ratio` | `ok` |
| `gross_margin` | 35.00% | 35.00% | 35.00% | 35.00% | 35.00% | `ratio` | `ok` |
| `horizontal_change_assets_end` | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | `money` | `ok` |
| `horizontal_change_capex` | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | `money` | `ok` |
| `horizontal_change_cogs` | 101.40 | 101.40 | 101.40 | 101.40 | 101.40 | `money` | `ok` |
| `horizontal_change_current_assets` | 40.00 | 40.00 | 40.00 | 40.00 | 40.00 | `money` | `ok` |
| `horizontal_change_ebit` | 28.08 | 28.08 | 28.08 | 28.08 | 28.08 | `money` | `ok` |
| `horizontal_change_equity_end` | 50.00 | 50.00 | 50.00 | 50.00 | 50.00 | `money` | `ok` |
| `horizontal_change_financing_cash_flow` | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | `money` | `ok` |
| `horizontal_change_gross_profit` | 54.60 | 54.60 | 54.60 | 54.60 | 54.60 | `money` | `ok` |
| `horizontal_change_investing_cash_flow` | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | `money` | `ok` |
| `horizontal_change_net_income` | 19.97 | 19.97 | 19.96 | 19.97 | 19.97 | `money` | `ok` |
| `horizontal_change_net_ppe_end` | 45.00 | 45.00 | 45.00 | 45.00 | 45.00 | `money` | `ok` |
| `horizontal_change_operating_cash_flow` | 27.77 | 27.77 | 27.76 | 27.77 | 27.77 | `money` | `ok` |
| `horizontal_change_revenue` | 156.00 | 156.00 | 156.00 | 156.00 | 156.00 | `money` | `ok` |
| `horizontal_change_total_debt` | 27.50 | 27.50 | 27.50 | 27.50 | 27.50 | `money` | `ok` |
| `horizontal_change_total_liabilities` | 50.00 | 50.00 | 50.00 | 50.00 | 50.00 | `money` | `ok` |
| `horizontal_growth_assets_end` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `horizontal_growth_capex` | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | `ratio` | `ok` |
| `horizontal_growth_cogs` | 12.00% | 10.71% | 9.68% | 8.82% | 8.11% | `ratio` | `ok` |
| `horizontal_growth_current_assets` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `horizontal_growth_ebit` | 12.00% | 10.71% | 9.68% | 8.82% | 8.11% | `ratio` | `ok` |
| `horizontal_growth_equity_end` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `horizontal_growth_financing_cash_flow` | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | `ratio` | `invalid_denominator` |
| `horizontal_growth_gross_profit` | 12.00% | 10.71% | 9.68% | 8.82% | 8.11% | `ratio` | `ok` |
| `horizontal_growth_investing_cash_flow` | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | `ratio` | `invalid_denominator` |
| `horizontal_growth_net_income` | 12.00% | 10.72% | 9.67% | 8.82% | 8.11% | `ratio` | `ok` |
| `horizontal_growth_net_ppe_end` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `horizontal_growth_operating_cash_flow` | 12.00% | 10.71% | 9.67% | 8.82% | 8.11% | `ratio` | `ok` |
| `horizontal_growth_revenue` | 12.00% | 10.71% | 9.68% | 8.82% | 8.11% | `ratio` | `ok` |
| `horizontal_growth_total_debt` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `horizontal_growth_total_liabilities` | 3.70% | 3.57% | 3.45% | 3.33% | 3.23% | `ratio` | `ok` |
| `interest_coverage` | 9.00 lần | 9.00 lần | 9.00 lần | 9.00 lần | 9.00 lần | `times` | `ok` |
| `inventory_turnover` | 8.56 lần | 9.48 lần | 10.40 lần | 11.32 lần | 12.24 lần | `times` | `ok` |
| `liabilities_to_assets` | 50.00% | 50.00% | 50.00% | 50.00% | 50.00% | `ratio` | `ok` |
| `liabilities_to_equity` | 1.00 lần | 1.00 lần | 1.00 lần | 1.00 lần | 1.00 lần | `times` | `ok` |
| `market_cap` | 1,350,000.00 | 1,350,000.00 | 1,350,000.00 | 1,350,000.00 | 1,350,000.00 | `VND` | `ok` |
| `net_debt` | 445.83 | 445.56 | 445.30 | 445.03 | 444.76 | `VND` | `ok` |
| `net_debt_to_ebitda` | 1.33 lần | 1.20 lần | 1.10 lần | 1.01 lần | 0.93 lần | `times` | `ok` |
| `net_income_growth` | 12.00% | 10.72% | 9.67% | 8.82% | 8.11% | `ratio` | `ok` |
| `ocf_growth` | 12.00% | 10.71% | 9.67% | 8.82% | 8.11% | `ratio` | `ok` |
| `ocf_margin` | 17.80% | 17.80% | 17.80% | 17.80% | 17.80% | `ratio` | `ok` |
| `ocf_to_debt` | 33.66% | 35.98% | 38.15% | 40.17% | 42.07% | `ratio` | `ok` |
| `ocf_to_net_income` | 1.39 lần | 1.39 lần | 1.39 lần | 1.39 lần | 1.39 lần | `times` | `ok` |
| `payables_turnover` | 10.04 lần | 11.12 lần | 12.19 lần | 13.27 lần | 14.34 lần | `times` | `ok` |
| `payables_turnover_credit` | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | `times` | `missing_input` |
| `port_revenue_per_teu__PORT` | 1,500 | 1,500 | 1,500 | 1,500 | 1,500 | `VND/TEU` | `ok` |
| `port_utilization__PORT` | 80.00% | 80.00% | 80.00% | 80.00% | 80.00% | `ratio` | `ok` |
| `quick_ratio` | 1.43 lần | 1.44 lần | 1.44 lần | 1.45 lần | 1.45 lần | `times` | `ok` |
| `receivables_turnover` | 8.96 lần | 9.92 lần | 10.88 lần | 11.84 lần | 12.80 lần | `times` | `ok` |
| `receivables_turnover_credit` | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | N/A (`missing_input`) | `times` | `missing_input` |
| `revenue_cagr` | 12.00% | 10.71% | 10.19% | 9.74% | 9.33% | `ratio` | `ok` |
| `revenue_growth` | 12.00% | 10.71% | 9.68% | 8.82% | 8.11% | `ratio` | `ok` |
| `revenue_per_ton__PORT` | 300 | 300 | 300 | 300 | 300 | `VND/ton` | `ok` |
| `segment_margin__PORT` | 20.00% | 20.00% | 20.00% | 20.00% | 20.00% | `ratio` | `ok` |
| `shipping_revenue_per_teu__PORT` | 4,000 | 4,000 | 4,000 | 4,000 | 4,000 | `VND/TEU` | `ok` |
| `trend_index_assets_end` | 100.00 | 103.57 | 107.14 | 110.71 | 114.29 | `index` | `ok` |
| `trend_index_capex` | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | `index` | `ok` |
| `trend_index_cogs` | 100.00 | 110.71 | 121.43 | 132.14 | 142.86 | `index` | `ok` |
| `trend_index_current_assets` | 100.00 | 103.57 | 107.14 | 110.71 | 114.29 | `index` | `ok` |
| `trend_index_ebit` | 100.00 | 110.71 | 121.43 | 132.14 | 142.86 | `index` | `ok` |
| `trend_index_equity_end` | 100.00 | 103.57 | 107.14 | 110.71 | 114.29 | `index` | `ok` |
| `trend_index_financing_cash_flow` | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | `index` | `invalid_denominator` |
| `trend_index_gross_profit` | 100.00 | 110.71 | 121.43 | 132.14 | 142.86 | `index` | `ok` |
| `trend_index_investing_cash_flow` | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | N/A (`invalid_denominator`) | `index` | `invalid_denominator` |
| `trend_index_net_income` | 100.00 | 110.72 | 121.43 | 132.14 | 142.86 | `index` | `ok` |
| `trend_index_net_ppe_end` | 100.00 | 103.57 | 107.14 | 110.71 | 114.29 | `index` | `ok` |
| `trend_index_operating_cash_flow` | 100.00 | 110.71 | 121.43 | 132.14 | 142.86 | `index` | `ok` |
| `trend_index_revenue` | 100.00 | 110.71 | 121.43 | 132.14 | 142.86 | `index` | `ok` |
| `trend_index_total_debt` | 100.00 | 103.57 | 107.14 | 110.71 | 114.29 | `index` | `ok` |
| `trend_index_total_liabilities` | 100.00 | 103.57 | 107.14 | 110.71 | 114.29 | `index` | `ok` |
| `vertical_bs_cash` | 11.58% | 12.14% | 12.66% | 13.14% | 13.60% | `ratio` | `ok` |
| `vertical_bs_current_assets` | 40.00% | 40.00% | 40.00% | 40.00% | 40.00% | `ratio` | `ok` |
| `vertical_bs_current_liabilities` | 25.00% | 25.00% | 25.00% | 25.00% | 25.00% | `ratio` | `ok` |
| `vertical_bs_equity_end` | 50.00% | 50.00% | 50.00% | 50.00% | 50.00% | `ratio` | `ok` |
| `vertical_bs_inventory_end` | 4.18% | 4.03% | 3.90% | 3.77% | 3.66% | `ratio` | `ok` |
| `vertical_bs_net_ppe_end` | 45.00% | 45.00% | 45.00% | 45.00% | 45.00% | `ratio` | `ok` |
| `vertical_bs_non_current_assets` | 60.00% | 60.00% | 60.00% | 60.00% | 60.00% | `ratio` | `ok` |
| `vertical_bs_non_current_liabilities` | 25.00% | 25.00% | 25.00% | 25.00% | 25.00% | `ratio` | `ok` |
| `vertical_bs_total_liabilities` | 50.00% | 50.00% | 50.00% | 50.00% | 50.00% | `ratio` | `ok` |
| `vertical_is_cogs` | 65.00% | 65.00% | 65.00% | 65.00% | 65.00% | `ratio` | `ok` |
| `vertical_is_ebit` | 18.00% | 18.00% | 18.00% | 18.00% | 18.00% | `ratio` | `ok` |
| `vertical_is_gross_profit` | 35.00% | 35.00% | 35.00% | 35.00% | 35.00% | `ratio` | `ok` |
| `vertical_is_interest_expense` | 2.00% | 2.00% | 2.00% | 2.00% | 2.00% | `ratio` | `ok` |
| `vertical_is_net_income` | 12.80% | 12.80% | 12.80% | 12.80% | 12.80% | `ratio` | `ok` |
| `vertical_is_revenue` | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | `ratio` | `ok` |
| `working_capital` | 420.00 | 435.00 | 450.00 | 465.00 | 480.00 | `VND` | `ok` |
