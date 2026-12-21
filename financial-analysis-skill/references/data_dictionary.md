# Từ điển dữ liệu tài chính (Data Dictionary)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics; giai đoạn 2021–2025  
**Phiên bản schema:** 1.0 (giữ nguyên tên biến); tài liệu cập nhật 21/12/2026  
**Mục đích:** Chuẩn hóa đầu vào cho Skill phân tích tài chính, tính chỉ tiêu, DuPont, so sánh cùng ngành và hồi quy; bảo đảm truy xuất nguồn và kiểm chứng kết quả.

Tài liệu này là quy ước dữ liệu dùng chung, không phải bộ dữ liệu tài chính thực tế. Các công thức và chính sách phân tích chi tiết nằm trong các tệp khác của `references/`.

## 1. Phạm vi nhóm và phân ngành

| Mã chứng khoán (company_id) | Ngành do nhóm lựa chọn |
|---|---|
| GMD | Vận tải |
| VSC | Vận tải |
| TMS | Vận tải |
| PVT | Vận tải |
| HAH | Vận tải |

ICB L3 là cấp phân ngành Sector (cấp 3) của Industry Classification Benchmark. Theo cấu trúc ICB hiện hành của FTSE Russell, nhóm Industrial Transportation có mã **502060**. Một số nguồn phân ngành Việt Nam sử dụng hệ mã cũ **2770** (Vận tải, kho bãi). Đây là hai cách mã hóa theo phiên bản phân ngành khác nhau, không phải hai ngành độc lập để gộp dữ liệu.

- Quy ước chuẩn dự kiến: lưu `industry_icb_l3` dưới dạng chuỗi `"502060"` sau khi kiểm tra nguồn phân ngành từng doanh nghiệp; lưu mã nguồn gốc `industry_icb_l3_raw`, phiên bản `icb_version`, nguồn `classification_source` và năm áp dụng.
- Nguồn phân ngành do giảng viên yêu cầu chưa xác nhận mã số (ảnh danh sách nhóm chỉ thể hiện tên ngành). Không khẳng định giảng viên dùng mã 502060 hay 2770. Nếu nguồn chính thức của môn dùng 2770, ghi mã đó ở dữ liệu gốc, lưu bảng đối chiếu có nguồn; không ngầm trộn hai phiên bản ICB.
- Năm phân tích là 2021–2025; không áp phân loại hiện tại cho tất cả các năm lịch sử nếu nguồn lịch sử không xác nhận. Ghi rõ khi áp dụng danh sách nhóm cố định cho toàn kỳ.
- Danh sách 5 mã là phạm vi mẫu của nhóm. Trung vị tính riêng 5 doanh nghiệp phải được gọi là trung vị mẫu so sánh, không mặc nhiên là trung vị toàn ngành. Có thể mở rộng tập doanh nghiệp cùng ICB L3 nếu nguồn và phương pháp đồng nhất.

## 2. Cấu trúc dữ liệu và khóa định danh

Dữ liệu lưu dạng Excel (.xlsx) hoặc CSV UTF-8. Tên biến bằng tiếng Anh, chữ thường, snake_case; giữ mã cổ phiếu dạng chữ hoa và mã ngành dạng chuỗi để không mất số 0 ở đầu.

| Bảng/sheet | Một dòng biểu diễn | Khóa nghiệp vụ |
|---|---|---|
| Financials | Một doanh nghiệp trong một năm tài chính | company_id + year (sau khi chọn phạm vi BCTC và phiên bản dữ liệu) |
| Market_Monthly | Một cổ phiếu trong một tháng | company_id + period_month |
| Transport_Operations | Một doanh nghiệp, một năm, một phân khúc hoạt động | company_id + year + segment_id |
| Sources | Nguồn của một biến thuộc một bản ghi | dataset + record_key + field_name |
| Ratio_Results (đầu ra) | Một chỉ tiêu của một doanh nghiệp trong một năm | company_id + year + metric |
| Industry_Benchmark (đầu ra) | Thống kê một chỉ tiêu cho một tập so sánh trong một năm | year + industry_icb_l3 + metric + peer_set_id |

Các sheet Market_Monthly, Transport_Operations và Sources đã có trong workbook mở rộng. Header không đồng nghĩa dữ liệu đã được thu thập đầy đủ; xem bảng cấu trúc tại mục 12.

### Mức độ bắt buộc

- **B** — thông tin bắt buộc để xác định bản ghi thật và kiểm tra tính so sánh; dữ liệu thiếu phải được báo lỗi/cảnh báo trước khi phân tích.
- **C** — trường cần khi tính chỉ tiêu hoặc thực hiện mô hình tương ứng; có thể để trống nếu nguồn không công bố, nhưng chỉ tiêu phụ thuộc phải là N/A.
- **T** — trường tùy chọn, hỗ trợ truy xuất hoặc phân tích bổ sung.
- **K** — trường kết quả do Skill tính toán; không bắt buộc người nhập gõ số liệu đã tính.

Các bảng sau sử dụng kiểu dữ liệu string (chuỗi), integer (số nguyên), number (số thực), date (YYYY-MM-DD), boolean (true/false). Số liệu tiền tệ trong Financials sử dụng `currency` và hệ số `unit` của cùng bản ghi, trừ trường có quy định riêng.

## 3. Metadata — thông tin doanh nghiệp và kỳ báo cáo

