# Phân tích hiệu quả hoạt động (Efficiency Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Phiên bản:** 1.1  
**Vai trò trong Skill:** [financial_formulas.md](financial_formulas.md) quy định công thức tính toán chuẩn; tài liệu này hướng dẫn Skill sử dụng kết quả 5 chỉ tiêu hiệu quả hoạt động để đánh giá năng lực khai thác tài sản, quản trị tồn kho và luân chuyển công nợ, đối chiếu với mẫu so sánh cùng ngành và đưa ra nhận định tài chính có căn cứ dữ liệu.

> **Lưu ý về dữ liệu:** Tài liệu này chỉ quy định phương pháp, công thức, khung diễn giải và kiểm thử bằng số liệu giả định/mô phỏng. Các ví dụ số học dưới đây **không phải** số liệu thực tế của `GMD`, `VSC`, `TMS`, `PVT` hoặc `HAH` và không được gộp vào mẫu ngành thật.

---

## 1. Mục tiêu phân tích hiệu quả hoạt động

1. Đánh giá khả năng của doanh nghiệp trong việc sử dụng tổng tài sản, tài sản cố định hữu hình (`net_ppe`), hàng tồn kho và công nợ thương mại để tạo ra doanh thu và duy trì hoạt động kinh doanh liên tục.
2. Theo dõi xu hướng biến động hiệu suất vận hành từng năm qua giai đoạn **2021–2025** — giai đoạn ngành vận tải, cảng biển và logistics Việt Nam chịu tác động mạnh từ chu kỳ mở rộng đội tàu/cầu cảng, biến động giá cước, giá nhiên liệu và tiến trình chuyển đổi số, logistics xanh, cảng thông minh.
3. Phân tích mối liên kết nhân quả giữa hiệu quả hoạt động với khả năng sinh lời (`ROA`, `ROE` qua mô hình DuPont), chu kỳ chuyển đổi tiền mặt (`CCC`), thanh khoản ngắn hạn và dòng tiền từ hoạt động kinh doanh (`CFO`).
4. So sánh vị thế hiệu suất khai thác với các doanh nghiệp cùng ngành, phân biệt rõ **trung vị mẫu so sánh** (5 doanh nghiệp của nhóm) với **trung vị toàn ngành** (cùng mã ICB L3) và đặc thù từng phân khúc (khai thác cảng, vận tải biển, giao nhận logistics).
5. Đề xuất các giải pháp tối ưu công suất khai thác tài sản, kiểm soát tồn kho vật tư/nhiên liệu và chính sách tín dụng thương mại có căn cứ từ dữ liệu.

---

## 2. Hệ thống 5 chỉ tiêu hiệu quả hoạt động chuẩn

Nhóm hiệu quả hoạt động gồm đúng **5 mã chỉ tiêu chính thức** thống nhất với mục 3 của [financial_formulas.md](financial_formulas.md). Giữ nguyên chính xác tên mã (phân biệt chữ hoa/chữ thường) và đơn vị lưu trữ (`times` — lần) để đồng bộ giữa tài liệu, Excel đầu ra (`Financials`, `Formula_Index`, `Ratio_Results`) và mã Python:

1. `ATO` — Vòng quay tổng tài sản (*Asset Turnover*) — Đơn vị: `times` (lần)
2. `fixed_asset_turnover` — Vòng quay tài sản cố định hữu hình (*Fixed Asset Turnover*) — Đơn vị: `times` (lần)
3. `inventory_turnover` — Vòng quay hàng tồn kho (*Inventory Turnover*) — Đơn vị: `times` (lần)
4. `receivables_turnover` — Vòng quay khoản phải thu (*Receivables Turnover*) — Đơn vị: `times` (lần)
5. `payables_turnover` — Vòng quay khoản phải trả (*Payables Turnover*) — Đơn vị: `times` (lần)

> **Lưu ý về biến thể theo doanh thu bán chịu / mua chịu:** Hai chỉ tiêu `receivables_turnover_credit` và `payables_turnover_credit` thuộc nhóm vốn lưu động ở mục 7 của [financial_formulas.md](financial_formulas.md) và [working_capital.md](working_capital.md); được trình bày liên kết khi có dữ liệu thuyết minh hợp lệ nhưng **không** coi là hai mã chính thức bổ sung của nhóm 5 chỉ tiêu này.

---

## 3. Dữ liệu đầu vào và quy tắc chuẩn hóa

### 3.1. Danh mục biến đầu vào và biến dẫn xuất chuẩn

Toàn bộ tên biến tuân thủ [data_dictionary.md](data_dictionary.md) (chữ thường, `snake_case`), lấy từ Báo cáo kết quả hoạt động kinh doanh (KQKD), Bảng cân đối kế toán (BCĐKT) và Thuyết minh BCTC:

