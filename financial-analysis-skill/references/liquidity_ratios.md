# Phân tích khả năng thanh toán (Liquidity Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Phiên bản:** 1.2  
**Vai trò trong Skill:** [financial_formulas.md](financial_formulas.md) quy định công thức tính toán chuẩn; tài liệu này hướng dẫn Skill sử dụng kết quả 4 chỉ tiêu khả năng thanh toán ngắn hạn để đánh giá mức độ an toàn thanh khoản, đối chiếu với mẫu so sánh cùng ngành và đưa ra nhận định tài chính có căn cứ dữ liệu.

> **Lưu ý về dữ liệu:** Tài liệu này chỉ quy định phương pháp, công thức, khung diễn giải và kiểm thử bằng số liệu giả định/mô phỏng. Các ví dụ số học dưới đây **không phải** số liệu thực tế của `GMD`, `VSC`, `TMS`, `PVT` hoặc `HAH` và không được gộp vào mẫu ngành thật.

---

## 1. Mục tiêu phân tích khả năng thanh toán

1. Đánh giá năng lực của doanh nghiệp trong việc sử dụng tài sản ngắn hạn để đáp ứng các nghĩa vụ nợ ngắn hạn đến hạn thanh toán.
2. Theo dõi xu hướng biến động thanh khoản qua giai đoạn **2021–2025** — giai đoạn ngành logistics Việt Nam chịu tác động mạnh từ biến động giá cước, chi phí nhiên liệu, đứt gãy chuỗi cung ứng và áp lực đầu tư chuyển đổi (phát triển nhân lực, logistics xanh, chuyển đổi số, khu thương mại tự do và logistics thông minh).
3. Kiểm tra chất lượng tài sản ngắn hạn: khả năng thanh toán có phụ thuộc quá nhiều vào hàng tồn kho, khoản phải thu khách hàng hay các tài sản ngắn hạn kém thanh khoản khác không; đối chiếu khả năng thanh toán trên sổ sách với dòng tiền hoạt động thực tế (`CFO`).
4. So sánh vị thế thanh khoản với các doanh nghiệp cùng ngành, phân biệt rõ **trung vị mẫu so sánh** (5 doanh nghiệp của nhóm) với **trung vị toàn ngành** (cùng mã ICB L3).
5. Đề xuất các giải pháp quản trị tiền mặt, thu hồi công nợ và cơ cấu kỳ hạn nợ ngắn hạn có căn cứ từ dữ liệu.

---

## 2. Hệ thống 4 chỉ tiêu khả năng thanh toán chuẩn

Nhóm khả năng thanh toán gồm đúng **4 mã chỉ tiêu** thống nhất với [financial_formulas.md](financial_formulas.md). Giữ nguyên chính xác tên mã (phân biệt chữ hoa/chữ thường) và đơn vị lưu trữ để đồng bộ giữa tài liệu, Excel đầu ra (`Financials`, `Formula_Index`, `Ratio_Results`) và mã Python:

1. `current_ratio` — Hệ số thanh toán hiện hành (*Current Ratio*) — Đơn vị: `times` (lần)
2. `quick_ratio` — Hệ số thanh toán nhanh (*Quick Ratio*) — Đơn vị: `times` (lần)
3. `cash_ratio` — Hệ số thanh toán bằng tiền (*Cash Ratio*) — Đơn vị: `times` (lần)
4. `working_capital` — Vốn lưu động ròng (*Net Working Capital*) — Đơn vị: `money`

---

## 3. Dữ liệu đầu vào và yêu cầu chuẩn hóa

### 3.1. Danh mục biến đầu vào chuẩn

Toàn bộ tên biến tuân thủ [data_dictionary.md](data_dictionary.md) (chữ thường, `snake_case`), lấy từ Bảng cân đối kế toán và Báo cáo lưu chuyển tiền tệ tại cùng ngày kết thúc kỳ báo cáo:

| Tên biến chuẩn | Ý nghĩa | Nguồn BCTC | Vai trò trong nhóm thanh khoản |
|---|---|---|---|
| `current_assets` | Tổng tài sản ngắn hạn cuối kỳ | BCĐKT | Tử số của `current_ratio`, `quick_ratio`; thành phần dương của `working_capital` |
| `current_liabilities` | Tổng nợ ngắn hạn cuối kỳ | BCĐKT | Mẫu số của `current_ratio`, `quick_ratio`, `cash_ratio`; thành phần trừ của `working_capital` |
| `inventory_end` | Hàng tồn kho cuối kỳ (thuộc TSNH) | BCĐKT | Khoản mục loại trừ khỏi `current_assets` khi tính `quick_ratio` |
| `cash` | Tiền và các khoản tương đương tiền cuối kỳ | BCĐKT | Tử số của `cash_ratio` |
| `receivables_end` | Phải thu khách hàng cuối kỳ (cùng định nghĩa với `receivables_begin`; ghi rõ cách xử lý dự phòng theo quy định nguồn/thuyết minh) | BCĐKT / Thuyết minh | Biến bổ trợ đối chiếu chất lượng công nợ và tốc độ thu tiền |
| `operating_cash_flow`, `short_term_debt` | Lưu chuyển tiền thuần từ HĐKD, vay và nợ thuê tài chính ngắn hạn | LCTT / BCĐKT / Thuyết minh | Biến bổ trợ phục vụ diễn giải chất lượng thanh khoản và áp lực nợ vay đến hạn |