| Tên biến | Tên tiếng Việt | Định nghĩa / quy tắc | Kiểu | Đơn vị | Nguồn | Mức |
|---|---|---|---|---|---|---|
| company_id | Mã chứng khoán | Mã định danh duy nhất trong nhóm, VD GMD | string | — | Sở GDCK, BCTC | B |
| company_name | Tên doanh nghiệp | Tên pháp lý theo báo cáo | string | — | BCTC | T |
| industry_icb_l3 | Mã ICB L3 | Mã chuẩn theo phiên bản đã xác minh; không mặc định nếu thiếu nguồn | string | — | Nguồn phân ngành | B |
| industry_name | Tên ngành | Tên ngành theo phiên bản phân loại | string | — | Nguồn phân ngành | T |
| industry_icb_l3_raw | Mã ICB nguồn gốc | Mã nguyên bản trước khi ánh xạ | string | — | Nguồn phân ngành | C |
| icb_version | Phiên bản ICB | Phiên bản/hệ mã và thời điểm áp dụng | string | — | Tài liệu phân ngành | C |
| classification_source | Nguồn phân ngành | URL hoặc tên tài liệu và ngày tra cứu | string | — | Tài liệu phân ngành | C |
| year | Năm tài chính | Năm kết thúc kỳ tài chính; 2021–2025 | integer | năm | BCTC | B |
| period_start | Ngày bắt đầu kỳ | Ngày đầu kỳ tài chính | date | — | BCTC | C |
| period_end | Ngày kết thúc kỳ | Ngày chốt BCTC, không giả định mọi kỳ kết thúc 31/12 | date | — | BCTC | C |
| statement_scope | Phạm vi báo cáo | consolidated (hợp nhất); separate (riêng lẻ) | string | — | BCTC | B |
| audited | Kiểm toán | true nếu BCTC năm đã kiểm toán; false nếu chưa | boolean | — | Báo cáo kiểm toán | C |
| audit_opinion | Ý kiến kiểm toán | Loại ý kiến và ghi chú nếu có | string | — | Báo cáo kiểm toán | T |
| restated | Số liệu điều chỉnh | true nếu sử dụng số liệu được trình bày lại; ghi rõ phiên bản | boolean | — | BCTC, thuyết minh | C |
| currency | Loại tiền tệ | Mã ISO, VD VND hoặc USD | string | — | BCTC | B |
| unit | Hệ số đơn vị | 1 = đơn vị tiền; 1000 = nghìn; 1000000 = triệu; 1000000000 = tỷ | integer | hệ số | BCTC | B |
| source | Nguồn chính | URL/tên báo cáo, năm, trang; chi tiết theo Sources nếu nhiều nguồn | string | — | BCTC, công bố | B |

**Chính sách BCTC:** Ưu tiên BCTC hợp nhất năm đã kiểm toán của doanh nghiệp. Nếu không có, dùng BCTC riêng lẻ và ghi rõ phạm vi, lý do và tình trạng kiểm toán. Không ghép số liệu hợp nhất với riêng lẻ trong cùng chỉ tiêu; không âm thầm so sánh chuỗi thay đổi phạm vi hay so sánh peer khác phạm vi. Đánh dấu khác biệt, đánh giá tính so sánh và trình bày hạn chế. Nếu dữ liệu được điều chỉnh hồi tố, dùng phiên bản có thể đối chiếu và lưu vết.

## 4. Báo cáo kết quả hoạt động kinh doanh (Income Statement)

Các giá trị thu nhập/lợi nhuận có thể âm theo bản chất; các khoản mục chi phí được chuẩn hóa là số dương khi phát sinh chi phí thông thường (hoàn nhập có thể âm), để công thức trừ chi phí nhất quán.

| Tên biến | Tên tiếng Việt | Định nghĩa / quy tắc | Kiểu | Đơn vị | Nguồn | Mức |
|---|---|---|---|---|---|---|
| revenue | Doanh thu thuần | Doanh thu bán hàng, cung cấp dịch vụ sau giảm trừ | number | tiền | KQKD | C |
| credit_sales | Doanh thu bán chịu | Phần doanh thu bán chịu thuần, không mặc định bằng tổng doanh thu | number | tiền | Thuyết minh/BCTC công khai | C |
| purchases | Giá trị hàng/dịch vụ mua chịu | Mẫu số DPO nếu có và phù hợp phạm vi phải trả người bán; không suy đoán từ giá vốn | number | tiền | BCTC/thuyết minh công khai | C |
| cogs | Giá vốn hàng bán | Chi phí trực tiếp ghi nhận vào giá vốn | number | tiền | KQKD | C |
| gross_profit | Lợi nhuận gộp | Doanh thu thuần trừ giá vốn | number | tiền | KQKD | C |
| selling_expenses | Chi phí bán hàng | Chi phí bán hàng trong kỳ | number | tiền | KQKD | T |
| admin_expenses | Chi phí quản lý DN | Chi phí quản lý doanh nghiệp | number | tiền | KQKD | T |
| financial_revenue | Doanh thu tài chính | Thu nhập tài chính trong kỳ | number | tiền | KQKD | T |
| financial_expenses | Chi phí tài chính | Tổng chi phí tài chính, có thể gồm lãi vay | number | tiền | KQKD | T |
| interest_expense | Chi phí lãi vay | Lãi vay ghi nhận vào chi phí kỳ; không trừ hai lần cùng chi phí tài chính | number | tiền | KQKD/thuyết minh | C |
| profit_before_tax | Lợi nhuận trước thuế | Tổng lợi nhuận kế toán trước thuế | number | tiền | KQKD | C |
| income_tax | Chi phí thuế TNDN | Thuế hiện hành + hoãn lại theo báo cáo | number | tiền | KQKD | T |
| net_income | LNST toàn doanh nghiệp | Tổng LNST của phạm vi BCTC đã chọn | number | tiền | KQKD | C |
| net_income_parent | LNST thuộc cổ đông công ty mẹ | Phần LNST thuộc chủ sở hữu công ty mẹ; không đồng nhất với net_income khi có NCI | number | tiền | KQKD hợp nhất | C |
| ebit | Lợi nhuận trước lãi vay và thuế | Số công bố hoặc số tính theo định nghĩa đã chốt trong tài liệu công thức; lưu cách tính | number | tiền | KQKD/thuyết minh | C |
| depreciation_amortization | Khấu hao và phân bổ | Chi phí khấu hao/phân bổ trong kỳ, không lấy số hao mòn lũy kế | number | tiền | LCTT/thuyết minh | C |
| ebitda | EBITDA | Số công bố hoặc EBIT + khấu hao/phân bổ theo cùng định nghĩa; ghi phương pháp | number | tiền | BCTC/thuyết minh, tính toán | C |

