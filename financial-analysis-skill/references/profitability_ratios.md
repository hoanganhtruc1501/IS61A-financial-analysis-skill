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
- **Phương pháp diễn giải:** So sánh khoảng cách giữa `gross_margin` và `ebit_margin` để nhận diện áp lực từ chi phí bán hàng, chi phí quản lý doanh nghiệp hoặc các khoản thu nhập/chi phí khác (nếu `ebit` được tính theo công thức `profit_before_tax + interest_expense`). Luôn nêu rõ phương pháp xác định `ebit`.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `revenue > 0`; giữ dấu âm khi `ebit < 0`. Không so sánh trực tiếp doanh nghiệp dùng EBIT công bố thuần HĐKD với doanh nghiệp dùng `profit_before_tax + interest_expense` mà không ghi chú khác biệt định nghĩa.

#### 3) `ebitda_margin` — Biên EBITDA
- **Định nghĩa:** Tỷ lệ lợi nhuận trước lãi vay, thuế, khấu hao và phân bổ trên doanh thu thuần.
- **Công thức:** `ebitda_margin = ebitda / revenue`
- **Đơn vị:** `ratio`.
- **Ý nghĩa kinh tế (ngành vận tải):** Các doanh nghiệp cảng biển và vận tải biển có tỷ trọng TSCĐ hữu hình lớn (`fixed_asset_intensity` cao), khiến chi phí khấu hao tạo chênh lệch đáng kể giữa các doanh nghiệp có tuổi đội tàu/cầu cảng hoặc chính sách khấu hao khác nhau. `ebitda_margin` hỗ trợ đánh giá biên tạo lợi nhuận trước khấu hao, nhưng **không phải là dòng tiền thực thu** (vì bỏ qua biến động vốn lưu động và nhu cầu `capex` duy trì đội tàu/cảng).
- **Ví dụ giả định:** `225 / 1.200 = 0.1875` (`18,75%`).
- **Phương pháp diễn giải:** Đọc song song với `ebit_margin` (chênh lệch phản ánh gánh nặng khấu hao trên doanh thu) và đối chiếu với `ocf_margin` để kiểm tra khả năng chuyển hóa EBITDA thành tiền mặt.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `revenue > 0`; chỉ tự tính `ebitda = ebit + depreciation_amortization` khi có đủ cả hai biến và xác nhận khấu hao là chi phí phát sinh trong kỳ. Thiếu khấu hao trong kỳ → `N/A` (`missing_input`).

#### 4) `ROS` — Biên lợi nhuận ròng
- **Định nghĩa:** Tỷ lệ lợi nhuận sau thuế toàn doanh nghiệp trên doanh thu thuần.
- **Công thức:** `ROS = net_income / revenue`
- **Đơn vị:** `ratio`.
- **Ý nghĩa kinh tế (ngành vận tải):** Cho biết hiệu quả chuyển hóa cuối cùng từ doanh thu sang lợi nhuận ròng sau khi tính đủ chi phí hoạt động, lãi vay, chênh lệch tỷ giá (rất đáng chú ý với doanh nghiệp vay ngoại tệ mua tàu hoặc thu cước bằng USD), lãi/lỗ công ty liên kết và thuế TNDN.
- **Ví dụ giả định:** `120 / 1.200 = 0.10` (`10,00%`).
- **Phương pháp diễn giải:** Đọc đồng thời với tốc độ tăng trưởng doanh thu (doanh thu tăng nhanh nhưng `ROS` giảm cho thấy biên bị thu hẹp) và kiểm tra chất lượng lợi nhuận qua tỷ số `ocf_to_net_income`. `ROS` là nhân tố đầu tiên trong phân rã DuPont.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `revenue > 0`. Nếu `net_income < 0` và `revenue > 0`, giữ nguyên giá trị `ROS` âm.

