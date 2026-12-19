# Phân tích báo cáo tài chính theo chiều dọc (Common-size)

**Phạm vi** Ngành vận tải, cảng biển và logistics, giai đoạn 2021–2025.

## 1. Mục tiêu

Đánh giá tỷ trọng chi phí và lợi nhuận trong doanh thu, cơ cấu tài sản và nguồn vốn trong tổng tài sản. Chuẩn hóa mẫu số để so sánh các doanh nghiệp khác quy mô và xác định đặc điểm của khai thác cảng, vận tải biển và giao nhận logistics. Dùng thêm [horizontal_analysis.md](horizontal_analysis.md) để giải thích cơ cấu thay đổi theo thời gian.

## 2. Công thức và mã chỉ tiêu

`X_is` và `X_bs` là các khoản mục gốc trên báo cáo kết quả kinh doanh và bảng cân đối kế toán trong [data_dictionary.md](data_dictionary.md).

| Công thức chuẩn | Cách tính | Đơn vị lưu | Mã đầu ra minh họa |
|---|---|---|---|
| `vertical_is` | `X_is / revenue` | `ratio` | `vertical_is_cogs`, `vertical_is_net_income` |
| `vertical_bs` | `X_bs / assets_end` | `ratio` | `vertical_bs_net_ppe_end`, `vertical_bs_total_liabilities`, `vertical_bs_equity_end` |