### 3.2. Quy tắc chuẩn hóa dữ liệu

- **Dùng số dư cuối kỳ (tại ngày lập BCĐKT):** Bốn chỉ tiêu thanh khoản phản ánh trạng thái tại một thời điểm, do đó sử dụng trực tiếp số dư cuối kỳ (`current_assets`, `current_liabilities`, `inventory_end`, `cash`), **không** dùng số bình quân đầu/cuối kỳ và **không** cộng dồn số dư giữa các quý để ra cuối năm.
- **Phạm vi BCTC:** Ưu tiên BCTC hợp nhất năm đã kiểm toán (`statement_scope = consolidated`, `audited = true`). Nếu không có BCTC hợp nhất, sử dụng BCTC riêng lẻ (`separate`) và ghi rõ phạm vi, lý do, tình trạng kiểm toán. Không ghép số liệu từ hai phạm vi khác nhau trong cùng phép tính hoặc bảng so sánh.
- **Tiền tệ và đơn vị (`currency`, `unit`):** Quy đổi toàn bộ số tiền về cùng đơn vị chuẩn (`giá trị gốc × unit` đúng một lần) trước khi tính toán. Ba hệ số thanh toán lưu dạng số thực (`times`), hiển thị làm tròn 2 chữ số thập phân; `working_capital` lưu theo đơn vị tiền chuẩn (`money`), giữ nguyên dấu âm nếu `current_assets < current_liabilities`.
- **Đối chiếu thuyết minh:** Khi diễn giải, cần kiểm tra thuyết minh về **tiền bị hạn chế sử dụng** (ký quỹ bảo lãnh, phong tỏa), chất lượng khoản phải thu khách hàng (`receivables_end`, dự phòng phải thu khó đòi) và lịch trả nợ vay dài hạn đến hạn trả.

---

## 4. Công thức, ý nghĩa và quy tắc áp dụng cho từng chỉ tiêu

### 4.1. Bảng tổng hợp công thức chuẩn

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu / hiển thị | Lưu ý đặc thù ngành vận tải, cảng biển, logistics |
|---|---|---|---|---|
| `current_ratio` | Hệ số thanh toán hiện hành | `current_assets / current_liabilities` | `times` (`1.375` → `1,38` lần) | Phản ánh mức bao phủ nợ ngắn hạn bằng toàn bộ TSNH; chịu tác động từ công nợ cước vận tải, chi phí nhiên liệu, thuê tàu và nợ vay mua tàu/cầu cảng đến hạn. |
| `quick_ratio` | Hệ số thanh toán nhanh | `(current_assets - inventory_end) / current_liabilities` | `times` (`1.10` → `1,10` lần) | Proxy rộng sau khi loại hàng tồn kho (nhiên liệu bunker, vật tư, phụ tùng sửa chữa tàu/cẩu); cần kiểm tra chất lượng khoản phải thu và chi phí trả trước ngắn hạn. |
| `cash_ratio` | Hệ số thanh toán bằng tiền | `cash / current_liabilities` | `times` (`0.375` → `0,38` lần) | Đo khả năng thanh toán tức thời bằng tiền và tương đương tiền; không tự cộng đầu tư tài chính ngắn hạn và cần kiểm tra thuyết minh tiền bị hạn chế sử dụng. |
| `working_capital` | Vốn lưu động ròng | `current_assets - current_liabilities` | `money` (`150` tỷ VND) | Cho biết phần thặng dư (hoặc thâm hụt) TSNH so với nợ ngắn hạn; chịu ảnh hưởng mạnh bởi chu kỳ đầu tư dự án cảng/đội tàu và điều khoản thanh toán với hãng tàu, chủ hàng. |

### 4.2. Đặc tả chi tiết từng chỉ tiêu

