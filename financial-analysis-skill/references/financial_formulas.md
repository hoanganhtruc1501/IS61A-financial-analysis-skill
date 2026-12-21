# Hệ thống công thức chỉ tiêu tài chính (Financial Formulas)

**Học phần IS61A | Ngành vận tải, cảng biển và logistics | GMD, VSC, TMS, PVT, HAH | 2021–2025**

**Phiên bản 1.0** — Bảng công thức chuẩn để phát triển Python và kiểm thử Skill. Tài liệu chỉ định phương pháp tính, không chứa số liệu thực tế của 5 doanh nghiệp. Các ví dụ dưới đây đều giả định. Tên trường nguồn tuân thủ [data_dictionary.md](data_dictionary.md); các biến dẫn xuất không phải cột đầu vào mới.

## A. Quy tắc chung trước khi tính

1. **Phạm vi:** ưu tiên BCTC hợp nhất năm đã kiểm toán; nếu không có, sử dụng BCTC riêng lẻ và ghi rõ. Không ghép các phạm vi trong cùng chỉ tiêu. Phải kiểm tra tính tương đồng giữa các DN, năm, phân khúc và kỳ.
2. **Chuẩn hóa:** chuyển tiền tệ về đơn vị chuẩn trước khi tính (VND nếu dữ liệu BCTC bằng VND; ghi tỷ giá khi cần). Giá trị gốc × hệ số `unit` đúng một lần. Số cổ phiếu, giá cổ phiếu, sản lượng không nhân hệ số BCTC. Các ví dụ tiền tệ trình bày bằng tỷ VND để dễ đọc; khi tính VND/cổ phiếu, VND/TEU hoặc VND/tấn chuyển đúng sang VND.
3. **Bình quân:** dùng số dư đầu và cuối kỳ cùng định nghĩa. Thiếu một số dư thì N/A; không lấy cuối kỳ thay ngầm. Năm 2021 cần đầu kỳ/cuối năm 2020 tương ứng; tăng trưởng năm 2021 cần số năm 2020.
4. **Đơn vị đầu ra:** ratio lưu số thập phân (0.12 → 12% khi hiển thị); times lưu số lần; days lưu số ngày; money lưu đơn vị tiền chuẩn đã khai báo; index lưu điểm chỉ số. Phần trăm và lần không được nhân thêm 100 trong dữ liệu.
5. **Hàm chia an toàn:** thiếu dữ liệu hoặc mẫu số 0 → N/A, không tạo số; mẫu số âm nếu không có ý nghĩa kinh tế → N/A. Giữ tử số âm khi phù hợp (lỗ, OCF âm, EBIT âm). Không làm tròn trước khi tính trung vị hoặc DuPont.
6. **Dữ liệu nguồn:** giữ dấu dòng tiền thuần; chi phí và CAPEX ghi theo quy ước Data Dictionary. Không tự suy ra số liệu không công bố. Lưu `source`, `status`, `warning`, phương pháp/proxy và phạm vi.
7. **So sánh:** chỉ so chỉ tiêu cùng mã, công thức, phạm vi, năm, đơn vị và phương pháp. Không ép chỉ tiêu đặc thù vào DN không có hoạt động tương ứng. Mẫu Excel hiện hành đã có các sheet và trường mở rộng nêu tại data_dictionary.md; có header không đồng nghĩa có đủ dữ liệu thực tế.

### A.1. Biến trung gian và tiền xử lý

| Biến dẫn xuất | Công thức hoặc quy tắc |
|---|---|
| avg_assets | (assets_begin + assets_end) / 2 |
| avg_equity | (equity_begin + equity_end) / 2 |
| avg_equity_parent | (equity_parent_begin + equity_parent_end) / 2 |
| avg_inventory | (inventory_begin + inventory_end) / 2 |
| avg_receivables | (receivables_begin + receivables_end) / 2 |
| avg_payables | (payables_begin + payables_end) / 2 |
| avg_net_ppe | (net_ppe_begin + net_ppe_end) / 2 |
| gross_profit | Dùng số công bố; nếu thiếu và đủ revenue, cogs thì revenue - cogs; đối chiếu nếu cả hai có. |
| ebit | Ưu tiên số công bố cùng định nghĩa; nếu không có, profit_before_tax + interest_expense (lợi nhuận trước lãi vay và thuế theo cách cộng lại lãi vay, có thể gồm thu nhập ngoài HĐKD; không gọi là lợi nhuận thuần hoạt động). Ghi phương pháp. |
| ebitda | Ưu tiên số công bố theo định nghĩa nhất quán; nếu thiếu, ebit + depreciation_amortization; khấu hao là chi phí trong kỳ, không dùng hao mòn lũy kế. |
| total_debt | Nợ vay chịu lãi công bố; nếu thiếu chỉ cộng short_term_debt + long_term_debt khi đủ dữ liệu và đã xác nhận phạm vi, không tính trùng nợ thuê tài chính. |
| bv_equity | VCSH cuối kỳ thuộc cổ đông công ty mẹ quy về VND; nếu BCTC riêng và phạm vi tương đương thì dùng equity_end quy về VND. |
| days | 365 cho kỳ tài chính đủ năm theo quy ước của Skill. |
| *_prev, *_base | Giá trị cùng biến ở năm trước hoặc năm gốc; không phải cột dữ liệu nhập mới. |
| n_years | Số khoảng năm từ năm gốc đến năm cuối. |

### A.2. Dữ liệu giả định dùng để kiểm tra từng công thức

