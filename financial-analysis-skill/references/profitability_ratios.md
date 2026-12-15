# Phân tích khả năng sinh lời (Profitability Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Phiên bản:** 1.1  
**Vai trò trong Skill:** [financial_formulas.md](financial_formulas.md) quy định công thức tính toán chuẩn; tài liệu này hướng dẫn Skill sử dụng kết quả 7 chỉ tiêu khả năng sinh lời để đánh giá hiệu quả tạo lợi nhuận, đối chiếu với mẫu so sánh cùng ngành và đưa ra nhận định tài chính có căn cứ dữ liệu.

> **Lưu ý về dữ liệu:** Tài liệu này chỉ quy định phương pháp, công thức, khung diễn giải và kiểm thử bằng số liệu giả định/mô phỏng. Các ví dụ số học dưới đây **không phải** số liệu thực tế của `GMD`, `VSC`, `TMS`, `PVT` hoặc `HAH` và không được gộp vào mẫu ngành thật.

---

## 1. Mục tiêu phân tích khả năng sinh lời

1. Đánh giá khả năng tạo lợi nhuận của doanh nghiệp qua các tầng kết quả kinh doanh (từ lợi nhuận gộp, lợi nhuận trước lãi vay và thuế, đến lợi nhuận sau thuế trên doanh thu, tài sản và vốn chủ sở hữu).
2. Phân tích xu hướng biến động khả năng sinh lời trong giai đoạn **2021–2025**, kết hợp kiểm tra chất lượng tăng trưởng và chất lượng lợi nhuận (đối chiếu lợi nhuận kế toán với dòng tiền kinh doanh).
3. So sánh vị thế sinh lời với các doanh nghiệp cùng ngành, phân biệt rõ **trung vị mẫu so sánh** (5 doanh nghiệp của nhóm) với **trung vị toàn ngành** (cùng mã ICB L3).
4. Phân tách rõ vai trò của hiệu quả kinh doanh (`ROS`), hiệu suất sử dụng tài sản (`ATO`) và đòn bẩy tài chính (`EM`) thông qua phân tích DuPont.
5. Đề xuất các hướng kiểm tra và giải pháp quản trị cải thiện khả năng sinh lời có căn cứ từ dữ liệu và nguồn công bố chính thức.

---

## 2. Hệ thống 7 chỉ tiêu khả năng sinh lời chuẩn

Nhóm khả năng sinh lời gồm đúng **7 mã chỉ tiêu** thống nhất với [financial_formulas.md](financial_formulas.md). Giữ nguyên chính xác tên mã (phân biệt chữ hoa/chữ thường) để đồng bộ giữa tài liệu, Excel đầu ra và mã Python:

1. `gross_margin` — Biên lợi nhuận gộp (*Gross Profit Margin*)
2. `ebit_margin` — Biên EBIT (*EBIT Margin*)
3. `ebitda_margin` — Biên EBITDA (*EBITDA Margin*)
4. `ROS` — Biên lợi nhuận ròng / Tỷ suất sinh lời trên doanh thu (*Return on Sales*)
5. `ROA` — Tỷ suất sinh lời trên tổng tài sản (*Return on Assets*)
6. `ROE` — Tỷ suất sinh lời trên vốn chủ sở hữu toàn doanh nghiệp (*Return on Equity*)
7. `ROE_PARENT` — Tỷ suất sinh lời trên vốn chủ sở hữu thuộc cổ đông công ty mẹ (*Parent ROE*)

---

## 3. Dữ liệu đầu vào và yêu cầu chuẩn hóa

### 3.1. Danh mục biến đầu vào chuẩn

Toàn bộ tên biến tuân thủ [data_dictionary.md](data_dictionary.md) (chữ thường, `snake_case`):