## 5. Bảng cân đối kế toán (Balance Sheet)

Các trường không có hậu tố begin/end ở bảng này mặc định là **số dư cuối kỳ**. Trường begin là số đầu kỳ và end là số cuối kỳ, cùng định nghĩa và phạm vi báo cáo. Không tạo thêm tên đồng nghĩa như total_assets ngoài trường chuẩn assets_end.

| Tên biến | Tên tiếng Việt | Định nghĩa / quy tắc | Kiểu | Đơn vị | Nguồn | Mức |
|---|---|---|---|---|---|---|
| assets_begin | Tổng tài sản đầu kỳ | Số dư đầu kỳ hoặc cuối kỳ liền trước tương đương | number | tiền | BCĐKT | C |
| assets_end | Tổng tài sản cuối kỳ | Tổng tài sản tại ngày chốt BCTC | number | tiền | BCĐKT | C |
| current_assets | Tài sản ngắn hạn | Tổng tài sản ngắn hạn cuối kỳ | number | tiền | BCĐKT | C |
| non_current_assets | Tài sản dài hạn | Tổng tài sản dài hạn cuối kỳ | number | tiền | BCĐKT | T |
| cash | Tiền và tương đương tiền | Tiền và các khoản tương đương tiền cuối kỳ, không mặc định gồm toàn bộ đầu tư ngắn hạn | number | tiền | BCĐKT | C |
| short_term_investments | Đầu tư tài chính ngắn hạn | Khoản đầu tư ngắn hạn theo báo cáo; xác định phần có khả năng chuyển đổi khi cần | number | tiền | BCĐKT/thuyết minh | C |
| inventory_begin | Hàng tồn kho đầu kỳ | Giá trị ghi sổ thuần sau dự phòng | number | tiền | BCĐKT | C |
| inventory_end | Hàng tồn kho cuối kỳ | Giá trị ghi sổ thuần sau dự phòng | number | tiền | BCĐKT | C |
| receivables_begin | Phải thu khách hàng đầu kỳ | Khoản phải thu thương mại khách hàng, phạm vi ngắn/dài hạn nhất quán | number | tiền | BCĐKT/thuyết minh | C |
| receivables_end | Phải thu khách hàng cuối kỳ | Cùng định nghĩa với receivables_begin; nêu cách xử lý dự phòng | number | tiền | BCĐKT/thuyết minh | C |
| payables_begin | Phải trả người bán đầu kỳ | Khoản phải trả thương mại, phạm vi ngắn/dài hạn nhất quán | number | tiền | BCĐKT/thuyết minh | C |
| payables_end | Phải trả người bán cuối kỳ | Cùng định nghĩa với payables_begin | number | tiền | BCĐKT/thuyết minh | C |
| net_ppe_begin | TSCĐ hữu hình đầu kỳ | Giá trị ghi sổ thuần tài sản hữu hình; không gồm tài sản vô hình | number | tiền | BCĐKT/thuyết minh | C |
| net_ppe_end | TSCĐ hữu hình cuối kỳ | Giá trị ghi sổ thuần tài sản hữu hình cuối kỳ | number | tiền | BCĐKT/thuyết minh | C |
| total_liabilities | Tổng nợ phải trả | Bao gồm nợ ngắn hạn và dài hạn, không đồng nghĩa nợ vay | number | tiền | BCĐKT | C |
| current_liabilities | Nợ phải trả ngắn hạn | Tổng nợ ngắn hạn cuối kỳ | number | tiền | BCĐKT | C |
| non_current_liabilities | Nợ phải trả dài hạn | Tổng nợ dài hạn cuối kỳ | number | tiền | BCĐKT | C |
| short_term_debt | Nợ vay ngắn hạn | Nợ chịu lãi ngắn hạn, kể cả khoản vay dài hạn đến hạn nếu đã phân loại | number | tiền | BCĐKT/thuyết minh | C |
| long_term_debt | Nợ vay dài hạn | Nợ chịu lãi dài hạn không trùng short_term_debt | number | tiền | BCĐKT/thuyết minh | C |
| total_debt | Tổng nợ vay chịu lãi | Tổng nợ vay ngắn/dài hạn theo quy ước nợ vay; ghi rõ xử lý thuê tài chính và không tính trùng | number | tiền | BCĐKT/thuyết minh | C |
| lease_liabilities | Nợ thuê tài chính/thuê được ghi nhận | Số dư nghĩa vụ thuê đã ghi nhận theo chuẩn mực áp dụng, nếu tách được | number | tiền | BCĐKT/thuyết minh | C |
| equity_begin | Vốn chủ sở hữu đầu kỳ | Tổng VCSH của phạm vi BCTC, bao gồm NCI khi hợp nhất | number | tiền | BCĐKT | C |
| equity_end | Vốn chủ sở hữu cuối kỳ | Cùng phạm vi với equity_begin | number | tiền | BCĐKT | C |
| equity_parent_begin | VCSH thuộc công ty mẹ đầu kỳ | Tổng VCSH trừ lợi ích CĐ không kiểm soát, nếu phù hợp | number | tiền | BCĐKT hợp nhất | C |
| equity_parent_end | VCSH thuộc công ty mẹ cuối kỳ | Cùng phạm vi với equity_parent_begin | number | tiền | BCĐKT hợp nhất | C |