#### 1) `current_ratio` — Hệ số thanh toán hiện hành
- **Định nghĩa:** Tỷ số cho biết mỗi đồng nợ ngắn hạn của doanh nghiệp được đảm bảo bởi bao nhiêu đồng tài sản ngắn hạn tại ngày báo cáo.
- **Công thức:** `current_ratio = current_assets / current_liabilities`
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `550 / 400 = 1.375` (hiển thị `1,38` lần).
- **Phương pháp diễn giải:** Tỷ số lớn hơn `1,00` cho thấy tổng tài sản ngắn hạn vượt nợ ngắn hạn tại thời điểm khóa sổ, nhưng **không tự động đảm bảo** doanh nghiệp trả nợ đúng hạn nếu TSNH tập trung vào các khoản phải thu chậm luân chuyển. Với doanh nghiệp vận tải biển và cảng biển, cần đối chiếu áp lực chi phí nhiên liệu, thuê tàu định hạn, cổ tức phải trả và phần nợ vay dài hạn đến hạn trả trong 12 tháng tới.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `current_liabilities > 0`. Nếu `current_liabilities = 0` → `N/A` (`zero_denominator`); nếu `current_liabilities < 0` → `N/A` (`invalid_denominator`).

#### 2) `quick_ratio` — Hệ số thanh toán nhanh
- **Định nghĩa:** Tỷ số đo lường khả năng bao phủ nợ ngắn hạn bằng các tài sản ngắn hạn có tính thanh khoản cao hơn sau khi loại trừ hàng tồn kho.
- **Công thức:** `quick_ratio = (current_assets - inventory_end) / current_liabilities`
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `(550 - 110) / 400 = 1.10` (hiển thị `1,10` lần).
- **Phương pháp diễn giải:** Theo quy ước của Skill, đây là **proxy thanh toán nhanh rộng** (không trộn với công thức *acid-test* nghiêm ngặt), vì phần còn lại sau khi trừ tồn kho có thể vẫn bao gồm chi phí trả trước ngắn hạn, thuế GTGT được khấu trừ hoặc phải thu khó thu. Trong ngành logistics, hàng tồn kho thường gồm nhiên liệu tàu biển, dầu mỡ, vật tư phụ tùng cảng — không phải hàng hóa thương mại để bán lấy tiền ngay, nên khoảng cách `current_ratio - quick_ratio` phản ánh tỷ trọng tồn kho trên nợ ngắn hạn và cần kiểm tra biến động giá nhiên liệu.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `current_liabilities > 0`, `inventory_end >= 0` và `inventory_end <= current_assets`. Nếu doanh nghiệp dịch vụ logistics thuần không có tồn kho và công bố `inventory_end = 0` hợp lệ thì `quick_ratio = current_ratio`. Nếu thiếu `inventory_end` → trả về `N/A` (`missing_input`), không tự gán `0`.

#### 3) `cash_ratio` — Hệ số thanh toán bằng tiền
- **Định nghĩa:** Tỷ số phản ánh mức độ bao phủ trực tiếp nợ ngắn hạn bằng lượng tiền và các khoản tương đương tiền hiện có tại ngày báo cáo.
- **Công thức:** `cash_ratio = cash / current_liabilities`
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `150 / 400 = 0.375` (hiển thị `0,38` lần).
- **Phương pháp diễn giải:** Đây là thước đo thanh khoản khắt khe nhất. Tuy nhiên, `cash_ratio` thấp không mặc nhiên đồng nghĩa với rủi ro mất khả năng thanh toán nếu doanh nghiệp có dòng tiền kinh doanh (`operating_cash_flow`) ổn định, vòng quay thu tiền nhanh (`DSO` thấp) và các hạn mức tín dụng ngắn hạn dự phòng sẵn sàng. Ngược lại, `cash_ratio` rất cao kéo dài có thể phản ánh lượng tiền nhàn rỗi chưa được tối ưu hóa sinh lời hoặc doanh nghiệp đang tích lũy tiền cho kế hoạch giải ngân CAPEX lớn (đóng tàu, mở rộng bến cảng, đầu tư hệ thống cảng thông minh).
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `current_liabilities > 0` và `cash >= 0`. **Không** tự động cộng thêm đầu tư tài chính ngắn hạn (tiền gửi có kỳ hạn trên 3 tháng) vào tử số; cần đọc thuyết minh để kiểm tra khoản tiền bị hạn chế sử dụng.