| Nhóm biến | Tên biến chuẩn | Ý nghĩa | Nguồn BCTC |
|---|---|---|---|
| **Biến lưu lượng (KQKD)** | `revenue`, `cogs` | Doanh thu thuần; Giá vốn hàng bán (ghi nhận theo độ lớn chi phí dương) | Báo cáo KQKD |
| **Biến số dư (BCĐKT)** | `assets_begin`, `assets_end` | Tổng tài sản đầu kỳ và cuối kỳ | BCĐKT |
| **Biến số dư (BCĐKT)** | `net_ppe_begin`, `net_ppe_end` | Giá trị ghi sổ thuần TSCĐ hữu hình đầu kỳ và cuối kỳ (không gồm TSCĐ vô hình hay toàn bộ TSDH) | BCĐKT / Thuyết minh |
| **Biến số dư (BCĐKT)** | `inventory_begin`, `inventory_end` | Hàng tồn kho thuần sau dự phòng đầu kỳ và cuối kỳ | BCĐKT |
| **Biến số dư (BCĐKT)** | `receivables_begin`, `receivables_end` | Phải thu thương mại khách hàng đầu kỳ và cuối kỳ (nhất quán phạm vi ngắn/dài hạn và cách xử lý dự phòng) | BCĐKT / Thuyết minh |
| **Biến số dư (BCĐKT)** | `payables_begin`, `payables_end` | Phải trả thương mại người bán đầu kỳ và cuối kỳ (không dùng toàn bộ nợ phải trả) | BCĐKT / Thuyết minh |
| **Biến dẫn xuất bình quân** | `avg_assets`, `avg_net_ppe`, `avg_inventory`, `avg_receivables`, `avg_payables` | Số dư bình quân kỳ: `(đầu kỳ + cuối kỳ) / 2` (tự động tính trong Python/Excel, không nhập tay) | Tính từ BCĐKT |
| **Biến bổ trợ (nếu có)** | `credit_sales`, `purchases` | Doanh thu bán chịu và giá trị mua chịu trong kỳ đúng phạm vi (tuyệt đối không tự suy từ `revenue` hay `cogs`) | Thuyết minh BCTC |

### 3.2. Quy tắc chuẩn hóa dữ liệu

- **Bắt buộc dùng số dư bình quân `(đầu kỳ + cuối kỳ) / 2`:** Tử số (`revenue`, `cogs`) là dòng phát sinh cả kỳ, do đó mẫu số phải là số dư bình quân cùng kỳ. Để tính cho năm **2021**, bắt buộc thu thập số dư cuối năm **2020** (tương đương đầu kỳ 2021). Nếu thiếu một trong hai mốc đầu kỳ hoặc cuối kỳ, chỉ tiêu phụ thuộc trả về `N/A` (`missing_input`), **không** lấy số cuối kỳ thay cho số bình quân.
- **Phạm vi BCTC:** Ưu tiên BCTC hợp nhất năm đã kiểm toán (`statement_scope = consolidated`, `audited = true`). Nếu không có BCTC hợp nhất, sử dụng BCTC riêng lẻ (`separate`) và ghi rõ phạm vi, lý do, tình trạng kiểm toán. Không trộn hai phạm vi khác nhau trong cùng phép tính hoặc bảng so sánh.
- **Tiền tệ và đơn vị (`currency`, `unit`):** Quy đổi toàn bộ số tiền về cùng đơn vị chuẩn (`giá trị gốc × unit` đúng một lần) trước khi tính toán. Không so sánh kỳ bất thường (ví dụ báo cáo 6 tháng hoặc 9 tháng) với kỳ đủ năm 12 tháng nếu chưa có quy ước chuẩn hóa; không cộng dồn các hệ số quý để ra năm.
- **Quy tắc làm tròn:** Giữ nguyên số thực chưa làm tròn trong toàn bộ quá trình tính toán trung gian và đối chiếu chéo; chỉ làm tròn **2 chữ số thập phân** khi hiển thị báo cáo.

---

## 4. Công thức, ý nghĩa và quy tắc áp dụng cho từng chỉ tiêu

### 4.1. Bảng tổng hợp công thức chuẩn

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu / hiển thị | Lưu ý đặc thù ngành vận tải, cảng biển, logistics |
|---|---|---|---|---|
| `ATO` | Vòng quay tổng tài sản | `revenue / avg_assets` | `times` (`0.80` → `0,80` lần) | Phản ánh hiệu suất tạo doanh thu của toàn bộ quy mô tài sản; thường giảm tạm thời khi doanh nghiệp đầu tư mới tàu biển hoặc mở rộng bến cảng chưa chạy hết công suất. |
| `fixed_asset_turnover` | Vòng quay TSCĐ hữu hình | `revenue / avg_net_ppe` | `times` (`1.333333` → `1,33` lần) | Đo lường hiệu quả khai thác đội tàu, cẩu bờ, bến bãi và kho vận; chịu ảnh hưởng mạnh bởi tuổi tàu, mức độ khấu hao lũy kế và chính sách thuê ngoài phương tiện. |
| `inventory_turnover` | Vòng quay hàng tồn kho | `cogs / avg_inventory` | `times` (`7.20` → `7,20` lần) | Tồn kho trong ngành chủ yếu là nhiên liệu tàu biển (bunker), dầu mỡ, vật tư và phụ tùng bảo trì chứ không phải hàng hóa thương mại; chịu tác động từ biến động giá dầu. |
| `receivables_turnover` | Vòng quay khoản phải thu | `revenue / avg_receivables` | `times` (`6.666667` → `6,67` lần) | Proxy đo tốc độ thu hồi công nợ cước vận tải, xếp dỡ và lưu kho; chịu tác động từ kỳ đối soát chứng từ điện tử (e-Port, e-DO) và điều khoản tín dụng với hãng tàu/chủ hàng. |
| `payables_turnover` | Vòng quay khoản phải trả | `cogs / avg_payables` | `times` (`9.00` → `9,00` lần) | Proxy đo tốc độ thanh toán cho nhà cung cấp nhiên liệu, dịch vụ cảng và thuê tàu; phản ánh khả năng tận dụng tín dụng thương mại hoặc áp lực thanh khoản. |