#### 5) `ROA` — Tỷ suất sinh lời trên tổng tài sản
- **Định nghĩa:** Tỷ lệ lợi nhuận sau thuế toàn doanh nghiệp trên tổng tài sản bình quân trong kỳ.
- **Công thức:** `ROA = net_income / avg_assets`, với `avg_assets = (assets_begin + assets_end) / 2`
- **Đơn vị:** `ratio`.
- **Ý nghĩa kinh tế (ngành vận tải):** Đo lường hiệu quả sử dụng toàn bộ tài sản (đội tàu, cầu cảng, kho bãi, vốn lưu động, đầu tư vào công ty liên kết) để tạo ra lợi nhuận. Trong ngành thâm dụng vốn, `ROA` thường giảm tạm thời trong giai đoạn đầu tư mở rộng cảng/đóng mới tàu trước khi tài sản mới khai thác hết công suất.
- **Ví dụ giả định:** `120 / 1.500 = 0.08` (`8,00%`).
- **Phương pháp diễn giải:** Phân tách `ROA = ROS × ATO` để xác định `ROA` thay đổi do biên lợi nhuận (`ROS`) hay do hiệu suất khai thác tài sản (`ATO`), kết hợp đọc tốc độ tăng tài sản (`asset_growth`), `capex_to_revenue` và tỷ lệ sử dụng công suất (`port_utilization` nếu có).
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu đủ cả `assets_begin` và `assets_end`, và `avg_assets > 0`. Thiếu số đầu kỳ → `N/A` (`missing_input`). Giữ dấu `ROA` âm nếu `net_income < 0` và `avg_assets > 0`.

#### 6) `ROE` — Tỷ suất sinh lời trên vốn chủ sở hữu
- **Định nghĩa:** Tỷ lệ lợi nhuận sau thuế toàn doanh nghiệp trên vốn chủ sở hữu bình quân toàn doanh nghiệp.
- **Công thức:** `ROE = net_income / avg_equity`, với `avg_equity = (equity_begin + equity_end) / 2`
- **Đơn vị:** `ratio`.
- **Ý nghĩa kinh tế (ngành vận tải):** Phản ánh mức sinh lời tạo ra cho toàn bộ nguồn vốn chủ sở hữu. Doanh nghiệp vận tải thường dùng nợ vay dài hạn để tài trợ tàu hoặc hạ tầng cảng, vì vậy `ROE` nhạy cảm với cả kết quả kinh doanh lẫn mức độ đòn bẩy tài chính.
- **Ví dụ giả định:** `120 / 600 = 0.20` (`20,00%`).
- **Phương pháp diễn giải:** Luôn kết hợp phân tích DuPont 3 yếu tố (`ROE = ROS × ATO × EM`) và đối chiếu khả năng trả nợ (`debt_to_equity`, `interest_coverage`). `ROE` cao chủ yếu do `EM` tăng mạnh đi kèm biên lợi nhuận suy yếu mang hàm ý rủi ro tài chính cao hơn là cải thiện hiệu quả cốt lõi.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu đủ `equity_begin` và `equity_end`, và `avg_equity > 0`. Nếu `avg_equity <= 0` → `N/A` (`invalid_denominator` hoặc `zero_denominator`). Nếu `equity_begin` và `equity_end` đổi dấu (một đầu âm, một đầu dương) dù `avg_equity > 0` → gắn cảnh báo và đánh dấu `not_comparable` khi so sánh ngành; tuyệt đối không diễn giải kết quả dương cơ học do cả tử số và mẫu số cùng âm là sinh lời tốt.

#### 7) `ROE_PARENT` — ROE thuộc cổ đông công ty mẹ
- **Định nghĩa:** Tỷ lệ lợi nhuận sau thuế thuộc cổ đông công ty mẹ trên vốn chủ sở hữu bình quân thuộc cổ đông công ty mẹ.
- **Công thức:** `ROE_PARENT = net_income_parent / avg_equity_parent`, với `avg_equity_parent = (equity_parent_begin + equity_parent_end) / 2`
- **Đơn vị:** `ratio`.
- **Ý nghĩa kinh tế (ngành vận tải):** Nhiều tập đoàn cảng biển và vận tải sở hữu các công ty con khai thác cảng hoặc đội tàu với tỷ lệ sở hữu dưới 100% (phát sinh lợi ích cổ đông không kiểm soát — NCI). `ROE_PARENT` giúp đánh giá riêng hiệu quả sinh lời thực sự thuộc về cổ đông công ty mẹ.
- **Ví dụ giả định:** `100 / 550 = 0.181818` (`18,18%`).
- **Phương pháp diễn giải:** So sánh khoảng cách giữa `ROE` và `ROE_PARENT` để nhận diện mức độ đóng góp lợi nhuận của các công ty con có NCI lớn; không đánh đồng hai chỉ tiêu và không dùng `ROE_PARENT` thay thế `ROE` chuẩn trong mô hình DuPont mặc định.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu đủ `net_income_parent`, `equity_parent_begin`, `equity_parent_end` cùng phạm vi hợp nhất và `avg_equity_parent > 0`. Nếu thiếu trường công ty mẹ (hoặc dùng BCTC riêng lẻ không tách phạm vi tương ứng) → `N/A` (`missing_input` hoặc `not_applicable` tùy bối cảnh). Nếu vốn thuộc cổ đông mẹ đầu/cuối kỳ đổi dấu dù bình quân dương, áp dụng `not_comparable` như ROE: để trống value chuẩn, chỉ trình bày tỷ lệ số học riêng kèm cảnh báo, không đưa vào benchmark.