Tất cả số tiền dưới đây tính bằng **tỷ VND**, trừ khi ghi rõ. Không gán các số liệu này cho doanh nghiệp thật. Ví dụ đặc thù có thể là các tình huống phân khúc khác nhau, không cộng gộp.

| Nhóm | Dữ liệu ví dụ |
|---|---|
| KQKD | revenue = 1.200; credit_sales = 900; purchases = 600; cogs = 720; gross_profit = 480; ebit = 175; ebitda = 225; depreciation_amortization = 50; profit_before_tax = 150; interest_expense = 25; net_income = 120; net_income_parent = 100 |
| Tài sản | assets_begin = 1.400; assets_end = 1.600; current_assets = 550; cash = 150; inventory_begin = 90; inventory_end = 110; receivables_begin = 160; receivables_end = 200; net_ppe_begin = 800; net_ppe_end = 1.000 |
| Nguồn vốn | current_liabilities = 400; total_liabilities = 950; payables_begin = 70; payables_end = 90; total_debt = 500; equity_begin = 550; equity_end = 650; equity_parent_begin = 500; equity_parent_end = 600 |
| Dòng tiền | operating_cash_flow = 180; investing_cash_flow = -250; financing_cash_flow = 100; capex = 240; cash_begin = 120; cash_end = 150; fx_effect_on_cash = 0 |
| Kỳ trước | revenue_prev = 1.000; net_income_prev = 100; assets_end_prev = 1.400; equity_end_prev = 550; operating_cash_flow_prev = 150 |
| Năm gốc CAGR/index | revenue_base = 800 (2021), revenue = 1.200 (2025), n_years = 4 |
| Thị trường | stock_price = 24.000 VND/CP; shares_outstanding = 50.000.000 CP; eps = 2.000 VND/CP (giả định công bố); market_cap = 1.200 tỷ VND; bv_equity = 600 tỷ VND |
| Vận tải | segment_revenue = 360; segment_profit = 54; fuel_expense = 60; port_throughput_teu = 180.000; port_capacity_teu = 240.000/năm; shipping_volume_teu = 120.000; cargo_volume_ton = 900.000; fleet_vessels = 10; fleet_capacity_dwt = 500.000; fleet_capacity_teu = 14.000 (chỉ khi đúng đội tàu container) |

## B. Danh mục công thức

Mã chỉ tiêu phân biệt hoa/thường; giữ `ROS`, `ROA`, `ROE`, `CCC`, `revenue_growth` và `ocf_growth` tương thích với mẫu kiểm thử hiện có. Công thức trong cột biến chuẩn tương đương công thức toán học; dấu `**` là lũy thừa. Các biến đã chuẩn hóa theo phần A; điều kiện riêng không thay thế các quy tắc chung.

### 1. Khả năng sinh lời
Tệp tham chiếu chuyên sâu: [profitability_ratios.md](profitability_ratios.md).
ROE mặc định lấy lợi nhuận và vốn chủ sở hữu của toàn DN theo phạm vi BCTC; tính riêng ROE_PARENT nếu BCTC hợp nhất công bố đầy đủ phần thuộc công ty mẹ. Không đánh đồng hai chỉ tiêu.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `gross_margin` | Biên lợi nhuận gộp / Gross Profit Margin | `gross_profit / revenue` | ratio | Phần doanh thu còn lại sau giá vốn. | revenue > 0; đối chiếu gross_profit = revenue - cogs. | 0.4 (40.00%) |
| `ebit_margin` | Biên EBIT / EBIT Margin | `ebit / revenue` | ratio | Khả năng sinh lợi trước chi phí lãi vay và thuế. | revenue > 0; nêu phương pháp tính EBIT. | 0.145833 (14.58%) |
| `ebitda_margin` | Biên EBITDA / EBITDA Margin | `ebitda / revenue` | ratio | Lợi nhuận trước lãi vay, thuế, khấu hao; không đồng nghĩa dòng tiền. | revenue > 0; định nghĩa EBITDA nhất quán. | 0.1875 (18.75%) |
| `ROS` | Biên lợi nhuận ròng / Return on Sales | `net_income / revenue` | ratio | LNST trên mỗi đồng doanh thu thuần. | revenue > 0; giữ LNST âm. | 0.1 (10.00%) |
| `ROA` | Tỷ suất sinh lời tài sản / Return on Assets | `net_income / avg_assets` | ratio | LNST trên tài sản bình quân toàn DN. | avg_assets > 0; đủ cả hai số dư. | 0.08 (8.00%) |
| `ROE` | Tỷ suất sinh lời VCSH / Return on Equity | `net_income / avg_equity` | ratio | LNST trên VCSH bình quân theo phạm vi đã chốt. | VCSH bình quân > 0; cảnh báo số dư đầu/cuối âm hoặc đổi dấu. | 0.2 (20.00%) |
| `ROE_PARENT` | ROE thuộc công ty mẹ / Parent ROE | `net_income_parent / avg_equity_parent` | ratio | Chỉ tiêu bổ sung theo phạm vi khác, không thay thế ROE chính. | VCSH bình quân > 0; đủ dữ liệu cùng phạm vi. | 0.181818 (18.18%) |