### 4.2. Đặc tả chi tiết từng chỉ tiêu

#### 1) `ATO` — Vòng quay tổng tài sản
- **Định nghĩa:** Đo lường lượng doanh thu thuần tạo ra trên mỗi đồng tổng tài sản bình quân của doanh nghiệp trong kỳ.
- **Công thức:** `ATO = revenue / avg_assets` (với `avg_assets = (assets_begin + assets_end) / 2`).
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `1.200 / 1.500 = 0,80` lần.
- **Phương pháp diễn giải & đặc thù ngành:** `ATO` tăng có thể do doanh thu tăng nhanh hơn tài sản hoặc quy mô tài sản giảm; không tự kết luận hiệu suất vận hành cải thiện nếu chưa kiểm chứng. Trong ngành vận tải và cảng biển, việc đầu tư thêm tàu, bến cảng hoặc kho bãi làm mẫu số (`avg_assets`) tăng ngay trong kỳ xây dựng cơ bản trước khi phát sinh đủ doanh thu. Cần kiểm tra tiến độ chạy thử dự án, sản lượng TEU/tấn thông qua, giá cước và liên kết với mô hình DuPont (`ROA = ROS × ATO`; `ROE = ROS × ATO × EM`).
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `avg_assets > 0`, đủ cả `assets_begin` và `assets_end`; kiểm tra ngoại lệ nếu `revenue < 0`.

#### 2) `fixed_asset_turnover` — Vòng quay TSCĐ hữu hình
- **Định nghĩa:** Đo lường lượng doanh thu thuần tạo ra trên mỗi đồng giá trị ghi sổ thuần bình quân của tài sản cố định hữu hình.
- **Công thức:** `fixed_asset_turnover = revenue / avg_net_ppe` (với `avg_net_ppe = (net_ppe_begin + net_ppe_end) / 2`).
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `1.200 / 900 = 1,333333...` (hiển thị `1,33` lần).
- **Phương pháp diễn giải & đặc thù ngành:** Cần kiểm tra tuổi đội tàu, chính sách khấu hao, thanh lý tàu cũ, tỷ trọng thuê tàu/thiết bị ngoài và tiến độ mở rộng cảng. Chỉ tiêu cao do đội tàu/thiết bị đã khấu hao gần hết hoặc do mô hình thuê ngoài nhiều không đồng nghĩa hiệu quả vận hành thực chất cao hơn. Không so sánh máy móc doanh nghiệp sở hữu nhiều hạ tầng cảng/tàu (`GMD`, `VSC`, `PVT`, `HAH`) với doanh nghiệp giao nhận ít tài sản cố định (`TMS`).
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `avg_net_ppe > 0`; không dùng tổng tài sản dài hạn hoặc nguyên giá TSCĐ thay cho giá trị thuần (`net_ppe`).

#### 3) `inventory_turnover` — Vòng quay hàng tồn kho
- **Định nghĩa:** Đo lường số vòng luân chuyển của hàng tồn kho bình quân thông qua giá vốn hàng bán trong kỳ.
- **Công thức:** `inventory_turnover = cogs / avg_inventory` (với `avg_inventory = (inventory_begin + inventory_end) / 2`).
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `720 / 100 = 7,20` lần.
- **Phương pháp diễn giải & đặc thù ngành:** Trong doanh nghiệp cảng biển và vận tải biển, hàng tồn kho chủ yếu gồm nhiên liệu tàu biển (dầu FO/DO), dầu nhờn, vật tư và phụ tùng sửa chữa tàu/cẩu. Vòng quay tăng giúp giảm vốn lưu động bị ứ đọng nhưng nếu quá cao có thể phản ánh mức dự trữ nhiên liệu/phụ tùng thấp, tiềm ẩn rủi ro gián đoạn khai thác. Cần đối chiếu biến động giá nhiên liệu thế giới, an toàn vận hành và dự phòng giảm giá hàng tồn kho.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `avg_inventory > 0` và `cogs > 0`. Nếu doanh nghiệp dịch vụ logistics thuần xác nhận mô hình không có hàng tồn kho (`inventory_begin = 0` và `inventory_end = 0`), ghi nhận trạng thái `not_applicable` (`N/A`); nếu có tồn kho nhưng thiếu số liệu, ghi `missing_input`, không tự điền `0`.

