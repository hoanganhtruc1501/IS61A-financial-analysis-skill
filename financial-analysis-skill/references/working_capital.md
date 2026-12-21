# Quản trị vốn lưu động và Chu kỳ chuyển đổi tiền mặt (Working Capital & CCC)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Phiên bản:** 1.3  
**Vai trò trong Skill:** [financial_formulas.md](financial_formulas.md) (Mục B.7, A.2, D.4) quy định công thức chuẩn; tài liệu này hướng dẫn Skill sử dụng 9 chỉ tiêu vốn lưu động và chu kỳ chuyển đổi tiền mặt (`CCC`) để đánh giá thời gian thu hồi công nợ, lưu kho vật tư/nhiên liệu, thanh toán nhà cung cấp và tác động lên dòng tiền kinh doanh (`CFO`) cùng thanh khoản của doanh nghiệp vận tải.

> **Lưu ý về phạm vi mã chỉ tiêu & dữ liệu:**
> - Chỉ tiêu **Vốn lưu động ròng (`working_capital = current_assets - current_liabilities`)** đã thuộc nhóm thanh khoản tại [liquidity_ratios.md](liquidity_ratios.md); tài liệu này chỉ tham chiếu liên kết, **không tạo mã trùng**.
> - Toàn bộ con số trong tài liệu này là số liệu giả định/mô phỏng (`SIM_WC_FULL`, `SIM_A`, mẫu giả định `TMS`) dùng để thiết kế kiểm thử công thức và minh họa quy trình; **không phải** số liệu BCTC thực tế của `GMD`, `VSC`, `TMS`, `PVT` hay `HAH` và tuyệt đối không được gộp vào tập dữ liệu ngành thật.

---

## 1. Mục tiêu phân tích vốn lưu động và chu kỳ tiền mặt

1. Đo lường số ngày vốn bị chiếm dụng ở khoản phải thu khách hàng (`DSO`), số ngày lưu giữ hàng tồn kho nhiên liệu/vật tư (`DIO`), thời gian tận dụng tín dụng nhà cung cấp (`DPO`) và tổng thời gian chu kỳ chuyển đổi tiền mặt (`CCC`) trong giai đoạn **2021–2025**.
2. Phân tách minh bạch giữa **hệ tính đại diện (proxy)** dùng `revenue` và `cogs` (phục vụ so sánh thống nhất toàn mẫu) với **hệ tính theo bán/mua chịu (`CREDIT`)** khi doanh nghiệp công bố đủ `credit_sales` và `purchases` đúng phạm vi.
3. So sánh hiệu quả quản trị vốn lưu động giữa các mô hình hoạt động đặc thù trong ngành (khai thác cảng biển, vận tải biển, giao nhận – kho vận logistics).
4. Kết nối biến động `DSO`, `DIO`, `DPO`, `CCC` với dòng tiền hoạt động (`CFO` tại [cash_flow_analysis.md](cash_flow_analysis.md)), khả năng thanh toán (`working_capital`, `current_ratio` tại [liquidity_ratios.md](liquidity_ratios.md)) và tốc độ luân chuyển công nợ/tồn kho ([efficiency_ratios.md](efficiency_ratios.md)), từ đó đề xuất hướng kiểm tra và cải thiện có căn cứ dữ liệu.

---

## 2. Hệ thống 9 mã chỉ tiêu chính thức

Giữ nguyên chính xác 9 mã chỉ tiêu (phân biệt chữ hoa/chữ thường) theo [financial_formulas.md](financial_formulas.md) Mục B.7 và quy ước `days = 365` cho kỳ tài chính đủ năm:

### 2.1. Nhóm chuẩn (Proxy — dùng thống nhất để so sánh cùng ngành)

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức theo biến chuẩn | Đơn vị lưu |
|---|---|---|---|
| `DSO` | Số ngày phải thu (*Days Sales Outstanding*) | `avg_receivables / revenue * days` | `days` |
| `DIO` | Số ngày tồn kho (*Days Inventory Outstanding*) | `avg_inventory / cogs * days` | `days` |
| `DPO` | Số ngày phải trả (*Days Payables Outstanding*) | `avg_payables / cogs * days` | `days` |
| `CCC` | Chu kỳ chuyển đổi tiền mặt (*Cash Conversion Cycle*) | `DSO + DIO - DPO` | `days` |

### 2.2. Nhóm biến thể theo bán chịu / mua chịu (`CREDIT` — tính riêng khi có dữ liệu công bố)

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức theo biến chuẩn | Đơn vị lưu |
|---|---|---|---|
| `DSO_CREDIT` | Số ngày phải thu theo doanh thu bán chịu | `avg_receivables / credit_sales * days` | `days` |
| `DPO_CREDIT` | Số ngày phải trả theo giá trị mua chịu | `avg_payables / purchases * days` | `days` |
| `CCC_CREDIT` | Chu kỳ tiền mặt theo bán/mua chịu | `DSO_CREDIT + DIO - DPO_CREDIT` | `days` |
| `receivables_turnover_credit` | Vòng quay phải thu theo bán chịu | `credit_sales / avg_receivables` | `times` |
| `payables_turnover_credit` | Vòng quay phải trả theo mua chịu | `purchases / avg_payables` | `times` |

> **Quy tắc tách hệ tính bắt buộc:** Không trộn `DSO`/`DPO`/`CCC` (proxy) với `DSO_CREDIT`/`DPO_CREDIT`/`CCC_CREDIT` trong cùng công thức hoặc cùng bảng so sánh ngành; tuyệt đối không ghép một vế proxy với một vế `CREDIT` để tính `CCC_CREDIT`.

---

## 3. Dữ liệu đầu vào, biến bình quân và chuẩn hóa

### 3.1. Danh mục biến đầu vào chuẩn

Toàn bộ tên biến tuân thủ [data_dictionary.md](data_dictionary.md) (chữ thường, `snake_case`):

| Tên biến chuẩn | Ý nghĩa | Nguồn BCTC | Lưu ý phạm vi bắt buộc |
|---|---|---|---|
| `revenue` | Doanh thu thuần | KQKD | Mẫu số đại diện (proxy) của `DSO` |
| `cogs` | Giá vốn hàng bán | KQKD | Chuẩn hóa độ lớn dương; mẫu số của `DIO` và mẫu số proxy của `DPO` |
| `receivables_begin`, `receivables_end` | Phải thu thương mại khách hàng đầu kỳ và cuối kỳ | BCĐKT / Thuyết minh | Chỉ lấy **phải thu khách hàng** (phạm vi ngắn/dài hạn và xử lý dự phòng nhất quán), không dùng tổng phải thu |
| `inventory_begin`, `inventory_end` | Hàng tồn kho thuần sau dự phòng đầu kỳ và cuối kỳ | BCĐKT | Giá trị ghi sổ thuần; phân biệt số `0` công bố với mô hình không phát sinh hàng tồn kho |
| `payables_begin`, `payables_end` | Phải trả người bán thương mại đầu kỳ và cuối kỳ | BCĐKT / Thuyết minh | Chỉ lấy **phải trả người bán thương mại**, tuyệt đối không dùng toàn bộ nợ phải trả |
| `credit_sales` | Doanh thu bán chịu thuần | Thuyết minh / BCTC công khai | Chỉ dùng khi nguồn công bố rõ và cùng phạm vi với phải thu; **không tự suy** từ `revenue` |
| `purchases` | Giá trị hàng hóa/dịch vụ mua chịu trong kỳ | Thuyết minh / BCTC công khai | Chỉ dùng khi nguồn công bố rõ và cùng phạm vi với phải trả; **không tự suy** từ `cogs` |

