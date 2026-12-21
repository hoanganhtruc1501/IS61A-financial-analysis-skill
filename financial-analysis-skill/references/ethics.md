# Nguyên tắc đạo đức và quản trị dữ liệu tài chính

## 1. Mục đích và phạm vi

Áp dụng cho mọi thành viên và công cụ AI tham gia Financial Analysis Skill IS61A: thu thập, tổ chức, xử lý, tính chỉ tiêu, hồi quy CAPM, so sánh mẫu ngành vận tải và lập báo cáo TMS trong giai đoạn 2021–2025. Mục tiêu: trung thực, khách quan, có thể kiểm chứng, bảo mật và có trách nhiệm. Không biến phân tích học thuật thành cam kết lợi nhuận hoặc khuyến nghị giao dịch cá nhân.

## 2. Thu thập dữ liệu có trách nhiệm

1. Ưu tiên BCTC hợp nhất đã kiểm toán; nếu không có, dùng BCTC riêng và ghi rõ phạm vi, kiểm toán, ý kiến kiểm toán, kỳ báo cáo, phiên bản điều chỉnh và hạn chế. Không ghép tử số và mẫu số khác phạm vi/kỳ.
2. Ưu tiên công bố của doanh nghiệp, sở giao dịch và nhà cung cấp được phép sử dụng. Đối chiếu số liệu quan trọng với nguồn gốc, không dùng dữ liệu không xác định nguồn như sự thật đã kiểm chứng.
3. Ghi đầy đủ nguồn trong `Sources`: dataset, record_key, field_name, source_url, source_page, access_date, original_value, original_unit, transformation, note. Trường `source` tại sheet liên quan phải liên kết/truy vết được nguồn. Ghi ngày và lý do chọn nguồn khi có chênh lệch.
4. Tôn trọng điều khoản sử dụng, quyền tác giả và quyền truy cập; không vượt quyền truy cập, không tải lên GitHub tài liệu hạn chế phân phối hoặc dữ liệu thương mại chưa được phép chia sẻ. Có thể lưu đường dẫn và metadata thay cho bản sao khi thích hợp.
5. Không thu thập hoặc công bố thông tin cá nhân không cần thiết, tài khoản truy cập, khóa API, mật khẩu, dữ liệu nội bộ chưa được phép. Chỉ dùng mức quyền tối thiểu cần thiết; kiểm tra nội dung và lịch sử commit trước khi chia sẻ.

## 3. Xử lý và bảo đảm chất lượng dữ liệu

- Giữ dữ liệu gốc/phương thức truy xuất; tạo bản chuẩn hóa riêng, ghi đơn vị gốc và phép chuyển đổi. Dùng VND theo quy ước schema, trình bày triệu đồng theo báo cáo nếu phù hợp, không chuyển đổi hai lần; tỷ lệ lưu dạng thập phân, trình bày phần trăm khi cần.
- Kiểm tra khóa duy nhất, kỳ, phạm vi, đơn vị, ngày, dữ liệu thiếu, số dư âm và tính nhất quán kế toán theo data_dictionary.md. Không sửa số nguồn chỉ để khớp phương trình; đối chiếu thuyết minh và ghi lý do/cảnh báo.
- Thiếu dữ liệu không đồng nghĩa bằng 0. Không tự nội suy/điền giá trị khi không có căn cứ. Nếu được phép ước lượng hoặc dùng proxy, ghi rõ cách làm, giới hạn và tránh trộn số proxy với số đo chính xác. Ví dụ DSO/DPO chuẩn dùng doanh thu thuần/giá vốn theo quy ước nhóm; công thức bán chịu/mua chịu tính riêng khi đủ dữ liệu.
- Không xóa ngoại lệ chỉ vì nó làm kết quả bất lợi; xác minh, giữ giá trị hợp lệ kể cả lỗ/dòng tiền âm. Nếu loại dữ liệu, lưu mã, kỳ, trường, lý do, quy tắc và ảnh hưởng tới kết quả; không ghi đè bản gốc.
- Bản ghi mô phỏng/giả định phải được nhận diện rõ (ví dụ SIM_A) và tách khỏi dữ liệu thực tế; không đưa vào trung vị thực tế, không gán tên TMS/GMD/VSC/PVT/HAH cho ví dụ giả định rồi mô tả như số công bố.

## 4. Đạo đức trong tính toán và so sánh