#### 4) `receivables_turnover` — Vòng quay khoản phải thu
- **Định nghĩa:** Đo lường tốc độ thu hồi công nợ khách hàng trong kỳ dựa trên proxy doanh thu thuần.
- **Công thức:** `receivables_turnover = revenue / avg_receivables` (với `avg_receivables = (receivables_begin + receivables_end) / 2`).
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `1.200 / 180 = 6,666667...` (hiển thị `6,67` lần).
- **Phương pháp diễn giải & đặc thù ngành:** Khi thuyết minh BCTC công bố rõ doanh thu bán chịu (`credit_sales`) cùng phạm vi, có thể tính bổ trợ `receivables_turnover_credit = credit_sales / avg_receivables` (ví dụ `900 / 180 = 5,00` lần) nhưng không thay thế mã proxy chuẩn. Cần đối chiếu điều khoản thanh toán cước vận tải/xếp dỡ, tiến độ đối soát chứng từ điện tử (e-Port, e-DO), tuổi nợ quá hạn, dự phòng phải thu khó đòi và dòng tiền kinh doanh (`CFO`). Vòng quay tăng chưa chắc do thu hồi công nợ tốt hơn nếu cơ cấu dịch vụ hoặc tỷ trọng bán chịu thay đổi.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `revenue > 0` và `avg_receivables > 0`; chỉ lấy khoản phải thu thương mại khách hàng, không dùng toàn bộ tổng khoản phải thu.

#### 5) `payables_turnover` — Vòng quay khoản phải trả
- **Định nghĩa:** Đo lường tốc độ thanh toán công nợ cho nhà cung cấp trong kỳ dựa trên proxy giá vốn hàng bán.
- **Công thức:** `payables_turnover = cogs / avg_payables` (với `avg_payables = (payables_begin + payables_end) / 2`).
- **Đơn vị:** `times` (lần).
- **Ví dụ giả định:** `720 / 80 = 9,00` lần.
- **Phương pháp diễn giải & đặc thù ngành:** Giá vốn hàng bán không đồng nghĩa với số tiền thực chi trả nhà cung cấp hay giá trị mua chịu. Khi có giá trị mua chịu (`purchases`) đúng phạm vi, có thể tính bổ trợ `payables_turnover_credit = purchases / avg_payables` (ví dụ `600 / 80 = 7,50` lần) nhưng không trộn lẫn hai phương pháp. Vòng quay tăng có thể do doanh nghiệp thanh toán sớm hoặc bị nhà cung cấp siết hạn mức tín dụng; vòng quay giảm có thể do tận dụng được tín dụng thương mại thuận lợi hoặc đang gặp áp lực thanh khoản. Cần đối chiếu điều khoản thanh toán với nhà cung cấp nhiên liệu, chủ tàu cho thuê, dịch vụ cảng và dòng tiền `CFO`.
- **Điều kiện áp dụng & ngoại lệ:** Yêu cầu `cogs > 0` và `avg_payables > 0`; chỉ dùng phải trả người bán thương mại, không dùng toàn bộ nợ phải trả.

---

## 5. Ví dụ tính toán kiểm chứng và đối chiếu chéo

### 5.1. Bộ số liệu giả định (`SIM_EFF_FULL`)

Sử dụng thống nhất bộ số liệu giả định từ [financial_formulas.md](financial_formulas.md) cho mã kiểm thử `SIM_EFF_FULL`, năm 2025 (đơn vị: **tỷ VND**):
- **KQKD:** `revenue = 1.200`; `cogs = 720`; `net_income = 120` (bổ trợ: `credit_sales = 900`; `purchases = 600`).
- **BCĐKT (đầu kỳ / cuối kỳ → bình quân):**
  - `assets_begin = 1.400`, `assets_end = 1.600` $\rightarrow$ `avg_assets = 1.500`
  - `net_ppe_begin = 800`, `net_ppe_end = 1.000` $\rightarrow$ `avg_net_ppe = 900`
  - `inventory_begin = 90`, `inventory_end = 110` $\rightarrow$ `avg_inventory = 100`
  - `receivables_begin = 160`, `receivables_end = 200` $\rightarrow$ `avg_receivables = 180`
  - `payables_begin = 70`, `payables_end = 90` $\rightarrow$ `avg_payables = 80`
  - `equity_begin = 550`, `equity_end = 650` $\rightarrow$ `avg_equity = 600`

### 5.2. Bảng kết quả tính toán 5 chỉ tiêu

| Mã chỉ tiêu | Phép tính | Giá trị lưu chưa làm tròn | Đơn vị lưu | Kết quả hiển thị |
|---|---|---:|---|---:|
| `ATO` | `1.200 / 1.500` | `0.80` | `times` | `0,80` lần |
| `fixed_asset_turnover` | `1.200 / 900` | `1.333333...` | `times` | `1,33` lần |
| `inventory_turnover` | `720 / 100` | `7.20` | `times` | `7,20` lần |
| `receivables_turnover` | `1.200 / 180` | `6.666667...` | `times` | `6,67` lần |
| `payables_turnover` | `720 / 80` | `9.00` | `times` | `9,00` lần |

### 5.3. Đối chiếu chéo với nhóm Vốn lưu động và DuPont

- **Liên kết nhóm vốn lưu động (chu kỳ chuẩn 365 ngày tại [working_capital.md](working_capital.md)):**
  - `DSO = 365 / receivables_turnover = 365 / 6.666667... = 54.75` ngày.
  - `DIO = 365 / inventory_turnover = 365 / 7.20 = 50.694444...` ngày (`50,69` ngày).
  - `DPO = 365 / payables_turnover = 365 / 9.00 = 40.555556...` ngày (`40,56` ngày).
  - `CCC = DSO + DIO - DPO = 64.888889...` ngày (`64,89` ngày).
  - *(Chỉ áp dụng quan hệ nghịch đảo này khi các vòng quay dương và sử dụng cùng phương pháp proxy).*