#### 4) `working_capital` — Vốn lưu động ròng
- **Định nghĩa:** Chênh lệch tuyệt đối giữa tổng tài sản ngắn hạn và tổng nợ ngắn hạn tại thời điểm kết thúc kỳ kế toán.
- **Công thức:** `working_capital = current_assets - current_liabilities`
- **Đơn vị:** `money` (lưu theo đơn vị tiền chuẩn, ví dụ VND hoặc tỷ VND).
- **Ví dụ giả định:** `550 - 400 = 150` tỷ VND (hoặc `150.000.000.000` VND nếu chuẩn lưu là VND).
- **Phương pháp diễn giải:** `working_capital > 0` cho thấy một phần tài sản ngắn hạn được tài trợ bằng nguồn vốn dài hạn (vốn chủ sở hữu hoặc nợ dài hạn), tạo vùng đệm an toàn thanh khoản; tuy nhiên, vốn lưu động dương quá lớn cũng có thể phản ánh vốn bị ứ đọng ở hàng tồn kho hoặc khoản phải thu. Ngược lại, `working_capital < 0` hàm ý nợ ngắn hạn đang tài trợ cho một phần tài sản dài hạn — tín hiệu cần đánh giá kỹ cùng mô hình thu tiền, điều khoản thanh toán, kỳ hạn nợ và dòng tiền hoạt động. Lưu ý: không đánh đồng `working_capital` với vốn lưu động hoạt động thuần hay chu kỳ chuyển đổi tiền mặt (`CCC` tại [working_capital.md](working_capital.md)).
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu đủ `current_assets` và `current_liabilities` cùng ngày báo cáo (khi `current_liabilities >= 0`). Giữ nguyên giá trị âm nếu `0 <= current_assets < current_liabilities`; nếu `current_liabilities = 0` và `current_assets` hợp lệ thì `working_capital = current_assets`. Nếu `current_liabilities < 0` thì trả về `N/A` (`invalid_input` sau khi thống nhất mã trạng thái với `data_dictionary.md` và mã Python).

---

## 5. Ví dụ tính toán kiểm chứng

### 5.1. Bộ số liệu giả định (`SIM_LIQ_FULL`)

Sử dụng thống nhất bộ số liệu giả định từ [financial_formulas.md](financial_formulas.md) cho mã kiểm thử `SIM_LIQ_FULL`, năm 2025 (đơn vị: **tỷ VND**):
- `current_assets = 550`
- `current_liabilities = 400`
- `inventory_end = 110`
- `cash = 150`

### 5.2. Bảng kết quả tính toán 4 chỉ tiêu

| Mã chỉ tiêu | Phép tính | Giá trị lưu chưa làm tròn | Đơn vị lưu | Kết quả hiển thị |
|---|---|---:|---|---:|
| `current_ratio` | `550 / 400` | `1.375` | `times` | `1,38` lần |
| `quick_ratio` | `(550 - 110) / 400` | `1.100` | `times` | `1,10` lần |
| `cash_ratio` | `150 / 400` | `0.375` | `times` | `0,38` lần |
| `working_capital` | `550 - 400` | `150` (hoặc `150.000.000.000` VND) | `money` | `150,00` tỷ VND |

### 5.3. Đối chiếu chéo công thức trên bộ số liệu giả định

- `current_ratio >= quick_ratio >= cash_ratio`: `1.375 >= 1.100 >= 0.375` (thỏa mãn).
- `current_ratio - quick_ratio = inventory_end / current_liabilities`: `1.375 - 1.100 = 0.275 = 110 / 400` (khớp chính xác).
- `working_capital = current_liabilities × (current_ratio - 1)`: `400 × (1.375 - 1) = 150` tỷ VND (khớp chính xác).

> **Cảnh báo sử dụng ví dụ:** Bộ số liệu `SIM_LIQ_FULL` trên chỉ phục vụ kiểm thử công thức và mã Python; đây **không phải** số liệu thực tế của `GMD`, `VSC`, `TMS`, `PVT` hay `HAH` và tuyệt đối không được đưa vào mẫu tính trung vị ngành thật.

---

## 6. Phương pháp diễn giải khả năng thanh toán (ngành vận tải, cảng biển, logistics)

### 6.1. Nguyên tắc diễn giải cốt lõi