### 3.2. Biến dẫn xuất bình quân và quy tắc chuẩn hóa

- **Biến bình quân (không phải cột nhập mới):**
  - `avg_receivables = (receivables_begin + receivables_end) / 2`
  - `avg_inventory = (inventory_begin + inventory_end) / 2`
  - `avg_payables = (payables_begin + payables_end) / 2`
- **Không thay số đầu kỳ thiếu bằng số cuối kỳ hoặc `0`:** Năm 2021 bắt buộc thu thập số dư cuối năm 2020 (hoặc đầu kỳ 2021 tương đương) để tính số dư bình quân; nếu thiếu số đầu kỳ hoặc cuối kỳ (ô trống hoặc `NaN`) thì chỉ tiêu phụ thuộc trả về `N/A` (`missing_input`).
- **Quy ước số ngày (`days = 365`) và kỳ báo cáo đủ 12 tháng:** Áp dụng cố định `days = 365` cho kỳ tài chính đủ năm (nhất quán tài liệu TCDN W7+8+9). Kỳ bất thường (không đủ 12 tháng) phải đánh dấu `not_comparable`, không đem so sánh trực tiếp với kỳ đủ năm và không cộng dồn chỉ tiêu ngày giữa các tháng/quý.
- **Phạm vi BCTC và chuẩn hóa tiền tệ:** Ưu tiên BCTC hợp nhất năm đã kiểm toán (`consolidated`, `audited = true`); nếu dùng BCTC riêng lẻ phải ghi rõ phạm vi, lý do và tình trạng kiểm toán. Chuẩn hóa hệ số đơn vị theo công thức `normalized_amount = amount * unit` đúng một lần để đưa toàn bộ biến về đơn vị cơ sở của cùng đồng tiền gốc trước khi tính toán (không tự tạo tỷ giá nếu khác đồng tiền; nếu các biến trong cùng công thức khác đồng tiền mà không có tỷ giá xác minh thì trả `not_comparable`). Ghi nhận `restated = true` nếu dùng số liệu điều chỉnh hồi tố. Không làm tròn số dư bình quân hay `DSO`/`DIO`/`DPO` trước khi tính `CCC` hoặc trung vị.
- **Đồng bộ với [input_template.xlsx](../assets/input_template.xlsx):** File `input_template.xlsx` đã được đồng bộ với `data_dictionary.md` và `financial_formulas.md` (từ commit `2e2ca8e`), bao gồm **74 trường dữ liệu** trong sheet `Financials` (thuộc bộ mẫu **9 sheet Excel** và **63 công thức tham chiếu**), đã thiết lập đầy đủ các biến đầu vào cho cả 9 chỉ tiêu nhóm vốn lưu động. Nếu thiếu dữ liệu trong thực tế công bố (đặc biệt `credit_sales`, `purchases`), chỉ tiêu phụ thuộc trả về `N/A` (`missing_input`). *(Lưu ý: cần rà soát đồng bộ lại mô tả mẫu cũ 13 trường ở cuối `data_dictionary.md` theo đúng workbook thực tế của nhóm.)*

---

## 4. Đặc tả chi tiết từng chỉ tiêu

### 4.1. Nhóm chỉ tiêu ngày chuẩn (Proxy)

1. **`DSO` (`avg_receivables / revenue * 365`, đơn vị `days`):** Đo số ngày bình quân vốn bị khách hàng chiếm dụng tính theo proxy doanh thu thuần. Điều kiện: `revenue > 0`, `receivables_begin >= 0`, `receivables_end >= 0`.
2. **`DIO` (`avg_inventory / cogs * 365`, đơn vị `days`):** Đo số ngày bình quân tồn kho vật tư, nhiên liệu, phụ tùng nằm trong doanh nghiệp trước khi đưa vào giá vốn. Điều kiện: `cogs > 0`, `inventory_begin >= 0`, `inventory_end >= 0`. Nếu xác nhận doanh nghiệp không phát sinh hàng tồn kho theo mô hình hoạt động → `not_applicable` (lưu ý: không mặc định doanh nghiệp không cung cấp dịch vụ lưu kho là không có hàng tồn kho); nếu có tồn kho bằng `0` được công bố hợp lệ → `DIO = 0`.
3. **`DPO` (`avg_payables / cogs * 365`, đơn vị `days`):** Đo thời gian bình quân doanh nghiệp thanh toán cho nhà cung cấp theo proxy giá vốn. Điều kiện: `cogs > 0`, `payables_begin >= 0`, `payables_end >= 0`.
4. **`CCC` (`DSO + DIO - DPO`, đơn vị `days`):**

$$
\mathrm{CCC} = \mathrm{DSO} + \mathrm{DIO} - \mathrm{DPO}
$$

Đo số ngày ròng từ khi doanh nghiệp chi tiền thanh toán đầu vào đến khi thu được tiền bán hàng/dịch vụ. Bắt buộc có đủ cả 3 thành phần `DSO`, `DIO`, `DPO` hợp lệ (`status = ok`), **cùng phạm vi BCTC** và cùng hệ tính proxy; nếu từng thành phần tính được riêng lẻ nhưng khác phạm vi BCTC thì `CCC` phải trả về `N/A` với `status = not_comparable`. `CCC` âm là giá trị hợp lệ (cho thấy doanh nghiệp thu tiền nhanh hơn hoặc giữ tiền nhà cung cấp lâu hơn chu kỳ tồn kho + phải thu), tuyệt đối **không tự cắt về `0`**.

### 4.2. Nhóm chỉ tiêu biến thể theo bán chịu / mua chịu (`CREDIT`)

5. **`DSO_CREDIT` (`avg_receivables / credit_sales * 365`, đơn vị `days`):** Đo số ngày phải thu sát thực hơn khi có doanh thu bán chịu công bố cùng phạm vi (`credit_sales > 0`, `receivables_begin >= 0`, `receivables_end >= 0`).
6. **`DPO_CREDIT` (`avg_payables / purchases * 365`, đơn vị `days`):** Đo số ngày phải trả sát thực hơn khi có giá trị mua chịu công bố cùng phạm vi (`purchases > 0`, `payables_begin >= 0`, `payables_end >= 0`).
7. **`CCC_CREDIT` (`DSO_CREDIT + DIO - DPO_CREDIT`, đơn vị `days`):** Chu kỳ chuyển đổi tiền mặt theo dữ liệu bán/mua chịu. Yêu cầu đủ cả `DSO_CREDIT`, `DIO` và `DPO_CREDIT` hợp lệ và **cùng phạm vi BCTC** (nếu các thành phần khác phạm vi BCTC thì `CCC_CREDIT` trả về `N/A` với `status = not_comparable`); không thay thế một vế bị thiếu bằng `DSO` hoặc `DPO` proxy.
8. **`receivables_turnover_credit` (`credit_sales / avg_receivables`, đơn vị `times`):** Số vòng quay phải thu theo doanh thu bán chịu (`credit_sales > 0` ở **tử số**, `avg_receivables > 0` ở **mẫu số**, với `receivables_begin >= 0` và `receivables_end >= 0`).
9. **`payables_turnover_credit` (`purchases / avg_payables`, đơn vị `times`):** Số vòng quay phải trả theo giá trị mua chịu (`purchases > 0` ở **tử số**, `avg_payables > 0` ở **mẫu số**, với `payables_begin >= 0` và `payables_end >= 0`).