- **Liên kết phân tích DuPont 3 yếu tố:**
  - `ROS = 120 / 1.200 = 0.10`; `ATO = 0.80`; `EM = 1.500 / 600 = 2.50`.
  - `ROA = ROS × ATO = 0.10 × 0.80 = 0.08` (`120 / 1.500`, khớp chính xác).
  - `ROE = ROS × ATO × EM = 0.10 × 0.80 × 2.50 = 0.20` (`120 / 600`, khớp chính xác).

> **Cảnh báo sử dụng ví dụ:** Toàn bộ dữ liệu `SIM_EFF_FULL` trên là số liệu giả định phục vụ kiểm thử công thức và mã Python; tuyệt đối không gộp vào tập mẫu benchmark thực tế của 5 doanh nghiệp.

---

## 6. Phương pháp diễn giải hiệu quả hoạt động (ngành vận tải, cảng biển, logistics)

### 6.1. Nguyên tắc diễn giải cốt lõi

1. **Khung lập luận 4 bước (`WHAT → WHY → SO WHAT → WHAT NEXT`):** Nêu rõ trị số và mức thay đổi theo thời gian (đơn vị: **lần**), phân tích giả thuyết nguyên nhân từ biến động tử số (`revenue`, `cogs`) và mẫu số (`avg_*`), đánh giá tác động đến khả năng sinh lời (`ROA`, `ROE`) và dòng tiền (`CFO`), đồng thời chỉ rõ dữ liệu cần kiểm tra xác minh.
2. **Không mặc định vòng quay cao luôn tốt:** Vòng quay tài sản cố định cao do tài sản đã khấu hao hết hoặc vòng quay tồn kho cao do dự trữ nhiên liệu/phụ tùng thiếu hụt có thể ẩn chứa rủi ro vận hành. Mọi nhận định nguyên nhân phải có bằng chứng từ BCTC, thuyết minh, sản lượng khai thác hoặc báo cáo thường niên.
3. **Đọc đồng bộ đa chiều:** Luôn phân tích các chỉ tiêu vòng quay cùng biên lợi nhuận (`gross_margin`, `ROS`), hiệu suất sinh lời (`ROA`), dòng tiền hoạt động (`CFO`), thanh khoản ngắn hạn và chu kỳ chuyển đổi tiền mặt (`CCC`).

### 6.2. Khung rà soát nguyên nhân theo từng chỉ tiêu

| Chỉ tiêu | Khi **tăng**, cần kiểm tra các giả thuyết | Khi **giảm**, cần kiểm tra các giả thuyết | Dữ liệu / Nguồn cần đối chiếu xác minh |
|---|---|---|---|
| `ATO` | Doanh thu tăng nhờ giá cước/sản lượng phục hồi hoặc tối ưu công suất khai thác; hoặc quy mô tổng tài sản thu hẹp do thanh lý tài sản, giảm tiền/công nợ. | Đầu tư CAPEX lớn (đóng tàu mới, mở rộng cầu cảng, kho bãi thông minh) làm tổng tài sản tăng nhanh hơn doanh thu; hoặc công suất khai thác dư thừa, giá cước giảm. | Báo cáo thường niên (sản lượng TEU/tấn, công suất cảng), thuyết minh XDCB dở dang, bảng DuPont (`ROA = ROS × ATO`). |
| `fixed_asset_turnover` | Khai thác vượt công suất thiết kế, giá cước tăng, đẩy mạnh thuê ngoài phương tiện/kho bãi, hoặc TSCĐ hữu hình đã khấu hao lũy kế lớn làm giá trị thuần giảm. | Tiếp nhận tàu mới hoặc đưa bến cảng mới vào vận hành giai đoạn đầu chưa lấp đầy công suất; thị trường vận tải trầm lắng làm doanh thu sụt giảm. | Thuyết minh TSCĐ hữu hình (nguyên giá, khấu hao lũy kế), tuổi đội tàu, chi phí thuê ngoài trong giá vốn. |
| `inventory_turnover` | Quản trị vật tư/nhiên liệu tinh gọn, giá vốn tăng theo giá dầu trong khi lượng dự trữ giảm; hoặc mức dự trữ vật tư bảo trì đang ở ngưỡng thấp. | Tích trữ nhiên liệu dự phòng khi giá dầu biến động; vật tư/phụ tùng chậm luân chuyển; hoặc sản lượng vận tải/xếp dỡ giảm làm giá vốn giảm. | Thuyết minh hàng tồn kho, dự phòng giảm giá hàng tồn kho, biến động giá nhiên liệu bunker và chi phí bảo trì. |
| `receivables_turnover` | Thu hồi công nợ nhanh hơn nhờ số hóa quy trình đối soát (e-Port, e-DO), siết chặt tín dụng khách hàng; hoặc tỷ trọng doanh thu thu tiền ngay tăng lên. | Khách hàng (hãng tàu, chủ hàng) chậm thanh toán, nới lỏng thời hạn tín dụng để giữ thị phần, hoặc phát sinh nợ quá hạn/nợ khó đòi. | Thuyết minh phải thu khách hàng, dự phòng phải thu khó đòi, chỉ số `DSO` và báo cáo LCTT (`CFO`). |
| `payables_turnover` | Doanh nghiệp thanh toán sớm để hưởng chiết khấu, giảm thời hạn tín dụng được cấp, hoặc giá vốn tăng mạnh cuối kỳ. | Tận dụng tốt hơn chính sách tín dụng thương mại của nhà cung cấp nhiên liệu/thuê tàu; hoặc doanh nghiệp chậm trả nợ do áp lực thanh khoản. | Thuyết minh phải trả người bán, điều khoản thanh toán nhà cung cấp, chỉ số `DPO` và khả năng thanh toán ngắn hạn. |