1. **Khung lập luận 4 bước (`WHAT → WHY → SO WHAT → WHAT NEXT`):** Nêu rõ trị số và mức biến động (tính bằng **lần** đối với 3 hệ số, và **đơn vị tiền tệ** đối với `working_capital`), phân tích giả thuyết nguyên nhân từ biến động tử số và mẫu số, đánh giá tác động thực chất đến khả năng chi trả và xác định dữ liệu cần kiểm tra tiếp.
2. **Không kết luận máy móc theo ngưỡng chuẩn:** Không khẳng định tự động rằng `current_ratio < 1` là mất khả năng thanh toán hoặc `current_ratio > 2` là rất tốt. Phải kiểm chứng bằng BCTC, thuyết minh, kỳ hạn nợ, dòng tiền kinh doanh (`CFO`) và báo cáo thường niên; nếu thiếu bằng chứng phải ghi rõ hạn chế.
3. **Gắn với bối cảnh chuyển dịch ngành Logistics Việt Nam 2021–2025:** Đối chiếu diễn biến thanh khoản của doanh nghiệp với 5 chủ đề trọng tâm từ *Báo cáo Logistics Việt Nam giai đoạn 2021–2025*:
   - **Phát triển nhân lực logistics (2021):** Chi phí nhân sự chuyên môn cao, đào tạo vận hành chuỗi cung ứng và thuyền viên tăng trong giai đoạn khan hiếm lao động, tạo áp lực lên chi phí phải trả ngắn hạn và nhu cầu duy trì quỹ tiền mặt dự phòng.
   - **Logistics xanh (2022):** Yêu cầu chuyển đổi nhiên liệu sạch (giảm phát thải carbon, nhiên liệu lưu huỳnh thấp) và đầu tư phương tiện, thiết bị cảng thân thiện môi trường làm thay đổi cơ cấu tồn kho nhiên liệu và gia tăng nghĩa vụ nợ vay trung – dài hạn chuyển sang ngắn hạn.
   - **Chuyển đổi số trong logistics (2023):** Ứng dụng cảng điện tử (e-Port), lệnh giao hàng điện tử (e-DO), hệ thống quản trị kho/vận tải (WMS/TMS) giúp rút ngắn thời gian đối soát chứng từ, cải thiện tốc độ thu hồi công nợ khách hàng (`receivables_end` giảm) và nâng cao tỷ trọng tiền mặt thực thu (`cash_ratio` cải thiện).
   - **Khu thương mại tự do — FTZ (2024):** Sự hình thành các mô hình FTZ gắn với cảng biển nước sâu mở rộng dịch vụ trung chuyển, ngoại quan, lưu kho giá trị gia tăng, làm thay đổi quy mô vốn lưu động, hàng hóa lưu kho và chu kỳ công nợ thương mại quốc tế.
   - **Logistics thông minh (2025):** Đầu tư tự động hóa bến cảng, robot kho bãi, AI điều phối đội tàu/xe đòi hỏi CAPEX lớn; cần theo dõi chặt chẽ xem doanh nghiệp có sử dụng nguồn nợ ngắn hạn để tài trợ cho các khoản đầu tư công nghệ dài hạn này hay không (biểu hiện qua `working_capital` giảm mạnh hoặc chuyển âm).

### 6.2. Khung rà soát nguyên nhân theo từng chỉ tiêu

| Chỉ tiêu | Khi **tăng**, cần kiểm tra các giả thuyết | Khi **giảm**, cần kiểm tra các giả thuyết | Dữ liệu / Nguồn cần đối chiếu xác minh |
|---|---|---|---|
| `current_ratio` | Tiền mặt tích lũy từ dòng tiền kinh doanh; phải thu khách hàng hoặc tồn kho tăng; giảm nợ ngắn hạn hay tái cấu trúc nợ sang dài hạn. | TSNH suy giảm do dùng tiền đầu tư CAPEX (tàu/cảng/công nghệ); nợ vay dài hạn đến hạn trả tăng; hoặc tăng chiếm dụng vốn nhà cung cấp. | Bảng common-size BCĐKT ngắn hạn, thuyết minh vay và nợ thuê tài chính ngắn hạn, báo cáo LCTT (`CFO`, `CFI`). |
| `quick_ratio` | Tiền và phải thu khách hàng tăng nhanh hơn nợ ngắn hạn, hoặc tồn kho nhiên liệu/vật tư giảm. Khoảng cách `current_ratio - quick_ratio` thu hẹp cho thấy TSNH ít phụ thuộc tồn kho hơn. | Khách hàng chậm thanh toán làm tăng dự phòng phải thu khó đòi; tài sản ngắn hạn kém thanh khoản tăng; tiền mặt giảm hoặc nợ ngắn hạn tăng. | Thuyết minh phải thu khách hàng (`receivables_end`), dự phòng nợ khó đòi, chi phí trả trước ngắn hạn và `DSO`. |
| `cash_ratio` | Dòng tiền kinh doanh (`CFO`) thặng dư mạnh; thu hồi công nợ hiệu quả nhờ số hóa quy trình; hoặc nhận tiền từ phát hành vốn/vay dài hạn chưa giải ngân. | Dòng tiền kinh doanh âm; chi đầu tư đội tàu, nâng cấp cảng xanh/thông minh; trả nợ gốc vay hoặc chi trả cổ tức tiền mặt. | Báo cáo LCTT (`CFO`, `CFI`, `CFF`), thuyết minh tiền bị hạn chế sử dụng, kế hoạch giải ngân dự án. |
| `working_capital` | Quy mô hoạt động mở rộng đi kèm bổ sung nguồn vốn dài hạn; cải thiện tích lũy tiền và công nợ ròng. Lưu ý chênh lệch quy mô khi so sánh số tuyệt đối. | Dùng nguồn vốn ngắn hạn tài trợ tài sản dài hạn; nợ ngắn hạn đến hạn dồn vào cuối kỳ; hoặc mô hình thu tiền trước của khách hàng mở rộng. | Đối chiếu `working_capital` với `revenue` (`working_capital / revenue`), `CCC`, và cấu trúc kỳ hạn nợ trên thuyết minh. |

---

## 7. Phương pháp so sánh trung vị (Benchmarking)

### 7.1. Nguyên tắc phân biệt tập so sánh