### 2. Khả năng thanh toán
Tệp tham chiếu chuyên sâu: [liquidity_ratios.md](liquidity_ratios.md).
Quy ước thanh toán nhanh: dùng TSNH trừ hàng tồn kho; không xem toàn bộ phần còn lại như tiền sẵn có. Không trộn với công thức acid-test nghiêm ngặt.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `current_ratio` | Hệ số thanh toán hiện hành / Current Ratio | `current_assets / current_liabilities` | times | Tài sản ngắn hạn trên mỗi đồng nợ ngắn hạn. | current_liabilities > 0. | 1.38 |
| `quick_ratio` | Hệ số thanh toán nhanh / Quick Ratio | `(current_assets - inventory_end) / current_liabilities` | times | Khả năng bao phủ nợ ngắn hạn sau loại hàng tồn kho. | Nợ ngắn hạn > 0; inventory_end phải thuộc TSNH. Là proxy rộng vì có thể còn trả trước/tài sản kém thanh khoản. | 1.10 |
| `cash_ratio` | Hệ số thanh toán bằng tiền / Cash Ratio | `cash / current_liabilities` | times | Tiền và tương đương tiền trực tiếp bao phủ nợ ngắn hạn. | Nợ ngắn hạn > 0; không cộng đầu tư ngắn hạn mặc định. | 0.38 |
| `working_capital` | Vốn lưu động ròng / Net Working Capital | `current_assets - current_liabilities` | money | Số dư tài sản ngắn hạn sau khi trừ nợ ngắn hạn. | Giữ giá trị âm; số liệu cùng ngày. | 150.00 tỷ VND |

### 3. Hiệu quả hoạt động
Tệp tham chiếu chuyên sâu: [efficiency_ratios.md](efficiency_ratios.md).
Dùng revenue và cogs làm đại diện (proxy) thống nhất trong bảng so sánh; ghi nguồn và phương pháp. Nếu có credit_sales/purchases, tính riêng biến thể chính xác; không trộn hai hệ tính.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `ATO` | Vòng quay tổng tài sản / Total Asset Turnover | `revenue / avg_assets` | times | Doanh thu trên mỗi đồng tài sản bình quân. | `avg_assets > 0`. Doanh thu bằng 0 được chấp nhận khi đã xác nhận hợp lệ. | 0.80 |
| `fixed_asset_turnover` | Vòng quay TSCĐ hữu hình / Fixed Asset Turnover | `revenue / avg_net_ppe` | times | Hiệu suất sử dụng TSCĐ hữu hình thuần. | `avg_net_ppe > 0`, dùng TSCĐ hữu hình thuần. Doanh thu bằng 0 được chấp nhận khi đã xác nhận hợp lệ. | 1.33 |
| `inventory_turnover` | Vòng quay hàng tồn kho / Inventory Turnover | `cogs / avg_inventory` | times | Số vòng luân chuyển hàng tồn kho theo giá vốn. | avg_inventory > 0, cogs > 0; nếu mô hình không có tồn kho thì N/A. | 7.20 |
| `receivables_turnover` | Vòng quay phải thu / Receivables Turnover | `revenue / avg_receivables` | times | Tốc độ thu công nợ khách hàng. | avg_receivables > 0, tử số > 0; cùng phương pháp DSO. | 6.67 |
| `payables_turnover` | Vòng quay phải trả / Payables Turnover | `cogs / avg_payables` | times | Tốc độ thanh toán người bán. | avg_payables > 0, tử số > 0; cùng phương pháp DPO. | 9.00 |

### 4. Cơ cấu vốn và khả năng trả nợ
Tệp tham chiếu chuyên sâu: [solvency_ratios.md](solvency_ratios.md).
Phân biệt tổng nợ phải trả và nợ vay chịu lãi. Nợ thuê chỉ tính vào total_debt nếu phù hợp định nghĩa đã xác minh; không cộng lại khi đã nằm trong nợ vay. Thống nhất toàn mẫu trước khi so sánh.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `liabilities_to_assets` | Hệ số nợ phải trả/TTS / Liabilities to Assets | `total_liabilities / assets_end` | ratio | Tỷ trọng tài sản tài trợ bằng toàn bộ nợ phải trả. | assets_end > 0; không dùng total_debt thay. | 0.59375 (59.38%) |
| `liabilities_to_equity` | Nợ phải trả/VCSH / Liabilities to Equity | `total_liabilities / equity_end` | times | Mức nợ phải trả so với vốn toàn DN. | equity_end > 0; phạm vi toàn DN. | 1.46 |
| `debt_to_assets` | Nợ vay chịu lãi/TTS / Interest-bearing Debt to Assets | `total_debt / assets_end` | ratio | Tỷ trọng nguồn tài trợ chịu lãi. | assets_end > 0; ghi chính sách thuê tài chính. | 0.3125 (31.25%) |
| `debt_to_equity` | Nợ vay chịu lãi/VCSH / Interest-bearing Debt to Equity | `total_debt / equity_end` | times | Đòn bẩy từ nợ vay chịu lãi. | equity_end > 0, phạm vi toàn DN. | 0.77 |
| `interest_coverage` | Khả năng trả lãi vay / Interest Coverage | `ebit / interest_expense` | times | EBIT bao phủ chi phí lãi vay trong kỳ. | interest_expense > 0; lãi vay bằng 0 => N/A, giải thích không phát sinh; EBIT âm giữ dấu. | 7.00 |
| `net_debt` | Nợ vay ròng / Net Debt | `total_debt - cash` | money | Nợ vay chịu lãi sau khi trừ tiền và tương đương tiền. | Có thể âm (tiền ròng); không tự cộng đầu tư ngắn hạn. | 350.00 tỷ VND |
| `net_debt_to_ebitda` | Nợ vay ròng/EBITDA / Net Debt to EBITDA | `(total_debt - cash) / ebitda` | times | Nợ vay ròng tương đối với EBITDA; không phải thời hạn trả nợ thực tế. | ebitda > 0; nợ vay ròng âm ghi chú vị thế tiền ròng. | 1.56 |