---

## 7. Phương pháp so sánh trung vị (Benchmarking)

### 7.1. Nguyên tắc phân biệt tập so sánh và phân khúc

- **Trung vị mẫu so sánh:** Khi tập so sánh chỉ gồm **5 doanh nghiệp của nhóm** (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), bắt buộc gọi là **trung vị mẫu so sánh**, tuyệt đối không gọi là trung vị toàn ngành.
- **Trung vị toàn ngành:** Chỉ sử dụng khi mở rộng đủ tập doanh nghiệp niêm yết cùng mã phân ngành ICB L3 đã xác minh (không tự gán mã ICB hoặc trộn các phiên bản mã phân ngành khác nhau).
- **Lưu ý đặc thù phân khúc:** Trong nhóm 5 doanh nghiệp, mô hình tài sản của nhóm khai thác cảng (`GMD`, `VSC`), vận tải biển (`PVT`, `HAH`) và giao nhận logistics (`TMS`) có tỷ trọng TSCĐ hữu hình và tồn kho khác biệt rõ rệt; cần nêu rõ đặc thù phân khúc và hạn chế cỡ mẫu nhỏ khi nhận xét vị thế.

### 7.2. Quy trình 5 bước so sánh trung vị và tính tứ phân vị

1. **Chuẩn hóa điều kiện:** Tính riêng từng chỉ tiêu, từng năm trên các doanh nghiệp có cùng định nghĩa biến, cùng kỳ báo cáo đủ năm, cùng phạm vi BCTC, cùng phương pháp proxy và cùng đơn vị chuẩn.
2. **Lọc quan sát hợp lệ:** Chỉ đưa vào tập tính trung vị các giá trị hữu hạn có `status = ok`. Loại bỏ toàn bộ giá trị `N/A`, `missing_input`, `zero_denominator`, `invalid_denominator`, `not_applicable`, `not_comparable` và dữ liệu mô phỏng (`SIM_EFF_FULL`, `SIM_A`). Tuyệt đối **không** thay `N/A` bằng `0`.
3. **Tính thống kê phân vị trên số liệu chưa làm tròn:**

| Công cụ | Phương pháp tính `industry_median`, `industry_q1`, `industry_q3` |
|---|---|
| Excel | `MEDIAN`, `QUARTILE.INC(..., 1)` và `QUARTILE.INC(..., 3)` |
| Python Pandas | `median()`, `quantile(0.25, interpolation="linear")` và `quantile(0.75, interpolation="linear")` |

4. **Tính chênh lệch (`gap`):** Tính `gap = value - industry_median`. Toàn bộ 5 chỉ tiêu nhóm hiệu quả hoạt động đều diễn giải chênh lệch bằng đơn vị **lần** (ví dụ `+0,15` lần hoặc `-0,25` lần, tuyệt đối **không** viết là *điểm phần trăm*).
5. **Ghi nhận đầy đủ siêu dữ liệu benchmark:** Luôn báo cáo kèm `peer_set_id`, danh sách mã trong mẫu, `peer_count` (số doanh nghiệp hợp lệ thực tế) và nêu rõ **có hay không bao gồm doanh nghiệp mục tiêu** trong mẫu tính trung vị.

### 7.3. Ví dụ minh họa giả định so sánh trung vị

> **Lưu ý:** Toàn bộ số liệu dưới đây là **số liệu giả định** dùng để minh họa cách tính `Q1`, `Trung vị`, `Q3` và `gap` cho nhóm 5 doanh nghiệp, **không phải** số liệu thực tế.

Giả sử chỉ tiêu **`ATO` năm 2025** (đơn vị: `lần`) của 5 doanh nghiệp trong mẫu so sánh lần lượt là:

| Doanh nghiệp | `ATO` giả định (lần) | So với trung vị mẫu so sánh (`gap`) |
|---|---:|---:|
| `GMD` | `0,70` | `-0,10` lần |
| `VSC` | `0,60` | `-0,20` lần |
| `TMS` | `1,20` | `+0,40` lần |
| `PVT` | `0,80` | `0,00` lần |
| `HAH` | `1,00` | `+0,20` lần |

Sắp xếp theo thứ tự tăng dần: `0,60` (`VSC`), `0,70` (`GMD`), `0,80` (`PVT`), `1,00` (`HAH`), `1,20` (`TMS`).

- **Tứ phân vị 1 (`Q1`):** `0,70` lần
- **Trung vị mẫu so sánh (`industry_median`):** `0,80` lần
- **Tứ phân vị 3 (`Q3`):** `1,00` lần
- **Số doanh nghiệp hợp lệ (`peer_count`):** `5`