NCI = lợi ích cổ đông không kiểm soát. Khi tính ROE, nhất quán: net_income và equity toàn DN, hoặc net_income_parent và equity_parent; không trộn hai phạm vi. DuPont dùng cùng phạm vi và quy ước số dư bình quân với ROE đã chọn.

## 6. Báo cáo lưu chuyển tiền tệ (Cash Flow Statement)

Dòng tiền thu vào dương, chi ra âm đối với các dòng tiền thuần; riêng các trường chi tiêu cụ thể capex và dividends_paid lưu độ lớn dòng chi (dương với khoản chi thông thường).

| Tên biến | Tên tiếng Việt | Định nghĩa / quy tắc | Kiểu | Đơn vị | Nguồn | Mức |
|---|---|---|---|---|---|---|
| operating_cash_flow | LCTT từ HĐKD | Dòng tiền thuần kinh doanh (CFO/OCF) | number | tiền | LCTT | C |
| investing_cash_flow | LCTT từ HĐĐT | Dòng tiền thuần đầu tư (CFI) | number | tiền | LCTT | C |
| financing_cash_flow | LCTT từ HĐTC | Dòng tiền thuần tài chính (CFF) | number | tiền | LCTT | C |
| capex | Chi đầu tư TSCĐ | Tiền chi mua sắm/xây dựng tài sản dài hạn theo phạm vi capex đã xác định; dòng chi lưu dương | number | tiền | LCTT/thuyết minh | C |
| dividends_paid | Cổ tức đã trả | Tiền cổ tức/lợi nhuận đã trả, không phải số công bố chưa thanh toán | number | tiền | LCTT | T |
| net_cash_flow | Lưu chuyển tiền thuần | Tổng dòng tiền HĐKD, HĐĐT và HĐTC trước ảnh hưởng tỷ giá nếu báo cáo tách riêng | number | tiền | LCTT | C |
| cash_begin | Tiền và tương đương tiền đầu kỳ | Số dư đầu kỳ theo LCTT | number | tiền | LCTT | C |
| cash_end | Tiền và tương đương tiền cuối kỳ | Số dư cuối kỳ theo LCTT, đối chiếu cash | number | tiền | LCTT | C |
| fx_effect_on_cash | Ảnh hưởng tỷ giá lên tiền | Tác động chênh lệch tỷ giá quy đổi tiền; giữ dấu công bố | number | tiền | LCTT | C |

## 7. Dữ liệu thị trường và hồi quy

Dữ liệu định giá theo năm có thể đặt ở Financials; lợi suất cho CAPM phải đặt ở Market_Monthly, không trộn dòng theo tháng với bảng năm. Mọi giá tính vốn hóa dùng giá chưa điều chỉnh phù hợp số lượng cổ phiếu tại cùng ngày; giá/lợi suất điều chỉnh dùng cho chuỗi lợi suất, ghi phương pháp xử lý cổ tức/chia tách.

| Tên biến | Tên tiếng Việt | Định nghĩa / quy tắc | Kiểu | Đơn vị | Nguồn | Mức |
|---|---|---|---|---|---|---|
| price_date | Ngày giá tham chiếu | Ngày giao dịch của giá cổ phiếu | date | — | Sở GDCK/nguồn thị trường | C |
| stock_price | Giá cổ phiếu | Giá đóng cửa ngày tham chiếu, chưa điều chỉnh để tính vốn hóa | number | VND/cp | Nguồn thị trường | C |
| shares_outstanding | Số CP đang lưu hành | Số cổ phiếu tại cùng ngày tham chiếu, loại cổ phiếu quỹ nếu có | integer | cp | BCTC/CBTT | C |
| weighted_average_shares | CP lưu hành bình quân gia quyền | Số cổ phiếu bình quân gia quyền trong kỳ theo EPS cơ bản | number | cp | Thuyết minh BCTC | C |
| eps | EPS cơ bản | Lãi cơ bản trên cổ phiếu, theo phạm vi và số CP phù hợp | number | VND/cp | BCTC | C |
| market_cap | Vốn hóa | Giá chưa điều chỉnh × số CP đang lưu hành cùng ngày, quy về đơn vị tiền chuẩn | number | tiền chuẩn | Tính toán/nguồn thị trường | C |
| period_month | Tháng lợi suất | YYYY-MM; một dòng/mã/tháng | string | tháng | Chuỗi thị trường | C |
| adjusted_close | Giá điều chỉnh | Giá dùng để tính lợi suất, theo phương pháp nguồn có ghi rõ | number | VND/cp | Nguồn thị trường | C |
| stock_return | Lợi suất cổ phiếu tháng | Lợi suất tháng theo cơ sở điều chỉnh đã chọn | number | ratio | Tính từ dữ liệu thị trường | C |
| market_index_id | Chỉ số tham chiếu | Mã chỉ số thị trường nơi cổ phiếu niêm yết theo đề bài | string | — | Sở GDCK | C |
| market_return | Lợi suất thị trường tháng | Lợi suất tháng của chỉ số tham chiếu, cùng tháng với cổ phiếu | number | ratio | Nguồn chỉ số | C |
| risk_free_rate_annual | Lãi suất phi rủi ro năm | Lợi suất TPCP kỳ hạn 10 năm ở thời điểm phù hợp | number | ratio/năm | Nguồn công bố trái phiếu | C |
| risk_free_rate | Lãi suất phi rủi ro tháng | Lợi suất phi rủi ro đã quy đổi về tháng, ghi công thức và phương pháp | number | ratio/tháng | Tính từ lợi suất năm | C |

