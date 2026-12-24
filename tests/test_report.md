# Báo cáo kiểm thử nghiệm thu IS61A

**24/12/2026 · Huy · PR #8 · work/tests**

**233/233 ca đạt trên dữ liệu mô phỏng**. Pytest thu thập đúng 233 mã ca khác nhau và chạy đủ theo thứ tự, không bỏ qua, không có lỗi thu thập. Cả 163 mã ca ban đầu vẫn có trong lần cuối. Cả 63 mã tài chính được đối chiếu sau khi ghi và đọc lại Excel. Kết quả chưa xác nhận dữ liệu thực của TMS hoặc PVT.

## Phiên bản và bằng chứng

- Đồng bộ [main c9103cb](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/c9103cbe3a263d1dfd1a30671dc5e4485437a5e1) vào [work/tests 8696a39](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/8696a39d9d44bf1204996dddd8d82049747d71a5). Mốc tái hiện trước sửa là [566b33a](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/566b33a076d4e1cbc839f03314b2926e5e2dcf1f).
- Mã kiểm thử cuối [6095bade0046941a76f63c7b208f4627b41fd7c3](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/6095bade0046941a76f63c7b208f4627b41fd7c3). Các tệp mã nguồn, tham chiếu, mẫu và bài kiểm thử dùng để chạy đã đối chiếu theo mã Git blob. Thay đổi tiếp theo chỉ cập nhật tài liệu kiểm thử và nhật ký.
- [Ma trận 63 mã, 20 tình huống và lệnh chạy](test_cases.md) · [Nhật ký từng ca](test_log.txt) · [Đầu vào mô phỏng](sample_data.xlsx) · [Đáp án độc lập](expected_results.xlsx).
- Windows, Python 3.12.14. `pip install --no-index -r requirements.txt` xác nhận đủ các phiên bản trong môi trường sẵn có. Chưa thử tải mới thư viện trong môi trường sạch. Biên dịch toàn bộ thư mục scripts thành công.

## Kết quả thực chạy

| Tệp | Đạt | Nội dung |
|---|---:|---|
| test_formulas.py | 116 | Công thức, dòng tiền, DuPont, các lỗi đầu vào, liên kết giữa chỉ tiêu |
| test_integration.py | 70 | 63 mã đọc từ Excel xuất ra, từ điển, báo cáo, đối chiếu thủ công và 3 ca sửa ô |
| test_integration_pipeline.py | 12 | Quy trình 5 doanh nghiệp, tách dữ liệu thật và mô phỏng, tái tạo báo cáo, kỳ tùy chọn |
| test_validate_data.py | 9 | Mẫu trống, nguồn, tiền tệ, kỳ, tiêu đề, cảnh báo |
| test_advanced_analysis.py | 14 | Chiều ngang, chiều dọc, nhóm đối chứng, CAPM |
| test_capm.py | 12 | Beta, Ke, chuỗi thời gian và giới hạn của mẫu |
| **Tổng** | **233** | **0 lỗi, 0 bỏ qua** |

Lệnh `python tests/test_formulas.py` chạy riêng 116/116 ca thành công. Các ca này đã nằm trong tổng số 233. Lần đầu đạt 158/163. Sau đợt sửa đầu, 228/229 ca đạt. Ca mới phát hiện nội dung hướng dẫn mẫu còn trong báo cáo. Lần tiếp theo đạt 230/230. Sau khi thêm ba ca nhập trực tiếp qua Excel, toàn bộ 233 ca đạt trong 98,44 giây.

## Cách tái hiện và xử lý

Tại mốc trước sửa, chạy `python -m pytest tests/ -v -k <tên_ca>`. Các dòng dưới đây lấy theo mã trước sửa, riêng hàng cuối theo [919ad50](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/919ad50d4c9f211636826d7a37bfe00e75528b98). Để kiểm tra sau sửa, chạy cùng tên ca trên phiên bản cuối.