---

## 5. Ví dụ tính toán kiểm chứng

### 5.1. Bộ số liệu giả định (`SIM_PROFIT_FULL`)

Sử dụng thống nhất bộ số liệu giả định từ [financial_formulas.md](financial_formulas.md) (đơn vị: **tỷ VND**):
- Kết quả kinh doanh: `revenue = 1.200`; `cogs = 720`; `gross_profit = 480`; `profit_before_tax = 150`; `interest_expense = 25`; `ebit = 175`; `depreciation_amortization = 50`; `ebitda = 225`; `net_income = 120`; `net_income_parent = 100`.
- Bảng cân đối kế toán: `assets_begin = 1.400`, `assets_end = 1.600` → `avg_assets = 1.500`; `equity_begin = 550`, `equity_end = 650` → `avg_equity = 600`; `equity_parent_begin = 500`, `equity_parent_end = 600` → `avg_equity_parent = 550`.

### 5.2. Bảng kết quả tính toán 7 chỉ tiêu

| Mã chỉ tiêu | Phép tính | Giá trị lưu (`ratio`) | Kết quả hiển thị |
|---|---|---:|---:|
| `gross_margin` | `480 / 1.200` | `0.400000` | `40,00%` |
| `ebit_margin` | `175 / 1.200` | `0.145833` | `14,58%` |
| `ebitda_margin` | `225 / 1.200` | `0.187500` | `18,75%` |
| `ROS` | `120 / 1.200` | `0.100000` | `10,00%` |
| `ROA` | `120 / 1.500` | `0.080000` | `8,00%` |
| `ROE` | `120 / 600` | `0.200000` | `20,00%` |
| `ROE_PARENT` | `100 / 550` | `0.181818` | `18,18%` |

### 5.3. Đối chiếu chéo DuPont trên bộ số liệu giả định

- `ROS = 120 / 1.200 = 0.10`
- `ATO = 1.200 / 1.500 = 0.80` (lần)
- `EM = 1.500 / 600 = 2.50` (lần)
- `ROE_DUPONT = 0.10 × 0.80 × 2.50 = 0.20` (`20,00%`), khớp chính xác với `ROE` trực tiếp (`0.20`) khi không làm tròn trung gian.

> **Cảnh báo sử dụng ví dụ:** Bộ số liệu trên chỉ dùng để kiểm chứng công thức tính toán; đây **không phải** số liệu thực tế của `GMD`, `VSC`, `TMS`, `PVT` hay `HAH` và tuyệt đối không được đưa vào tập dữ liệu tính trung vị ngành thật.

---

## 6. Phương pháp diễn giải khả năng sinh lời (ngành vận tải, cảng biển, logistics)

### 6.1. Nguyên tắc diễn giải cốt lõi