Nếu chọn CAPM, cần tối thiểu 36 quan sát tháng (khuyến nghị 60 tháng 01/2021–12/2025) theo đề IS61A; cần giá tham chiếu tháng 12/2020 nếu tính lợi suất tháng 01/2021 từ giá. Nếu chọn mô hình panel ROA/ROE, dùng dữ liệu năm và ít nhất 30 quan sát hợp lệ. Chỉ 5 công ty × 5 năm = tối đa 25 quan sát; cần mở rộng mẫu cùng ngành nếu chọn hướng panel. Các biến LEV, SIZE, GROWTH, LIQ, TANG phải được định nghĩa trong tài liệu hồi quy trước khi ước lượng; không tự gán dữ liệu thiếu. Không bắt buộc tích hợp cả hai hướng.

## 8. Dữ liệu đặc thù Vận tải — cảng biển — logistics

Bảng Transport_Operations chỉ sử dụng thông tin công bố chính thức (báo cáo thường niên, thuyết minh phân khúc, báo cáo hoạt động công khai). Không bắt buộc mọi doanh nghiệp phải có cùng tất cả chỉ tiêu. Chỉ so sánh các biến cùng mô hình hoạt động, đơn vị và phạm vi (vận tải biển, khai thác cảng hoặc kho bãi/logistics).

| Tên biến | Tên tiếng Việt | Định nghĩa / quy tắc | Kiểu | Đơn vị | Nguồn | Mức |
|---|---|---|---|---|---|---|
| segment_id | Mã phân khúc | Mã phân khúc theo báo cáo; lưu phân loại chuẩn khi ánh xạ | string | — | BCTN/thuyết minh | C |
| segment_name | Tên phân khúc | VD vận tải biển, khai thác cảng, logistics; theo công bố | string | — | BCTN/thuyết minh | C |
| segment_revenue | Doanh thu phân khúc | Doanh thu theo phạm vi bên ngoài/nội bộ đã ghi rõ; không cộng trùng | number | tiền | Thuyết minh phân khúc | C |
| segment_profit | Lợi nhuận phân khúc | Lợi nhuận theo định nghĩa nguồn; ghi rõ mức lợi nhuận để so sánh | number | tiền | Thuyết minh phân khúc | T |
| port_throughput_teu | Sản lượng container qua cảng | Số TEU thông qua cảng trong kỳ theo phạm vi khai thác | number | TEU | BCTN/báo cáo hoạt động | C |
| port_capacity_teu | Công suất thiết kế cảng | Công suất container danh nghĩa cùng cảng và kỳ quy đổi | number | TEU/năm | BCTN/công bố công suất | C |
| shipping_volume_teu | Sản lượng container vận chuyển | TEU được vận chuyển trong kỳ; khác với sản lượng qua cảng | number | TEU | BCTN/báo cáo vận tải | C |
| cargo_volume_ton | Khối lượng hàng vận tải | Khối lượng hàng tính bằng tấn; ghi loại hàng/phạm vi | number | tấn | BCTN/báo cáo vận tải | C |
| fleet_vessels | Số tàu khai thác | Số tàu đang khai thác tại thời điểm chốt; ghi phạm vi sở hữu/thuê | integer | tàu | BCTN | C |
| fleet_capacity_dwt | Trọng tải đội tàu | Tổng trọng tải toàn phần đội tàu theo phạm vi công bố | number | DWT | BCTN | C |
| fleet_capacity_teu | Sức chở đội tàu container | Tổng sức chở danh nghĩa của đội tàu container | number | TEU | BCTN | C |
| fuel_expense | Chi phí nhiên liệu | Chi phí nhiên liệu theo kỳ và phạm vi phân khúc, không mặc định bằng giá vốn | number | tiền | BCTN/thuyết minh | C |
| warehouse_area_m2 | Diện tích kho bãi khai thác | Diện tích theo phạm vi công bố tại thời điểm chốt | number | m² | BCTN | T |

Ghi ngày chốt, nguồn và quy ước phạm vi cho từng biến. TEU là đơn vị container tương đương 20 feet; DWT là trọng tải toàn phần. Không quy đổi TEU sang tấn/DWT khi không có cơ sở dữ liệu. Không cộng sản lượng qua cảng với sản lượng vận chuyển để suy ra sản lượng toàn DN. Chỉ tính doanh thu trên TEU/tấn khi tử số và mẫu số cùng phân khúc, kỳ và phạm vi; chỉ tính tỷ lệ sử dụng công suất cảng khi công suất và sản lượng đồng nhất.

## 9. Nguồn chi tiết và trường đầu ra

### 9.1. Sources — truy vết dữ liệu

| Tên biến | Định nghĩa | Kiểu | Mức |
|---|---|---|---|
| dataset | Tên bảng/sheet | string | B |
| record_key | Giá trị khóa bản ghi; VD GMD-2025 | string | B |
| field_name | Tên biến chuẩn đang được truy vết | string | B |
| source_url | URL hoặc mã tài liệu công khai có thể tra cứu | string | B |
| source_page | Trang, dòng hoặc mục thuyết minh | string | C |
| access_date | Ngày truy cập nguồn | date | B |
| original_value | Số liệu đúng theo nguồn trước chuẩn hóa | number/string | C |
| original_unit | Đơn vị ghi tại nguồn | string | C |
| transformation | Quy đổi, ánh xạ, xử lý dấu, tính từ trường khác, phiên bản | string | C |
| note | Ghi chú hạn chế, thay đổi phạm vi, số liệu điều chỉnh | string | T |