### 5. Tăng trưởng
Tệp tham chiếu chuyên sâu: [growth_ratios.md](growth_ratios.md).
Hậu tố _prev nghĩa là giá trị cùng trường ở năm liền trước, cùng kỳ và phạm vi; _base là năm gốc. CAGR ví dụ 2021–2025 có 4 khoảng năm. Nếu 2020 thiếu, tăng trưởng YoY 2021 = N/A. Không dùng CAGR để che biến động giữa kỳ.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `revenue_growth` | Tăng trưởng doanh thu / Revenue Growth | `(revenue - revenue_prev) / revenue_prev` | ratio | Biến động so với năm liền trước, cần đọc cùng mức tuyệt đối. | Cơ sở kỳ trước > 0; kỳ trước thiếu, 0 hoặc âm => N/A cho tốc độ %, vẫn báo chênh lệch tuyệt đối nếu đủ dữ liệu. | 0.2 (20.00%) |
| `net_income_growth` | Tăng trưởng LNST / Net Income Growth | `(net_income - net_income_prev) / net_income_prev` | ratio | Biến động so với năm liền trước, cần đọc cùng mức tuyệt đối. | Cơ sở kỳ trước > 0; kỳ trước thiếu, 0 hoặc âm => N/A cho tốc độ %, vẫn báo chênh lệch tuyệt đối nếu đủ dữ liệu. | 0.2 (20.00%) |
| `asset_growth` | Tăng trưởng tổng tài sản / Asset Growth | `(assets_end - assets_end_prev) / assets_end_prev` | ratio | Biến động so với năm liền trước, cần đọc cùng mức tuyệt đối. | Cơ sở kỳ trước > 0; kỳ trước thiếu, 0 hoặc âm => N/A cho tốc độ %, vẫn báo chênh lệch tuyệt đối nếu đủ dữ liệu. | 0.142857 (14.29%) |
| `equity_growth` | Tăng trưởng VCSH / Equity Growth | `(equity_end - equity_end_prev) / equity_end_prev` | ratio | Biến động so với năm liền trước, cần đọc cùng mức tuyệt đối. | Cơ sở kỳ trước > 0; kỳ trước thiếu, 0 hoặc âm => N/A cho tốc độ %, vẫn báo chênh lệch tuyệt đối nếu đủ dữ liệu. | 0.181818 (18.18%) |
| `ocf_growth` | Tăng trưởng dòng tiền kinh doanh / OCF Growth | `(operating_cash_flow - operating_cash_flow_prev) / operating_cash_flow_prev` | ratio | Biến động so với năm liền trước, cần đọc cùng mức tuyệt đối. | Cơ sở kỳ trước > 0; kỳ trước thiếu, 0 hoặc âm => N/A cho tốc độ %, vẫn báo chênh lệch tuyệt đối nếu đủ dữ liệu. | 0.2 (20.00%) |
| `revenue_cagr` | Tăng trưởng kép doanh thu / Revenue CAGR | `(revenue / revenue_base) ** (1 / n_years) - 1` | ratio | Tốc độ tăng trưởng bình quân kép trong một giai đoạn. | Đầu/cuối > 0, n_years > 0; không nhầm số năm với số quan sát. | 0.106682 (10.67%) |

### 6. Dòng tiền
Tệp tham chiếu chuyên sâu: [cash_flow_analysis.md](cash_flow_analysis.md).
OCF = CFO = operating_cash_flow. Đọc dấu CFO, CFI, CFF riêng; không coi CFI âm hoặc FCF âm tự động là xấu (cần xét mục đích đầu tư và khả năng tài trợ).

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `ocf_margin` | Biên dòng tiền kinh doanh / Operating Cash Flow Margin | `operating_cash_flow / revenue` | ratio | Khả năng biến doanh thu thành tiền kinh doanh. | revenue > 0; OCF âm giữ dấu. | 0.15 (15.00%) |
| `ocf_to_net_income` | Dòng tiền kinh doanh/LNST / OCF to Net Income | `operating_cash_flow / net_income` | times | Mức hỗ trợ của dòng tiền đối với lợi nhuận kế toán. | net_income > 0; LNST âm/0 => N/A tỷ số; so sánh số tuyệt đối riêng. | 1.50 |
| `ocf_to_debt` | Dòng tiền kinh doanh/nợ vay / OCF to Debt | `operating_cash_flow / total_debt` | ratio | Dòng tiền HĐKD so với dư nợ vay cuối kỳ. | total_debt > 0; OCF âm giữ dấu. | 0.36 (36.00%) |
| `FCF` | Dòng tiền tự do đơn giản / Free Cash Flow | `operating_cash_flow - capex` | money | Tiền kinh doanh sau chi đầu tư TSCĐ. | capex là độ lớn dòng chi dương; nếu thiếu capex không coi bằng 0; khác FCFF/FCFE. | -60.00 tỷ VND |
| `capex_to_revenue` | Cường độ chi đầu tư / CAPEX to Revenue | `capex / revenue` | ratio | Mức chi đầu tư so với doanh thu. | revenue > 0; capex dùng cùng phạm vi. | 0.2 (20.00%) |

