# Phân tích khả năng thanh toán (Liquidity Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics  
**Doanh nghiệp:** `GMD`, `VSC`, `TMS`, `PVT`, `HAH`  
**Giai đoạn phân tích:** 2021–2025  
**Phiên bản:** 1.1  
**Vai trò:** Tài liệu hướng dẫn phân tích nhóm chỉ tiêu khả năng thanh toán ngắn hạn trong Skill.

---

## 1. Mục đích và phạm vi phân tích

Tài liệu này quy định phương pháp tính toán, kiểm tra, diễn giải và so sánh bốn chỉ tiêu khả năng thanh toán ngắn hạn của các doanh nghiệp thuộc ngành vận tải, cảng biển và logistics.

Các mục tiêu chính:

1. Đánh giá khả năng sử dụng tài sản ngắn hạn để đáp ứng các nghĩa vụ nợ ngắn hạn của doanh nghiệp.
2. Phân tích xu hướng biến động thanh khoản trong giai đoạn 2021–2025, gắn với những thay đổi của ngành logistics Việt Nam.
3. Đánh giá chất lượng tài sản ngắn hạn, đặc biệt là mức độ phụ thuộc vào hàng tồn kho, khoản phải thu và các tài sản có tính thanh khoản thấp.
4. Đối chiếu khả năng thanh toán trên sổ sách với dòng tiền thực tế từ hoạt động kinh doanh (`CFO`).
5. So sánh khả năng thanh toán giữa năm doanh nghiệp trong mẫu nghiên cứu và xác định vị thế tương đối của từng doanh nghiệp.
6. Đề xuất giải pháp quản trị tiền mặt, thu hồi công nợ và kiểm soát cơ cấu nợ ngắn hạn dựa trên bằng chứng tài chính.

**Lưu ý về dữ liệu:** Tài liệu này chỉ quy định phương pháp phân tích và kiểm thử bằng dữ liệu giả định. Mọi ví dụ số học trong tài liệu đều là số liệu mô phỏng, không phải số liệu thực tế của `GMD`, `VSC`, `TMS`, `PVT` hoặc `HAH`. Không được đưa dữ liệu mô phỏng vào mẫu so sánh doanh nghiệp thực tế.

---

## 2. Hệ thống chỉ tiêu khả năng thanh toán

Nhóm khả năng thanh toán bao gồm đúng bốn mã chỉ tiêu, thống nhất với `financial_formulas.md`.

| STT | Mã chỉ tiêu | Tên tiếng Việt | Tên tiếng Anh | Đơn vị |
|---|---|---|---|---|
| 1 | `current_ratio` | Hệ số thanh toán hiện hành | Current Ratio | `times` |
| 2 | `quick_ratio` | Hệ số thanh toán nhanh | Quick Ratio | `times` |
| 3 | `cash_ratio` | Hệ số thanh toán bằng tiền | Cash Ratio | `times` |
| 4 | `working_capital` | Vốn lưu động ròng | Net Working Capital | `money` |

Các mã chỉ tiêu phải được giữ nguyên chính xác, phân biệt chữ hoa và chữ thường, nhằm bảo đảm đồng bộ giữa tài liệu, dữ liệu đầu vào, Excel và chương trình Python.

---

## 3. Dữ liệu đầu vào và nguyên tắc chuẩn hóa

### 3.1. Danh mục biến đầu vào

Toàn bộ biến đầu vào phải tuân thủ quy ước đặt tên trong `data_dictionary.md`, sử dụng chữ thường và định dạng `snake_case`.

| Tên biến | Ý nghĩa | Nguồn dữ liệu | Vai trò |
|---|---|---|---|
| `current_assets` | Tổng tài sản ngắn hạn cuối kỳ | BCĐKT | Tử số của `current_ratio`, `quick_ratio`; thành phần dương của `working_capital` |
| `current_liabilities` | Tổng nợ ngắn hạn cuối kỳ | BCĐKT | Mẫu số của ba hệ số thanh toán; thành phần trừ của `working_capital` |
| `inventory_end` | Hàng tồn kho cuối kỳ | BCĐKT | Khoản mục loại trừ khi tính `quick_ratio` |
| `cash` | Tiền và các khoản tương đương tiền cuối kỳ | BCĐKT | Tử số của `cash_ratio` |
| `operating_cash_flow` | Lưu chuyển tiền thuần từ hoạt động kinh doanh | LCTT | Đánh giá chất lượng thanh khoản |
| `receivables_end` | Các khoản phải thu ngắn hạn cuối kỳ | BCĐKT | Đánh giá chất lượng tài sản ngắn hạn |
| `short_term_debt` | Vay và nợ thuê tài chính ngắn hạn | BCĐKT và thuyết minh | Đánh giá áp lực nợ vay đến hạn |

### 3.2. Quy tắc chuẩn hóa

**1. Sử dụng số dư cuối kỳ**

Bốn chỉ tiêu thanh khoản phản ánh trạng thái tài chính tại một thời điểm. Vì vậy, phải sử dụng số dư tại ngày kết thúc kỳ kế toán.

Không sử dụng số bình quân đầu kỳ và cuối kỳ để thay thế số dư cuối kỳ trong các công thức này.

Không cộng dồn số dư giữa các quý để xác định số dư cuối năm.

**2. Phạm vi báo cáo tài chính**

Ưu tiên sử dụng báo cáo tài chính hợp nhất năm đã kiểm toán:

- `statement_scope = consolidated`
- `audited = true`

Nếu không có báo cáo hợp nhất, có thể sử dụng báo cáo riêng lẻ nhưng phải ghi rõ:

- Phạm vi báo cáo: `separate`.
- Tình trạng kiểm toán.
- Lý do sử dụng báo cáo riêng lẻ.

Không ghép số liệu báo cáo hợp nhất và báo cáo riêng lẻ trong cùng một phép tính hoặc bảng so sánh.

**3. Tiền tệ và đơn vị**

Tất cả số liệu tiền tệ phải được quy đổi về cùng đơn vị chuẩn trước khi tính toán.

Nguyên tắc:

`Giá trị chuẩn = Giá trị gốc × Hệ số quy đổi đơn vị`

Chỉ thực hiện quy đổi một lần.

Ba hệ số thanh toán được lưu dưới dạng số thực với đơn vị `times`, giữ độ chính xác trong tính toán và hiển thị tối đa hai chữ số thập phân.

`working_capital` được lưu theo đơn vị tiền tệ chuẩn (`money`), giữ nguyên dấu âm nếu giá trị tài sản ngắn hạn nhỏ hơn nợ ngắn hạn.

**4. Kiểm tra thuyết minh báo cáo tài chính**

Trước khi đưa ra nhận định, cần kiểm tra:

- Tiền bị hạn chế sử dụng, tiền ký quỹ và tiền phong tỏa.
- Chất lượng khoản phải thu và dự phòng phải thu khó đòi.
- Các khoản vay và nợ thuê tài chính ngắn hạn.
- Nợ dài hạn đến hạn trả trong 12 tháng tiếp theo.
- Các nghĩa vụ thanh toán ngắn hạn có giá trị lớn.

---

## 4. Công thức và phương pháp tính toán

### 4.1. Bảng tổng hợp công thức

| Mã chỉ tiêu | Công thức chuẩn | Đơn vị | Ý nghĩa |
|---|---|---|---|
| `current_ratio` | `current_assets / current_liabilities` | `times` | Khả năng bao phủ nợ ngắn hạn bằng tổng tài sản ngắn hạn |
| `quick_ratio` | `(current_assets - inventory_end) / current_liabilities` | `times` | Khả năng thanh toán sau khi loại trừ hàng tồn kho |
| `cash_ratio` | `cash / current_liabilities` | `times` | Khả năng thanh toán trực tiếp bằng tiền |
| `working_capital` | `current_assets - current_liabilities` | `money` | Phần chênh lệch giữa tài sản ngắn hạn và nợ ngắn hạn |

### 4.2. Hệ số thanh toán hiện hành (`current_ratio`)

**Định nghĩa:**

Cho biết mỗi đồng nợ ngắn hạn được bảo đảm bởi bao nhiêu đồng tài sản ngắn hạn.

**Công thức:**

`current_ratio = current_assets / current_liabilities`

**Ví dụ giả định:**

- Tài sản ngắn hạn: 550 tỷ VND.
- Nợ ngắn hạn: 400 tỷ VND.

`current_ratio = 550 / 400 = 1.375 lần`

Kết quả hiển thị: **1,38 lần**.

**Phương pháp diễn giải:**

- `current_ratio > 1`: Tài sản ngắn hạn lớn hơn nợ ngắn hạn tại ngày báo cáo.
- `current_ratio = 1`: Tài sản ngắn hạn bằng nợ ngắn hạn.
- `current_ratio < 1`: Tài sản ngắn hạn không đủ bao phủ toàn bộ nợ ngắn hạn trên sổ sách.

Tuy nhiên, không được kết luận doanh nghiệp mất khả năng thanh toán chỉ vì hệ số nhỏ hơn 1.

Cần xem xét thêm khả năng thu hồi công nợ, tính thanh khoản của tài sản, dòng tiền kinh doanh và lịch thanh toán các khoản vay.

Đối với doanh nghiệp vận tải và cảng biển, cần đặc biệt chú ý đến chi phí nhiên liệu, tiền thuê tàu, nghĩa vụ thanh toán nhà cung cấp và nợ vay dài hạn đến hạn trả.

**Điều kiện áp dụng:**

- Yêu cầu `current_assets` và `current_liabilities` hợp lệ.
- Nếu `current_liabilities = 0`: trả về `N/A`, trạng thái `zero_denominator`.
- Nếu `current_liabilities < 0`: trả về `N/A`, trạng thái `invalid_denominator`.

### 4.3. Hệ số thanh toán nhanh (`quick_ratio`)

**Định nghĩa:**

Phản ánh khả năng thanh toán nợ ngắn hạn bằng tài sản ngắn hạn sau khi loại trừ hàng tồn kho.

**Công thức:**

`quick_ratio = (current_assets - inventory_end) / current_liabilities`

**Ví dụ giả định:**

- Tài sản ngắn hạn: 550 tỷ VND.
- Hàng tồn kho: 110 tỷ VND.
- Nợ ngắn hạn: 400 tỷ VND.

`quick_ratio = (550 - 110) / 400 = 1.10 lần`

**Phương pháp diễn giải:**

Theo quy ước của Skill, đây là chỉ tiêu thanh toán nhanh theo phương pháp loại trừ hàng tồn kho.

Cần lưu ý rằng phần tài sản còn lại sau khi loại trừ hàng tồn kho vẫn có thể chứa:

- Khoản phải thu khó đòi.
- Chi phí trả trước ngắn hạn.
- Thuế GTGT được khấu trừ.
- Các tài sản ngắn hạn chưa thể chuyển đổi nhanh thành tiền.

Vì vậy, `quick_ratio` không đồng nghĩa với lượng tài sản có thể chuyển đổi ngay thành tiền.

Đối với ngành vận tải và logistics, hàng tồn kho có thể bao gồm nhiên liệu, dầu mỡ, vật tư và phụ tùng sửa chữa tàu hoặc thiết bị cảng. Cần xem xét khả năng sử dụng và chuyển đổi các khoản mục này thành tiền.

Khoảng cách giữa `current_ratio` và `quick_ratio` phản ánh mức độ phụ thuộc vào hàng tồn kho:

`current_ratio - quick_ratio = inventory_end / current_liabilities`

Khoảng cách càng lớn cho thấy hàng tồn kho chiếm tỷ trọng càng đáng kể so với nợ ngắn hạn.

**Điều kiện áp dụng:**

- `current_liabilities > 0`.
- `inventory_end >= 0`.
- `inventory_end <= current_assets`.
- Phải có đầy đủ dữ liệu `inventory_end`.

Nếu thiếu `inventory_end`, trả về `N/A`, trạng thái `missing_input`. Không tự động thay thế giá trị thiếu bằng 0.

Nếu doanh nghiệp không có hàng tồn kho và số dư bằng 0 được xác nhận từ báo cáo tài chính, `quick_ratio = current_ratio`.

### 4.4. Hệ số thanh toán bằng tiền (`cash_ratio`)

**Định nghĩa:**

Đo lường khả năng thanh toán nợ ngắn hạn trực tiếp bằng tiền và các khoản tương đương tiền hiện có.

**Công thức:**

`cash_ratio = cash / current_liabilities`

**Ví dụ giả định:**

- Tiền và tương đương tiền: 150 tỷ VND.
- Nợ ngắn hạn: 400 tỷ VND.

`cash_ratio = 150 / 400 = 0.375 lần`

Kết quả hiển thị: **0,38 lần**.

**Phương pháp diễn giải:**

Đây là chỉ tiêu có yêu cầu khắt khe nhất trong ba hệ số thanh toán.

- `cash_ratio` cao cho thấy doanh nghiệp có lượng tiền sẵn có tương đối lớn so với nợ ngắn hạn.
- `cash_ratio` thấp cho thấy doanh nghiệp phụ thuộc nhiều hơn vào việc thu hồi công nợ, luân chuyển tài sản hoặc huy động nguồn vốn khác để thanh toán.

Tuy nhiên, hệ số thấp không mặc nhiên đồng nghĩa với rủi ro mất khả năng thanh toán.

Cần kiểm tra:

- Dòng tiền thuần từ hoạt động kinh doanh (`operating_cash_flow`).
- Khả năng thu hồi công nợ.
- Các hạn mức tín dụng còn khả dụng.
- Lịch trả nợ vay.
- Kế hoạch đầu tư và giải ngân vốn.

Ngược lại, hệ số quá cao trong nhiều kỳ có thể phản ánh lượng tiền nhàn rỗi chưa được sử dụng hiệu quả hoặc doanh nghiệp đang tích lũy tiền để thực hiện các dự án đầu tư lớn.

**Lưu ý:**

Không tự động cộng các khoản đầu tư tài chính ngắn hạn vào tử số. Cần căn cứ vào định nghĩa chuẩn của Skill và phân loại khoản mục trên báo cáo tài chính.

Đặc biệt phải kiểm tra tiền bị hạn chế sử dụng.

**Điều kiện áp dụng:**

- `current_liabilities > 0`.
- `cash >= 0`.
- Phải có đầy đủ dữ liệu `cash`.

### 4.5. Vốn lưu động ròng (`working_capital`)

**Định nghĩa:**

Phản ánh phần chênh lệch tuyệt đối giữa tài sản ngắn hạn và nợ ngắn hạn tại thời điểm kết thúc kỳ kế toán.

**Công thức:**

`working_capital = current_assets - current_liabilities`

**Ví dụ giả định:**

- Tài sản ngắn hạn: 550 tỷ VND.
- Nợ ngắn hạn: 400 tỷ VND.

`working_capital = 550 - 400 = 150 tỷ VND`

**Phương pháp diễn giải:**

- `working_capital > 0`: Tài sản ngắn hạn lớn hơn nợ ngắn hạn, tạo vùng đệm thanh khoản.
- `working_capital = 0`: Tài sản ngắn hạn bằng nợ ngắn hạn.
- `working_capital < 0`: Nợ ngắn hạn lớn hơn tài sản ngắn hạn, cần đánh giá nguy cơ mất cân đối nguồn vốn.

Vốn lưu động ròng dương không mặc nhiên đồng nghĩa với quản trị tài chính tốt. Doanh nghiệp vẫn có thể gặp khó khăn nếu vốn bị ứ đọng trong khoản phải thu khó thu hoặc hàng tồn kho chậm luân chuyển.

Vốn lưu động ròng âm cũng không mặc nhiên đồng nghĩa với doanh nghiệp mất khả năng thanh toán. Cần xem xét đặc điểm mô hình kinh doanh, chu kỳ thu tiền, điều khoản thanh toán và dòng tiền hoạt động.