Gắn tên khoản mục chuẩn vào mã khi xuất. Kết quả kinh doanh dùng doanh thu thuần của cùng kỳ. Cả tài sản và nguồn vốn trong bảng cân đối kế toán dùng tổng tài sản tại cùng ngày. Công thức theo [financial_formulas.md, mục B.10](financial_formulas.md#10-phân-tích-chiều-ngang-và-chiều-dọc).

## 3. Chọn khoản mục, kỳ và cấu phần

| Nguồn | Khoản mục cần kiểm tra |
|---|---|
| Báo cáo kết quả kinh doanh | `revenue`, `cogs`, `gross_profit`, `ebit`, `interest_expense`, `net_income` |
| Bảng cân đối kế toán | `current_assets`, `non_current_assets`, `net_ppe_end`, `cash`, `inventory_end`, `total_liabilities`, `current_liabilities`, `non_current_liabilities`, `equity_end` |

Lấy khoản mục đã định nghĩa từ `Financials` của [input_template.xlsx](../assets/input_template.xlsx). Ưu tiên BCTC hợp nhất năm đã kiểm toán. Nếu dùng BCTC riêng, lưu phạm vi, lý do và tình trạng kiểm toán. Đồng nhất doanh nghiệp, phạm vi, kỳ kế toán, chính sách kế toán và đơn vị. Chuẩn hóa tiền trước khi chia, áp dụng hệ số `unit` đúng một lần và giữ cách ghi dấu theo Data Dictionary. Giá vốn và chi phí lãi vay thông thường được ghi theo độ lớn dương. LNST và VCSH có thể giữ dấu âm.

Một khoản mục chi tiết có thể cùng xuất hiện với khoản mục tổng trong bảng phân tích. Khi tính tổng tỷ trọng hoặc lập biểu đồ 100%, chỉ chọn một nhóm các thành phần đầy đủ và loại trừ lẫn nhau. Chẳng hạn, dùng tài sản ngắn hạn và dài hạn. TSCĐ hữu hình có thể nằm trong tài sản dài hạn và được trình bày riêng trong bảng chi tiết. Áp dụng tương tự với tổng nợ phải trả và nợ ngắn hạn, dài hạn.

## 4. Ví dụ tính tay và kiểm tra chéo

`SIM_VERT_FULL` là bộ dữ liệu mô phỏng. Các khoản tiền trình bày theo tỷ VND. Bộ ví dụ dưới đây có doanh thu 1.200 tỷ VND và tổng tài sản 1.600 tỷ VND.

| Báo cáo | Khoản mục | Giá trị | Cơ sở chia | Tỷ trọng |
|---|---|---:|---:|---:|
| KQKD | Doanh thu thuần | 1.200 | 1.200 | 100% |
| KQKD | Giá vốn | 720 | 1.200 | 60% |
| KQKD | Lợi nhuận gộp | 480 | 1.200 | 40% |
| KQKD | EBIT | 175 | 1.200 | 14,5833% |
| KQKD | LNST | 120 | 1.200 | 10% |
| BCĐKT | TSCĐ hữu hình thuần | 1.000 | 1.600 | 62,5% |
| BCĐKT | Tài sản ngắn hạn | 550 | 1.600 | 34,375% |
| BCĐKT | Tổng nợ phải trả | 950 | 1.600 | 59,375% |
| BCĐKT | VCSH | 650 | 1.600 | 40,625% |

- Kiểm tra `720 + 480 = 1200` và `60% + 40% = 100%` khi giá vốn ghi dương và cùng phạm vi với doanh thu, lợi nhuận gộp.
- Kiểm tra `950 + 650 = 1600` và `59,375% + 40,625% = 100%`. Kiểm tra tổng tài sản ngắn hạn và dài hạn khi cả hai khoản mục có dữ liệu.
- LNST/doanh thu là `120 / 1200 = 0.10`, khớp ROS nếu cùng định nghĩa LNST và doanh thu. Nợ phải trả/tổng tài sản là `950 / 1600 = 0.59375`, khớp `liabilities_to_assets` khi cùng dữ liệu. Đối chiếu [profitability_ratios.md](profitability_ratios.md) và [solvency_ratios.md](solvency_ratios.md).

## 5. Diễn giải theo đặc thù ngành

- Tỷ trọng giá vốn cao cần đối chiếu chi phí nhiên liệu, thuê tàu, khấu hao, nhân công và cơ cấu dịch vụ.
- Tỷ trọng TSCĐ hữu hình cao thường gắn với sở hữu tàu, cảng hoặc kho. Đọc cùng ATO, CAPEX, công suất và tuổi tài sản để đánh giá hiệu suất.
- Tỷ trọng nợ tăng cần kiểm tra lịch đáo hạn, CFO, nguồn tài trợ đầu tư và thay đổi VCSH. Nợ phải trả có thể vượt 100% tổng tài sản nếu VCSH âm và bảng cân đối vẫn khớp.
- Khi tỷ trọng biến động, đặt cạnh giá trị gốc của cả tử số và mẫu số để xác định biến nào dẫn dắt thay đổi. Kiểm tra thuyết minh trước khi kết luận.

## 6. So sánh và biểu đồ

- So cùng khoản mục, mã, năm, công thức, định nghĩa, phương pháp và phạm vi. Dùng giá trị hữu hạn, `status = ok`, chưa làm tròn để tính trung vị và Q1/Q3 bằng `QUARTILE.INC` hoặc tương đương. Ghi danh sách, `peer_set_id`, `peer_count`, doanh nghiệp mục tiêu và mã ICB L3 nếu đã được xác minh. Khi thiếu mẫu hợp lệ, giữ kết quả đã tính, để trống các phân vị và `gap`, ghi số quan sát cùng lý do.
- Ví dụ tỷ trọng TSCĐ hữu hình giả định của GMD, VSC, TMS, PVT và HAH lần lượt là 45%, 55%, 50%, 65% và 70%. Tính cả TMS, Q1 = 50%, **trung vị mẫu = 55%**, Q3 = 65%, `peer_count = 5`. TMS thấp hơn trung vị 5 điểm phần trăm. `gap = 0.50 - 0.55 = -0.05`.
- Biểu đồ đề xuất là **100% stacked bar** cho tài sản ngắn hạn và dài hạn, hoặc cho nợ phải trả và VCSH, khi đủ cấu phần, tổng khớp và tất cả phần đều không âm. Trong `SIM_VERT_FULL`, một cột nguồn vốn gồm **59,375% nợ phải trả** và **40,625% VCSH**. Nếu VCSH âm hoặc cấu phần thiếu, dùng bảng hoặc biểu đồ cột riêng, giữ dấu và ghi chú phần thiếu.

## 7. Ngoại lệ và ca kiểm thử

Xét trường thiếu, khả năng so sánh, kiểu dữ liệu và điều kiện mẫu số. Đầu ra `N/A` để trống `value` và ghi `status`, `warning`. Giá trị âm hoặc trên 100% có thể hợp lệ khi đúng định nghĩa và có bằng chứng. Giữ nguyên số gốc khi cân đối lệch, điều tra chênh lệch theo đơn vị công bố và ghi chú trước khi vẽ biểu đồ cơ cấu.

| Ca kiểm thử | Kết quả kỳ vọng |
|---|---|
| `SIM_VERT_FULL` đầy đủ | Các tỷ trọng ở mục 4 khớp phép tính tay. KQKD và BCĐKT đều dùng mẫu số quy định. |
| `revenue = 0` | Các tỷ trọng KQKD phụ thuộc doanh thu là `zero_denominator`. |
| Tổng tài sản bằng 0 hoặc âm | Các tỷ trọng BCĐKT lần lượt là `zero_denominator` hoặc `invalid_denominator`. |
| LNST = −120, doanh thu = 1.200 | `vertical_is_net_income = -0.10`, trạng thái `ok`. |
| Tổng tài sản 1.600, nợ 1.650 và VCSH −50 | Tỷ trọng nợ 103,125%, VCSH −3,125%, tổng 100%. Giữ giá trị và dùng bảng hoặc cột riêng. |
| Thiếu `net_ppe_end`, tổng tài sản hợp lệ | Chỉ tiêu TSCĐ `missing_input`. Các chỉ tiêu có đủ đầu vào vẫn tính. |
| Chọn đồng thời tổng nợ và nợ ngắn/dài hạn cho một cột 100% | Từng tỷ trọng có thể hợp lệ. Cột 100% chỉ dùng nhóm không chồng lấn, ví dụ tổng nợ và VCSH. |
| Tổng tài sản 1.600 nhưng tổng nợ 950 và VCSH 640 | Tổng cơ cấu nguồn vốn là 99,375%. Ghi chênh lệch 10 tỷ VND, kiểm tra BCTC và hoãn biểu đồ 100% cho nhóm này. |
| Doanh thu âm, số sai định dạng hoặc khác phạm vi | Lần lượt `invalid_denominator`, `invalid_input` hoặc `not_comparable` cho chỉ tiêu bị ảnh hưởng. |

## 8. Định dạng đầu ra

Sheet `Ratio_Results` dùng khóa `company_id + year + metric`, với `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`. Ghi nguồn báo cáo, phạm vi, kỳ, mẫu số và quy ước dấu trong `source` hoặc metadata liên kết. Lưu tỷ lệ dạng thập phân và định dạng phần trăm ở lớp hiển thị. Giữ giá trị âm hoặc lớn hơn 1 khi kiểm tra xác nhận hợp lệ.

| company_id | year | metric | value | unit | status |
|---|---:|---|---:|---|---|
| SIM_VERT_FULL | 2025 | vertical_is_cogs | 0.6 | ratio | ok |
| SIM_VERT_FULL | 2025 | vertical_bs_net_ppe_end | 0.625 | ratio | ok |

## 9. Nguồn và nghiệm thu

- **Tài liệu học phần Phân tích dữ liệu TCDN W7+8+9**, trang PDF 20–22, 27 và 43. Tham chiếu common-size, diễn giải cấu trúc chi phí và benchmark.
- Đối chiếu [financial_formulas.md](financial_formulas.md), [data_dictionary.md](data_dictionary.md), [input_template.xlsx](../assets/input_template.xlsx), [horizontal_analysis.md](horizontal_analysis.md), [profitability_ratios.md](profitability_ratios.md) và [solvency_ratios.md](solvency_ratios.md).
- Kiểm tra mẫu số, mã khoản mục, ví dụ, dấu âm, phép đối chiếu tổng, biểu đồ đề xuất và ca kiểm thử kỳ vọng. Kiểm tra Preview GitHub và mở Pull Request về `main`.
