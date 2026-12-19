# Phân tích khả năng tăng trưởng (Growth Ratios)

**Phạm vi** Ngành vận tải, cảng biển và logistics, giai đoạn 2021–2025. Mẫu so sánh gồm GMD, VSC, TMS, PVT và HAH.

## 1. Mục tiêu

Đo mức mở rộng doanh thu, lợi nhuận sau thuế (LNST), tài sản, vốn chủ sở hữu (VCSH) và dòng tiền kinh doanh (CFO). Đọc đồng thời quy mô, biên lợi nhuận, hiệu suất tài sản và dòng tiền để đánh giá chất lượng tăng trưởng. Tìm bằng chứng về tác động của giá cước, sản lượng, cơ cấu dịch vụ, công suất mới và các khoản phát sinh bất thường.

## 2. Sáu chỉ tiêu chuẩn

Các chỉ tiêu lưu dưới dạng `ratio`, ví dụ `0.20` hiển thị 20%. So sánh năm liền trước (YoY) yêu cầu mẫu số dương. CAGR yêu cầu doanh thu dương ở cả hai đầu mốc và số khoảng năm lớn hơn 0.

| Mã | Công thức chuẩn | Ý nghĩa và điều kiện | Ví dụ |
|---|---|---|---|
| `revenue_growth` | `(revenue - revenue_prev) / revenue_prev` | Mức thay đổi doanh thu thuần so với năm trước. Yêu cầu `revenue_prev > 0`. | Từ 1.000 lên 1.200 tỷ VND, tăng 20%. |
| `net_income_growth` | `(net_income - net_income_prev) / net_income_prev` | Mức thay đổi LNST toàn doanh nghiệp. Yêu cầu `net_income_prev > 0`. | Từ 100 lên 120 tỷ VND, tăng 20%. |
| `asset_growth` | `(assets_end - assets_end_prev) / assets_end_prev` | Mức thay đổi quy mô tổng tài sản cuối năm. Yêu cầu `assets_end_prev > 0`. | Từ 1.400 lên 1.600 tỷ VND, tăng 14,285714%. |
| `equity_growth` | `(equity_end - equity_end_prev) / equity_end_prev` | Mức thay đổi VCSH toàn doanh nghiệp cuối năm. Yêu cầu `equity_end_prev > 0`. | Từ 550 lên 650 tỷ VND, tăng 18,181818%. |
| `ocf_growth` | `(operating_cash_flow - operating_cash_flow_prev) / operating_cash_flow_prev` | Mức thay đổi CFO so với năm trước. Yêu cầu `operating_cash_flow_prev > 0`. | Từ 150 lên 180 tỷ VND, tăng 20%. |
| `revenue_cagr` | `(revenue / revenue_base) ** (1 / n_years) - 1` | Mức tăng trưởng kép bình quân năm từ doanh thu gốc đến doanh thu cuối giai đoạn. Yêu cầu `revenue > 0`, `revenue_base > 0` và `n_years > 0`. | Từ 800 tỷ VND năm 2021 lên 1.200 tỷ VND năm 2025, CAGR 10,6682%/năm. |