- **Trung vị mẫu so sánh:** Khi tập so sánh chỉ gồm **5 doanh nghiệp của nhóm** (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), bắt buộc gọi là **trung vị mẫu so sánh**, tuyệt đối không gọi là trung vị toàn ngành.
- **Trung vị toàn ngành:** Chỉ sử dụng khi mở rộng đủ tập doanh nghiệp niêm yết cùng mã phân ngành ICB L3 đã xác minh (không tự gán mã ICB hoặc trộn các phiên bản mã phân ngành khác nhau).
- Luôn ghi rõ `peer_set_id`, danh sách mã trong mẫu, `peer_count` (số doanh nghiệp hợp lệ thực tế), phạm vi BCTC và nêu rõ **có hay không bao gồm doanh nghiệp mục tiêu** trong mẫu tính trung vị.

### 7.2. Quy trình 5 bước so sánh trung vị và tính tứ phân vị

1. **Chuẩn hóa điều kiện:** Tính riêng từng chỉ tiêu, từng năm trên các doanh nghiệp có cùng định nghĩa biến, cùng ngày/kỳ báo cáo, cùng phạm vi BCTC và cùng đơn vị chuẩn.
2. **Lọc quan sát hợp lệ:** Chỉ đưa vào tập tính trung vị các giá trị hữu hạn có `status = ok`. Loại bỏ toàn bộ giá trị `N/A`, `missing_input`, `zero_denominator`, `invalid_denominator`, `not_comparable` và dữ liệu mô phỏng (`SIM_LIQ_FULL`, `SIM_A`). Tuyệt đối **không** thay `N/A` bằng `0`.
3. **Tính thống kê phân vị trên số liệu chưa làm tròn:**

| Công cụ | Phương pháp tính `industry_median`, `industry_q1`, `industry_q3` |
|---|---|
| Excel | `MEDIAN`, `QUARTILE.INC(..., 1)` và `QUARTILE.INC(..., 3)` |
| Python Pandas | `median()`, `quantile(0.25, interpolation="linear")` và `quantile(0.75, interpolation="linear")` |

4. **Tính chênh lệch (`gap`):** Tính `gap = value - industry_median`. Đối với 3 hệ số thanh toán, chênh lệch diễn giải bằng đơn vị **lần** (ví dụ `+0,20` lần, tuyệt đối **không** viết là *20 điểm phần trăm*); đối với `working_capital`, diễn giải bằng đơn vị **tiền tệ** cùng chuẩn (không xem vốn lưu động lớn hơn mặc nhiên là tốt hơn).
5. **Diễn giải vị thế và đặc thù mô hình:** Doanh nghiệp khai thác cảng (`GMD`, `VSC`) thường có chu kỳ thu tiền và cấu trúc tài sản khác với doanh nghiệp vận tải biển (`PVT`, `HAH`) hay giao nhận logistics (`TMS`), do đó cần nêu rõ đặc thù phân khúc và hạn chế quy mô mẫu 5 doanh nghiệp khi nhận xét.

### 7.3. Ví dụ minh họa giả định so sánh trung vị

Giả sử `current_ratio` năm 2025 hoàn toàn giả định của 5 mã (đã bao gồm doanh nghiệp mục tiêu trong mẫu, `peer_count = 5`):
- Số liệu giả định: `GMD = 1.50`; `VSC = 1.10`; `TMS = 1.30`; `PVT = 0.90`; `HAH = 1.70` (lần).
- Sắp xếp tăng dần: `0.90`; `1.10`; `1.30`; `1.50`; `1.70`.
- Kết quả thống kê mẫu so sánh:
  - **Trung vị mẫu so sánh (`industry_median`):** `1.30` lần
  - **Tứ phân vị (`industry_q1` / `industry_q3`):** `1.10` lần / `1.50` lần
  - **Chênh lệch (`gap`) của `GMD` giả định:** `1.50 - 1.30 = +0.20` lần (`GMD` cao hơn trung vị mẫu so sánh `0,20` lần, nằm tại ngưỡng `Q3`).

---

## 8. Quy tắc xử lý ngoại lệ và kiểm soát chất lượng

### 8.1. Bảng xử lý các trường hợp biên