---

## 5. Ví dụ tính toán và kiểm tra chéo (`SIM_WC_FULL`)

### 5.1. Bộ số liệu giả định (`SIM_WC_FULL`, năm 2025)

Sử dụng bộ số liệu giả định thống nhất với [financial_formulas.md](financial_formulas.md) Mục A.2 (đơn vị: **tỷ VND**, `days = 365`):
- KQKD & thuyết minh: `revenue = 1.200`; `cogs = 720`; `credit_sales = 900`; `purchases = 600`.
- Số dư đầu kỳ / cuối kỳ và bình quân:
  - Phải thu khách hàng: `receivables_begin = 160`, `receivables_end = 200` → `avg_receivables = 180`.
  - Hàng tồn kho: `inventory_begin = 90`, `inventory_end = 110` → `avg_inventory = 100`.
  - Phải trả người bán: `payables_begin = 70`, `payables_end = 90` → `avg_payables = 80`.

### 5.2. Bảng kết quả tính toán 9 chỉ tiêu

| Mã chỉ tiêu | Phép tính | Giá trị lưu chưa làm tròn | Kết quả hiển thị | Đơn vị |
|---|---|---:|---:|---|
| `DSO` | `180 / 1.200 * 365` | `54.7500000000` | `54,75` | `days` |
| `DIO` | `100 / 720 * 365` | `50.6944444444` | `50,69` | `days` |
| `DPO` | `80 / 720 * 365` | `40.5555555556` | `40,56` | `days` |
| `CCC` | `54.75 + 50.6944444444 - 40.5555555556` | `64.8888888889` | `64,89` | `days` |
| `DSO_CREDIT` | `180 / 900 * 365` | `73.0000000000` | `73,00` | `days` |
| `DPO_CREDIT` | `80 / 600 * 365` | `48.6666666667` | `48,67` | `days` |
| `CCC_CREDIT` | `73.00 + 50.6944444444 - 48.6666666667` | `75.0277777778` | `75,03` | `days` |
| `receivables_turnover_credit` | `900 / 180` | `5.0000000000` | `5,00` | `times` |
| `payables_turnover_credit` | `600 / 80` | `7.5000000000` | `7,50` | `times` |

*(Ghi chú: Tính `CCC` và `CCC_CREDIT` trực tiếp từ giá trị chưa làm tròn của từng thành phần; sai khác ở chữ số thập phân thứ 2 khi cộng tay các số đã làm tròn hiển thị là bình thường.)*

### 5.3. Đối chiếu liên kết với nhóm vòng quay ([efficiency_ratios.md](efficiency_ratios.md))

Khi vòng quay dương và dùng đúng cùng tử số/mẫu số (`days = 365`), kiểm tra đẳng thức nghịch đảo trong sai số máy tính (`math.isclose`, `abs_tol = 1e-10`):
- `DSO = 365 / receivables_turnover = 365 / (1.200 / 180) = 365 / 6.6666666667 = 54.75` ngày (khớp).
- `DIO = 365 / inventory_turnover = 365 / (720 / 100) = 365 / 7.20 = 50.6944444444` ngày (khớp).
- `DPO = 365 / payables_turnover = 365 / (720 / 80) = 365 / 9.00 = 40.5555555556` ngày (khớp).
- `DSO_CREDIT = 365 / receivables_turnover_credit = 365 / 5.00 = 73.00` ngày (khớp).
- `DPO_CREDIT = 365 / payables_turnover_credit = 365 / 7.50 = 48.6666666667` ngày (khớp).

---

## 6. Diễn giải theo đặc thù ngành vận tải, cảng biển và logistics

### 6.1. Khung chẩn đoán biến động theo từng chỉ tiêu

Áp dụng khung `WHAT → WHY → SO WHAT → WHAT NEXT`, coi các nguyên nhân dưới đây là **giả thuyết cần kiểm chứng** bằng thuyết minh BCTC, báo cáo thường niên và dữ liệu phân khúc trước khi kết luận:

| Chỉ tiêu | Khi **tăng**, cần kiểm tra các giả thuyết | Khi **giảm**, cần kiểm tra các giả thuyết | Dữ liệu đối chiếu xác minh |
|---|---|---|---|
| `DSO` / `DSO_CREDIT` | Kéo dài thời gian đối soát chứng từ cước/xếp dỡ với hãng tàu và chủ hàng lớn; nới lỏng điều khoản tín dụng để giữ khách; phát sinh nợ quá hạn khó thu. | Thu hồi công nợ hiệu quả hơn; tăng tỷ trọng khách hàng trả ngay/đặt cọc; thay đổi cơ cấu mảng dịch vụ sang nhóm thu tiền nhanh. | Thuyết minh tuổi nợ phải thu, dự phòng phải thu khó đòi, mức tập trung khách hàng lớn, biến động phải thu trên BCLCTT. |
| `DIO` | Dự trữ nhiên liệu hàng hải (*bunker*), dầu mỡ, vật tư và phụ tùng bảo trì đội tàu/cẩu cảng tăng để đón đầu giá dầu hoặc chuẩn bị kỳ lên đà/sửa chữa lớn; hàng tồn kho chậm luân chuyển tăng. | Quản trị vật tư tinh gọn hơn; tồn kho nhiên liệu cuối kỳ giảm do biến động giá dầu giảm hoặc tối ưu kế hoạch mua sắm; cảnh báo nếu dự trữ xuống quá thấp gây rủi ro gián đoạn khai thác. | Thuyết minh cơ cấu hàng tồn kho (nguyên vật liệu, nhiên liệu, công cụ dụng cụ), dự phòng giảm giá HTK, giá dầu/nhiên liệu. |
| `DPO` / `DPO_CREDIT` | Tận dụng được điều khoản thanh toán thuận lợi hơn từ nhà cung cấp nhiên liệu, thuê tàu, dịch vụ cảng; **hoặc** tín hiệu tiêu cực do doanh nghiệp thiếu tiền mặt nên chậm thanh toán. | Trả nợ nhà cung cấp nhanh hơn (hưởng chiết khấu thanh toán sớm hoặc nhà cung cấp siết hạn mức tín dụng); giá vốn thay đổi mạnh làm lệch mẫu số proxy. | Thuyết minh phải trả người bán theo đối tác/kỳ hạn, lịch sử chậm trả (nếu có), `cash_ratio` và `CFO`. |
| `CCC` / `CCC_CREDIT` | Thời gian vốn bị chiếm dụng dài hơn, làm tăng nhu cầu tài trợ vốn lưu động ngắn hạn và gây áp lực trực tiếp lên `CFO`. | Rút ngắn chu kỳ vốn lưu động, giải phóng tiền mặt. Tuy nhiên, **`CCC` giảm không tự động tốt** nếu đạt được bằng cách cắt giảm tồn kho vật tư dưới mức an toàn hoặc kéo dài `DPO` do mất khả năng thanh toán đúng hạn. | Phân rã mức đóng góp của `ΔDSO`, `ΔDIO`, `ΔDPO` vào `ΔCCC`; đối chiếu `working_capital`, `current_ratio` và `CFO`. |