| Ca và vị trí | Đầu vào và kết quả ban đầu | Kỳ vọng và cách xử lý |
|---|---|---|
| `test_market_ratios_conditions_and_pb_fx_conversion` · test_formulas.py:1682,1696 · financial_ratios.py:1500 | Số cổ phiếu ngày 30/06 và giá 31/12/2025. Cột ngoài mẫu bị bỏ qua nên vốn hóa trả ok. | Khi đã xác minh hai ngày khác nhau, market_cap và PB phải trống, not_comparable. Dùng thông báo đối chiếu theo doanh nghiệp và năm. Không đặt ngưỡng 31 ngày. |
| `test_transport_all_and_total_segment_no_suffix` · test_formulas.py:1735 · financial_ratios.py:1596 | ALL và TOTAL cùng doanh nghiệp, cùng năm. Khóa tổng bị trùng, nhận NaN ở phép kiểm tra 0,75. | Giữ ca trùng và kiểm tra invalid_input, không dùng cho benchmark. Kiểm tra hai bí danh riêng với cùng số liệu, vẫn yêu cầu 0,75 và 50.000 DWT/tàu, không có hậu tố. |
| `test_edge_zero_negative_equity_scope_and_proxy_credit` · test_formulas.py:1891,1902 · financial_ratios.py:1087 | NO_INV thiếu số dư, cờ ngoài mẫu bị bỏ qua nên trả missing_input dù đã xác nhận không phát sinh tồn kho. | Phân biệt thiếu thông tin với xác nhận không áp dụng. Kiểm tra vòng quay tồn kho, DIO, CCC và CCC_CREDIT. Không thay ô trống bằng 0. |
| `test_report_limits` · test_formulas.py:2081 · generate_report.py:35,64–75 | ROA thiếu tài sản đầu kỳ. Bảng Markdown in nan, mất trạng thái và cảnh báo. | Xuất N/A, status và warning. Bảo toàn nguồn, xử lý dấu phân cách và xuống dòng. |
| `test_full_5_company_pipeline_and_determinism` · test_integration_pipeline.py:374–376 | Hai thư mục run1, run2. Đường dẫn TEMP trên Windows sau chuẩn hóa làm hai báo cáo khác nhau. | Kiểm tra từng đường dẫn trỏ đúng tệp log, chuẩn hóa riêng đường dẫn đó và so sánh nguyên văn phần còn lại cùng toàn bộ bảng tỷ số. |
| `test_simulated_report_and_metadata` · test_integration.py:59 · report_template.md:3,184 | Hai ví dụ về cú pháp biến mẫu còn ở đầu và cuối báo cáo SIM_B. | Bỏ hai chỉ dẫn soạn mẫu đã hết tác dụng. Giữ kiểm tra không còn dấu mở biến, nhãn mô phỏng và số liệu. |

## Đối chiếu độc lập và giới hạn

- Giữ nguyên hai workbook của nhánh kiểm thử và toàn bộ `references/`. Đối chiếu tên trường của 9 sheet với `data_dictionary.md` và 74 cột Financials. Kiểm tra thứ tự Formula_Index, mã phân khúc, đơn vị, nguồn, trạng thái, khóa duy nhất và sai số từng dòng. Tính lại 63 phép thế số ở mục 4 của ma trận và đối chiếu với Formula63, sau đó so với kết quả xuất ra. CAPM có bộ kiểm thử riêng.
- Lệnh chạy SIM_B xuất 574 dòng tỷ số, 134 mã sau khi mở rộng theo khoản mục và phân khúc. CAPM hoàn tất. Mẫu này không có dòng benchmark hợp lệ. Trung vị, tứ phân vị và nhóm 5/4 doanh nghiệp được kiểm tra bằng các bộ mô phỏng riêng.
- Validator ghi 0 lỗi chặn và 212 cảnh báo. Có 203 cảnh báo dữ liệu mô phỏng, 6 cảnh báo liên quan đến mã ICB còn thiếu, 2 cảnh báo tỷ giá và 1 cảnh báo thiếu năm hỗ trợ 2020. Không dùng kết quả này để kết luận về doanh nghiệp thật.
- **Cần nhóm trưởng rà soát trước khi gộp.** Hai tín hiệu kiểm tra thủ công dùng API `validation_issues` hiện có, không thêm cột Excel. Chỉ truyền `SHARES_REFERENCE_MISMATCH` hoặc `NO_INVENTORY_CONFIRMED` sau khi kiểm tra chứng từ, với sheet Financials, khóa doanh nghiệp-năm và thông báo nguồn. Xem hai ví dụ trong test_formulas.py. CLI không tự xác minh các sự kiện này từ ô trống. Nếu xác nhận không phát sinh tồn kho mâu thuẫn với số dư khác 0 thì trả invalid_input.
- Ba tệp `efficiency_ratios.md`, `industry_specific_ratios.md` và `industry_benchmark.md` hiện chứa mã Python. Khi duyệt cần thống nhất cách trình bày tài liệu. Giữ nguyên các tệp đó trong PR này.