| Tình huống ngoại lệ | Quy tắc xử lý đầu ra | Mã `status` chuẩn | Ghi chú / Cảnh báo (`warning`) |
|---|---|---|---|
| `current_liabilities = 0` | `current_ratio`, `quick_ratio`, `cash_ratio` trả về `N/A` (để trống `value`); `working_capital = current_assets` nếu `current_assets` hợp lệ | `zero_denominator` (cho 3 hệ số); `ok` (cho `working_capital`) | Ghi rõ nợ ngắn hạn bằng `0`; không gán `0` cho các hệ số. |
| `current_liabilities < 0` | `current_ratio`, `quick_ratio`, `cash_ratio` trả về `N/A` (`invalid_denominator`); `working_capital` trả về `N/A` (`invalid_input`) sau khi thống nhất trạng thái với `data_dictionary.md` và mã Python | `invalid_denominator` (cho 3 hệ số); `invalid_input` (cho `working_capital`) | Nợ ngắn hạn âm là số dư bất thường, không dùng để tạo kết quả `working_capital` hợp lệ giả tạo; cần kiểm tra lại BCTC nguồn. |
| Thiếu một hoặc nhiều biến đầu vào (`inventory_end`, `cash`...) | Chỉ tiêu phụ thuộc trả về `N/A`; các chỉ tiêu đủ đầu vào vẫn tính bình thường | `missing_input` | Ví dụ thiếu `inventory_end` thì chỉ `quick_ratio = N/A`; không điền `0` thay ô trống. |
| `inventory_end = 0` được công bố hợp lệ | `quick_ratio = current_ratio` | `ok` | Ghi chú doanh nghiệp không có hàng tồn kho cuối kỳ. |
| Bất thường logic (`current_assets < 0`, `inventory_end < 0`, `cash < 0`, hoặc `inventory_end > current_assets`, `cash > current_assets`) | Không tự ý sửa số liệu gốc; trả về `N/A` cho chỉ tiêu bị ảnh hưởng và gắn cảnh báo kiểm tra chất lượng dữ liệu | `invalid_input` | Yêu cầu bổ sung/đồng bộ `invalid_input` vào `data_dictionary.md` và kiểm tra hỗ trợ trong mã Python; phân biệt rõ dữ liệu sai/bất thường với dữ liệu bị thiếu (`missing_input`). |
| Khác phạm vi BCTC (`consolidated` vs `separate`), khác ngày khóa sổ hoặc chưa quy đổi đơn vị | Không so sánh trực tiếp | `not_comparable` | Chuẩn hóa về cùng phạm vi, ngày báo cáo và đơn vị tiền tệ trước khi tính. |
| Chỉ tiêu tính được hợp lệ nhưng thiếu dữ liệu nhóm so sánh | **Giữ nguyên `value` của chỉ tiêu**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` | Giữ `ok` cho bản thân chỉ tiêu | Ghi cảnh báo thiếu dữ liệu benchmark và `peer_count` vào cột `warning`. |

### 8.2. Thứ tự ưu tiên xử lý trạng thái và kiểm tra chéo (`tests/test_ratios.py`)

1. **Thứ tự xử lý trạng thái nhất quán cho mã Python:**
   - **Bước 1 — Kiểm tra thiếu biến đầu vào bắt buộc (`missing_input`):** Nếu thiếu bất kỳ biến đầu vào nào cần cho chỉ tiêu (ví dụ thiếu `current_assets` hoặc `current_liabilities` cho `current_ratio` và `working_capital`; thiếu `inventory_end` cho `quick_ratio`; thiếu `cash` cho `cash_ratio`), trả về `N/A` với `status = missing_input` trước khi kiểm tra mẫu số bằng `0` hay dấu âm.
   - **Bước 2 — Kiểm tra tính hợp lệ của giá trị/mẫu số (`invalid_input` / `invalid_denominator` / `zero_denominator`):** Khi đầu vào không thiếu, kiểm tra các giá trị âm/bất thường (`current_liabilities < 0` → `invalid_denominator` cho 3 hệ số và `invalid_input` cho `working_capital`; các khoản mục âm hoặc vượt quá `current_assets` bất thường → `invalid_input`) và mẫu số bằng `0` (`current_liabilities = 0` → `zero_denominator` cho 3 hệ số).
2. **Kiểm tra chéo trên dữ liệu hợp lệ (chưa làm tròn):**
   - `current_ratio >= quick_ratio` (khi `inventory_end >= 0` và `current_liabilities > 0`).
   - `cash_ratio <= quick_ratio` (khi tiền và hàng tồn kho là hai khoản mục tách biệt không chồng lấn trong `current_assets`).
   - `abs((current_ratio - quick_ratio) - (inventory_end / current_liabilities)) <= 1e-10`.
   - Đối với kiểm thử vốn lưu động ròng (khi dữ liệu quy đổi về VND và có thể đạt quy mô hàng trăm tỷ đồng, tránh ngưỡng `1e-6` quá chặt do dấu phẩy động):
     ```python
     import math

     math.isclose(
         working_capital,
         current_liabilities * (current_ratio - 1),
         rel_tol=1e-10,
         abs_tol=1.0,
     )
     ```
     *(Ghi chú: ví dụ trên giả định đơn vị lưu trữ là VND; nếu đơn vị lưu trữ là tỷ VND, có thể điều chỉnh `abs_tol` tương ứng với độ chính xác đơn vị nhưng vẫn giữ `rel_tol=1e-10`).*
3. **Các ca kiểm thử biên cần bổ sung vào bộ test:**
   - **Ca 1 (`SIM_LIQ_FULL`):** `current_assets = 550`, `current_liabilities = 400`, `inventory_end = 110`, `cash = 150` → `current_ratio = 1.375`, `quick_ratio = 1.10`, `cash_ratio = 0.375`, `working_capital = 150`.
   - **Ca 2 (Vốn lưu động âm):** `current_assets = 300`, `current_liabilities = 400` → `current_ratio = 0.75`, `working_capital = -100` (giữ nguyên dấu âm).
   - **Ca 3 (Nợ ngắn hạn bằng 0):** `current_assets = 200`, `current_liabilities = 0` → `current_ratio`, `quick_ratio`, `cash_ratio` trả về `N/A` (`zero_denominator`); `working_capital = 200` (`ok`).
   - **Ca 4 (Nợ ngắn hạn âm):** `current_assets = 200`, `current_liabilities = -50` → `current_ratio`, `quick_ratio`, `cash_ratio` trả về `N/A` (`invalid_denominator`); `working_capital` trả về `N/A` (`invalid_input`).
   - **Ca 5 (Thiếu tồn kho):** Có `current_assets`, `current_liabilities`, `cash` nhưng trống `inventory_end` → `quick_ratio` trả về `N/A` (`missing_input`), 3 chỉ tiêu còn lại giữ nguyên kết quả `ok`.

---

## 9. Chuẩn hóa định dạng đầu ra (`Ratio_Results`)

Kết quả tính toán được xuất vào bảng `Ratio_Results` theo đúng schema tại [data_dictionary.md](data_dictionary.md). Trong dữ liệu máy đọc, `value` lưu dạng **số thuần túy** (không chứa dấu phân cách hàng nghìn dạng chuỗi hay chữ `"lần"`).

### 9.1. Ví dụ minh họa trên bộ dữ liệu giả định `SIM_LIQ_FULL` (năm 2025, chuẩn lưu VND)

| company_id | year | metric | value | unit | status | warning |
|---|---:|---|---:|---|---|---|
| SIM_LIQ_FULL | 2025 | current_ratio | 1.375 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_LIQ_FULL | 2025 | quick_ratio | 1.10 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_LIQ_FULL | 2025 | cash_ratio | 0.375 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_LIQ_FULL | 2025 | working_capital | 150000000000 | money | ok | Đơn vị chuẩn: VND; thiếu dữ liệu nhóm so sánh |

### 9.2. Quy định các trường mở rộng

Bổ sung đầy đủ các cột theo schema chuẩn: `industry_icb_l3`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `source`, `warning`. Khi thiếu dữ liệu đầu vào hoặc dữ liệu/mẫu số không hợp lệ, để trống ô `value`, điền mã trạng thái chuẩn vào `status` và giải thích cụ thể ở `warning`.

---

## 10. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): khung phân tích khả năng thanh toán ngắn hạn, vốn lưu động ròng và chuẩn mực benchmarking.
- **FinTech AI Session 1** & **Example Session1** (*Lumen Electronics*): phương pháp trình bày số liệu tài chính, nguyên tắc kiểm chứng chéo dòng tiền và chất lượng tài sản ngắn hạn.
- **Bộ Công Thương — Báo cáo Logistics Việt Nam giai đoạn 2021–2025**:
  - *Báo cáo Logistics Việt Nam 2021 — Phát triển nhân lực logistics*: https://saigonnewport.com.vn/tin-tuc/pdf/tin-tuc-chuyen-nganh/bao-cao-logistics-viet-nam-2021.html
  - *Báo cáo Logistics Việt Nam 2022 — Logistics xanh*: https://www.vinacontrol.com.vn/files/BanTinVinacontrol/Bao-cao-Logistics-Viet-Nam-2022.pdf
  - *Báo cáo Logistics Việt Nam 2023 — Chuyển đổi số trong logistics*: https://logistics.gov.vn/bao-cao-logistics-viet-nam-2023/
  - *Báo cáo Logistics Việt Nam 2024 — Khu thương mại tự do*: https://dangcongsan.vn/upload/2006988/20250627/a2e757931ca87e4cb14813341663b996Sach-Bao-cao-Logistics-2024-full-ngay-7-12.pdf
  - *Báo cáo Logistics Việt Nam 2025 — Logistics thông minh*: https://cdn.hstatic.net/files/200001055703/file/bao_cao_logistics_viet_nam_2025.pdf
- [data_dictionary.md](data_dictionary.md) & [financial_formulas.md](financial_formulas.md): quy ước tên biến chuẩn, đơn vị và công thức đồng bộ toàn hệ thống.
- Tài liệu liên quan trong `references/`: [working_capital.md](working_capital.md), [cash_flow_analysis.md](cash_flow_analysis.md), [solvency_ratios.md](solvency_ratios.md), [industry_benchmark.md](industry_benchmark.md).