**Lưu ý:**

Không đánh đồng `working_capital` với vốn lưu động hoạt động thuần hoặc chu kỳ chuyển đổi tiền mặt (`CCC`). Các chỉ tiêu này được phân tích riêng trong `working_capital.md`.

**Điều kiện áp dụng:**

- Phải có đầy đủ `current_assets` và `current_liabilities`.
- Không yêu cầu `current_liabilities > 0`.
- Nếu `current_liabilities = 0`, vẫn tính bình thường.
- Giữ nguyên giá trị âm nếu tài sản ngắn hạn nhỏ hơn nợ ngắn hạn.

---

## 5. Ví dụ tính toán và kiểm chứng công thức

### 5.1. Bộ dữ liệu giả định

Mã kiểm thử: `SIM_LIQ_FULL`  
Năm: 2025  
Đơn vị: tỷ VND.

| Biến | Giá trị giả định |
|---|---:|
| `current_assets` | 550 |
| `current_liabilities` | 400 |
| `inventory_end` | 110 |
| `cash` | 150 |

### 5.2. Kết quả tính toán

| Mã chỉ tiêu | Phép tính | Giá trị chưa làm tròn | Kết quả hiển thị |
|---|---|---:|---:|
| `current_ratio` | 550 / 400 | 1.375 | 1,38 lần |
| `quick_ratio` | (550 - 110) / 400 | 1.100 | 1,10 lần |
| `cash_ratio` | 150 / 400 | 0.375 | 0,38 lần |
| `working_capital` | 550 - 400 | 150 tỷ VND | 150,00 tỷ VND |

### 5.3. Kiểm tra chéo công thức

**Kiểm tra 1:**

`current_ratio >= quick_ratio >= cash_ratio`

`1.375 >= 1.100 >= 0.375`

Kết quả: Thỏa mãn.

**Kiểm tra 2:**

`current_ratio - quick_ratio = inventory_end / current_liabilities`

`1.375 - 1.100 = 110 / 400`

`0.275 = 0.275`

Kết quả: Khớp chính xác.

**Kiểm tra 3:**

`working_capital = current_liabilities * (current_ratio - 1)`

`400 * (1.375 - 1) = 150`

Kết quả: Khớp chính xác.

**Cảnh báo:** Toàn bộ dữ liệu trong ví dụ này chỉ phục vụ kiểm thử công thức và chương trình Python. Không được sử dụng trong mẫu so sánh doanh nghiệp thực tế.

---

## 6. Phương pháp diễn giải khả năng thanh toán

### 6.1. Khung lập luận WHAT – WHY – SO WHAT – WHAT NEXT

Mọi nhận định về khả năng thanh toán cần tuân thủ bốn bước:

**Bước 1 – WHAT: Điều gì đang xảy ra?**

- Nêu giá trị chỉ tiêu của doanh nghiệp.
- So sánh với năm trước.
- Xác định mức tăng hoặc giảm.
- Đối chiếu với trung vị mẫu so sánh.

**Bước 2 – WHY: Vì sao xảy ra biến động?**

Phân tích nguyên nhân từ sự thay đổi của tử số và mẫu số.

Ví dụ:

- Tài sản ngắn hạn tăng do tiền hoặc khoản phải thu tăng.
- Nợ ngắn hạn tăng do vay nợ hoặc các khoản phải trả tăng.
- Hàng tồn kho tăng làm khoảng cách giữa hệ số hiện hành và hệ số nhanh mở rộng.

Không được khẳng định nguyên nhân nếu chưa có dữ liệu xác minh.

**Bước 3 – SO WHAT: Biến động có ý nghĩa gì?**

Đánh giá tác động đối với:

- Khả năng thanh toán các nghĩa vụ đến hạn.
- Mức độ an toàn tài chính ngắn hạn.
- Chất lượng tài sản ngắn hạn.
- Sự phụ thuộc vào nguồn vốn bên ngoài.
- Khả năng duy trì hoạt động kinh doanh.

**Bước 4 – WHAT NEXT: Cần kiểm tra hoặc hành động gì tiếp theo?**

Đề xuất giải pháp phù hợp với nguyên nhân đã xác định, chẳng hạn:

- Tăng tốc thu hồi công nợ.
- Kiểm soát chi phí và dòng tiền.
- Hạn chế sử dụng nợ ngắn hạn để tài trợ đầu tư dài hạn.
- Cơ cấu lại kỳ hạn vay.
- Duy trì lượng tiền dự phòng hợp lý.

### 6.2. Nguyên tắc diễn giải

Không kết luận máy móc theo ngưỡng chuẩn.

Ví dụ:

- Không mặc định `current_ratio < 1` đồng nghĩa với mất khả năng thanh toán.
- Không mặc định `current_ratio > 2` đồng nghĩa với tình hình tài chính rất tốt.
- Không mặc định `cash_ratio` thấp đồng nghĩa với doanh nghiệp thiếu tiền.
- Không mặc định `working_capital` lớn hơn là tốt hơn.

Mọi kết luận cần được kiểm chứng bằng:

1. Bảng cân đối kế toán.
2. Báo cáo lưu chuyển tiền tệ.
3. Thuyết minh báo cáo tài chính.
4. Báo cáo thường niên.
5. Cấu trúc và kỳ hạn các khoản nợ.

Nếu không có đủ bằng chứng, phải nêu rõ hạn chế dữ liệu.