1. **Khung lập luận 4 bước (`WHAT → WHY → SO WHAT → WHAT NEXT`):** Không dừng ở việc mô tả "chỉ tiêu tăng/giảm". Mỗi nhận định phải nêu rõ mức độ biến động (tính bằng **điểm phần trăm** đối với tỷ lệ), động lực/giả thuyết giải thích, hàm ý đối với rủi ro hoặc hiệu quả, và hạng mục cần kiểm tra tiếp theo.
2. **Phân biệt bằng chứng với giả thuyết:** Các yếu tố gợi ý trong bảng dưới đây là **giả thuyết cần kiểm chứng**, không phải kết luận tự động. Trước khi khẳng định nguyên nhân, Skill phải đối chiếu chuỗi doanh thu, cơ cấu chi phí (common-size), dòng tiền (`CFO`), biến động tài sản, thuyết minh BCTC hoặc báo cáo thường niên và trích dẫn nguồn cụ thể. Nếu thiếu dữ liệu xác minh, phải ghi rõ *"chưa đủ bằng chứng"*.
3. **Không đánh đồng tăng trưởng kế toán với cải thiện hiệu quả:** Trường hợp doanh thu tăng nhưng `ROS` giảm (như case mô phỏng Lumen Electronics: doanh thu tăng `20,0%`, LNST tăng `8,1%`, nhưng `ROS` giảm `1,1 điểm %` từ `11,1%` xuống `10,0%` và `OCF` giảm `90,5%`) cho thấy tăng trưởng quy mô có thể đi kèm suy giảm biên lợi nhuận và áp lực chuyển hóa tiền mặt. Luôn đọc các chỉ tiêu sinh lời cùng `ocf_margin` và `ocf_to_net_income` (xem thêm [cash_flow_analysis.md](cash_flow_analysis.md)).

### 6.2. Khung rà soát nguyên nhân theo từng chỉ tiêu

| Chỉ tiêu | Khi **tăng**, cần kiểm tra các giả thuyết | Khi **giảm**, cần kiểm tra các giả thuyết | Dữ liệu / Nguồn cần đối chiếu xác minh |
|---|---|---|---|
| `gross_margin` | Giá cước/phí xếp dỡ tăng; kiểm soát tốt giá vốn; dịch chuyển cơ cấu sang mảng biên cao hơn (ví dụ khai thác cảng so với giao nhận thuần). | Chi phí nhiên liệu tăng; chi phí thuê/khai thác tàu và nhân công tăng; giá cước giảm do dư cung; khấu hao tài sản mới tăng nhanh hơn doanh thu. | Thuyết minh doanh thu & giá vốn theo phân khúc, `fuel_cost_ratio`, sản lượng TEU/tấn, báo cáo thường niên. |
| `ebit_margin` | Hiệu quả kiểm soát chi phí bán hàng và quản lý DN (`SG&A / revenue` giảm); quy mô doanh thu giúp pha loãng định phí. | Chi phí hoạt động tăng nhanh hơn doanh thu; phát sinh khoản lỗ/chi phí khác (nếu dùng EBIT theo cách cộng lại lãi vay). | Bảng common-size KQKD (`selling_expenses`, `admin_expenses`), thuyết minh chi phí hoạt động và thu nhập khác. |
| `ebitda_margin` | Năng lực tạo lợi nhuận trước khấu hao cải thiện; hiệu suất khai thác đội tàu/cầu cảng tăng. | Áp lực chi phí kinh doanh bằng tiền (nhiên liệu, thuê ngoài, vận hành) tăng mạnh làm co hẹp biên trước khấu hao. | Đối chiếu `ebit_margin`, `depreciation_amortization / revenue`, `ocf_margin` và `port_utilization`. |
| `ROS` | Khả năng chuyển doanh thu thành LNST cải thiện (biên hoạt động tăng, lãi từ công ty liên kết tăng, lãi tỷ giá hoặc chi phí lãi vay giảm). | Chi phí tài chính/lãi vay tăng, lỗ chênh lệch tỷ giá, thuế suất hiệu lực tăng hoặc lỗ từ công ty liên kết bào mòn lợi nhuận hoạt động. | Thuyết minh doanh thu/chi phí tài chính, lãi lỗ công ty liên kết, thuế TNDN và đối chiếu `ocf_to_net_income`. |
| `ROA` | Hiệu quả khai thác tài sản cải thiện (biên lợi nhuận mở rộng và/hoặc vòng quay tài sản tăng). | Tổng tài sản tăng nhanh hơn lợi nhuận (ví dụ đầu tư mở rộng cảng, đóng mới/mua tàu đang trong giai đoạn chưa chạy hết công suất) hoặc hiệu quả kinh doanh suy giảm. | Phân rã `ROA = ROS × ATO`, `asset_growth`, `fixed_asset_intensity`, `capex_to_revenue`, tiến độ dự án đầu tư. |
| `ROE` | Cải thiện đồng bộ biên sinh lời (`ROS`), vòng quay tài sản (`ATO`) và/hoặc sử dụng đòn bẩy tài chính (`EM`) hiệu quả. | LNST giảm; vốn chủ sở hữu tăng nhanh hơn lợi nhuận (phát hành thêm vốn, giữ lại lợi nhuận lớn chưa sinh lời tương xứng); đòn bẩy giảm. | Phân rã DuPont (`ROS × ATO × EM`), biến động vốn điều lệ/VCSH, `debt_to_equity`, `interest_coverage`. |
| `ROE_PARENT` | Lợi nhuận phân bổ cho cổ đông công ty mẹ tăng mạnh hơn mức tăng vốn chủ sở hữu thuộc công ty mẹ. | Tỷ phần lợi nhuận thuộc công ty mẹ giảm (do công ty con sở hữu tỷ lệ thấp chiếm tỷ trọng lãi lớn hơn hoặc công ty mẹ/công ty con sở hữu cao suy giảm lợi nhuận) hoặc vốn mẹ tăng nhanh. | Thuyết minh cơ cấu sở hữu công ty con, tỷ trọng `net_income_parent / net_income` và biến động NCI. |