### 9.2. Ratio_Results & Industry_Benchmark

| Tên biến | Định nghĩa | Kiểu | Đơn vị | Mức |
|---|---|---|---|---|
| company_id | Mã DN trong bảng kết quả | string | — | K |
| year | Năm tài chính | integer | năm | K |
| industry_icb_l3 | Mã ngành đã xác minh | string | — | K |
| metric | Mã chỉ tiêu ổn định, VD ROS, ROA, ROE, CCC, revenue_growth, ocf_growth | string | — | K |
| value | Giá trị chỉ tiêu, trống nếu không tính hợp lệ | number | theo unit | K |
| unit | Đơn vị kết quả: ratio, times, days, money (giá trị chuẩn VND), VND, index, VND/share, VND/TEU, VND/ton, DWT/vessel, TEU/vessel (khác unit hệ số của Financials) | string | — | K |
| industry_median | Trung vị của tập hợp các giá trị chỉ tiêu hợp lệ, cùng năm/phương pháp | number | theo unit | K |
| industry_q1 | Tứ phân vị thứ nhất của tập hợp so sánh | number | theo unit | K |
| industry_q3 | Tứ phân vị thứ ba của tập hợp so sánh | number | theo unit | K |
| peer_count | Số doanh nghiệp hợp lệ thực sự dùng tính benchmark | integer | DN | K |
| peer_set_id | Mã tập so sánh xác định; lưu danh sách mã và phạm vi lấy mẫu | string | — | K |
| gap | Chênh lệch value - industry_median, cùng đơn vị | number | theo unit | K |
| status | ok, missing_input, zero_denominator, invalid_denominator, invalid_input, not_comparable, not_applicable | string | — | K |
| warning | Lý do không tính, lưu ý chất lượng hoặc hạn chế | string | — | K |
| source | Tham chiếu nguồn và công thức tính | string | — | K |

Nếu đầu ra là tỷ lệ, lưu giá trị dạng thập phân (0.12 = 12%); khi trình bày chênh lệch ratio phải đổi sang điểm phần trăm (0.04 = 4 điểm %). Với median, ghi rõ tập doanh nghiệp, phương pháp, phạm vi hợp nhất, có/không có doanh nghiệp đang phân tích trong mẫu; không tính nếu không còn quan sát hợp lệ. Nêu hạn chế nếu mẫu ít hoặc không đại diện toàn ngành. Tham chiếu quy tắc chi tiết trong [industry_benchmark.md](industry_benchmark.md).

Các cột trong bảng trên tạo thành schema chuẩn của Ratio_Results; Industry_Benchmark có 12 cột như mục 12.1. K là trường thuộc cấu trúc đầu ra, không bắt buộc mọi ô có giá trị: để trống value/statistics/gap khi không hợp lệ, mã ICB khi chưa xác minh theo quy tắc mẫu cố định, warning khi không có cảnh báo. Mã not_comparable do bản thân phép tính không phù hợp không có value chuẩn; số học nếu cần chỉ trình bày riêng. Nếu chỉ thiếu tập benchmark, giữ value hợp lệ và status ok. Script phải được đối chiếu schema này khi triển khai.

## 10. Chuẩn hóa và kiểm soát chất lượng