### 7. Vốn lưu động và chu kỳ tiền mặt
Tệp tham chiếu chuyên sâu: [working_capital.md](working_capital.md).
Dùng revenue và cogs làm đại diện (proxy) thống nhất trong bảng so sánh; ghi nguồn và phương pháp. Nếu có credit_sales/purchases, tính riêng biến thể chính xác; không trộn hai hệ tính. Quy ước 365 ngày cho kỳ đủ năm, nhất quán với bài giảng TCDN. Kỳ bất thường phải đánh dấu không so sánh. Tồn kho bằng 0 được công bố có thể khiến DIO = 0 nếu thực sự áp dụng; mô hình không có hàng tồn kho thì xác định rõ not_applicable.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `DSO` | Số ngày phải thu / Days Sales Outstanding | `avg_receivables / revenue * days` | days | Số ngày vốn nằm ở phải thu theo phương pháp đã chọn. | Mẫu số doanh thu > 0, phải thu bình quân >= 0. | 54.75 |
| `DIO` | Số ngày tồn kho / Days Inventory Outstanding | `avg_inventory / cogs * days` | days | Số ngày vốn nằm trong tồn kho. | cogs > 0, tồn kho bình quân >= 0; nếu không áp dụng thì N/A. | 50.69 |
| `DPO` | Số ngày phải trả / Days Payables Outstanding | `avg_payables / cogs * days` | days | Thời gian thanh toán nhà cung cấp theo phương pháp đã chọn. | Mẫu số > 0, phải trả bình quân >= 0. | 40.56 |
| `CCC` | Chu kỳ chuyển đổi tiền mặt / Cash Conversion Cycle | `DSO + DIO - DPO` | days | Số ngày từ chi tiền đầu vào đến thu tiền, theo mô hình vốn lưu động. | Phải có cả ba chỉ tiêu hợp lệ; CCC âm có thể có ý nghĩa, không tự cắt về 0. | 64.89 |
| `DSO_CREDIT` | Số ngày phải thu theo doanh thu bán chịu / Days Sales Outstanding (credit) | `avg_receivables / credit_sales * days` | days | Biến thể dùng dữ liệu bán chịu công bố. | credit_sales > 0, phải thu bình quân >= 0; không so trực tiếp với DSO proxy. | 73.00 |
| `DPO_CREDIT` | Số ngày phải trả theo mua chịu / Days Payables Outstanding (credit) | `avg_payables / purchases * days` | days | Biến thể dùng dữ liệu mua chịu công bố. | purchases > 0, phải trả bình quân >= 0; không so trực tiếp với DPO proxy. | 48.67 |
| `CCC_CREDIT` | Chu kỳ tiền mặt theo bán/mua chịu / Cash Conversion Cycle (credit) | `DSO_CREDIT + DIO - DPO_CREDIT` | days | Chu kỳ theo dữ liệu bán/mua chịu đủ điều kiện. | Cần đủ cả DSO_CREDIT, DIO, DPO_CREDIT; không ghép một vế proxy. | 75.03 |
| `receivables_turnover_credit` | Vòng quay phải thu theo bán chịu / Receivables Turnover (credit) | `credit_sales / avg_receivables` | times | Biến thể căn cứ doanh thu bán chịu. | credit_sales > 0, avg_receivables > 0. | 5.00 |
| `payables_turnover_credit` | Vòng quay phải trả theo mua chịu / Payables Turnover (credit) | `purchases / avg_payables` | times | Biến thể căn cứ mua chịu. | purchases > 0, avg_payables > 0. | 7.50 |

### 8. Phân tích DuPont
Tệp tham chiếu chuyên sâu: [dupont_analysis.md](dupont_analysis.md).
DuPont 3 yếu tố dùng ROS (LNST toàn DN), ATO và EM (VCSH toàn DN). ATO đã được định nghĩa ở nhóm 3, ROS ở nhóm 1. Không làm tròn từng thành phần trước khi nhân.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `EM` | Hệ số nhân VCSH / Equity Multiplier | `avg_assets / avg_equity` | times | Đòn bẩy tài sản bình quân so với VCSH bình quân. | Tài sản và VCSH bình quân > 0; đúng phạm vi ROE. | 2.50 |
| `ROE_DUPONT` | ROE theo DuPont / DuPont ROE | `ROS * ATO * EM` | ratio | Phân tách khả năng sinh lời, hiệu suất sử dụng tài sản và đòn bẩy. | Mọi thành phần phải hợp lệ, cùng phạm vi; đối chiếu ROE trực tiếp. | 0.2 (20.00%) |

### 9. Chỉ tiêu thị trường
Tệp tham chiếu chuyên sâu: [market_ratios.md](market_ratios.md).
bv_equity = equity_parent_end quy về VND khi dùng BCTC hợp nhất; nếu dùng BCTC riêng lẻ, dùng equity_end nếu đúng phạm vi cổ đông. EPS tự tính chỉ khi xác minh lợi nhuận dành cho cổ đông phổ thông sau các điều chỉnh liên quan và weighted_average_shares; schema không có tử số điều chỉnh độc lập nên ưu tiên EPS công bố. Giá định giá lấy ngày giao dịch cuối cùng không sau ngày chốt năm; ghi price_date, kỳ EPS và ngày công bố BCTC; nếu phân tích theo thông tin sẵn có tại thời điểm định giá thì tránh dùng BCTC chưa công bố. EV/EBITDA chưa quy định vì dữ liệu hiện chưa đủ để xác định EV đầy đủ (NCI, cổ phần ưu đãi và các điều chỉnh); không tự tạo.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `EPS` | Lãi cơ bản trên cổ phiếu / Basic Earnings per Share | `eps` | VND/share | Thu nhập thuộc cổ đông phổ thông trên một cổ phiếu bình quân. | Ưu tiên EPS cơ bản công bố; nếu tự tính phải xác minh tử số phù hợp EPS, không mặc định LNST toàn DN. | 2,000.00 |
| `market_cap` | Vốn hóa thị trường / Market Capitalization | `stock_price * shares_outstanding` | VND | Giá trị thị trường vốn cổ phần thường tại ngày tham chiếu. | Giá chưa điều chỉnh, số cổ phiếu cùng ngày, cả hai > 0; không nhân unit BCTC. | 1,200,000,000,000 VND |
| `PE` | Hệ số giá/lợi nhuận / Price to Earnings | `stock_price / eps` | times | Giá thị trường tương đối với EPS. | stock_price > 0, eps > 0; EPS <= 0 => N/A, giải thích. | 12.00 |
| `PB` | Hệ số giá/giá trị sổ sách / Price to Book | `market_cap / bv_equity` | times | Vốn hóa tương đối với VCSH thuộc cổ đông mẹ. | Vốn sổ sách phù hợp > 0; cùng ngày/kỳ, quy đổi VND; không trộn NCI. | 2.00 |