### 6.3. Liên hệ với bối cảnh logistics Việt Nam 2021–2025

Khi phân tích xu hướng thanh khoản, cần đặt kết quả trong bối cảnh phát triển ngành logistics Việt Nam.

| Năm | Chủ đề trọng tâm | Tác động cần xem xét đối với thanh khoản |
|---|---|---|
| 2021 | Phát triển nhân lực logistics | Chi phí nhân sự, đào tạo nhân lực chuyên môn và thuyền viên có thể làm tăng áp lực chi phí ngắn hạn. |
| 2022 | Logistics xanh | Đầu tư phương tiện, thiết bị thân thiện môi trường và chuyển đổi nhiên liệu có thể làm tăng nhu cầu vốn. |
| 2023 | Chuyển đổi số trong logistics | E-Port, e-DO, WMS và TMS có thể hỗ trợ rút ngắn thời gian xử lý chứng từ và thu hồi công nợ. |
| 2024 | Khu thương mại tự do (FTZ) | Mở rộng dịch vụ trung chuyển, kho ngoại quan và logistics giá trị gia tăng có thể làm thay đổi nhu cầu vốn lưu động. |
| 2025 | Logistics thông minh | Tự động hóa, AI và công nghệ cảng thông minh có thể tạo áp lực đầu tư và yêu cầu kiểm soát nguồn tài trợ dài hạn. |

**Nguyên tắc sử dụng bối cảnh ngành:**

- Chỉ sử dụng bối cảnh ngành để hình thành giả thuyết giải thích.
- Không tự động quy kết biến động tài chính của doanh nghiệp là kết quả trực tiếp của một xu hướng ngành.
- Phải có bằng chứng từ báo cáo thường niên, báo cáo tài chính hoặc tài liệu doanh nghiệp trước khi đưa ra kết luận.
- Không bổ sung số liệu thị trường hoặc số liệu doanh nghiệp nếu chưa có nguồn xác minh.

### 6.4. Rà soát nguyên nhân theo từng chỉ tiêu

| Chỉ tiêu | Khi tăng | Khi giảm | Dữ liệu cần kiểm tra |
|---|---|---|---|
| `current_ratio` | Tiền, phải thu hoặc tồn kho tăng; nợ ngắn hạn giảm; cơ cấu lại nợ. | Tài sản ngắn hạn giảm; nợ ngắn hạn tăng; vay dài hạn đến hạn trả. | BCĐKT, thuyết minh vay nợ, CFO, CFI. |
| `quick_ratio` | Tiền và phải thu tăng; tồn kho giảm; nợ ngắn hạn giảm. | Tiền và phải thu giảm; phải thu khó đòi tăng; nợ ngắn hạn tăng. | Phải thu khách hàng, dự phòng nợ khó đòi, DSO. |
| `cash_ratio` | CFO tăng; thu hồi công nợ tốt; nhận vốn hoặc vay nhưng chưa giải ngân. | CFO âm; đầu tư tài sản; trả nợ gốc; chi cổ tức tiền mặt. | CFO, CFI, CFF, thuyết minh tiền bị hạn chế sử dụng. |
| `working_capital` | Tài sản ngắn hạn tăng nhanh hơn nợ ngắn hạn. | Nợ ngắn hạn tăng nhanh hơn tài sản ngắn hạn. | BCĐKT, CCC, doanh thu, cấu trúc kỳ hạn nợ. |

Đối với `working_capital`, cần kết hợp tỷ lệ:

`working_capital / revenue`

để hỗ trợ so sánh giữa doanh nghiệp có quy mô khác nhau.

---

## 7. Phương pháp so sánh trung vị (Benchmarking)

### 7.1. Phân biệt trung vị mẫu so sánh và trung vị toàn ngành

**Trung vị mẫu so sánh:**

Được tính từ năm doanh nghiệp thuộc mẫu nghiên cứu:

- `GMD`
- `VSC`
- `TMS`
- `PVT`
- `HAH`

Khi chỉ sử dụng năm doanh nghiệp này, bắt buộc gọi là **trung vị mẫu so sánh**, không gọi là trung vị toàn ngành.

**Trung vị toàn ngành:**

Chỉ được sử dụng khi đã xác định đầy đủ tập doanh nghiệp niêm yết thuộc cùng mã phân ngành ICB L3 và có dữ liệu phù hợp.

Không tự gán mã ICB hoặc trộn các phiên bản phân ngành khác nhau.

Mỗi lần tính benchmark phải ghi rõ:

- `peer_set_id`
- Danh sách doanh nghiệp trong mẫu.
- `peer_count`
- Phạm vi báo cáo tài chính.
- Có hoặc không bao gồm doanh nghiệp mục tiêu trong mẫu.
- Năm phân tích.
- Đơn vị tính.

### 7.2. Quy trình tính toán

**Bước 1: Chuẩn hóa dữ liệu**

Các doanh nghiệp phải có:

- Cùng định nghĩa chỉ tiêu.
- Cùng năm báo cáo.
- Cùng phạm vi BCTC.
- Cùng đơn vị tiền tệ.
- Cùng phương pháp tính.

**Bước 2: Lọc dữ liệu hợp lệ**

Chỉ sử dụng các quan sát thỏa mãn:

- Giá trị hữu hạn.
- `status = ok`.
- Không phải dữ liệu mô phỏng.
- Không thuộc trường hợp `N/A`.