### 6.3. Liên kết phân tích DuPont 3 yếu tố

Sử dụng đẳng thức DuPont (chi tiết tại [dupont_analysis.md](dupont_analysis.md)):

$$
\mathrm{ROE}=\mathrm{ROS}\times\mathrm{ATO}\times\mathrm{EM}
$$

Trong đó, các thành phần tính theo biến chuẩn trên cùng phạm vi toàn doanh nghiệp:
- `ROS = net_income / revenue` (Biên lợi nhuận ròng)
- `ATO = revenue / avg_assets` (Vòng quay tổng tài sản)
- `EM = avg_assets / avg_equity` (Hệ số nhân vốn chủ sở hữu)

Hướng dẫn đọc kết quả phân rã DuPont:
- Nếu `ROE` tăng nhờ **`ROS` tăng** (trong khi `ATO` và `EM` ổn định): tín hiệu tích cực từ hiệu quả kinh doanh và kiểm soát chi phí (cần kiểm chứng thêm bằng dòng tiền `CFO`).
- Nếu `ROE` tăng nhờ **`ATO` tăng**: doanh nghiệp nâng cao hiệu suất khai thác tài sản (đội tàu, cầu cảng, kho bãi quay vòng doanh thu tốt hơn).
- Nếu `ROE` tăng chủ yếu nhờ **`EM` tăng** trong khi `ROS` và `ROA` giảm hoặc đi ngang: cảnh báo tăng trưởng ROE phụ thuộc vào đòn bẩy nợ; bắt buộc kiểm tra kèm `debt_to_equity`, `net_debt_to_ebitda` và `interest_coverage`.

---

## 7. Phương pháp so sánh trung vị (Benchmarking)

### 7.1. Nguyên tắc phân biệt tập so sánh

- **Trung vị mẫu so sánh:** Khi tập so sánh chỉ gồm **5 doanh nghiệp do nhóm lựa chọn** (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), bắt buộc gọi là **trung vị mẫu so sánh**, tuyệt đối không gọi là trung vị toàn ngành.
- **Trung vị toàn ngành:** Chỉ được dùng khi mở rộng đủ tập doanh nghiệp niêm yết cùng mã phân ngành ICB L3 đã xác minh (không trộn ngầm hệ mã `502060` với hệ mã cũ `2770`) theo cùng nguồn và cùng phương pháp tính.
- Luôn ghi rõ `peer_set_id`, danh sách mã trong mẫu, số doanh nghiệp hợp lệ thực tế (`peer_count`), phạm vi BCTC và nêu rõ **có hay không bao gồm doanh nghiệp mục tiêu** trong tập tính trung vị (quy tắc mở rộng chi tiết tại [industry_benchmark.md](industry_benchmark.md)).

### 7.2. Quy trình 5 bước so sánh trung vị và quy ước tính tứ phân vị