### 10. Phân tích chiều ngang và chiều dọc
Tệp tham chiếu chuyên sâu: [horizontal_analysis.md](horizontal_analysis.md).
X là khoản mục tiền tệ hợp lệ từ data_dictionary.md, không phải cột mới; lưu mã khoản mục cùng metric khi xuất theo dạng dài (VD horizontal_growth_revenue, vertical_is_cogs, vertical_bs_net_ppe_end). X_t, X_prev, X_base lần lượt giá trị kỳ hiện tại, kỳ trước, kỳ gốc. Chỉ số xu hướng dùng điểm chỉ số, không phải tỷ lệ %; xem thêm [vertical_analysis.md](vertical_analysis.md).

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `horizontal_change` | Phân tích ngang – chênh lệch tuyệt đối / Horizontal Absolute Change | `X_t - X_prev` | money | Số tiền tăng/giảm của khoản mục. | Cùng khoản mục, phạm vi, tiền tệ, hai kỳ liên tiếp. | 200.00 tỷ VND |
| `horizontal_growth` | Phân tích ngang – thay đổi tương đối / Horizontal Relative Change | `(X_t - X_prev) / X_prev` | ratio | Tốc độ tăng/giảm của khoản mục. | X_prev > 0; kỳ trước âm hoặc 0 => N/A; xem thêm chênh lệch tuyệt đối. | 0.2 (20.00%) |
| `trend_index` | Chỉ số xu hướng năm gốc / Base-year Trend Index | `X_t / X_base * 100` | index | So sánh quy mô với năm gốc = 100. | X_base > 0; không nhân 100 lần nữa; cùng định nghĩa. | 150.00 |
| `vertical_is` | Tỷ trọng khoản mục KQKD / Income Statement Common Size | `X_is / revenue` | ratio | Khoản mục chiếm bao nhiêu phần doanh thu thuần. | revenue > 0; giữ dấu theo quy ước chi phí/dòng thu. | 0.6 (60.00%) |
| `vertical_bs` | Tỷ trọng khoản mục BCĐKT / Balance Sheet Common Size | `X_bs / assets_end` | ratio | Cơ cấu tài sản, nợ hoặc VCSH so với tổng tài sản. | assets_end > 0; khoản mục tại cùng ngày. | 0.625 (62.50%) |

### 11. Chỉ tiêu đặc thù vận tải, cảng biển và logistics
Tệp tham chiếu chuyên sâu: [industry_specific_ratios.md](industry_specific_ratios.md).
CAPEX intensity đã có mã capex_to_revenue ở nhóm 6 (không tạo chỉ tiêu trùng). Dữ liệu phân khúc phải tính theo một công ty, năm, segment_id; các ví dụ doanh thu của từng loại phân khúc là tình huống giả định độc lập, không cộng chúng. Với sheet đầu ra theo công ty-năm, mã chỉ tiêu phân khúc phải chứa định danh phân khúc để giữ khóa duy nhất (hoặc tách bảng kết quả phân khúc). Chỉ benchmark nhóm cùng hoạt động và phạm vi; không suy dữ liệu đặc thù từ tỷ lệ ngành chung.