1. Dùng duy nhất công thức và tên biến đã chốt tại financial_formulas.md, data_dictionary.md và các hướng dẫn chuyên đề. Nếu đổi công thức, đồng bộ workbook/script/test, ghi changelog và phiên bản trước khi chạy lại; không chọn công thức theo kết quả mong muốn.
2. Khi so sánh, dùng cùng kỳ, đơn vị, phạm vi, định nghĩa chỉ tiêu và chính sách dữ liệu. Báo các khác biệt và giới hạn; không kết luận doanh nghiệp tốt/xấu chỉ từ một tỷ lệ.
3. Nhóm đối chiếu cố định: GMD, VSC, TMS, PVT, HAH; phân biệt trung vị mẫu 5 doanh nghiệp (gồm TMS) với trung vị 4 doanh nghiệp đối chiếu (loại TMS) nếu phân tích riêng. Không gọi trung vị của mẫu là trung vị toàn ngành. Không tự gán mã ICB L3 khi chưa xác minh; lưu mã gốc, phiên bản và nguồn phân loại.
4. Công bố peer_set_id, peer_count, cách lọc và quy tắc cảnh báo cỡ mẫu theo industry_benchmark.md. Không thay đổi tập so sánh sau khi thấy kết quả chỉ để TMS có lợi thế.
5. Với CAPM, không giả mạo giá/lãi suất hoặc chọn kỳ, chỉ số, cách loại điểm, phương pháp kiểm định để tạo alpha, beta, p-value mong muốn. Báo n, CI, p-value, R², kết quả bất lợi và giới hạn mô hình theo regression_guidelines.md. Không diễn giải tương quan là nhân quả.

## 5. Trình bày trung thực và sử dụng AI

- Báo rõ số công bố, số tính toán, số ước tính, proxy, dữ liệu mô phỏng và dự báo. Chỉ đưa kết luận có bằng chứng; ghi nguồn và kỳ cho số liệu, bảng, biểu đồ. Cảnh báo phải xuất hiện cùng kết quả bị ảnh hưởng, không chỉ ở phụ lục.
- Không cắt trục, chọn kỳ, làm tròn hay thay thang đo gây hiểu lầm; dùng nhất quán % và điểm phần trăm. Không tạo biểu đồ cho giá trị thiếu như thể bằng 0. Chênh lệch với benchmark dùng đúng đơn vị và định nghĩa.
- Không bịa dẫn chứng, tài liệu, số trang, lời giải thích của doanh nghiệp, kết quả kiểm định, bảng số liệu, hình ảnh hoặc phát biểu về ESG. Nếu chưa có bằng chứng, ghi giả thuyết cần xác minh hoặc N/A.
- Công cụ AI hỗ trợ lập cấu trúc, viết mã, kiểm tra và diễn giải. Người thực hiện chịu trách nhiệm đối chiếu công thức, dữ liệu nguồn, chạy kiểm thử và đánh giá đầu ra. Không đánh dấu đã chạy/đã kiểm toán/đã xác minh khi chưa làm. Ghi nhận việc sử dụng AI theo quy định học phần; không sao chép nguyên văn không ghi nguồn.
- Công bố lợi ích/xung đột nếu có (ví dụ đang nắm giữ cổ phiếu hoặc nhận tài trợ liên quan); không đưa nội dung quảng bá trá hình. Phân tách nhận định, giả định và dữ kiện.

## 6. Đạo đức quản trị tài chính và ESG: góc nhìn CFO

Đối với doanh nghiệp vận tải/logistics, cân bằng hiệu quả sinh lời, tăng trưởng, khả năng thanh toán và trả nợ, với an toàn lao động, môi trường và minh bạch quản trị. Không đánh đổi nghĩa vụ tài chính, an toàn hoặc môi trường chỉ để nâng chỉ tiêu ngắn hạn.

