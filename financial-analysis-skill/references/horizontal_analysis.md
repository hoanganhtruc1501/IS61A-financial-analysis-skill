# Phân tích báo cáo tài chính theo chiều ngang (Horizontal Analysis)

**Phạm vi** Ngành vận tải, cảng biển và logistics, giai đoạn 2021–2025.

## 1. Mục tiêu

Đo chênh lệch tuyệt đối, tốc độ thay đổi so với năm liền trước và xu hướng từ năm gốc của từng khoản mục. Qua đó xác định năm biến động mạnh, khoản mục đóng góp lớn và giả thuyết cần kiểm tra. Đọc kết quả cùng cơ cấu tại [vertical_analysis.md](vertical_analysis.md).

## 2. Công thức và mã chỉ tiêu

`X_t`, `X_prev` và `X_base` là giá trị cùng một khoản mục tiền tệ hợp lệ trong [data_dictionary.md](data_dictionary.md) ở năm phân tích, năm liền trước và năm gốc. Các ký hiệu này được xác định từ dữ liệu theo năm.

| Công thức chuẩn | Phép tính | Đơn vị lưu | Ví dụ mã đầu ra |
|---|---|---|---|
| `horizontal_change` | `X_t - X_prev` | `money` | `horizontal_change_revenue` |
| `horizontal_growth` | `(X_t - X_prev) / X_prev` | `ratio` | `horizontal_growth_revenue` |
| `trend_index` | `X_t / X_base * 100` | `index` | `trend_index_revenue` |