| Mã chỉ tiêu | Tên Việt / English | Công thức theo biến chuẩn | Đơn vị | Ý nghĩa | Điều kiện riêng | Ví dụ giả định |
|---|---|---|---|---|---|---|
| `port_utilization` | Tỷ lệ sử dụng công suất cảng / Port Utilization | `port_throughput_teu / port_capacity_teu` | ratio | Sản lượng qua cảng so với công suất thiết kế cùng kỳ. | Công suất dương; cùng cảng/phạm vi/kỳ; >100% kiểm tra và giải thích, không tự cắt. | 0.75 (75.00%) |
| `port_revenue_per_teu` | Doanh thu cảng/TEU / Port Revenue per TEU | `segment_revenue / port_throughput_teu` | VND/TEU | Doanh thu cảng bình quân trên đơn vị container qua cảng. | Sản lượng > 0, doanh thu cùng phân khúc cảng; không dùng doanh thu toàn DN. | 2,000,000.00 |
| `shipping_revenue_per_teu` | Doanh thu vận tải/TEU / Shipping Revenue per TEU | `segment_revenue / shipping_volume_teu` | VND/TEU | Doanh thu vận tải container trên TEU vận chuyển. | Sản lượng > 0, doanh thu cùng phân khúc vận tải container. | 3,000,000.00 |
| `revenue_per_ton` | Doanh thu vận tải/tấn / Revenue per Ton | `segment_revenue / cargo_volume_ton` | VND/ton | Doanh thu vận tải trên tấn hàng cùng loại/phạm vi. | Khối lượng > 0, doanh thu cùng phân khúc; không quy đổi TEU sang tấn. | 400,000.00 |
| `fuel_cost_ratio` | Tỷ trọng chi phí nhiên liệu / Fuel Cost Ratio | `fuel_expense / segment_revenue` | ratio | Mức chi nhiên liệu so với doanh thu cùng phân khúc. | Doanh thu > 0; chi phí đúng phạm vi; không dùng giá vốn làm nhiên liệu. | 0.166667 (16.67%) |
| `segment_margin` | Biên lợi nhuận phân khúc / Segment Profit Margin | `segment_profit / segment_revenue` | ratio | Khả năng sinh lời phân khúc theo loại lợi nhuận công bố. | Doanh thu > 0; định nghĩa segment_profit tương đồng. | 0.15 (15.00%) |
| `fixed_asset_intensity` | Tỷ trọng TSCĐ hữu hình / Fixed Asset Intensity | `net_ppe_end / assets_end` | ratio | Mức độ thâm dụng tài sản hữu hình cuối kỳ. | assets_end > 0; đọc cùng tuổi tài sản, đầu tư và thuê. | 0.625 (62.50%) |
| `fleet_dwt_per_vessel` | Trọng tải bình quân mỗi tàu / DWT per Vessel | `fleet_capacity_dwt / fleet_vessels` | DWT/vessel | Quy mô bình quân đội tàu theo trọng tải. | Số tàu > 0; cùng ngày, đội tàu và phạm vi sở hữu/thuê. | 50,000.00 |
| `fleet_teu_per_vessel` | Sức chở container bình quân mỗi tàu / TEU per Vessel | `fleet_capacity_teu / fleet_vessels` | TEU/vessel | Sức chở bình quân đội tàu container. | Chỉ nếu fleet_vessels đếm đúng tàu container trong tử số; thiếu phạm vi => N/A. | 1,400.00 |


## C. Kiểm tra so sánh với trung vị

Theo từng năm và mã chỉ tiêu: tính median của giá trị hợp lệ có cùng phương pháp; peer_count là số DN thực sự được dùng. Gap = value - industry_median. Ví dụ 5 tỷ lệ giả định 0.08, 0.10, 0.12, 0.15, 0.20 → trung vị 0.12; DN đạt 0.08 có gap -0.04 (thấp hơn 4 điểm phần trăm). Nếu chỉ dùng 5 mã của nhóm, gọi là **trung vị mẫu so sánh**, không phải toàn ngành. Ghi rõ có/không có DN mục tiêu trong mẫu; quy tắc chọn tập so sánh chi tiết được quy định tại [industry_benchmark.md](industry_benchmark.md).

Không đưa dữ liệu mô phỏng vào mẫu thật. Không so proxy với dạng chính xác. Không tính median khi không có quan sát hợp lệ; báo số quan sát và lý do loại, không coi N/A bằng 0.

## D. Kiểm thử và đối chiếu

### D.1. Ví dụ tính tay

- avg_assets = (1.400 + 1.600)/2 = 1.500; avg_equity = (550 + 650)/2 = 600.
- ROS = 120 / 1.200 = 0.10 (10%); ROA = 120 / 1.500 = 0.08 (8%).
- ROE trực tiếp = 0.20000000; ROE DuPont = 0.20000000. Kiểm tra đồng nhất khi không làm tròn trung gian.
- DSO = 54.750000; DIO = 50.694444; DPO = 40.555556; CCC = 64.888889 ngày. Sai khác nhỏ khi hiển thị do làm tròn là bình thường.
- FCF = 180 - 240 = -60 tỷ VND; dòng tiền đầu tư âm không tự động đồng nghĩa kinh doanh kém.
- Đối chiếu bảng cân đối mẫu: 1.600 = 950 + 650; dòng tiền: 180 - 250 + 100 = 30, tiền cuối kỳ = 120 + 30 + 0 = 150.

### D.2. Kiểm thử dữ liệu Lumen hiện có

Dùng `tests/sample_data.xlsx` và `tests/expected_results.xlsx` (dữ liệu mô phỏng). Đối chiếu độc lập:

| Chỉ tiêu | Kết quả kỳ vọng |
|---|---|
| ROS 2024 | 0.111 |
| ROS 2025 | 0.10 |
| revenue_growth 2025 | 0.20 |
| ocf_growth 2025 | -0.9047619047619048 |
| ROA 2025 khi thiếu tài sản | N/A — missing_input |

### D.3. Trường hợp biên bắt buộc