| Tên biến chuẩn | Ý nghĩa | Nguồn BCTC | Vai trò trong nhóm sinh lời |
|---|---|---|---|
| `revenue` | Doanh thu thuần | KQKD | Mẫu số của `gross_margin`, `ebit_margin`, `ebitda_margin`, `ROS` |
| `cogs` | Giá vốn hàng bán | KQKD | Đối chiếu `gross_profit = revenue - cogs` và chẩn đoán biên gộp |
| `gross_profit` | Lợi nhuận gộp | KQKD | Tử số của `gross_margin` |
| `ebit` | Lợi nhuận trước lãi vay và thuế | KQKD / Thuyết minh | Tử số của `ebit_margin` |
| `ebitda` | Lợi nhuận trước lãi vay, thuế, khấu hao và phân bổ | BCTC / Thuyết minh / Tính toán | Tử số của `ebitda_margin` |
| `net_income` | Lợi nhuận sau thuế toàn doanh nghiệp | KQKD | Tử số của `ROS`, `ROA`, `ROE` |
| `net_income_parent` | Lợi nhuận sau thuế thuộc cổ đông công ty mẹ | KQKD hợp nhất | Tử số của `ROE_PARENT` |
| `assets_begin`, `assets_end` | Tổng tài sản đầu kỳ và cuối kỳ | BCĐKT | Tính `avg_assets` (mẫu số của `ROA`) |
| `equity_begin`, `equity_end` | VCSH toàn doanh nghiệp đầu kỳ và cuối kỳ (gồm NCI nếu hợp nhất) | BCĐKT | Tính `avg_equity` (mẫu số của `ROE`) |
| `equity_parent_begin`, `equity_parent_end` | VCSH thuộc công ty mẹ đầu kỳ và cuối kỳ | BCĐKT hợp nhất | Tính `avg_equity_parent` (mẫu số của `ROE_PARENT`) |
| `profit_before_tax`, `interest_expense`, `depreciation_amortization` | LNTT, chi phí lãi vay, chi phí khấu hao và phân bổ trong kỳ | KQKD / LCTT / Thuyết minh | Biến bổ trợ để tính `ebit` và `ebitda` theo quy tắc nguồn khi BCTC không công bố trực tiếp |

### 3.2. Quy tắc chuẩn hóa dữ liệu và đồng bộ mẫu nhập

- **Phạm vi BCTC:** Ưu tiên BCTC hợp nhất năm đã kiểm toán (`statement_scope = consolidated`, `audited = true`). Nếu doanh nghiệp không có BCTC hợp nhất, sử dụng BCTC riêng lẻ (`separate`) và ghi rõ phạm vi, lý do cùng tình trạng kiểm toán. Không ghép số liệu hợp nhất với riêng lẻ trong cùng một chỉ tiêu hay chuỗi so sánh.
- **Số dư đầu kỳ và kỳ gốc:** Bắt buộc thu thập số dư cuối năm 2020 (hoặc đầu kỳ 2021) tương ứng để tính các số dư bình quân năm 2021 (`avg_assets`, `avg_equity`, `avg_equity_parent`). Thiếu số dư đầu kỳ phải trả về `N/A` (`missing_input`); **không** thay bằng `0` và **không** lấy số cuối kỳ thay ngầm.
- **Tiền tệ và đơn vị (`currency`, `unit`):** Quy đổi toàn bộ số tiền về cùng đơn vị chuẩn (`giá trị gốc × unit` đúng một lần) trước khi tính toán. Lưu tỷ lệ đầu ra ở dạng **số thập phân** (ví dụ `0.12`), hiển thị ở dạng phần trăm (`12,00%`); không nhân thêm `100` trong dữ liệu lưu trữ.
- **Quy tắc tổng hợp nhiều kỳ:** Khi tổng hợp tỷ suất biên lợi nhuận theo kỳ dài hơn (ví dụ từ dữ liệu tháng/quý lên năm), phải tính từ `SUM(tử số) / SUM(mẫu số)`, tuyệt đối không cộng hoặc lấy trung bình cộng giản đơn các tỷ lệ kỳ.
- **Đồng bộ với [input_template.xlsx](../assets/input_template.xlsx):** File `input_template.xlsx` đã được đồng bộ với `data_dictionary.md` và `financial_formulas.md` (từ commit `2e2ca8e`), bao gồm **74 trường dữ liệu** trong sheet `Financials` (thuộc bộ mẫu **9 sheet Excel** và **63 công thức tham chiếu**). Tất cả các biến đầu vào phục vụ tính toán 7 chỉ tiêu khả năng sinh lời đã được thiết lập đầy đủ. Nếu số liệu thực tế chưa được nhập hoặc không được công bố, chỉ tiêu phụ thuộc phải trả về `N/A` và ghi rõ trạng thái `missing_input`.