Công thức, mã và đơn vị theo [financial_formulas.md, mục B.5](financial_formulas.md#5-tăng-trưởng).

## 3. Dữ liệu đầu vào và ghép kỳ

1. Lấy `revenue` và `net_income` từ báo cáo kết quả kinh doanh, `assets_end` và `equity_end` từ bảng cân đối kế toán, `operating_cash_flow` từ báo cáo lưu chuyển tiền tệ. Dùng định nghĩa và tên trường tại [data_dictionary.md](data_dictionary.md).
2. Ưu tiên BCTC hợp nhất năm đã kiểm toán. Nếu dùng BCTC riêng, lưu phạm vi, lý do và tình trạng kiểm toán. Kiểm tra cùng độ dài kỳ, chính sách kế toán và đơn vị. Lưu nguồn, kỳ, phiên bản điều chỉnh hồi tố và căn cứ quy đổi tiền tệ. Áp dụng hệ số `unit` của đầu vào đúng một lần và tính trên số chưa làm tròn.
3. Ghép theo `company_id`, cùng phạm vi BCTC và đúng năm. Tạo `*_prev` bằng cách lấy năm `t - 1`, `*_base` bằng cách lấy năm gốc đã chọn và `n_years` bằng năm cuối trừ năm gốc. Đây là biến dẫn xuất theo mục A.1 của [financial_formulas.md](financial_formulas.md) và các trường gốc nằm trong sheet `Financials` của [input_template.xlsx](../assets/input_template.xlsx).
4. Muốn tính YoY 2021, lấy giá trị năm 2020 tương ứng. Nếu thiếu 2022, YoY 2023 để trống, dù có dữ liệu 2021. CAGR 2021–2025 dùng `n_years = 2025 - 2021 = 4`. Khi hai đầu kỳ hợp lệ, có thể tính CAGR dù thiếu một năm giữa, đồng thời ghi chú khoảng trống khi diễn giải.

## 4. Tính tay trên dữ liệu mô phỏng

Bộ `SIM_GROWTH_FULL` dùng 2025 và 2024 để tính YoY. Các khoản tiền trong bảng tính theo tỷ VND. Đây là mẫu kiểm chứng độc lập với dữ liệu các doanh nghiệp thật.

| Khoản mục | 2024 | 2025 | Chênh lệch tuyệt đối | Tỷ lệ YoY |
|---|---:|---:|---:|---:|
| Doanh thu thuần | 1.000 | 1.200 | +200 | 20% |
| LNST | 100 | 120 | +20 | 20% |
| Tổng tài sản cuối năm | 1.400 | 1.600 | +200 | 14,285714% |
| VCSH cuối năm | 550 | 650 | +100 | 18,181818% |
| CFO | 150 | 180 | +30 | 20% |

Doanh thu gốc 2021 là 800 tỷ VND. CAGR 2021–2025 bằng `(1200 / 800) ** (1 / 4) - 1`, xấp xỉ `0.1066819197` hay **10,6682%/năm**. Khi đối chiếu, dùng kết quả chưa làm tròn.

## 5. Diễn giải theo đặc thù ngành

| Kết quả cần giải thích | Bằng chứng cần đối chiếu |
|---|---|
| Doanh thu thay đổi | Sản lượng TEU hoặc tấn, giá cước, cơ cấu phân khúc, tỷ trọng dịch vụ và thời điểm dự án đi vào khai thác. |
| LNST tăng nhanh hơn doanh thu | ROS, giá vốn, chi phí lãi vay, lãi bán tài sản và khoản thu nhập bất thường. |
| Tài sản tăng nhanh hơn doanh thu | CAPEX, ATO, tiến độ đầu tư tàu, cảng hoặc kho và công suất thực tế. Tài sản mới có thể được ghi nhận trước khi tạo đủ doanh thu. |
| VCSH thay đổi | Tăng vốn, LNST giữ lại, cổ tức và các biến động khác trong thuyết minh VCSH. |
| CFO thay đổi | Thu hồi công nợ, tồn kho, phải trả, tác động thời điểm thu chi và biến động các yếu tố vốn lưu động. |

Dùng CAGR để mô tả mức tăng kép giữa hai đầu mốc và dùng chuỗi YoY để giải thích từng năm. Chỉ kết luận một nguyên nhân khi có dữ liệu hỗ trợ. [Phân tích chiều ngang](horizontal_analysis.md) · [Phân tích dòng tiền](cash_flow_analysis.md)

## 6. Benchmark và trình bày xu hướng

- Tính trung vị, Q1 và Q3 trên các quan sát hữu hạn có `status = ok`, cùng chỉ tiêu, năm, định nghĩa, kỳ và phạm vi BCTC. Với CAGR, đối chiếu cùng giai đoạn 2021–2025. Dùng `QUARTILE.INC` hoặc phân vị nội suy tuyến tính tương đương và giữ giá trị chưa làm tròn.
- Ghi `peer_set_id`, số doanh nghiệp hợp lệ `peer_count` và việc có tính doanh nghiệp mục tiêu. Xác minh ICB L3 trước khi gắn mã. Nếu mẫu chỉ có năm doanh nghiệp, ghi **trung vị mẫu so sánh**. Với kết quả hợp lệ thiếu benchmark, giữ giá trị và trạng thái của chỉ tiêu, để trống các thống kê cùng `gap`, ghi số quan sát hợp lệ và lý do.
- Ví dụ YoY doanh thu giả định của GMD, VSC, TMS, PVT và HAH lần lượt là 10%, 8%, 20%, 15% và 25%. Tính cả TMS trong mẫu, `peer_count = 5`, Q1 = 10%, trung vị = 15%, Q3 = 20%. TMS cao hơn trung vị **5 điểm phần trăm**. Đây là ví dụ độc lập với `SIM_GROWTH_FULL`.

Bảng báo cáo bố trí cột 2021–2025 và mỗi hàng là một chỉ tiêu. Với mẫu minh họa ở mục 4, hàng YoY doanh thu để trống các ô 2021–2024 vì thiếu số của ít nhất một kỳ trong từng cặp. Ô 2025 hiển thị 20%. Biểu đồ đường dùng trục năm 2021–2025 và để khoảng trống tại điểm thiếu, chẳng hạn đặt **Show empty cells as Gaps** trong Excel. Đặt CAGR 2021–2025 ở cột riêng cuối bảng hoặc ghi chú bên cạnh biểu đồ.

## 7. Ngoại lệ và ca kiểm thử

Kiểm tra trường thiếu, khả năng so sánh, kiểu dữ liệu và độ hữu hạn, rồi kiểm tra điều kiện công thức. Trả về `N/A` bằng ô `value` trống và ghi `status`, `warning`. Nếu mẫu số không thỏa điều kiện nhưng hai kỳ có giá trị hợp lệ và cùng phạm vi, vẫn có thể báo chênh lệch tuyệt đối tại bảng chiều ngang. Từ lỗ sang lãi cần nêu giá trị hai kỳ và mức cải thiện tuyệt đối.

| Ca kiểm thử | Kết quả kỳ vọng |
|---|---|
| Đủ dữ liệu `SIM_GROWTH_FULL` | Năm tỷ lệ YoY và CAGR khớp mục 4, trạng thái `ok`. |
| YoY 2021 thiếu 2020 | `missing_input` đối với khoản mục thiếu năm 2020. |
| Có 2021 và 2023 nhưng thiếu 2022 | YoY 2023 là `missing_input`. |
| Kỳ trước bằng 0, kỳ này bằng 20 | YoY `zero_denominator`, chênh lệch tuyệt đối +20. |
| LNST từ −20 lên 100 | YoY `invalid_denominator`, mức cải thiện +120 và mô tả chuyển từ lỗ sang lãi. |
| LNST từ 100 xuống −20 | YoY `-1.20`, hiển thị −120%, trạng thái `ok`. |
| CAGR doanh thu 800 năm 2021 và 1.200 năm 2025 | Dùng 4 khoảng năm, kết quả xấp xỉ 10,6682%. |
| CAGR thiếu năm gốc, gốc bằng 0 hoặc gốc âm | Lần lượt `missing_input`, `zero_denominator` và `invalid_denominator`. |
| CAGR có doanh thu cuối kỳ bằng 0 hoặc âm, hoặc số khoảng năm không dương | `invalid_input` nếu các đầu vào khác hợp lệ. |
| Kỳ hoặc phạm vi khác nhau và chưa chuẩn hóa được | `not_comparable` cho phép so sánh bị ảnh hưởng. |
| Số sai định dạng hoặc không hữu hạn | `invalid_input`, ghi trường cần đối chiếu. |

## 8. Định dạng đầu ra và nguồn

Sheet `Ratio_Results` dùng khóa `company_id + year + metric` với các trường `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`. Với CAGR, ghi năm kết thúc ở `year` và cả hai mốc trong `source` hoặc metadata liên kết. Chênh lệch tuyệt đối sử dụng mã chiều ngang chuẩn nếu cần xuất thành dòng riêng.

| company_id | year | metric | value | unit | status | source tóm tắt |
|---|---:|---|---:|---|---|---|
| SIM_GROWTH_FULL | 2025 | revenue_growth | 0.20 | ratio | ok | Mẫu mô phỏng, YoY 2024–2025 |
| SIM_GROWTH_FULL | 2025 | revenue_cagr | 0.1066819197003215 | ratio | ok | Mẫu mô phỏng, 2021–2025, 4 khoảng năm |

- **Tài liệu học phần Phân tích dữ liệu TCDN W7+8+9**, trang PDF 28–29 và 43. Dùng cho phân tích xu hướng, chất lượng tăng trưởng và benchmark.
- Công thức và mã trường theo [financial_formulas.md](financial_formulas.md), [data_dictionary.md](data_dictionary.md) và [input_template.xlsx](../assets/input_template.xlsx). Tham chiếu cách trình bày, đối chiếu chỉ tiêu tại [profitability_ratios.md](profitability_ratios.md), [horizontal_analysis.md](horizontal_analysis.md) và [cash_flow_analysis.md](cash_flow_analysis.md).

## 9. Checklist nghiệm thu

- Đủ sáu mã chuẩn, năm liền trước và bốn khoảng CAGR đúng.
- Có phép tính tay, chênh lệch tuyệt đối, quy tắc thiếu kỳ và cơ sở 0/âm.
- Có ví dụ benchmark, hướng dẫn trình bày điểm thiếu và schema đầu ra.
- Đối chiếu ca kiểm thử kỳ vọng, Preview GitHub và mở Pull Request về `main`.