1. **Chuẩn hóa cùng điều kiện:** Tính từng chỉ tiêu theo từng doanh nghiệp và từng năm; đảm bảo cùng công thức, cùng định nghĩa biến (`ebit`, `ebitda`, phạm vi `ROE`), cùng kỳ tài chính và cùng phạm vi BCTC.
2. **Lọc quan sát hợp lệ:** Loại bỏ toàn bộ giá trị `N/A`, `missing_input`, `zero_denominator`, `invalid_denominator`, `not_comparable` và dữ liệu mô phỏng (`SIM_A`, `SIM_PROFIT_FULL`). Tuyệt đối **không** thay `N/A` bằng `0`. Nếu không còn quan sát hợp lệ nào thì không tính trung vị.
3. **Tính thống kê phân vị:** Tính trung vị (`industry_median`), tứ phân vị thứ nhất (`industry_q1`), tứ phân vị thứ ba (`industry_q3`) trên tập giá trị chưa làm tròn và ghi nhận `peer_count`. Để đảm bảo kết quả nhất quán giữa Excel và Python, áp dụng phương pháp tính tứ phân vị bao gồm hai đầu mút (nội suy tuyến tính):

| Công cụ | Phương pháp tính tứ phân vị (`industry_q1`, `industry_q3`) |
|---|---|
| Excel | `QUARTILE.INC` |
| Python Pandas | `quantile(0.25)` và `quantile(0.75)`, nội suy tuyến tính (`interpolation="linear"`) |

*(Lưu ý: Quy ước tính tứ phân vị này sẽ được đối chiếu và thống nhất chính thức trên toàn bộ Skill khi hoàn thiện [industry_benchmark.md](industry_benchmark.md).)*

4. **Tính chênh lệch (`gap`):** Tính `gap = value - industry_median` (cùng đơn vị `ratio`). Khi diễn giải bằng văn bản, quy đổi chênh lệch tỷ lệ sang **điểm phần trăm** (ví dụ `0.03` đọc là *"cao hơn 3 điểm phần trăm"*, không viết mơ hồ là *"cao hơn 3%"*).
5. **Diễn giải vị thế và hạn chế:** Xác định vị thế doanh nghiệp so với trung vị và khoảng tứ phân vị (`Q1–Q3`), liên kết nguyên nhân có bằng chứng (mô hình hoạt động cảng biển vs vận tải biển vs logistics, quy mô tài sản, đòn bẩy) và nêu rõ hạn chế về quy mô mẫu (ví dụ mẫu 5 doanh nghiệp nhỏ và có cơ cấu phân khúc không hoàn toàn đồng nhất).

### 7.3. Ví dụ minh họa giả định so sánh trung vị

Giả sử `ROE` năm 2025 hoàn toàn giả định của 5 mã trong mẫu so sánh (tính bao gồm doanh nghiệp mục tiêu trong mẫu, `peer_count = 5`, áp dụng quy ước `QUARTILE.INC` / `Pandas quantile(..., interpolation="linear")`):
- Số liệu giả định: `GMD = 0.18` (`18%`), `VSC = 0.10` (`10%`), `TMS = 0.13` (`13%`), `PVT = 0.15` (`15%`), `HAH = 0.22` (`22%`).
- Sắp xếp tăng dần: `10%`, `13%`, `15%`, `18%`, `22%`.
- Kết quả thống kê mẫu so sánh:
  - **Trung vị mẫu so sánh (`industry_median`):** `0.15` (`15,00%`)
  - **Tứ phân vị (`industry_q1` / `industry_q3`):** `0.13` (`13,00%`) / `0.18` (`18,00%`)
  - **Chênh lệch (`gap`) của `GMD` giả định:** `0.18 - 0.15 = +0.03` → `GMD` giả định cao hơn trung vị mẫu so sánh **3 điểm phần trăm** (nằm tại ngưỡng `Q3` của mẫu).

---

## 8. Quy tắc xử lý ngoại lệ và kiểm soát chất lượng

### 8.1. Bảng xử lý các trường hợp biên