---

## 4. Công thức, ý nghĩa và quy tắc áp dụng cho từng chỉ tiêu

### 4.1. Biến dẫn xuất và quy ước tiền xử lý

| Biến dẫn xuất | Công thức / Quy tắc chuẩn theo [financial_formulas.md](financial_formulas.md) |
|---|---|
| `avg_assets` | `(assets_begin + assets_end) / 2` |
| `avg_equity` | `(equity_begin + equity_end) / 2` |
| `avg_equity_parent` | `(equity_parent_begin + equity_parent_end) / 2` |
| `gross_profit` | Ưu tiên số công bố; nếu thiếu nhưng đủ `revenue` và `cogs` thì tính `revenue - cogs`; đối chiếu khi có cả hai. |
| `ebit` | Ưu tiên số công bố cùng định nghĩa; nếu thiếu, tính `profit_before_tax + interest_expense` và ghi rõ phương pháp (lưu ý cách cộng lại lãi vay có thể bao gồm thu nhập/chi phí ngoài HĐKD, không gọi là lợi nhuận thuần từ HĐKD). |
| `ebitda` | Ưu tiên số công bố nhất quán; nếu thiếu, tính `ebit + depreciation_amortization` (chỉ dùng chi phí khấu hao/phân bổ **trong kỳ**, tuyệt đối không lấy hao mòn lũy kế). |

**Quy ước phạm vi ROE và DuPont:** `ROE` mặc định và phân tích DuPont 3 yếu tố sử dụng `net_income` và `avg_equity` (toàn doanh nghiệp theo phạm vi BCTC đã chốt). `ROE_PARENT` là chỉ tiêu bổ sung phản ánh riêng phần thuộc cổ đông công ty mẹ khi BCTC hợp nhất công bố đầy đủ, không thay thế `ROE` chuẩn và không được trộn tử số/mẫu số giữa hai phạm vi.

### 4.2. Bảng tổng hợp công thức chuẩn

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu / hiển thị | Lưu ý đặc thù ngành vận tải, cảng biển, logistics |
|---|---|---|---|---|
| `gross_margin` | Biên lợi nhuận gộp | `gross_profit / revenue` | `ratio` (`0.40` → `40,00%`) | Đo phần doanh thu còn lại sau giá vốn; chịu tác động trực tiếp từ giá cước vận tải/xếp dỡ, chi phí nhiên liệu, chi phí thuê/khai thác tàu và khấu hao tài sản vận hành. |
| `ebit_margin` | Biên EBIT | `ebit / revenue` | `ratio` (`0.145833` → `14,58%`) | Phản ánh khả năng sinh lợi trước lãi vay và thuế; phải giữ nhất quán cùng một định nghĩa `ebit` giữa các năm và giữa các doanh nghiệp khi so sánh. |
| `ebitda_margin` | Biên EBITDA | `ebitda / revenue` | `ratio` (`0.1875` → `18,75%`) | Hữu ích với doanh nghiệp thâm dụng tài sản cố định (tàu biển, cầu cảng, cẩu, kho bãi) có khấu hao lớn, nhưng **không đồng nghĩa** với dòng tiền kinh doanh (`CFO`). |
| `ROS` | Sinh lời trên doanh thu | `net_income / revenue` | `ratio` (`0.10` → `10,00%`) | Cho biết mỗi 100 đồng doanh thu thuần tạo ra bao nhiêu đồng LNST toàn doanh nghiệp sau khi trừ toàn bộ chi phí hoạt động, chi phí tài chính và thuế. |
| `ROA` | Sinh lời trên tài sản | `net_income / avg_assets` | `ratio` (`0.08` → `8,00%`) | Đo hiệu quả sinh lời trên tổng tài sản bình quân; cần đọc cùng mức độ đầu tư mới đội tàu/cảng, công suất khai thác và vòng quay tổng tài sản (`ATO`). |
| `ROE` | Sinh lời trên VCSH | `net_income / avg_equity` | `ratio` (`0.20` → `20,00%`) | Đo khả năng tạo lợi nhuận trên VCSH toàn doanh nghiệp; bắt buộc phân tích kèm đòn bẩy tài chính (`EM`) để tránh hiểu nhầm ROE cao do vay nợ lớn. |
| `ROE_PARENT` | ROE thuộc công ty mẹ | `net_income_parent / avg_equity_parent` | `ratio` (`0.181818` → `18,18%`) | Đánh giá riêng lợi ích thuộc cổ đông công ty mẹ khi doanh nghiệp có lợi ích cổ đông không kiểm soát (NCI) đáng kể; không dùng thay thế `ROE` chuẩn. |