| Vấn đề | Cách đánh giá có trách nhiệm |
|---|---|
| Tăng trưởng và đòn bẩy | Đọc tăng trưởng cùng CFO, FCF, hệ số trả lãi, nợ đến hạn và kế hoạch vốn; không khuyến khích tăng ROE chỉ bằng tăng vay |
| Năng lượng và môi trường | Kiểm tra chi phí nhiên liệu và số liệu phát thải nếu được công bố; phân biệt mục tiêu với thành quả thực tế; không tự gán mức giảm phát thải |
| An toàn và lao động | Xem thông tin công bố về an toàn khai thác, đào tạo, tai nạn và điều kiện lao động; không suy luận từ lợi nhuận đơn lẻ |
| Quản trị và minh bạch | Xem kiểm toán, công bố thông tin, giao dịch bên liên quan, xung đột lợi ích và giải trình; không cáo buộc nếu không có bằng chứng |
| Kế hoạch 2026–2030 | Mục tiêu định lượng cần có cơ sở, kỳ gốc, chỉ số đo, người chịu trách nhiệm, lộ trình, điều kiện tài chính và rủi ro; minh bạch đây là đề xuất, không phải cam kết doanh nghiệp |

Nếu thiếu dữ liệu ESG, ghi rõ hạn chế; không tự cho điểm ESG hoặc tuyên bố doanh nghiệp đạt chuẩn. Giải pháp cần xét tác động đối với cổ đông, chủ nợ, người lao động, khách hàng, cộng đồng và môi trường.

## 7. Kiểm soát, sai sót và trách nhiệm

| Vai trò | Trách nhiệm |
|---|---|
| Người thu thập | Nguồn, kỳ, đơn vị, quyền sử dụng, truy vết |
| Người chuẩn hóa | Kiểm tra chất lượng, nhật ký biến đổi, giữ dữ liệu gốc |
| Người viết code | Triển khai công thức đúng, có kiểm thử, xử lý thiếu và ngoại lệ |
| Người kiểm tra | Tính tay/đối chiếu độc lập, kiểm tra nguồn và kết quả, ghi sai khác |
| Nhóm trưởng | Duyệt phiên bản, giải quyết xung đột, không duyệt khi còn lỗi trọng yếu |

Khi phát hiện sai sót: dừng sử dụng kết quả bị ảnh hưởng → xác định nguồn/phạm vi → báo nhóm trưởng → sửa bản làm việc có nhật ký → chạy lại quy trình và kiểm thử → cập nhật bảng, biểu đồ, báo cáo và changelog → thông báo cho người dùng kết quả cũ nếu đã chia sẻ. Không che giấu sai sót hoặc xóa lịch sử để tránh trách nhiệm. Khi nguồn không được phép chia sẻ, dữ liệu có dấu hiệu bịa đặt hay lộ thông tin, ngừng công bố và xử lý theo quyền/quy định của dự án.

## 8. Cổng nghiệm thu đạo đức

- [ ] Nguồn truy vết được; phạm vi BCTC, năm, đơn vị và phiên bản rõ ràng.
- [ ] Dữ liệu gốc bảo toàn; có nhật ký chuẩn hóa và lý do loại dòng; không biến thiếu thành 0.
- [ ] Mẫu giả định tách biệt, không tham gia báo cáo/mẫu thực tế.
- [ ] Công thức, proxy, benchmark, ICB và CAPM tuân thủ tài liệu chuyên môn; có kiểm tra độc lập.
- [ ] Không che giấu kết quả bất lợi, giới hạn, cảnh báo, xung đột lợi ích và giả định dự báo.
- [ ] Bảng/biểu đồ không gây hiểu nhầm; dữ liệu và ảnh có nguồn, quyền sử dụng.
- [ ] Không có thông tin cá nhân không cần thiết, khóa bí mật hoặc tài liệu hạn chế phân phối trong GitHub.
- [ ] Các kết luận ESG và tài chính có căn cứ; người kiểm tra và nhóm trưởng xác nhận trước khi phát hành.

## 9. Tài liệu tham chiếu nội bộ

- [data_dictionary.md](data_dictionary.md), [financial_formulas.md](financial_formulas.md), [industry_benchmark.md](industry_benchmark.md), [regression_guidelines.md](regression_guidelines.md), [ratio_interpretation.md](ratio_interpretation.md).
- Tài liệu học phần IS61A và quy định học thuật của đơn vị đào tạo. Khi trích dẫn quy định pháp luật hoặc tiêu chuẩn chuyên ngành, phải xác minh văn bản có hiệu lực và ghi nguồn tương ứng; tài liệu này không thay thế tư vấn pháp lý hay chuẩn mực kiểm toán.

Trạng thái: nguyên tắc và checklist đánh giá của dự án; không phải xác nhận mọi dữ liệu hiện tại đã qua kiểm toán hoặc đã được kiểm thử.