Loại bỏ các trạng thái:

- `missing_input`
- `zero_denominator`
- `invalid_denominator`
- `invalid_input`
- `not_comparable`

Không thay thế dữ liệu thiếu bằng 0.

**Bước 3: Tính trung vị và tứ phân vị**

| Công cụ | Trung vị | Q1 | Q3 |
|---|---|---|---|
| Excel | `MEDIAN()` | `QUARTILE.INC(range,1)` | `QUARTILE.INC(range,3)` |
| Python Pandas | `median()` | `quantile(0.25, interpolation="linear")` | `quantile(0.75, interpolation="linear")` |

Tất cả thống kê phải được tính trên giá trị chưa làm tròn.

**Bước 4: Tính chênh lệch so với trung vị**

`gap = value - industry_median`

Đối với ba hệ số thanh toán, `gap` được biểu diễn bằng đơn vị lần.

Ví dụ:

`1.50 - 1.30 = +0.20 lần`

Không diễn giải là 20 điểm phần trăm.

Đối với `working_capital`, chênh lệch được biểu diễn bằng đơn vị tiền tệ chuẩn.

Không mặc định vốn lưu động lớn hơn đồng nghĩa với hiệu quả tài chính tốt hơn.

**Bước 5: Đánh giá vị thế doanh nghiệp**

Phân tích cần đặt trong đặc thù mô hình kinh doanh:

- `GMD`, `VSC`: Doanh nghiệp khai thác cảng.
- `PVT`, `HAH`: Doanh nghiệp vận tải biển.
- `TMS`: Doanh nghiệp giao nhận và logistics.

Các mô hình kinh doanh có chu kỳ thu tiền, cơ cấu tài sản và nhu cầu vốn lưu động khác nhau.

Do đó, trung vị của mẫu năm doanh nghiệp chỉ mang tính tham chiếu, không đại diện tuyệt đối cho toàn ngành.

### 7.3. Ví dụ minh họa tính trung vị

Giả sử hệ số `current_ratio` năm 2025 của năm doanh nghiệp có các giá trị giả định:

| Doanh nghiệp | Current Ratio |
|---|---:|
| GMD | 1.50 |
| VSC | 1.10 |
| TMS | 1.30 |
| PVT | 0.90 |
| HAH | 1.70 |

Sắp xếp tăng dần:

`0.90; 1.10; 1.30; 1.50; 1.70`

Kết quả:

- Trung vị mẫu so sánh: `1.30` lần.
- Q1: `1.10` lần.
- Q3: `1.50` lần.
- `peer_count = 5`.

Đối với GMD giả định:

`gap = 1.50 - 1.30 = +0.20 lần`

Như vậy, GMD có hệ số thanh toán hiện hành cao hơn trung vị mẫu so sánh 0,20 lần.

**Lưu ý:** Đây chỉ là ví dụ mô phỏng, không phải số liệu thực tế của các doanh nghiệp.

---

## 8. Xử lý ngoại lệ và kiểm soát chất lượng dữ liệu

### 8.1. Quy tắc xử lý ngoại lệ

| Tình huống | Kết quả xử lý | Status | Warning |
|---|---|---|---|
| `current_liabilities = 0` | Ba hệ số trả về N/A; `working_capital = current_assets` nếu đủ dữ liệu. | `zero_denominator` đối với ba hệ số; `ok` đối với working capital | Nợ ngắn hạn bằng 0. |
| `current_liabilities < 0` | Ba hệ số trả về N/A. | `invalid_denominator` | Kiểm tra số liệu nợ ngắn hạn. |
| Thiếu biến đầu vào | Chỉ tiêu phụ thuộc biến bị thiếu trả về N/A. | `missing_input` | Ghi rõ biến đầu vào bị thiếu. |
| `inventory_end = 0` hợp lệ | `quick_ratio = current_ratio`. | `ok` | Doanh nghiệp không có hàng tồn kho cuối kỳ. |
| `current_assets < 0` | Không tính các chỉ tiêu phụ thuộc dữ liệu bất thường. | `invalid_input` | Kiểm tra số liệu tài sản ngắn hạn. |
| `inventory_end < 0` | Không tính `quick_ratio`. | `invalid_input` | Kiểm tra dữ liệu hàng tồn kho. |
| `inventory_end > current_assets` | Không tính `quick_ratio`. | `invalid_input` | Kiểm tra ánh xạ dữ liệu. |
| `cash < 0` hoặc `cash > current_assets` | Không tính `cash_ratio`. | `invalid_input` | Kiểm tra dữ liệu tiền và tương đương tiền. |
| Khác phạm vi BCTC | Không so sánh trực tiếp. | `not_comparable` | Chuẩn hóa phạm vi báo cáo. |
| Khác ngày báo cáo hoặc đơn vị | Không so sánh trực tiếp. | `not_comparable` | Chuẩn hóa ngày và đơn vị. |
| Thiếu dữ liệu benchmark | Giữ nguyên kết quả chỉ tiêu; các trường benchmark để trống. | `ok` | Thiếu dữ liệu mẫu so sánh. |

### 8.2. Nguyên tắc xử lý dữ liệu thiếu

- Không tự động gán 0 cho dữ liệu bị thiếu.
- Không tự suy diễn giá trị từ các kỳ khác.
- Không thay thế dữ liệu không hợp lệ bằng giá trị trung bình ngành.
- Không đưa dữ liệu mô phỏng vào benchmark.
- Không xóa dấu âm của `working_capital`.
- Không tự ý điều chỉnh số liệu gốc trong báo cáo tài chính.