### 6.2. Liên hệ giữa `CCC`, thanh khoản và dòng tiền (`CFO`)

- **Phân biệt `CCC` âm hợp lệ:** Một số doanh nghiệp khai thác cảng hoặc giao nhận có thu phí nhanh/ứng trước của khách hàng (`DSO` thấp), hầu như không giữ hàng hóa thương mại (`DIO` rất thấp) trong khi có chu kỳ thanh toán nhà cung cấp dài hơn (`DPO` cao) có thể đạt **`CCC < 0`**. Đây là lợi thế tài trợ vốn lưu động hợp lệ nếu `DPO` nằm trong điều khoản bình thường và không phát sinh áp lực thanh toán quá hạn.
- **Bằng chứng minh họa từ tài liệu học phần (case giả lập Lumen Electronics):** Doanh thu năm 2025 tăng `20,0%` và LNST tăng `8,1%`, nhưng `CCC` bình quân tháng kéo dài thêm `41,10` ngày (từ `56,33` lên `97,43` ngày, chủ yếu do `DSO` tăng `27,05` ngày và `DIO` tăng `15,95` ngày trong khi `DPO` chỉ tăng `1,91` ngày), đi kèm `OCF` giảm khoảng `90,5%`. Điều này nhấn mạnh nguyên tắc: **tăng trưởng doanh thu phải luôn được đọc cùng biến động vốn lưu động và dòng tiền kinh doanh**.
- **Định hướng đề xuất quản trị có căn cứ:** Chỉ đề xuất siết điều khoản tín dụng khách hàng, chiết khấu thanh toán sớm, tối ưu kế hoạch dự trữ nhiên liệu/phụ tùng hoặc đàm phán lại kỳ hạn thanh toán nhà cung cấp khi đã kiểm chứng rõ thành phần chính kéo dài `CCC` và đánh giá đủ đánh đổi (rủi ro mất khách hàng, chi phí chiết khấu, rủi ro thiếu vật tư vận hành hoặc ảnh hưởng quan hệ nhà cung cấp).

---

## 7. Phương pháp so sánh trung vị (Benchmarking)

### 7.1. Nguyên tắc phân nhóm và quy ước tính tứ phân vị