**Cách diễn giải mẫu:** `TMS` giả định đạt `ATO = 1,20` lần, cao hơn trung vị mẫu so sánh `0,40` lần (`gap = 1,20 - 0,80 = +0,40` lần). Tuy nhiên, cần xem xét sự khác biệt về mô hình kinh doanh và mức độ thâm dụng tài sản (doanh nghiệp giao nhận logistics ít TSCĐ so với doanh nghiệp sở hữu hạ tầng cảng biển và đội tàu) trước khi kết luận `TMS` hoạt động hiệu quả hơn.

---

## 8. Quy tắc xử lý ngoại lệ và kiểm soát chất lượng

### 8.1. Bảng xử lý các trường hợp biên

| Tình huống ngoại lệ | Quy tắc xử lý đầu ra | Mã `status` chuẩn | Ghi chú / Cảnh báo (`warning`) |
|---|---|---|---|
| Mẫu số bình quân bằng `0` (`avg_assets = 0`, `avg_net_ppe = 0`...) | Trả về `N/A` (để trống `value`) | `zero_denominator` | Không gán `0` cho chỉ tiêu vòng quay. |
| Mẫu số bình quân âm (`avg_* < 0`) | Trả về `N/A` | `invalid_denominator` | Số dư tài sản/công nợ bình quân âm là bất thường; cần kiểm tra lại BCTC nguồn. |
| Thiếu số dư đầu kỳ hoặc cuối kỳ (ví dụ thiếu số cuối năm 2020 khi tính cho 2021) | Chỉ tiêu phụ thuộc trả về `N/A`; các chỉ tiêu đủ hai mốc số dư vẫn tính bình thường | `missing_input` | Tuyệt đối không lấy số cuối kỳ thay cho số dư bình quân. |
| Doanh nghiệp dịch vụ thuần không có tồn kho (`inventory_begin = 0` và `inventory_end = 0` hợp lệ) | `inventory_turnover` trả về `N/A` | `not_applicable` | Phân biệt rõ mô hình không phát sinh tồn kho (`not_applicable`) với thiếu dữ liệu (`missing_input`). |
| Doanh thu bằng `0` (`revenue = 0`) khi tính `ATO` hoặc `fixed_asset_turnover` | Có thể bằng `0.00` nếu dữ liệu được xác nhận hợp lệ | `ok` (kèm cảnh báo) | Xác nhận trên thuyết minh doanh nghiệp không có doanh thu phát sinh hợp lệ (ví dụ giai đoạn chưa vận hành thương mại). |
| Giá vốn bằng `0` (`cogs = 0`) khi tính `inventory_turnover` hoặc `payables_turnover` | Trả về `N/A` (để trống `value`) | `invalid_input` *(hoặc theo mã nhóm thống nhất)* | Không dùng `zero_denominator` vì tử số không phải mẫu số; cần kiểm tra lại phân loại chi phí giá vốn. |
| Doanh thu bằng `0` (`revenue = 0`) khi tính `receivables_turnover` | Trả về `N/A` (để trống `value`) | `invalid_input` *(hoặc theo mã nhóm thống nhất)* | Không dùng `zero_denominator` vì tử số không phải mẫu số; kiểm tra tính nhất quán giữa doanh thu và công nợ phải thu. |
| Doanh thu hoặc giá vốn âm bất thường (`revenue < 0` hoặc `cogs < 0`) | Trả về `N/A` và cảnh báo kiểm tra dữ liệu | `invalid_input` *(hoặc theo mã nhóm thống nhất)* | Không sử dụng `zero_denominator`; kiểm tra lại dấu và BCTC nguồn. |
| Khác phạm vi BCTC (`consolidated` vs `separate`), khác độ dài kỳ kế toán hoặc chưa quy đổi đơn vị | Không so sánh trực tiếp | `not_comparable` | Chuẩn hóa về cùng phạm vi, độ dài kỳ và đơn vị tiền tệ trước khi tính. |
| Chỉ tiêu tính được hợp lệ nhưng thiếu dữ liệu nhóm so sánh | **Giữ nguyên `value` của chỉ tiêu**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` | Giữ `ok` cho bản thân chỉ tiêu | Ghi cảnh báo thiếu dữ liệu benchmark và `peer_count` vào cột `warning`. |

### 8.2. Kiểm tra chéo trên dữ liệu hợp lệ (`tests/test_formulas.py`)

Khi triển khai kiểm thử tự động trên dữ liệu hợp lệ (chưa làm tròn), đảm bảo các đẳng thức sau thỏa mãn trong ngưỡng sai số dấu phẩy động (`rel_tol = 1e-10`):
- `math.isclose(ROA, ROS * ATO, rel_tol=1e-10)`
- `math.isclose(ROE, ROS * ATO * EM, rel_tol=1e-10)`
- `math.isclose(DSO * receivables_turnover, 365.0, rel_tol=1e-10)` (khi `receivables_turnover > 0`)
- `math.isclose(DIO * inventory_turnover, 365.0, rel_tol=1e-10)` (khi `inventory_turnover > 0`)
- `math.isclose(DPO * payables_turnover, 365.0, rel_tol=1e-10)` (khi `payables_turnover > 0`)

### 8.3. Các ca kiểm thử bắt buộc

> **Nguyên tắc kiểm thử:** Với các ca **2–5**, lấy **Ca 1** (`SIM_EFF_FULL`) làm bộ dữ liệu nền và chỉ thay đổi đúng các biến cần kiểm tra để tránh phát sinh lỗi thiếu đầu vào ngoài dự kiến.

| Ca | Tình huống kiểm thử | Kết quả kỳ vọng |
|---:|---|---|
| 1 | Đầy đủ dữ liệu `SIM_EFF_FULL` | Cả 5 chỉ tiêu hợp lệ (`status = ok`) |
| 2 | Thiếu `assets_begin` | `ATO = N/A`, `status = missing_input` |
| 3 | Tồn kho bình quân bằng `0` (`avg_inventory = 0`), chỉ tiêu vẫn áp dụng | `inventory_turnover = N/A`, `status = zero_denominator` |
| 4 | Phải trả bình quân âm (`avg_payables < 0`) | `payables_turnover = N/A`, `status = invalid_denominator` |
| 5 | Thiếu doanh thu bán chịu (`credit_sales`) và mua chịu (`purchases`) | Cả 5 chỉ tiêu proxy vẫn tính bình thường |
| 6 | Khác phạm vi BCTC hoặc phương pháp proxy | Không gộp benchmark (`status = not_comparable`) |
| 7 | Thiếu dữ liệu benchmark | Giữ nguyên kết quả hợp lệ (`status = ok`), bổ sung cảnh báo thiếu dữ liệu nhóm so sánh |

---

## 9. Chuẩn hóa định dạng đầu ra (`Ratio_Results`)

Kết quả tính toán được xuất vào bảng `Ratio_Results` theo đúng schema tại [data_dictionary.md](data_dictionary.md). Trong dữ liệu máy đọc, `value` lưu dạng **số thuần túy** chưa làm tròn (không chứa dấu phân cách hàng nghìn dạng chuỗi hay chữ `"lần"`).

### 9.1. Ví dụ minh họa trên bộ dữ liệu giả định `SIM_EFF_FULL` (năm 2025)

| company_id | year | metric | value | unit | status | warning |
|---|---:|---|---:|---|---|---|
| SIM_EFF_FULL | 2025 | ATO | 0.80 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_EFF_FULL | 2025 | fixed_asset_turnover | 1.3333333333 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_EFF_FULL | 2025 | inventory_turnover | 7.20 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_EFF_FULL | 2025 | receivables_turnover | 6.6666666667 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |
| SIM_EFF_FULL | 2025 | payables_turnover | 9.00 | times | ok | Thiếu dữ liệu nhóm so sánh (chưa có benchmark) |

### 9.2. Quy định các trường mở rộng

Bổ sung đầy đủ các cột theo schema chuẩn: `industry_icb_l3`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `source`, `warning`. Khi thiếu dữ liệu đầu vào hoặc mẫu số không hợp lệ, để trống ô `value`, điền mã trạng thái chuẩn vào `status` và giải thích cụ thể ở `warning`.

---

## 10. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): khung phân tích hiệu quả hoạt động, vòng quay tài sản/công nợ và chuẩn mực benchmarking.
- **FinTech AI Session 1** & **Example Session1** (*Lumen Electronics*): phương pháp trình bày số liệu tài chính, nguyên tắc kiểm chứng chéo và kết nối diễn giải đa chiều.
- **Bộ Công Thương — Báo cáo Logistics Việt Nam giai đoạn 2021–2025**:
  - *Báo cáo Logistics Việt Nam 2021 — Phát triển nhân lực logistics*: https://saigonnewport.com.vn/tin-tuc/pdf/tin-tuc-chuyen-nganh/bao-cao-logistics-viet-nam-2021.html
  - *Báo cáo Logistics Việt Nam 2022 — Logistics xanh*: https://www.vinacontrol.com.vn/files/BanTinVinacontrol/Bao-cao-Logistics-Viet-Nam-2022.pdf
  - *Báo cáo Logistics Việt Nam 2023 — Chuyển đổi số trong logistics*: https://logistics.gov.vn/bao-cao-logistics-viet-nam-2023/
  - *Báo cáo Logistics Việt Nam 2024 — Khu thương mại tự do*: https://dangcongsan.vn/upload/2006988/20250627/a2e757931ca87e4cb14813341663b996Sach-Bao-cao-Logistics-2024-full-ngay-7-12.pdf
  - *Báo cáo Logistics Việt Nam 2025 — Logistics thông minh*: https://cdn.hstatic.net/files/200001055703/file/bao_cao_logistics_viet_nam_2025.pdf
- [data_dictionary.md](data_dictionary.md) & [financial_formulas.md](financial_formulas.md): quy ước tên biến chuẩn, đơn vị và công thức đồng bộ toàn hệ thống.
- Tài liệu liên quan trong `references/`: [profitability_ratios.md](profitability_ratios.md), [working_capital.md](working_capital.md), [dupont_analysis.md](dupont_analysis.md), [cash_flow_analysis.md](cash_flow_analysis.md), [industry_benchmark.md](industry_benchmark.md).