Thay hậu tố `revenue` bằng tên khoản mục chuẩn để áp dụng cho biến khác, ví dụ `horizontal_change_operating_cash_flow` và `trend_index_assets_end`. `horizontal_growth_revenue` và `revenue_growth` cho cùng kết quả nếu sử dụng đúng một cặp dữ liệu. Dùng công thức đã quy định tại [financial_formulas.md](financial_formulas.md#10-phân-tích-chiều-ngang-và-chiều-dọc) và [growth_ratios.md](growth_ratios.md).

## 3. Khoản mục và chuẩn hóa kỳ

| Nguồn | Khoản mục tối thiểu |
|---|---|
| Báo cáo kết quả kinh doanh | `revenue`, `cogs`, `gross_profit`, `ebit`, `net_income` |
| Bảng cân đối kế toán | `assets_end`, `current_assets`, `net_ppe_end`, `total_liabilities`, `total_debt`, `equity_end` |
| Báo cáo lưu chuyển tiền tệ và thuyết minh | `operating_cash_flow`, `investing_cash_flow`, `financing_cash_flow`, `capex` |

- Ưu tiên BCTC hợp nhất năm đã kiểm toán. Nếu dùng BCTC riêng, lưu phạm vi, lý do và tình trạng kiểm toán. Ghép các giá trị theo cùng doanh nghiệp, định nghĩa, kỳ, phạm vi và chính sách kế toán. Ghi kỳ điều chỉnh hồi tố và nguồn của giá trị được dùng.
- Chênh lệch và tăng trưởng YoY lấy đúng kỳ `t - 1`. Thu thập năm 2020 để tính YoY năm 2021. Nếu 2022 thiếu, YoY 2023 để trống. Chỉ số xu hướng 2021–2025 dùng năm gốc cố định 2021 và được tính độc lập cho các năm có dữ liệu so sánh được.
- Chuẩn hóa số tiền về VND khi xử lý, áp dụng hệ số `unit` nguồn đúng một lần. Ghi tỷ giá, ngày và nguồn nếu cần quy đổi ngoại tệ. Giữ dấu dòng tiền đầu tư (CFI) và tài chính (CFF) theo nguồn đã chuẩn hóa. CAPEX ghi theo quy ước dòng chi dương của Data Dictionary.

## 4. Ví dụ tính tay

Bộ `SIM_HOR_FULL` là bộ mô phỏng. Giá trị tiền trong bảng trình bày theo tỷ VND. Các ô trống biểu thị năm hoặc chỉ tiêu chưa đủ dữ liệu.

| Khoản mục và dạng trình bày | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|
| Doanh thu thuần, tỷ VND | 800 | | | 1.000 | 1.200 |
| Chênh lệch doanh thu YoY, tỷ VND | | | | | +200 |
| Tăng trưởng doanh thu YoY | | | | | 20% |
| Chỉ số xu hướng doanh thu, điểm | 100 | | | 125 | 150 |
| Tổng tài sản, tỷ VND | | | | 1.400 | 1.600 |
| Chênh lệch tổng tài sản YoY, tỷ VND | | | | | +200 |
| Tăng trưởng tổng tài sản YoY | | | | | 14,285714% |
| CFO, tỷ VND | | | | 150 | 180 |
| Chênh lệch CFO YoY, tỷ VND | | | | | +30 |
| Tăng trưởng CFO YoY | | | | | 20% |

Doanh thu 2025 tăng `1200 - 1000 = 200` tỷ VND, tương ứng `200 / 1000 = 20%` YoY. Chỉ số xu hướng là `1200 / 800 * 100 = 150` điểm, tức doanh thu cao hơn năm gốc 50%. Tổng tài sản tăng `(1600 - 1400) / 1400 ≈ 14,285714%`, CFO tăng `(180 - 150) / 150 = 20%`.

## 5. Cách đọc và trình bày

1. Xác định khoản mục thay đổi lớn nhất theo số tiền. Khi phân tích đóng góp, dùng các khoản mục có quan hệ cộng trừ kiểm chứng được và tránh đếm trùng tổng với thành phần.
2. Đặt biến động doanh thu cạnh giá vốn, lợi nhuận và tài sản. Đối chiếu sản lượng, giá cước, CAPEX, công suất mới và tiến độ khai thác để kiểm chứng giả thuyết.
3. Phân tích CFI và CFF bằng mức tiền, dấu và bản chất giao dịch. Nếu kỳ trước âm thì dùng chênh lệch tuyệt đối và mô tả chiều biến động. Với nền dương rất nhỏ, ghi mức cơ sở bên cạnh tỷ lệ để người đọc thấy quy mô.
4. Dùng bảng khoản mục × năm với các dòng giá trị gốc, chênh lệch, tỷ lệ YoY và chỉ số xu hướng. Dùng biểu đồ đường cho chỉ số cùng năm gốc 2021, trục hoành gồm đủ năm 2021–2025 và để đứt đoạn tại ô trống. Với ví dụ trên, chuỗi doanh thu là 100, trống, trống, 125, 150 điểm. Các chuỗi giá trị tuyệt đối trên cùng biểu đồ phải cùng đơn vị tiền.

## 6. So sánh mẫu

So sánh `horizontal_growth` hoặc `trend_index` giữa các doanh nghiệp ở cùng khoản mục, cùng phương pháp, cùng kỳ và phạm vi. Chỉ số xu hướng cần cùng năm gốc. Dùng giá trị hữu hạn, `status = ok`, chưa làm tròn để tính trung vị, Q1 và Q3 bằng `QUARTILE.INC` hoặc tương đương. Ghi danh sách mẫu, `peer_set_id`, `peer_count` và doanh nghiệp mục tiêu có nằm trong mẫu hay không. Gắn mã ICB L3 sau khi xác minh. Nếu không có quan sát phù hợp, giữ kết quả hợp lệ, để trống các phân vị và `gap`, ghi số quan sát và lý do.

Ví dụ YoY của cùng một khoản mục tại GMD, VSC, TMS, PVT và HAH lần lượt là 5%, 10%, 20%, 15% và 25%. Tính cả TMS, Q1 = 10%, **trung vị mẫu = 15%**, Q3 = 20%, `peer_count = 5`. TMS cao hơn **5 điểm phần trăm**. Chênh lệch của `trend_index` trình bày bằng điểm chỉ số.

## 7. Ngoại lệ và ca kiểm thử

Xét trường thiếu, khả năng so sánh, hợp lệ của kiểu dữ liệu và mẫu số theo từng mã. Đầu ra `N/A` để trống `value` và ghi `status`, `warning`. Kỳ hiện tại âm vẫn hợp lệ với khoản mục có dấu, chẳng hạn LNST, CFO, CFI hoặc CFF.

| Ca kiểm thử | Kết quả kỳ vọng |
|---|---|
| Doanh thu mô phỏng 2021/2024/2025 là 800/1.000/1.200 tỷ VND | Năm 2025 chênh lệch +200 tỷ VND, tăng 20%, chỉ số xu hướng 150. |
| Thiếu năm liền trước | Chênh lệch và YoY `missing_input`. Chỉ số xu hướng vẫn tính nếu còn năm gốc và năm hiện tại hợp lệ. |
| Thiếu năm gốc | `trend_index` là `missing_input`. |
| Kỳ trước hoặc năm gốc bằng 0 | `horizontal_growth` hoặc `trend_index` tương ứng là `zero_denominator`. Chênh lệch tuyệt đối vẫn tính nếu đủ hai kỳ liền nhau. |
| Kỳ trước hoặc năm gốc âm | Tỷ lệ hoặc chỉ số tương ứng là `invalid_denominator`. Ví dụ CFO từ −20 lên 10, chênh lệch +30. |
| LNST kỳ trước 100, hiện tại −20, gốc 100 | Chênh lệch −120, tỷ lệ −120%, chỉ số −20 điểm. Cả ba giữ dấu, `status = ok`. |
| Năm gốc có giá trị dương | Chỉ số tại năm gốc bằng 100 điểm. |
| Năm 2021 thiếu 2020 hoặc có 2021 và 2023 nhưng thiếu 2022 | YoY và chênh lệch của năm bị thiếu kỳ liền trước là `missing_input`. |
| Hai kỳ khác phạm vi hoặc đơn vị chưa chuẩn hóa được | `not_comparable` cho phép tính dùng hai kỳ đó. |
| Khoản mục sai kiểu hoặc không hữu hạn | `invalid_input`, ghi trường và nguồn cần kiểm tra. |

## 8. Định dạng đầu ra

Sheet `Ratio_Results` dùng khóa `company_id + year + metric`. Ghi đủ `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`. Ghi mốc gốc 2021 trong `source` hoặc metadata được tham chiếu. Với `money`, lưu bằng VND và ghi hệ số trình bày nếu báo cáo dùng triệu VND (`vnd_per_display_unit = 1000000`).

| company_id | year | metric | value | unit | status |
|---|---:|---|---:|---|---|
| SIM_HOR_FULL | 2025 | horizontal_growth_revenue | 0.20 | ratio | ok |
| SIM_HOR_FULL | 2025 | trend_index_revenue | 150 | index | ok |
| SIM_HOR_FULL | 2025 | horizontal_change_revenue | 200000000000 | money | ok |

## 9. Nguồn và nghiệm thu

- **Tài liệu học phần Phân tích dữ liệu TCDN W7+8+9**, trang PDF 27–29 và 43. Tham chiếu phân tích xu hướng, common-size và benchmark.
- Đối chiếu công thức, biến và đầu ra tại [financial_formulas.md](financial_formulas.md), [data_dictionary.md](data_dictionary.md), [input_template.xlsx](../assets/input_template.xlsx), [growth_ratios.md](growth_ratios.md) và [vertical_analysis.md](vertical_analysis.md).
- Kiểm tra đủ ba công thức, mã gắn khoản mục, kỳ 2020 và năm gốc 2021, đơn vị, ví dụ, bảng và ca kiểm thử kỳ vọng. Kiểm tra Preview GitHub và mở Pull Request về `main`.