### 4.3. Đặc tả chi tiết từng chỉ tiêu

#### 1) `gross_margin` — Biên lợi nhuận gộp
- **Định nghĩa:** Tỷ lệ phần trăm lợi nhuận gộp thu được trên mỗi đồng doanh thu thuần.
- **Công thức:** `gross_margin = gross_profit / revenue`
- **Đơn vị:** `ratio` (lưu thập phân, hiển thị `%`).
- **Ý nghĩa kinh tế (ngành vận tải):** Phản ánh sức mạnh định giá (giá cước biển, phí xếp dỡ cảng, phí dịch vụ logistics) và năng lực kiểm soát chi phí trực tiếp (nhiên liệu, chi phí thuê tàu/vỏ container, chi phí thuyền viên, khấu hao trực tiếp).
- **Ví dụ giả định:** `480 / 1.200 = 0.40` (`40,00%`).
- **Phương pháp diễn giải:** Đọc cùng biến động doanh thu thuần, tỷ trọng `cogs / revenue` (common-size), chi phí nhiên liệu (`fuel_cost_ratio` nếu có) và cơ cấu doanh thu từng mảng (khai thác cảng thường có cấu trúc biên khác với vận tải biển hoặc giao nhận logistics).
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `revenue > 0`; đối chiếu `gross_profit ≈ revenue - cogs`. Nếu `revenue <= 0` hoặc thiếu đầu vào → trả về `N/A` (`zero_denominator` / `invalid_denominator` / `missing_input`). Giữ dấu âm nếu doanh nghiệp kinh doanh dưới giá vốn (`gross_profit < 0`).

#### 2) `ebit_margin` — Biên EBIT
- **Định nghĩa:** Tỷ lệ lợi nhuận trước chi phí lãi vay và thuế thu nhập doanh nghiệp trên doanh thu thuần.
- **Công thức:** `ebit_margin = ebit / revenue`
- **Đơn vị:** `ratio`.
- **Ý nghĩa kinh tế (ngành vận tải):** Đo lường khả năng sinh lợi sau khi đã tính đến giá vốn, chi phí bán hàng và chi phí quản lý doanh nghiệp, giúp so sánh hiệu quả tạo lợi nhuận trước ảnh hưởng của cấu trúc tài trợ (lãi vay) và thuế suất.
- **Ví dụ giả định:** `175 / 1.200 = 0.145833` (`14,58%`).
- **Phương pháp diễn giải:** So sánh khoảng cách giữa `gross_margin` và `ebit_margin` để nhận diện áp lực từ chi phí bán hàng, chi phí quản lý doanh nghiệp hoặc các khoản