Nếu phát hiện dữ liệu bất thường, phải giữ lại giá trị nguồn, đánh dấu trạng thái và ghi rõ cảnh báo.

### 8.3. Kiểm tra chéo công thức

Trên dữ liệu hợp lệ và chưa làm tròn, cần kiểm tra:

**Kiểm tra 1:**

`current_ratio >= quick_ratio`

Điều kiện: `inventory_end >= 0` và `current_liabilities > 0`.

**Kiểm tra 2:**

`cash_ratio <= quick_ratio`

Điều kiện: Tiền và hàng tồn kho là các khoản mục tách biệt, không chồng lấn và dữ liệu hợp lệ.

**Kiểm tra 3:**

`abs((current_ratio - quick_ratio) - (inventory_end / current_liabilities)) <= 1e-10`

**Kiểm tra 4:**

`abs(working_capital - current_liabilities * (current_ratio - 1)) <= 1e-6`

Các kiểm tra này phải thực hiện trên giá trị chưa làm tròn.

### 8.4. Các ca kiểm thử bắt buộc

**Ca 1 – SIM_LIQ_FULL**

Đầu vào:

- `current_assets = 550`
- `current_liabilities = 400`
- `inventory_end = 110`
- `cash = 150`

Kết quả:

- `current_ratio = 1.375`
- `quick_ratio = 1.10`
- `cash_ratio = 0.375`
- `working_capital = 150`

**Ca 2 – Vốn lưu động âm**

Đầu vào:

- `current_assets = 300`
- `current_liabilities = 400`

Kết quả:

- `current_ratio = 0.75`
- `working_capital = -100`

**Ca 3 – Mẫu số bằng 0**

Đầu vào:

- `current_assets = 200`
- `current_liabilities = 0`

Kết quả:

- `current_ratio = N/A`
- `quick_ratio = N/A`
- `cash_ratio = N/A`
- `working_capital = 200`

**Ca 4 – Thiếu hàng tồn kho**

Có đầy đủ `current_assets`, `current_liabilities`, `cash` nhưng thiếu `inventory_end`.

Kết quả:

- `current_ratio`: Tính bình thường.
- `quick_ratio = N/A`, trạng thái `missing_input`.
- `cash_ratio`: Tính bình thường.
- `working_capital`: Tính bình thường.

---

## 9. Chuẩn hóa đầu ra Ratio_Results

Kết quả tính toán được lưu trong bảng `Ratio_Results`, tuân thủ schema quy định tại `data_dictionary.md`.

### 9.1. Quy tắc lưu trữ

Trường `value` phải lưu dưới dạng số thuần túy:

- Không chứa dấu phân cách hàng nghìn dạng chuỗi.
- Không chứa chữ "lần".
- Không chứa đơn vị tiền tệ trong giá trị.
- Không làm tròn trước khi tính toán benchmark.

Ba hệ số được lưu với đơn vị `times`.

`working_capital` được lưu với đơn vị `money`, theo đơn vị tiền tệ chuẩn.

### 9.2. Ví dụ đầu ra giả định

Mã doanh nghiệp mô phỏng: `SIM_LIQ_FULL`  
Năm: 2025  
Đơn vị tiền tệ chuẩn: VND.

| company_id | year | metric | value | unit | status | warning |
|---|---:|---|---:|---|---|---|
| SIM_LIQ_FULL | 2025 | current_ratio | 1.375 | times | ok | Thiếu dữ liệu benchmark |
| SIM_LIQ_FULL | 2025 | quick_ratio | 1.10 | times | ok | Thiếu dữ liệu benchmark |
| SIM_LIQ_FULL | 2025 | cash_ratio | 0.375 | times | ok | Thiếu dữ liệu benchmark |
| SIM_LIQ_FULL | 2025 | working_capital | 150000000000 | money | ok | Đơn vị chuẩn: VND; thiếu benchmark |

### 9.3. Các trường dữ liệu mở rộng

Bảng `Ratio_Results` cần hỗ trợ các trường:

| Trường | Ý nghĩa |
|---|---|
| `company_id` | Mã định danh doanh nghiệp |
| `year` | Năm báo cáo |
| `metric` | Mã chỉ tiêu |
| `value` | Giá trị tính toán |
| `unit` | Đơn vị lưu trữ |
| `status` | Trạng thái tính toán |
| `industry_icb_l3` | Mã phân ngành ICB L3 đã xác minh |
| `industry_median` | Trung vị mẫu so sánh hoặc trung vị toàn ngành theo phạm vi đã khai báo |
| `industry_q1` | Tứ phân vị thứ nhất |
| `industry_q3` | Tứ phân vị thứ ba |
| `peer_count` | Số doanh nghiệp hợp lệ trong mẫu |
| `peer_set_id` | Mã định danh mẫu so sánh |
| `gap` | Chênh lệch so với trung vị |
| `source` | Nguồn dữ liệu |
| `warning` | Cảnh báo và hạn chế dữ liệu |

Nếu thiếu đầu vào hoặc mẫu số không hợp lệ:

- Để trống `value`.
- Ghi đúng mã `status`.
- Giải thích nguyên nhân trong `warning`.

Nếu chỉ thiếu dữ liệu benchmark:

- Giữ nguyên `value`.
- Giữ `status = ok` nếu phép tính hợp lệ.
- Để trống các trường benchmark.
- Ghi rõ số lượng quan sát hợp lệ và nguyên nhân thiếu dữ liệu.

---

## 10. Yêu cầu trình bày kết quả phân tích

Khi viết báo cáo phân tích khả năng thanh toán, cần trình bày theo trình tự:

1. Bảng số liệu bốn chỉ tiêu của từng doanh nghiệp giai đoạn 2021–2025.
2. Phân tích xu hướng biến động của từng chỉ tiêu.
3. So sánh với trung vị mẫu so sánh.
4. Đánh giá chất lượng tài sản ngắn hạn.
5. Đối chiếu với dòng tiền từ hoạt động kinh doanh.
6. Phân tích nguyên nhân dựa trên BCTC và thuyết minh.
7. Đưa ra đánh giá tổng hợp về mức độ an toàn thanh khoản.
8. Đề xuất giải pháp quản trị phù hợp.

**Yêu cầu bắt buộc:**

- Mọi nhận định định lượng phải có số liệu làm căn cứ.
- Không đưa ra nguyên nhân khi chưa có bằng chứng.
- Phân biệt rõ dữ liệu thực tế và ví dụ mô phỏng.
- Không gọi trung vị của năm doanh nghiệp là trung vị toàn ngành.
- Không so sánh các doanh nghiệp sử dụng phạm vi báo cáo khác nhau.
- Không chỉ dựa vào một hệ số để kết luận về khả năng thanh toán.
- Phải kết hợp phân tích số dư tài sản, nợ ngắn hạn và dòng tiền.

---

## 11. Tài liệu tham khảo và liên kết trong Skill

### 11.1. Tài liệu học thuật

1. **Phân tích dữ liệu TCDN W7+8+9** – Học viện Ngân hàng, Bộ môn Công nghệ Tài chính.
2. **FinTech AI Session 1** và **Example Session 1** – Tài liệu minh họa phương pháp phân tích và trình bày dữ liệu tài chính.

### 11.2. Báo cáo Logistics Việt Nam

1. **Báo cáo Logistics Việt Nam 2021 – Phát triển nhân lực logistics**

   https://saigonnewport.com.vn/tin-tuc/pdf/tin-tuc-chuyen-nganh/bao-cao-logistics-viet-nam-2021.html

2. **Báo cáo Logistics Việt Nam 2022 – Logistics xanh**

   https://www.vinacontrol.com.vn/files/BanTinVinacontrol/Bao-cao-Logistics-Viet-Nam-2022.pdf

3. **Báo cáo Logistics Việt Nam 2023 – Chuyển đổi số trong logistics**

   https://logistics.gov.vn/bao-cao-logistics-viet-nam-2023/

4. **Báo cáo Logistics Việt Nam 2024 – Khu thương mại tự do**

   https://dangcongsan.vn/upload/2006988/20250627/a2e757931ca87e4cb14813341663b996Sach-Bao-cao-Logistics-2024-full-ngay-7-12.pdf

5. **Báo cáo Logistics Việt Nam 2025 – Logistics thông minh**

   https://cdn.hstatic.net/files/200001055703/file/bao_cao_logistics_viet_nam_2025.pdf

### 11.3. Tài liệu nội bộ trong Skill

| Tài liệu | Vai trò |
|---|---|
| `data_dictionary.md` | Quy định tên biến, cấu trúc dữ liệu và đơn vị |
| `financial_formulas.md` | Quy định công thức tài chính chuẩn |
| `working_capital.md` | Phân tích vốn lưu động và chu kỳ chuyển đổi tiền mặt |
| `cash_flow_analysis.md` | Phân tích dòng tiền hoạt động |
| `solvency_ratios.md` | Phân tích khả năng thanh toán dài hạn |
| `industry_benchmark.md` | Phương pháp so sánh và xây dựng benchmark |

---

## 12. Nguyên tắc cuối cùng khi thực thi Skill

Skill phải tuân thủ các nguyên tắc sau:

1. Sử dụng đúng bốn mã chỉ tiêu: `current_ratio`, `quick_ratio`, `cash_ratio`, `working_capital`.
2. Tuân thủ công thức tại `financial_formulas.md`.
3. Sử dụng số dư cuối kỳ trên BCTC cùng phạm vi và cùng ngày báo cáo.
4. Chuẩn hóa đơn vị trước khi tính toán.
5. Không tự điền dữ liệu thiếu bằng 0.
6. Không sử dụng dữ liệu mô phỏng trong phân tích doanh nghiệp thực tế.
7. Không đưa dữ liệu không hợp lệ vào benchmark.
8. Phân biệt trung vị mẫu so sánh và trung vị toàn ngành.
9. Phân tích kết hợp cả hệ số thanh khoản, chất lượng tài sản và dòng tiền.
10. Mọi nhận định phải có căn cứ từ dữ liệu hoặc phải nêu rõ đó là giả thuyết cần xác minh.

**Mục tiêu cuối cùng:** Đánh giá không chỉ doanh nghiệp có đủ tài sản ngắn hạn để trang trải nợ ngắn hạn hay không, mà còn xác định chất lượng tài sản, khả năng chuyển đổi thành tiền, áp lực thanh toán thực tế và mức độ an toàn tài chính trong hoạt động vận tải, cảng biển và logistics.