| Tình huống ngoại lệ | Quy tắc xử lý đầu ra | Mã `status` chuẩn | Ghi chú / Cảnh báo (`warning`) |
|---|---|---|---|
| Doanh thu hoặc mẫu số bắt buộc bằng `0` | Trả về `N/A` (để trống `value`) | `zero_denominator` | Ghi rõ tên biến mẫu số bằng `0`; không tự gán `0`. |
| LNST âm, mẫu số hợp lệ dương (`revenue > 0`, `avg_assets > 0`, `avg_equity > 0`) | Giữ nguyên giá trị `ROS`, `ROA`, `ROE` âm | `ok` | Doanh nghiệp thua lỗ; giữ nguyên dấu âm khi phân tích xu hướng và so sánh. |
| `avg_equity` (hoặc `avg_equity_parent`) âm hoặc bằng `0` | Trả về `N/A` cho `ROE` (hoặc `ROE_PARENT`) | `invalid_denominator` (nếu `< 0`) hoặc `zero_denominator` (nếu `= 0`) | Ghi rõ nguyên nhân VCSH bình quân âm/bằng 0; không diễn giải tỷ số dương cơ học khi cả LNST và VCSH cùng âm. |
| VCSH đầu kỳ và cuối kỳ đổi dấu nhưng `avg_equity > 0` (áp dụng tương tự cho `ROE_PARENT` theo vốn của cổ đông mẹ) | Gắn cảnh báo; loại khỏi benchmark | `not_comparable` | Để trống value chuẩn. Nếu hiển thị giá trị số học phải ghi riêng ngoài bảng chuẩn, kèm cảnh báo; không kết luận sinh lời tốt theo cách thông thường. |
| Thiếu số dư đầu kỳ (`assets_begin`, `equity_begin`...) | Trả về `N/A` cho `ROA`, `ROE`, `ROE_PARENT` | `missing_input` | Không thay số đầu kỳ thiếu bằng `0` hoặc lấy số cuối kỳ thay ngầm. |
| Thiếu `ebitda` công bố | Chỉ tính `ebit + depreciation_amortization` khi đủ dữ liệu khấu hao trong kỳ; nếu vẫn thiếu → `N/A` | `ok` (nếu đủ) hoặc `missing_input` (nếu thiếu) | Ghi rõ phương pháp tính trong `source`/`warning`; không dùng hao mòn lũy kế. |
| Thiếu các trường thuộc công ty mẹ (`net_income_parent`, `equity_parent_*`) | `ROE_PARENT = N/A` | `missing_input` (hoặc `not_applicable` với BCTC riêng lẻ) | Không tự động lấy `ROE` toàn doanh nghiệp điền vào `ROE_PARENT`. |
| Khác phạm vi BCTC (`consolidated` vs `separate`), khác kỳ hoặc chưa quy đổi đơn vị | Không tính/không so sánh trực tiếp | `not_comparable` | Bắt buộc chuẩn hóa hoặc tách nhóm trước khi so sánh. |
| Chỉ tiêu tài chính tính được hợp lệ nhưng thiếu dữ liệu nhóm so sánh (chưa có trung vị ngành) | **Giữ nguyên `value` của chỉ tiêu**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` | Giữ `ok` cho bản thân chỉ tiêu | Ghi cảnh báo thiếu dữ liệu benchmark và `peer_count` vào cột `warning`; **không** đánh dấu bản thân chỉ tiêu là không hợp lệ và không tự tạo trung vị giả. |

### 8.2. Kiểm tra chéo bắt buộc trước khi xuất kết quả

1. **Khớp đẳng thức DuPont:** Khi `ROS`, `ATO`, `EM`, `ROE` đều hợp lệ trên cùng phạm vi toàn doanh nghiệp và chưa làm tròn trung gian, kiểm tra `|ROE - (ROS × ATO × EM)| <= 1e-10`.
2. **Đối chiếu lợi nhuận gộp:** Kiểm tra `gross_profit ≈ revenue - cogs` trong ngưỡng sai số làm tròn của BCTC nguồn; không tự ý sửa số liệu gốc.
3. **Kiểm thử trên dữ liệu mô phỏng Lumen (`tests/sample_data.xlsx`):** Với `SIM_A` (`revenue` 2024 = `20.000.000`, `net_income` 2024 = `2.220.000`; `revenue` 2025 = `24.000.000`, `net_income` 2025 = `2.400.000`, thiếu tài sản và VCSH):
   - `ROS` 2024 kỳ vọng = `0.111` (`11,1%`); `ROS` 2025 kỳ vọng = `0.10` (`10,0%`), giảm `1,1 điểm %`.
   - `ROA` 2025 và `ROE` 2025 kỳ vọng = `N/A` (để trống `value`) với `status = missing_input`.

---

## 9. Chuẩn hóa định dạng đầu ra (`Ratio_Results`)

Kết quả tính toán các chỉ tiêu khả năng sinh lời được ghi vào bảng `Ratio_Results` theo đúng schema thống nhất tại [data_dictionary.md](data_dictionary.md) (tương thích với `scripts/generate_report.py`).

### 9.1. Ví dụ cấu trúc cơ bản

**Trường hợp 1 — Bộ dữ liệu giả định đầy đủ tại Mục 5 (`SIM_PROFIT_FULL`):**

| company_id | year | metric | value | unit | status |
|---|---:|---|---:|---|---|
| SIM_PROFIT_FULL | 2025 | ROS | 0.10 | ratio | ok |
| SIM_PROFIT_FULL | 2025 | ROA | 0.08 | ratio | ok |
| SIM_PROFIT_FULL | 2025 | ROE | 0.20 | ratio | ok |

**Trường hợp 2 — Đối chiếu đúng bộ dữ liệu kiểm thử hiện có trong `tests/sample_data.xlsx` (`SIM_A`, thiếu tài sản và VCSH):**

| company_id | year | metric | value | unit | status | warning |
|---|---:|---|---:|---|---|---|
| SIM_A | 2025 | ROS | 0.10 | ratio | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_A | 2025 | ROA | | ratio | missing_input | Thiếu assets_begin, assets_end |
| SIM_A | 2025 | ROE | | ratio | missing_input | Thiếu equity_begin, equity_end |

### 9.2. Quy định bổ sung các trường mở rộng

Khi xuất bảng kết quả hoàn chỉnh cho phân tích và so sánh ngành, bổ sung đầy đủ các cột theo schema `Ratio_Results`:
- `industry_icb_l3`: Mã ngành ICB L3 đã xác minh (lưu dạng chuỗi).
- `industry_median`, `industry_q1`, `industry_q3`: Trung vị và tứ phân vị của tập so sánh hợp lệ cùng năm, cùng công thức (tính theo quy ước `QUARTILE.INC` / `Pandas quantile`).
- `peer_count`, `peer_set_id`: Số lượng doanh nghiệp hợp lệ thực tế và mã định danh tập so sánh.
- `gap`: Chênh lệch `value - industry_median` (cùng đơn vị `ratio`).
- `source`: Nguồn BCTC/tài liệu và ghi chú phương pháp tính (đặc biệt với `ebit`, `ebitda`).
- `warning`: Lý do không tính được, cảnh báo thiếu dữ liệu benchmark, lưu ý chất lượng dữ liệu hoặc hạn chế phạm vi so sánh.
- **Quy tắc ô trống và trạng thái độc lập với benchmark:** Mọi chỉ tiêu không tính được do thiếu đầu vào hoặc mẫu số không hợp lệ đều để trống cột `value` (không điền `0`), đồng thời bắt buộc điền `status` và giải thích cụ thể tại `warning`. Riêng trường hợp bản thân chỉ tiêu tài chính tính được hợp lệ nhưng chưa có trung vị ngành, vẫn giữ nguyên `value` và `status = ok`, để trống các trường benchmark và ghi cảnh báo thiếu dữ liệu benchmark ở cột `warning`.

---

## 10. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): khung 3 tầng khả năng sinh lời (`Margin → ROA → ROE`), phân tích DuPont và cây nhân tố DuPont, kiểm tra chất lượng dữ liệu, chất lượng lợi nhuận (`NI` vs `CFO`), benchmarking và case HABECO.
- **FinTech AI Session 1** (Workshop *Phân tích dữ liệu với AI trong FinTech*, Dr. Tuan Truong): phân tích khả năng sinh lời, nguyên tắc *"doanh thu tăng chưa chắc hiệu quả tăng"*, đối chiếu lợi nhuận kế toán với dòng tiền và tình huống Lumen Electronics.
- **Example Session1** (*Financial Data Analysis Blueprint — Lumen Electronics*): chuẩn trình bày biên lợi nhuận ròng, chênh lệch theo điểm phần trăm và yêu cầu kiểm chứng kết quả.
- [data_dictionary.md](data_dictionary.md): quy ước tên biến chuẩn, khóa bảng, đơn vị, phạm vi BCTC, trường `Sources` và schema `Ratio_Results`.
- [financial_formulas.md](financial_formulas.md): hệ thống công thức 11 nhóm chỉ tiêu, biến dẫn xuất, bộ số liệu giả định kiểm chứng và quy tắc trường hợp biên.
- Tài liệu liên quan trong `references/`: [dupont_analysis.md](dupont_analysis.md), [industry_benchmark.md](industry_benchmark.md), [cash_flow_analysis.md](cash_flow_analysis.md), [ratio_interpretation.md](ratio_interpretation.md).