| Tình huống | Kết quả |
|---|---|
| Mẫu số bắt buộc bằng 0 và chỉ tiêu vẫn áp dụng | `N/A`, mã `zero_denominator`. Ví dụ doanh thu bằng 0 khi doanh thu là mẫu số của `ROS`. |
| `revenue = 0` khi tính `ATO` hoặc `fixed_asset_turnover` | Nếu mẫu số hợp lệ và doanh thu bằng 0 đã được xác nhận, lưu `0` với mã `ok`. Nếu chưa xác minh được giá trị 0, trả về `N/A` với mã `invalid_input`. |
| `revenue = 0` khi tính `receivables_turnover`, hoặc `cogs = 0` khi tính `inventory_turnover` hoặc `payables_turnover` | `N/A`, mã `invalid_input` vì công thức yêu cầu tử số dương. |
| Doanh thu hoặc giá vốn âm ở tử số của chỉ tiêu vòng quay | `N/A`, mã `invalid_input` nếu mẫu số hợp lệ. Ghi rõ biến bất thường để kiểm tra BCTC. |
| Số dư đầu kỳ hoặc cuối kỳ âm bất thường khi tính vòng quay | Mẫu số bình quân âm dùng `invalid_denominator`. Nếu bình quân dương nhưng có một số dư bất thường, trả về `N/A` với mã `invalid_input`. Xem thứ tự xử lý tại [efficiency_ratios.md](efficiency_ratios.md#81-bảng-xử-lý-các-trường-hợp-biên). |
| Thiếu số đầu kỳ | N/A cho chỉ tiêu cần số bình quân; missing_input |
| VCSH bình quân hoặc cuối kỳ (tùy công thức) âm | N/A với ROE hoặc hệ số chia VCSH; invalid_denominator; ghi chú nguyên nhân |
| VCSH đầu/cuối kỳ đổi dấu dù bình quân dương | Đánh dấu not_comparable cho ROE, EM và ROE_DUPONT; áp dụng tương tự với ROE_PARENT nếu VCSH thuộc cổ đông mẹ đổi dấu dù bình quân dương. Để trống value chuẩn; nếu cần trình bày tỷ lệ số học, ghi riêng ngoài bảng chỉ tiêu chuẩn kèm cảnh báo và không benchmark. |
| LNST âm, tài sản bình quân dương | ROA âm hợp lệ; giữ dấu |
| EBITDA <= 0 | Nợ ròng/EBITDA N/A; zero_denominator hoặc invalid_denominator |
| EPS <= 0 | P/E N/A; ghi chú không có ý nghĩa định giá thông thường |
| Kỳ gốc tăng trưởng âm hoặc 0 | Tỷ lệ N/A; báo giá trị và chênh lệch tuyệt đối nếu có |
| BCTC phạm vi hoặc đơn vị không tương đồng | Không tính trước khi chuẩn hóa, not_comparable |
| Không có dữ liệu hoạt động đặc thù phù hợp | not_applicable nếu không có hoạt động; missing_input nếu có nhưng dữ liệu thiếu |
| Proxy và số liệu bán/mua chịu thật | Không trộn trong bảng so sánh; ghi phương pháp/source |
| DN chỉ có 5 năm dữ liệu và không có năm 2020 | Chỉ tiêu YoY 2021 N/A; không tự suy đoán |

### D.4. Kiểm tra liên kết công thức

- ROE trực tiếp ≈ ROS theo phạm vi ROE × ATO × EM (so trong sai số tính toán; khi triển khai dùng độ chấp nhận có cấu hình, ví dụ sai số tuyệt đối 1e-10 tỷ lệ cho dữ liệu chưa làm tròn).
- DSO ≈ 365 / vòng quay phải thu; DPO ≈ 365 / vòng quay phải trả; DIO ≈ 365 / vòng quay tồn kho khi cả hai dạng hợp lệ và dùng cùng mẫu số.
- Gross profit ≈ revenue - cogs; assets_end ≈ total_liabilities + equity_end; net_cash_flow ≈ CFO + CFI + CFF; đối chiếu cash_end với cash_begin + net_cash_flow + fx_effect_on_cash nếu có.
- Giá trị N/A không được đưa vào median hay thay thế bằng 0; cảnh báo/nguồn phải đi cùng kết quả.

Đây là đặc tả công thức và ví dụ đối chiếu. Chưa phải minh chứng Skill chạy thành công trên GMD, VSC, TMS, PVT, HAH; cần triển khai và kiểm thử mã Python sau khi đồng bộ mẫu đầu vào.

## E. Nguồn và quan hệ với các tệp khác

- Tài liệu học phần **Phân tích dữ liệu TCDN W7+8+9**, trang PDF 25–29 (chuẩn hóa, common-size, trend), 31–43 (profitability, DuPont, hiệu quả hoạt động, thanh khoản, nợ, dòng tiền, định giá và benchmarking). Công thức 365 ngày theo phần vốn lưu động ở trang PDF 34.
- **FinTech AI Session 1**, trang PDF 17–22: phân tích tài chính, sinh lời, thanh khoản, vốn lưu động và case Lumen. **Example Session1.docx** và workbook Lumen mô phỏng: giá trị kiểm thử.
- **IS61A_Hướng dẫn làm bài.pdf**: phạm vi 2021–2025, tính chỉ tiêu, trung vị nhóm ngành, kiểm tra kết quả và lựa chọn một mô hình hồi quy. Các quy ước lưu số thập phân, mẫu số âm/0, proxy, phạm vi ROE, tên mã chỉ tiêu và phương pháp chuyên biệt là quy ước triển khai của Skill, không gán cho giảng viên nếu tài liệu không nêu.
- [data_dictionary.md](data_dictionary.md): định nghĩa nguồn, schema, dấu, đơn vị và điều kiện. [ratio_interpretation.md](ratio_interpretation.md): nguyên tắc diễn giải. [regression_guidelines.md](regression_guidelines.md): CAPM hoặc panel (chưa khóa mô hình).
- Các file chuyên sâu được liên kết ở đầu từng nhóm; hoàn thiện các file đó nhất quán với tài liệu này và không tạo công thức khác cùng mã. Mã Python sẽ lấy đúng tên biến/mã chỉ tiêu, kiểm tra điều kiện rồi ghi schema Ratio_Results.

**Kiểm soát phiên bản:** nếu nhóm thay đổi công thức, phạm vi, đơn vị hoặc phương pháp proxy, cập nhật tài liệu, tệp chi tiết, mẫu dữ liệu, mã và bộ kiểm thử đồng bộ; không thay đổi ngầm ý nghĩa của cùng mã chỉ tiêu.