- **Tách biệt tuyệt đối Proxy và `CREDIT`:** Chỉ so sánh `DSO`, `DPO`, `CCC` trong cùng nhóm proxy; chỉ so sánh `DSO_CREDIT`, `DPO_CREDIT`, `CCC_CREDIT`, `receivables_turnover_credit`, `payables_turnover_credit` trong cùng nhóm `CREDIT`. Tuyệt đối **không trộn** hai phương pháp trong cùng một tập tính trung vị.
- **Điều kiện tương đồng và chống đếm trùng:** Lọc các giá trị hữu hạn có `status = ok`, cùng năm, cùng mã chỉ tiêu, kỳ đủ 12 tháng, cùng phạm vi BCTC và xem xét đặc thù phân khúc (cảng biển, vận tải biển, giao nhận). Mỗi khóa `company_id + year + metric` chỉ được tính đúng một lần.
- **Giữ nguyên giá trị âm và bằng `0` hợp lệ:** Giữ `CCC < 0` hợp lệ và `DSO`/`DIO`/`DPO = 0` hợp lệ (khi số dư bằng `0` được công bố và mô hình áp dụng) trong tập tính trung vị và tứ phân vị; không tự cắt về `0`, không tự winsorize và không loại giá trị chỉ vì bất lợi.
- **Phân biệt tập mẫu và xác minh mã ngành:** Trung vị tính trên 5 doanh nghiệp của nhóm (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`) phải gọi là **trung vị mẫu so sánh**, không mặc nhiên là trung vị toàn ngành. Xác minh mã `industry_icb_l3` từ nguồn chính thức (không tự điền, không trộn hệ mã `502060` và `2770`). Ghi rõ `peer_set_id`, danh sách mã, `peer_count`, có/không bao gồm doanh nghiệp mục tiêu và hạn chế cỡ mẫu nhỏ.
- **Quy ước tính trung vị và tứ phân vị (trên số chưa làm tròn, nhất quán Excel & Python):**

| Công cụ | Phương pháp tính `industry_median`, `industry_q1`, `industry_q3` |
|---|---|
| Excel | `MEDIAN`, `QUARTILE.INC(..., 1)` và `QUARTILE.INC(..., 3)` |
| Python Pandas | `median()`, `quantile(0.25, interpolation="linear")` và `quantile(0.75, interpolation="linear")` |

*(Thống nhất chính thức toàn Skill tại [industry_benchmark.md](industry_benchmark.md).)*

### 7.2. Ví dụ so sánh trung vị `CCC` (proxy) giả định

Giả sử `CCC` proxy năm 2025 hoàn toàn giả định của 5 mã trong mẫu so sánh (`peer_count = 5`, bao gồm doanh nghiệp mục tiêu):
- Số liệu giả định: `40`, `50`, `65` (`TMS`), `70`, `80` ngày.
- Sắp xếp tăng dần: `40`, `50`, `65`, `70`, `80`.
- Kết quả thống kê mẫu so sánh:
  - **Trung vị mẫu so sánh (`industry_median`):** `65,00` ngày
  - **Tứ phân vị (`industry_q1` / `industry_q3`):** `50,00` ngày / `70,00` ngày
  - **Chênh lệch (`gap`) của `TMS` giả định:** `65 - 65 = 0` ngày (nằm đúng mức trung vị mẫu so sánh; đơn vị của `gap` là **ngày** đối với chỉ tiêu `days`, và **lần** đối với chỉ tiêu vòng quay `times`).

---

## 8. Quy tắc xử lý ngoại lệ và thiết kế ca kiểm thử

### 8.1. Thứ tự ưu tiên kiểm tra lỗi và các bảng quy định ngoại lệ chuẩn

Hệ thống sử dụng thống nhất đúng **7 mã `status` chuẩn**: `ok`, `missing_input`, `zero_denominator`, `invalid_denominator`, `invalid_input`, `not_comparable`, `not_applicable`.

#### a) Quy ước phân biệt `NaN` / dữ liệu thiếu với dữ liệu không hợp lệ (nhất quán Python & Excel)

| Trường hợp | Mã `status` chuẩn |
|---|---|
| Ô trống hoặc `NaN` đại diện dữ liệu thiếu sau khi đọc Excel | `missing_input` |
| Giá trị vô hạn (`inf`, `-inf`), sai kiểu số hoặc dữ liệu có sẵn nhưng không hợp lệ | `invalid_input` |

#### b) Quy định thống nhất cho `DIO`, `CCC` và `CCC_CREDIT` khi không phát sinh hàng tồn kho

| Trường hợp | Chỉ tiêu | Mã `status` chuẩn |
|---|---|---|
| Xác nhận doanh nghiệp không phát sinh hàng tồn kho theo mô hình hoạt động | `DIO` | `not_applicable` |
| `DIO` không áp dụng | `CCC` | `not_applicable` |
| `DIO` không áp dụng | `CCC_CREDIT` | `not_applicable` |
| Có hàng tồn kho nhưng thiếu dữ liệu | Các chỉ tiêu phụ thuộc (`DIO`, `CCC`, `CCC_CREDIT`) | `missing_input` |

> **Cảnh báo nghiệp vụ:** Không được mặc định doanh nghiệp không cung cấp dịch vụ lưu kho là doanh nghiệp không có hàng tồn kho, vì doanh nghiệp vận tải, cảng biển và logistics vẫn có thể tồn tại **nhiên liệu, vật tư hoặc phụ tùng** trên Bảng cân đối kế toán. Chỉ gán `not_applicable` sau khi xác minh từ BCTC và thuyết minh rằng doanh nghiệp không phát sinh hàng tồn kho theo mô hình hoạt động.

#### c) Quy định không chồng chéo về số dư bình quân âm và số dư thành phần âm bất thường (đồng bộ [efficiency_ratios.md](efficiency_ratios.md))

Để tránh chồng chéo giữa kiểm tra số dư đầu/cuối kỳ âm với kiểm tra mẫu số bình quân âm khi lập trình Python (ví dụ `payables_begin = -90`, `payables_end = -70` → `avg_payables = -80`), quy định rõ trạng thái theo đúng vị trí của số dư bình quân trong công thức:

| Trường hợp | Mã `status` chuẩn |
|---|---|
| Số dư bình quân âm nằm ở **tử số** của chỉ tiêu ngày (`DSO`, `DIO`, `DPO`, `DSO_CREDIT`, `DPO_CREDIT`) | `invalid_input` |
| Số dư bình quân âm nằm ở **mẫu số** của chỉ tiêu vòng quay (`receivables_turnover_credit`, `payables_turnover_credit`) | `invalid_denominator` |
| Số dư bình quân dương (hoặc bằng `0`) nhưng **đầu kỳ hoặc cuối kỳ âm bất thường** (ví dụ `(-50 + 150) / 2 = 50` hoặc `(-50 + 50) / 2 = 0`) | `invalid_input` |
| Số dư bình quân bằng `0` ở **mẫu số** của chỉ tiêu vòng quay, **số dư thành phần hợp lệ** (`*_begin = 0` và `*_end = 0`) | `zero_denominator` |

#### d) Quy định riêng phân biệt tử số và mẫu số cho nhóm `CREDIT`

Đối với hai chỉ tiêu vòng quay `CREDIT` (`receivables_turnover_credit = credit_sales / avg_receivables` và `payables_turnover_credit = purchases / avg_payables`), `credit_sales` và `purchases` là **tử số**, còn `avg_receivables` và `avg_payables` là **mẫu số**. Do đó quy định riêng như sau:

| Trường hợp | Mã `status` đúng |
|---|---|
| `credit_sales = 0` khi tính `DSO_CREDIT` | `zero_denominator` |
| `credit_sales = 0` khi tính `receivables_turnover_credit`, mẫu số hợp lệ (`avg_receivables > 0`, thành phần `>= 0`) | `invalid_input` |
| `credit_sales < 0` khi tính `DSO_CREDIT` | `invalid_denominator` |
| `credit_sales < 0` khi tính `receivables_turnover_credit`, mẫu số hợp lệ (`avg_receivables > 0`, thành phần `>= 0`) | `invalid_input` |
| `purchases = 0` khi tính `DPO_CREDIT` | `zero_denominator` |
| `purchases = 0` khi tính `payables_turnover_credit`, mẫu số hợp lệ (`avg_payables > 0`, thành phần `>= 0`) | `invalid_input` |
| `purchases < 0` khi tính `DPO_CREDIT` | `invalid_denominator` |
| `purchases < 0` khi tính `payables_turnover_credit`, mẫu số hợp lệ (`avg_payables > 0`, thành phần `>= 0`) | `invalid_input` |
| `avg_receivables = 0` ở mẫu số vòng quay `CREDIT`, thành phần hợp lệ (`0` và `0`) | `zero_denominator` |
| `avg_receivables < 0` ở mẫu số vòng quay `CREDIT` | `invalid_denominator` |
| `avg_payables = 0` ở mẫu số vòng quay `CREDIT`, thành phần hợp lệ (`0` và `0`) | `zero_denominator` |
| `avg_payables < 0` ở mẫu số vòng quay `CREDIT` | `invalid_denominator` |

#### e) Thứ tự ưu tiên kiểm tra lỗi khi lập trình (không chồng chéo) và quy tắc truyền trạng thái cho `CCC` / `CCC_CREDIT`

Khi đồng thời phát sinh nhiều lỗi trên cùng một chỉ tiêu, mã Python kiểm tra đúng theo trình tự sau:
1. **Không áp dụng theo mô hình hoạt động** (đã xác minh không phát sinh hàng tồn kho cho `DIO`, kéo theo `CCC` và `CCC_CREDIT`) → `not_applicable`
2. **Ô trống hoặc `NaN` ở biến đầu vào bắt buộc** → `missing_input`
3. **Các biến trong cùng công thức khác phạm vi BCTC, kỳ bất thường không đủ 12 tháng hoặc khác đồng tiền chưa có tỷ giá xác minh** → `not_comparable`
4. **Giá trị vô hạn (`inf`, `-inf`) hoặc sai kiểu số** → `invalid_input`
5. **Kiểm tra mẫu số và số dư bình quân/thành phần theo loại chỉ tiêu:**
   - **Với chỉ tiêu vòng quay `CREDIT`** (`avg_*` nằm ở **mẫu số**):
     - Bước 5a: Nếu `avg_* < 0` → trả ngay **`invalid_denominator`** (ưu tiên trước kiểm tra thành phần âm để đảm bảo `payables_begin = -90`, `payables_end = -70`, `avg_payables = -80` trả về đúng `invalid_denominator`).
     - Bước 5b: Nếu `*_begin < 0` hoặc `*_end < 0` (tức `avg_* >= 0` nhưng có số dư thành phần âm bất thường) → trả **`invalid_input`**.
     - Bước 5c: Nếu `avg_* == 0` (với số dư thành phần hợp lệ `0` và `0`) → trả **`zero_denominator`**.
     - Bước 5d: Kiểm tra tử số: nếu `credit_sales <= 0` hoặc `purchases <= 0` → trả **`invalid_input`**.
   - **Với chỉ tiêu ngày** (`revenue`/`cogs`/`credit_sales`/`purchases` nằm ở **mẫu số**, `avg_*` nằm ở **tử số**):
     - Bước 5a: Nếu mẫu số `== 0` → trả **`zero_denominator`**; nếu mẫu số `< 0` → trả **`invalid_denominator`**.
     - Bước 5b: Kiểm tra tử số: nếu `avg_* < 0` hoặc `*_begin < 0` hoặc `*_end < 0` → trả **`invalid_input`**.
6. **Quy tắc kiểm tra đồng nhất phạm vi và truyền mã `status` cho `CCC` / `CCC_CREDIT`:**
   - Khi một thành phần (`DSO`/`DSO_CREDIT`, `DIO`, `DPO`/`DPO_CREDIT`) trả về `N/A`, `CCC` / `CCC_CREDIT` trả về `N/A` và **kế thừa đúng mã `status` của thành phần không hợp lệ đó** (ví dụ `DSO_CREDIT` trả `zero_denominator` → `CCC_CREDIT` trả `zero_denominator`; `DPO_CREDIT` trả `invalid_denominator` → `CCC_CREDIT` trả `invalid_denominator`; `DPO` trả `invalid_input` → `CCC` trả `invalid_input`). Nếu nhiều thành phần cùng lỗi, chọn mã theo thứ tự ưu tiên: `not_applicable` → `missing_input` → `not_comparable` → `invalid_input` → `zero_denominator` → `invalid_denominator`.
   - **Kiểm tra đồng nhất phạm vi BCTC giữa các thành phần:** Ngay cả khi `DSO`, `DIO`, `DPO` (hoặc `DSO_CREDIT`, `DIO`, `DPO_CREDIT`) đều tính được riêng lẻ và hợp lệ (`status = ok`), nếu các thành phần này sử dụng **các phạm vi BCTC khác nhau** (ví dụ `DSO`, `DIO` tính từ BCTC hợp nhất nhưng `DPO` tính từ BCTC riêng lẻ), thì `CCC` (và `CCC_CREDIT` tương ứng) phải trả về `N/A` với **`status = not_comparable`**, vì không thể cộng trừ các chỉ tiêu khác phạm vi.

| Tình huống ngoại lệ | Quy tắc xử lý đầu ra | Mã `status` chuẩn | Ghi chú / Cảnh báo (`warning`) |
|---|---|---|---|
| Xác nhận DN không phát sinh hàng tồn kho (kể cả nhiên liệu, vật tư, phụ tùng) | `DIO = N/A`, `CCC = N/A`, `CCC_CREDIT = N/A`; để trống `value` | `not_applicable` *(thống nhất cho cả `DIO`, `CCC`, `CCC_CREDIT`)* | Ghi rõ lý do không phát sinh hàng tồn kho theo mô hình hoạt động; `DSO`, `DPO`, `DSO_CREDIT`, `DPO_CREDIT` vẫn tính bình thường. |
| Ô trống hoặc `NaN` ở biến bắt buộc (thiếu đầu/cuối kỳ, thiếu `revenue`/`cogs`/`credit_sales`/`purchases`) | Chỉ tiêu phụ thuộc trả `N/A`; **không ảnh hưởng** chỉ tiêu độc lập | `missing_input` | Không thay ô thiếu bằng `0` hay số cuối kỳ. Thiếu `credit_sales`/`purchases` không ảnh hưởng nhóm proxy. |
| Các biến trong **cùng công thức** khác phạm vi BCTC hoặc kỳ không đủ 12 tháng | Để trống `value` cho chỉ tiêu bị trộn phạm vi/kỳ bất thường | `not_comparable` | Quy ước `days = 365` chỉ áp dụng cho kỳ đủ 12 tháng cùng phạm vi. |
| `DSO`, `DIO`, `DPO` (hoặc nhóm `CREDIT`) đều tính được riêng lẻ hợp lệ nhưng dùng **các phạm vi BCTC khác nhau** | Giữ kết quả riêng lẻ hợp lệ (`ok`) cho từng thành phần; riêng **`CCC` / `CCC_CREDIT` trả `N/A`** (để trống `value`) | `ok` *(từng thành phần riêng lẻ)*; `not_comparable` *(cho `CCC` / `CCC_CREDIT`)* | Không thể cộng trừ các chỉ tiêu khác phạm vi BCTC dù từng chỉ tiêu riêng lẻ hợp lệ; ghi rõ phạm vi lệch nhau tại `warning`. |
| Chỉ tiêu **đã tính hợp lệ** trên cùng phạm vi nhưng khác phạm vi với mẫu so sánh | **Giữ nguyên `value` và `status = ok`**; tách khỏi tập benchmark không tương đồng, ghi `peer_count = 0` vào cột `peer_count` nếu không có peer cùng phạm vi | `ok` | Ghi rõ trong `warning` lý do tách khỏi tập benchmark không tương đồng. |
| Giá trị `inf`/`-inf`, sai kiểu số, hoặc số dư bình quân dương/`0` nhưng đầu/cuối kỳ âm bất thường (ví dụ `(-50 + 150) / 2 = 50`) | Chỉ tiêu phụ thuộc trả về `N/A` (để trống `value`) | `invalid_input` | Yêu cầu xác minh dữ liệu nguồn trên BCĐKT/thuyết minh; không tự đổi dấu (đồng bộ `efficiency_ratios.md`). |
| Số dư bình quân âm (`avg_receivables < 0`, `avg_inventory < 0`, `avg_payables < 0`) | Chỉ tiêu ngày (nằm ở tử số) trả `N/A` (`invalid_input`); vòng quay `CREDIT` (nằm ở mẫu số) trả `N/A` (`invalid_denominator`) | `invalid_input` *(chỉ tiêu ngày & `CCC`/`CCC_CREDIT`)*; `invalid_denominator` *(vòng quay `CREDIT`)* | Thứ tự kiểm tra mẫu số âm ở vòng quay ưu tiên trước kiểm tra thành phần âm để không xung đột với `TC_WC_08a`. |
| `revenue`, `cogs`, `credit_sales`, `purchases` bằng `0` hoặc `< 0` | Với chỉ tiêu ngày & `CCC`/`CCC_CREDIT` phụ thuộc: trả `zero_denominator` / `invalid_denominator`. Với vòng quay `CREDIT` (là tử số, mẫu số hợp lệ): trả `invalid_input` | `zero_denominator` / `invalid_denominator` *(chỉ tiêu ngày & `CCC`/`CCC_CREDIT`)*; `invalid_input` *(vòng quay `CREDIT`)* | Xem bảng phân loại chi tiết tại Mục 8.1.d. |
| Số dư bình quân bằng `0` được công bố hợp lệ và mô hình vẫn áp dụng (`*_begin = 0`, `*_end = 0`) | `DSO` / `DIO` / `DPO` / `DSO_CREDIT` / `DPO_CREDIT` bằng `0.0` (`ok`); vòng quay `CREDIT` chia số dư `0` trả `N/A` (`zero_denominator`) | `ok` *(chỉ tiêu ngày)*; `zero_denominator` *(vòng quay `CREDIT`)* | Ghi chú xác nhận số dư thương mại/tồn kho bằng `0` hợp lệ theo BCTC nguồn. |
| `CCC` hoặc `CCC_CREDIT` âm hợp lệ (`DSO + DIO < DPO`) | Giữ nguyên giá trị âm | `ok` | Không tự cắt về `0`; diễn giải gắn với chu kỳ thu tiền và chính sách thanh toán nhà cung cấp. |
| Chỉ tiêu tính được hợp lệ nhưng không có doanh nghiệp so sánh hợp lệ | **Giữ nguyên `value` và `status = ok`**; ghi **`peer_count = 0` vào chính cột `peer_count`**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` | `ok` | Ghi rõ lý do thiếu benchmark vào `warning`; không đánh dấu bản thân chỉ tiêu là không hợp lệ. |

### 8.2. Danh mục ca kiểm thử bắt buộc (Thiết kế kiểm thử)

| Mã ca test | Kịch bản đầu vào (đơn vị giả định: tỷ VND, `days = 365`) | Kết quả kỳ vọng |
|---|---|---|
| `TC_WC_01` | **Đủ dữ liệu (`SIM_WC_FULL`):** `revenue = 1.200`, `cogs = 720`, `rec = 160/200`, `inv = 90/110`, `pay = 70/90`, `credit_sales = 900`, `purchases = 600` | Đủ 9 kết quả khớp Mục 5.2 (`DSO = 54.75`, `DIO = 50.694444`, `DPO = 40.555556`, `CCC = 64.888889`, `DSO_CREDIT = 73`, `DPO_CREDIT = 48.666667`, `CCC_CREDIT = 75.027778`, `rec_turn_credit = 5`, `pay_turn_credit = 7.5`; tất cả `ok`) và khớp `365 / vòng quay`. |
| `TC_WC_02` | **Số dư bằng `0` hợp lệ:** giữ `TC_WC_01`, biến thể A đặt `inventory_begin = inventory_end = 0` (xác nhận mô hình áp dụng); biến thể B đặt `receivables_begin = receivables_end = 0` | Biến thể A: `DIO = 0.0` (`ok`), `CCC = 14.194444` (`ok`). Biến thể B: `DSO = 0.0` (`ok`), `DSO_CREDIT = 0.0` (`ok`), nhưng `receivables_turnover_credit = N/A` (`zero_denominator`). |
| `TC_WC_03` | **Xác nhận không phát sinh hàng tồn kho theo mô hình hoạt động:** đã kiểm tra BCTC và thuyết minh xác nhận doanh nghiệp không phát sinh hàng tồn kho (kể cả nhiên liệu, vật tư, phụ tùng) | `DIO = N/A` (`not_applicable`), `CCC = N/A` (`not_applicable`), `CCC_CREDIT = N/A` (`not_applicable`); `DSO`, `DPO`, `DSO_CREDIT`, `DPO_CREDIT`, vòng quay `CREDIT` vẫn tính bình thường (`ok`). *(Ngược lại, nếu có hàng tồn kho nhưng ô trống/`NaN` thì trả `missing_input`.)* |
| `TC_WC_04` | **Thiếu số dư đầu kỳ (ô trống / `NaN`):** giữ `TC_WC_01`, đặt `receivables_begin = NaN` | `DSO`, `DSO_CREDIT`, `CCC`, `CCC_CREDIT`, `receivables_turnover_credit` trả `N/A` (`missing_input`); `DIO`, `DPO`, `DPO_CREDIT`, `payables_turnover_credit` vẫn tính `ok`. |
| `TC_WC_05` | **Thiếu bán chịu / mua chịu:** giữ `TC_WC_01`, đặt `credit_sales = NaN` và `purchases = NaN` | 4 mã proxy (`DSO`, `DIO`, `DPO`, `CCC`) giữ nguyên kết quả `ok`; 5 mã nhóm `CREDIT` trả `N/A` (`missing_input`). |
| `TC_WC_06a` | **Mẫu số proxy `0` / âm:** tách 2 biến thể `cogs = 0` và `revenue = -100` | `cogs = 0`: `DIO`, `DPO`, `CCC`, `CCC_CREDIT` trả `N/A` (`zero_denominator`). `revenue = -100`: `DSO`, `CCC` trả `N/A` (`invalid_denominator`). Các chỉ tiêu không phụ thuộc giữ nguyên `ok`. |
| `TC_WC_06b` | **Phân biệt tử số / mẫu số nhóm `CREDIT` và trạng thái `CCC_CREDIT`:** tách 2 biến thể `credit_sales = 0` (`avg_receivables = 180 > 0`) và `purchases = -600` (`avg_payables = 80 > 0`) | Với `credit_sales = 0`: `DSO_CREDIT = N/A` (`zero_denominator`), `CCC_CREDIT = N/A` (`zero_denominator`), `receivables_turnover_credit = N/A` (`invalid_input`). Với `purchases = -600`: `DPO_CREDIT = N/A` (`invalid_denominator`), `CCC_CREDIT = N/A` (`invalid_denominator`), `payables_turnover_credit = N/A` (`invalid_input`). |
| `TC_WC_07` | **`CCC` âm hợp lệ:** `revenue = 1.200`, `cogs = 720`, `avg_rec = 60`, `avg_inv = 20`, `avg_pay = 120` (các số dư đầu/cuối đều `>= 0`) | `DSO = 18.25`, `DIO = 10.138889`, `DPO = 60.833333` → `CCC = -32.444444` ngày (`ok`, giữ nguyên dấu âm). |
| `TC_WC_08a` | **Số dư bình quân âm:** `payables_begin = -90`, `payables_end = -70` (`avg_payables = -80`), `cogs = 720`, `purchases = 600` | `DPO = N/A` (`invalid_input`), `DPO_CREDIT = N/A` (`invalid_input`), `CCC = N/A` (`invalid_input`), `CCC_CREDIT = N/A` (`invalid_input`); riêng `payables_turnover_credit = N/A` (`invalid_denominator`). |
| `TC_WC_08b` | **Số dư thành phần âm bất thường dù bình quân dương:** `receivables_begin = -50`, `receivables_end = 150` (`avg_receivables = 50 > 0`), `revenue = 1.200`, `credit_sales = 900` | `DSO`, `DSO_CREDIT`, `CCC`, `CCC_CREDIT` và `receivables_turnover_credit` đều trả về `N/A` với `status = invalid_input`, kèm cảnh báo yêu cầu xác minh số dư đầu kỳ âm bất thường. |
| `TC_WC_09a` | **Kỳ không đủ năm / trộn phạm vi trong cùng công thức đơn lẻ:** kỳ báo cáo 6 tháng hoặc trộn `revenue` hợp nhất với `receivables` riêng lẻ | Trả về `N/A` (`not_comparable`), không áp `days = 365`. *(Nếu cả bộ dữ liệu doanh nghiệp đều dùng BCTC riêng lẻ hợp lệ kỳ đủ năm nhưng khác phạm vi peer hợp nhất thì giữ `status = ok` và tách khỏi benchmark không tương đồng.)* |
| `TC_WC_09b` | **`DSO`, `DIO`, `DPO` hợp lệ riêng lẻ nhưng khác phạm vi BCTC:** ví dụ `DSO` và `DIO` đều tính đầy đủ từ BCTC hợp nhất (`ok`), còn `DPO` tính đầy đủ từ BCTC riêng lẻ (`ok`) | `DSO`, `DIO`, `DPO` giữ kết quả tính riêng lẻ hợp lệ (`ok`), nhưng **`CCC` phải trả về `N/A` với `status = not_comparable`** kèm cảnh báo không thể cộng trừ các chỉ tiêu khác phạm vi BCTC *(áp dụng tương tự cho `CCC_CREDIT` khi `DSO_CREDIT`, `DIO`, `DPO_CREDIT` dùng các phạm vi BCTC khác nhau)*. |
| `TC_WC_10` | **Không có benchmark hợp lệ:** giữ `TC_WC_01` nhưng không có doanh nghiệp so sánh hợp lệ | Giữ nguyên toàn bộ `value` và `status = ok` cho cả 9 chỉ tiêu; ghi **`peer_count = 0` vào chính cột `peer_count`**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` và ghi cảnh báo thiếu benchmark ở `warning`. |

*Tóm tắt kiểm tra nhanh `CCC_CREDIT` trong `TC_WC_06b` (phục vụ đối chiếu `test_formulas.py`):*

| Tình huống | `CCC_CREDIT` | `status` |
|---|---|---|
| `credit_sales = 0` | `N/A` | `zero_denominator` |
| `purchases = -600` | `N/A` | `invalid_denominator` |

> **Lưu ý triển khai kiểm thử:** Khi triển khai mã Python, bổ sung bộ `SIM_WC_FULL` cùng các ca biên vào `tests/sample_data.xlsx`, giá trị kỳ vọng vào `tests/expected_results.xlsx` và mã kiểm thử vào `tests/test_formulas.py`; **giữ nguyên dữ liệu `SIM_A` hiện có** không ghi đè. Bảng trên là tài liệu thiết kế kiểm thử, **chưa phải** xác nhận mã Python đã chạy kiểm thử thành công.

---

## 9. Chuẩn hóa định dạng đầu ra (`Ratio_Results`)

Kết quả tính toán 9 chỉ tiêu vốn lưu động được ghi vào bảng `Ratio_Results` theo đúng schema tại [data_dictionary.md](data_dictionary.md) (tương thích với `scripts/generate_report.py`).

### 9.1. Ví dụ bảng đầu ra chuẩn (`SIM_WC_FULL`, năm 2025)

| company_id | year | metric | value | unit | status | source |
|---|---:|---|---:|---|---|---|
| SIM_WC_FULL | 2025 | DSO | 54.75 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: proxy (revenue), days=365 |
| SIM_WC_FULL | 2025 | DIO | 50.6944444444 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: cogs, days=365 |
| SIM_WC_FULL | 2025 | DPO | 40.5555555556 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: proxy (cogs), days=365 |
| SIM_WC_FULL | 2025 | CCC | 64.8888888889 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: proxy (DSO + DIO - DPO) |
| SIM_WC_FULL | 2025 | DSO_CREDIT | 73.0 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: credit (credit_sales), days=365 |
| SIM_WC_FULL | 2025 | DPO_CREDIT | 48.6666666667 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: credit (purchases), days=365 |
| SIM_WC_FULL | 2025 | CCC_CREDIT | 75.0277777778 | days | ok | Dữ liệu mô phỏng A.2; phương pháp: credit (DSO_CREDIT + DIO - DPO_CREDIT) |
| SIM_WC_FULL | 2025 | receivables_turnover_credit | 5.0 | times | ok | Dữ liệu mô phỏng A.2; phương pháp: credit (credit_sales / avg_receivables) |
| SIM_WC_FULL | 2025 | payables_turnover_credit | 7.5 | times | ok | Dữ liệu mô phỏng A.2; phương pháp: credit (purchases / avg_payables) |

### 9.2. Quy ước schema 15 cột chuẩn và lưu trữ dữ liệu

- **Đầy đủ 15 cột chuẩn của `Ratio_Results` (đúng thứ tự):** `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`. Không tự ý thêm cột tùy ý; mọi đề xuất thay đổi schema phải thống nhất qua nhóm.
- **Quy ước kiểu giá trị và đơn vị:** Cột `value` lưu dạng số thực chưa làm tròn theo độ chính xác máy; tuyệt đối **không** thêm chữ `"ngày"`, `"lần"` hay dấu phân cách chuỗi vào `value`. Dùng `unit = days` cho 7 chỉ tiêu ngày (`DSO`, `DIO`, `DPO`, `CCC`, `DSO_CREDIT`, `DPO_CREDIT`, `CCC_CREDIT`) và `unit = times` cho 2 chỉ tiêu vòng quay `CREDIT`.
- **Bảo toàn khóa duy nhất & tách phương pháp:** Không dùng lại cùng một mã `metric` cho cả hai phương pháp proxy và `CREDIT` (khóa duy nhất là `company_id + year + metric`). Luôn ghi rõ phương pháp (`proxy` hoặc `credit`), quy ước `days = 365`, và nguồn BCTC/thuyết minh trong cột `source` hoặc metadata liên kết.
- **Trạng thái độc lập với benchmark và quy ước `peer_count = 0`:** Khi chỉ tiêu tính được hợp lệ nhưng không có doanh nghiệp so sánh hợp lệ, giữ nguyên `value` và `status = ok`, ghi trực tiếp **`peer_count = 0` vào chính cột `peer_count`** của `Ratio_Results`, để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` và ghi giải thích nguyên nhân vào cột `warning` (không chỉ ghi `peer_count = 0` trong `warning`).

---

## 10. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): trang PDF 26 (Data Quality Checklist), trang PDF 29 (Growth ≠ Quality of Growth), trang PDF 34 (vốn lưu động, công thức `DSO`/`DIO`/`DPO`/`CCC` và quy ước `365` ngày), trang PDF 43 (Benchmarking), trang PDF 45 (cầu nối vốn lưu động sang `CFO` – case HBC), trang PDF 69 (đọc chu kỳ tiền mặt – case HABECO).
- **FinTech AI Session 1** (Workshop *Phân tích dữ liệu với AI trong FinTech*, Dr. Tuan Truong): trang PDF 20 (chu kỳ chuyển đổi tiền mặt `CCC` và phân tích vốn lưu động Lumen Electronics), trang PDF 22 (bức tranh tài chính Lumen 2024–2025), trang PDF 51 (quy tắc tính KPI `DSO`, `DIO`, `DPO`, `CCC`).
- **Example Session1** (*Financial Data Analysis Blueprint — Lumen Electronics*): Mục 1.1 (biến động `DSO`, `DIO`, `DPO`, `CCC` 2024–2025), Mục 4 (KPI Plan vốn lưu động), Mục 6 (Phát hiện 2 về kéo dài `CCC` và đóng góp của từng thành phần), Mục 8 (phân tích kịch bản rút ngắn `DSO`).
- [data_dictionary.md](data_dictionary.md): Mục 4–5 (biến KQKD và BCĐKT đầu/cuối kỳ), Mục 9.2 (schema `Ratio_Results` & `Industry_Benchmark`), Mục 10 (quy tắc số dư bình quân và khoản mục thay thế proxy/`CREDIT`).
- [financial_formulas.md](financial_formulas.md): Mục A.1 (biến bình quân và `days = 365`), Mục A.2 (bộ dữ liệu giả định), Mục B.7 (9 công thức vốn lưu động và chu kỳ tiền mặt), Mục C (so sánh trung vị), Mục D.4 (kiểm tra liên kết `365 / vòng quay`).
- Tài liệu liên kết trong `references/`: [efficiency_ratios.md](efficiency_ratios.md), [liquidity_ratios.md](liquidity_ratios.md), [cash_flow_analysis.md](cash_flow_analysis.md), [industry_benchmark.md](industry_benchmark.md).