**Trạng thái `invalid_input` dùng chung cho Skill.** Áp dụng khi trường đầu vào đã có dữ liệu nhưng vi phạm điều kiện của chỉ tiêu, chẳng hạn giá trị không hữu hạn, sai định dạng, tử số không thỏa điều kiện hoặc số dư thành phần bất thường dù bình quân vẫn dương. Để trống `value`, ghi tên trường và lý do trong `warning`, giữ số liệu gốc để đối chiếu. Dùng `missing_input` cho giá trị thiếu, `zero_denominator` cho mẫu số bằng 0 khi chỉ tiêu áp dụng và `invalid_denominator` cho mẫu số hữu hạn vi phạm điều kiện của chỉ tiêu. Dùng `not_applicable` khi chỉ tiêu không phù hợp với mô hình hoạt động và `not_comparable` khi không thể chuẩn hóa về cùng phạm vi, kỳ hoặc phương pháp. Điều kiện cụ thể theo từng chỉ tiêu nằm trong [financial_formulas.md](financial_formulas.md#d3-trường-hợp-biên-bắt-buộc).

1. **Kỳ:** chỉ sử dụng kỳ tài chính năm trong Financials; không trộn quý/tháng với năm. Thu thập số dư cuối 2020 hoặc đầu 2021 để tính số bình quân năm 2021. Nếu cần tăng trưởng năm 2021, thu thập số tương ứng cả năm 2020; nếu không, ghi N/A.
2. **Đơn vị:** nhập số theo đơn vị nguồn và hệ số unit; số tiền chuẩn = giá trị × unit, chỉ nhân một lần. Trước khi ghép hoặc tính, quy đổi về cùng currency/đơn vị tiền; không đổi tỷ giá tùy tiện. Nếu cần so sánh số tiền giữa các đồng tiền, ghi rõ nguồn tỷ giá, ngày, phương pháp. Giá trên cổ phiếu và số cổ phiếu không nhân hệ số BCTC.
3. **Dấu:** không biến số âm thành dương tùy tiện. Dòng tiền thuần giữ dấu; chuẩn hóa trường chi phí/chi tiêu theo định nghĩa riêng. Kiểm tra báo cáo nguồn trước khi đổi dấu.
4. **Dữ liệu thiếu:** ô trống/NaN (không có thông tin), phân biệt số 0 được công bố. Không suy diễn, thay thiếu bằng 0 hoặc tự tạo số. Không áp tiêu chí bắt buộc với trường không liên quan đến phân khúc; gắn trạng thái tương ứng.
5. **Trùng khóa và phạm vi:** kiểm tra trùng company_id + year sau khi chọn phiên bản BCTC; giữ nguồn gốc, không cộng hoặc ghi đè tùy tiện. Không tính chỉ tiêu từ các phạm vi khác nhau.
6. **Số dư bình quân:** sử dụng (đầu kỳ + cuối kỳ)/2 khi công thức yêu cầu; nếu thiếu đầu kỳ, không dùng cuối kỳ thay thế trừ khi quy tắc riêng được công bố và kết quả được đánh dấu. So sánh số dư đầu kỳ với cuối kỳ trước, lưu lý do nếu có điều chỉnh.
7. **Đối chiếu:** assets_end ≈ total_liabilities + equity_end; current_assets + non_current_assets ≈ assets_end; current_liabilities + non_current_liabilities ≈ total_liabilities; gross_profit ≈ revenue - cogs. Nếu đủ thông tin, kiểm tra net_cash_flow ≈ CFO + CFI + CFF và cash_end ≈ cash_begin + net_cash_flow + fx_effect_on_cash. Chênh lệch do làm tròn ghi theo đơn vị nguồn; không tự sửa số.
8. **Mẫu số:** mẫu số bằng 0 hoặc thiếu => N/A và warning; VCSH âm => đánh dấu ROE không có ý nghĩa so sánh thông thường, không coi ROE dương là hiệu quả nếu cả lợi nhuận và VCSH đều âm. Các trường hợp mẫu số âm khác xử lý theo tài liệu công thức.
9. **Khoản mục thay thế:** DSO và DPO chuẩn dùng doanh thu thuần và giá vốn làm proxy thống nhất cho so sánh. Nếu có số bán chịu/mua chịu công bố, tính riêng DSO_CREDIT, DPO_CREDIT, CCC_CREDIT và vòng quay CREDIT theo financial_formulas.md; không thay thế mã proxy, không ghép hai hệ tính.
10. **Kiểm soát nguồn:** chỉ dùng dữ liệu công khai được phép; không lưu dữ liệu cá nhân hay dữ liệu nội bộ chưa công bố trong repo. Ghi đầy đủ nguồn, năm, trang và phép biến đổi; báo cáo cả kết quả bất lợi và cảnh báo.

## 11. Ví dụ sử dụng và kiểm thử

Ví dụ minh họa sử dụng dữ liệu mô phỏng đã có trong `tests/sample_data.xlsx` — không phải dữ liệu của GMD, VSC, TMS, PVT hoặc HAH:

| company_id | industry_icb_l3 | year | currency | unit | revenue | net_income | operating_cash_flow |
|---|---|---:|---|---:|---:|---:|---:|
| SIM_A | DEMO | 2024 | USD | 1 | 20000000 | 2220000 | 2100000 |
| SIM_A | DEMO | 2025 | USD | 1 | 24000000 | 2400000 | 200000 |

| Kiểm tra | Kết quả mong đợi |
|---|---|
| ROS 2024 | 0.111 (11.1%) |
| ROS 2025 | 0.10 (10%) |
| revenue_growth 2025 | 0.20 (20%) |
| ocf_growth 2025 | -0.9047619 (khoảng -90.5%) |
| ROA khi thiếu assets_begin/assets_end | N/A; trạng thái missing_input |
| Ghép doanh nghiệp mô phỏng với mẫu ngành thực | Không cho phép nếu chưa tách bộ dữ liệu kiểm thử/mô phỏng |

Các giá trị trên đối chiếu với `tests/expected_results.xlsx`. Đây là ví dụ kiểm thử định nghĩa, chưa phải minh chứng chạy toàn bộ Skill trên doanh nghiệp thật.

## 12. Tích hợp vào Skill và tài liệu tham chiếu

### 12.1. Cấu trúc workbook hiện hành (đã đối chiếu trực tiếp)

Mẫu [input_template.xlsx](../assets/input_template.xlsx), commit [2e2ca8e](https://github.com/hoanganhtruc1501/IS61A-financial-analysis-skill/commit/2e2ca8ee21e8ad75cf9e2422d17989877b9aef46), gồm 9 sheet. Financials đã mở rộng từ 13 lên **74 cột**; giữ nguyên 13 cột đầu, không đổi ý nghĩa tên biến. Formula_Index có 63 dòng công thức (không tính header). Đây là mẫu nhập và danh mục tham chiếu, không phải dữ liệu thực đã hoàn thành.

| Sheet | Số cột | Vai trò/khóa |
|---|---:|---|
| Financials | 74 | company_id + year; 30 dòng mẫu cho 5 DN × 2020–2025 (2020 hỗ trợ kỳ trước) |
| Source | 2 | field, note — hướng dẫn nguồn, không phải bảng truy vết chi tiết |
| Market_Monthly | 10 | company_id + period_month; 305 dòng mẫu (12/2020–12/2025 cho 5 mã) |
| Transport_Operations | 20 | company_id + year + segment_id; nhập segment_id đã xác minh trước khi tính |
| Sources | 10 | dataset + record_key + field_name |
| Ratio_Results | 15 | company_id + year + metric |
| Industry_Benchmark | 12 | year + industry_icb_l3 + metric + peer_set_id |
| Field_Dictionary | 9 | sheet + field; danh mục trường và định nghĩa |
| Formula_Index | 9 | metric; 63 công thức tham chiếu |

**Financials — 74 cột theo đúng thứ tự workbook:**

- 1–13: company_id, industry_icb_l3, year, currency, unit, source, revenue, net_income, operating_cash_flow, assets_begin, assets_end, equity_begin, equity_end.
- 14–24: company_name, industry_name, industry_icb_l3_raw, icb_version, classification_source, period_start, period_end, statement_scope, audited, audit_opinion, restated.
- 25–39: credit_sales, purchases, cogs, gross_profit, selling_expenses, admin_expenses, financial_revenue, financial_expenses, interest_expense, profit_before_tax, income_tax, net_income_parent, ebit, depreciation_amortization, ebitda.
- 40–60: current_assets, non_current_assets, cash, short_term_investments, inventory_begin, inventory_end, receivables_begin, receivables_end, payables_begin, payables_end, net_ppe_begin, net_ppe_end, total_liabilities, current_liabilities, non_current_liabilities, short_term_debt, long_term_debt, total_debt, lease_liabilities, equity_parent_begin, equity_parent_end.
- 61–68: investing_cash_flow, financing_cash_flow, capex, dividends_paid, net_cash_flow, cash_begin, cash_end, fx_effect_on_cash.
- 69–74: price_date, stock_price, shares_outstanding, weighted_average_shares, eps, market_cap.

**Các sheet còn lại — header chính xác:**

- Market_Monthly: company_id, period_month, price_date, adjusted_close, stock_return, market_index_id, market_return, risk_free_rate_annual, risk_free_rate, source.
- Transport_Operations: company_id, year, period_end, statement_scope, currency, unit, segment_id, segment_name, segment_revenue, segment_profit, port_throughput_teu, port_capacity_teu, shipping_volume_teu, cargo_volume_ton, fleet_vessels, fleet_capacity_dwt, fleet_capacity_teu, fuel_expense, warehouse_area_m2, source.
- Sources: dataset, record_key, field_name, source_url, source_page, access_date, original_value, original_unit, transformation, note.
- Ratio_Results: company_id, year, industry_icb_l3, metric, value, unit, industry_median, industry_q1, industry_q3, peer_count, peer_set_id, gap, status, warning, source.
- Industry_Benchmark: year, industry_icb_l3, metric, peer_set_id, unit, industry_median, industry_q1, industry_q3, peer_count, status, warning, source.
- Field_Dictionary: sheet, group, field, label_vi, data_type, unit, level, source, definition.
- Formula_Index: group, metric, name_vi_en, formula, unit, meaning, condition, example_simulated, reference.

Đối với mẫu cố định chưa xác minh đủ ICB, cho phép khóa ICB trống tạm thời trong benchmark theo industry_benchmark.md; không tự gán mã, giữ mã đã xác minh của từng bản ghi. Quy tắc peer_count: 0 không thống kê; 1–2 chỉ median và gap hợp lệ, Q1/Q3 trống; 3–4 đủ thống kê kèm cảnh báo cỡ mẫu; từ 5 trở lên đủ thống kê. Không đổi status ok của chỉ tiêu hợp lệ chỉ vì thiếu benchmark. Bảng tháng giữ riêng dữ liệu CAPM, không nhét alpha/beta vào 63 công thức chuẩn hoặc tự thêm cột Ratio_Results; kết quả mô hình xuất riêng theo regression_guidelines.md.

### 12.2. Tài liệu tham chiếu
- [financial_formulas.md](financial_formulas.md): chỉ tiêu, công thức và đơn vị.
- [ratio_interpretation.md](ratio_interpretation.md): phương pháp diễn giải.
- [regression_guidelines.md](regression_guidelines.md): mô hình, biến và kiểm định.
- [industry_specific_ratios.md](industry_specific_ratios.md): phát triển các chỉ tiêu đặc thù nếu có dữ liệu phù hợp.
- `scripts/validate_data.py` và `scripts/financial_ratios.py` sẽ triển khai theo schema này; tài liệu hiện tại không khẳng định các script đã hoàn thiện.
- Nguồn phương pháp học phần: IS61A — Hướng dẫn làm bài, yêu cầu dữ liệu 2021–2025 và CAPM/panel; bài giảng Phân tích dữ liệu TCDN W7+8+9 (phần tích hợp dữ liệu, kiểm soát chất lượng, ratio, DuPont, benchmarking); FinTech AI Session 1 và dữ liệu thực hành Lumen Electronics.
- [FTSE Russell – Industry Classification Benchmark, Ground Rules v5.2, 11/2026](https://www.lseg.com/content/dam/ftse-russell/en_us/documents/ground-rules/icb-ground-rules.pdf), trang 23: mã Sector 502060 Industrial Transportation.
- [Stockbiz – Industrial Transportation](https://stockbiz.vn/en/markets/sectors/industrial-transportation): đối chiếu phân ngành 502060 và danh sách doanh nghiệp; [Stockbiz – hệ phân ngành cũ](https://web.stockbiz.vn/Industries.aspx?Code=2770&view=4): mã 2770 Vận tải, kho bãi. Ngày đối chiếu 15/12/2026.

**Lưu ý triển khai:** Khi nhóm bổ sung trường mới, sửa từ điển và mẫu nhập đồng bộ, ghi thay đổi schema, đối chiếu script và bổ sung trường hợp kiểm thử; không sửa ý nghĩa tên biến hiện có mà không theo dõi phiên bản.
