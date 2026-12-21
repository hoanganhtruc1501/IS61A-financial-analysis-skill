# Phân tích chỉ tiêu thị trường (Market Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Vận tải, cảng biển và logistics. Mẫu gồm GMD, VSC, TMS, PVT và HAH trong giai đoạn 2021–2025.

[financial_formulas.md](financial_formulas.md) (mục B.9) quy định công thức tính toán chuẩn. Tài liệu này hướng dẫn Skill tính toán, ghép dữ liệu, kiểm tra ngoại lệ, so sánh trung vị và diễn giải 4 chỉ tiêu thị trường cơ bản. Số liệu trong các ví dụ là giả định phục vụ kiểm thử.

> **Lưu ý về phạm vi:** Chỉ xây dựng đúng **4 mã chỉ tiêu đã chốt**. Mô hình định giá tài sản vốn (`CAPM`) thuộc `regression_guidelines.md`, không lẫn vào tài liệu này. Chỉ tiêu `EV/EBITDA` chưa được chuẩn hóa trong `financial_formulas.md`, tuyệt đối không tự tạo thêm mã chuẩn khi chưa được duyệt.

---

## 1. Mục tiêu và phạm vi phân tích

- Đo lường lợi nhuận cơ bản trên mỗi cổ phiếu (`EPS`), quy mô vốn hóa thị trường (`market_cap`) và mức giá thị trường tương đối so với lợi nhuận (`PE`) cũng như giá trị sổ sách (`PB`).
- Diễn giải biến động định giá trong bối cảnh kỳ vọng tăng trưởng, chu kỳ cước vận tải/xếp dỡ và mức độ rủi ro của từng phân khúc (khai thác cảng, vận tải biển, giao nhận logistics).
- **Không đưa ra khuyến nghị mua/bán** chỉ dựa trên mức `PE` hoặc `PB` thấp/cao; không tự suy diễn giá trị định giá hợp lý khi chưa có phân tích dòng tiền và mô hình định giá độc lập.

---

## 2. Hệ thống 4 chỉ tiêu thị trường chuẩn

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu | Lưu ý phạm vi |
|---|---|---|---|---|
| `EPS` | Lợi nhuận cơ bản trên mỗi cổ phiếu | `eps` | `VND/share` | Ưu tiên số EPS cơ bản công bố trên BCTC. |
| `market_cap` | Vốn hóa thị trường | `stock_price * shares_outstanding` | `VND` | Tính theo giá chưa điều chỉnh tại ngày tham chiếu. |
| `PE` | Hệ số giá trên lợi nhuận (*Price-to-Earnings*) | `stock_price / eps` | `times` | Yêu cầu `eps > 0` và `stock_price > 0`. |
| `PB` | Hệ số giá trên giá trị sổ sách (*Price-to-Book*) | `market_cap / bv_equity` | `times` | Yêu cầu `bv_equity > 0` và `market_cap > 0`. |

### Quy ước `bv_equity` và `EPS`

- **`bv_equity`:** Sử dụng `equity_parent_end` (VCSH thuộc cổ đông công ty mẹ cuối kỳ) quy về **VND** đối với BCTC hợp nhất, hoặc `equity_end` nếu BCTC riêng lẻ có phạm vi cổ đông tương đương.
- **`EPS`:** Ưu tiên số **EPS cơ bản công bố** trên báo cáo KQKD / thuyết minh. Chỉ tự tính khi đã xác minh đầy đủ **lợi nhuận thuộc cổ đông phổ thông đã điều chỉnh** (đã trừ quỹ khen thưởng, phúc lợi và cổ tức cổ phiếu ưu đãi nếu có) và **số lượng cổ phiếu phổ thông lưu hành bình quân gia quyền** trong kỳ. Tuyệt đối **không** lấy `LNST toàn doanh nghiệp / số cổ phiếu cuối kỳ`.

---

## 3. Thu thập, ghép dữ liệu và quy tắc chuẩn hóa

### 3.1. Danh mục biến đầu vào chuẩn

Tên biến và kiểu dữ liệu tuân thủ [data_dictionary.md](data_dictionary.md).

| Nguồn thông tin | Biến | Phạm vi & yêu cầu |
|---|---|---|
| Dữ liệu giao dịch thị trường | `stock_price`, `price_date` | Giá đóng cửa **chưa điều chỉnh** ở ngày giao dịch cuối cùng **không sau ngày chốt năm**. Không dùng giá đã điều chỉnh của chuỗi `CAPM` để tính vốn hóa. |
| Công bố số cổ phiếu | `shares_outstanding` | Số lượng cổ phiếu đang lưu hành tại **cùng ngày `price_date`**, đã **loại trừ cổ phiếu quỹ** theo định nghĩa nguồn; phải là số nguyên dương. |
| BCTC / Thuyết minh | `eps` | EPS cơ bản kỳ năm (VND/CP), ghi rõ kỳ EPS và ngày công bố BCTC. |
| BCĐKT (cuối kỳ) | `bv_equity` | VCSH thuộc cổ đông công ty mẹ cuối kỳ (`equity_parent_end`, quy về VND) hoặc `equity_end` (BCTC riêng). |

### 3.2. Quy tắc thời điểm thông tin và sự kiện vốn

- **Phân tích theo thông tin sẵn có (*Point-in-time*) vs Hồi cứu (*Retrospective*):**
  - Với phân tích dựa trên thông tin có sẵn tại ngày giá `price_date`, chỉ được dùng BCTC đã công bố tính đến ngày đó.
  - Nếu dùng BCTC năm được công bố **sau** ngày chốt giá (`price_date`), bắt buộc ghi rõ đây là **phân tích hồi cứu**.
- **Ghi nhận metadata bắt buộc:** Lưu rõ `price_date`, nguồn giá giao dịch, kỳ `EPS`, ngày công bố BCTC, phương pháp phân tích (`point_in_time` / `retrospective`) và cách xử lý sự kiện vốn trong trường `source` hoặc metadata đi kèm.
- **Kiểm tra sự kiện vốn:** Kiểm tra lịch sử chia tách, trả cổ tức bằng cổ phiếu, thưởng cổ phiếu và phát hành quyền mua để đảm bảo `stock_price`, `eps` và `shares_outstanding` tương thích cùng cơ sở.
- **Quy tắc đơn vị:** `stock_price` (`VND/share`) và `shares_outstanding` (cổ phiếu) giữ nguyên đơn vị thực tế; tuyệt đối **không** nhân hệ số `unit` của BCTC (ví dụ tỷ VND) vào giá cổ phiếu hoặc số lượng cổ phiếu. Chỉ quy đổi `bv_equity` về **VND** trước khi tính `PB` (kiểm tra trực tiếp hệ số `unit`, đồng tiền và giá trị gốc trên BCTC trước khi tính).

---

## 4. Ví dụ tính toán và kiểm tra chéo

### 4.1. Bộ dữ liệu mô phỏng `SIM_MARKET_FULL`

Năm 2025, đơn vị chuẩn **VND** (giá trị giả định phục vụ kiểm thử, tách riêng khỏi mẫu 5 doanh nghiệp thật):
- `stock_price = 24.000` VND/CP
- `shares_outstanding = 50.000.000` cổ phiếu
- `eps = 2.000` VND/CP (EPS cơ bản công bố)
- `bv_equity = 600` tỷ VND = `600.000.000.000` VND
- **Metadata thời điểm & phương pháp:**
  - `price_date = 2025-12-31`
  - Ngày xác định số cổ phiếu lưu hành: `2025-12-31`
  - Kỳ báo cáo `EPS`: năm tài chính `2025`
  - Ngày công bố BCTC giả định: `2026-03-15`
  - Phương pháp phân tích: **hồi cứu** (*retrospective*, do ngày công bố BCTC sau `price_date`; nếu dùng cho phân tích theo thông tin sẵn có tại thời điểm định giá phải ghi rõ `point_in_time`).

### 4.2. Kết quả kỳ vọng

| Mã chỉ tiêu | Thay số | Giá trị lưu chưa làm tròn | Đơn vị lưu | Kết quả hiển thị |
|---|---|---:|---|---:|
| `EPS` | `2.000` (công bố) | `2000` | `VND/share` | `2.000` VND/CP |
| `market_cap` | `24.000 × 50.000.000` | `1200000000000` | `VND` | `1.200` tỷ VND |
| `PE` | `24.000 / 2.000` | `12` | `times` | `12,00` lần |
| `PB` | `1.200.000.000.000 / 600.000.000.000` | `2` | `times` | `2,00` lần |

### 4.3. Kiểm tra chéo

- **Giá trị sổ sách trên mỗi cổ phiếu (`BVPS`):** `600.000.000.000 / 50.000.000 = 12.000` VND/CP.
- **Đối chiếu `PB`:** `stock_price / BVPS = 24.000 / 12.000 = 2,00` lần (khớp chính xác với `market_cap / bv_equity`).
- **Lưu ý kiểm tra đơn vị:** Việc đối chiếu `PB` với `stock_price / BVPS` chỉ kiểm tra tính nhất quán số học, **không phát hiện được lỗi sai đơn vị `bv_equity`** nếu cả hai công thức cùng dùng VCSH sai đơn vị; phải kiểm tra trực tiếp hệ số `unit`, đồng tiền và giá trị gốc trên BCTC trước khi tính.

---

## 5. Phương pháp diễn giải trong ngành vận tải, cảng biển và logistics

1. **`EPS`:** Biến động theo lợi nhuận dành cho cổ đông phổ thông và số lượng cổ phiếu bình quân gia quyền. Lưu ý `EPS` phản ánh lợi nhuận kế toán thuộc về cổ đông phổ thông, **không đồng nghĩa với lượng tiền mặt cổ đông nhận được** (cần đối chiếu cổ tức tiền mặt và dòng tiền tự do `FCF`).
2. **`PE`:**
   - `PE` thấp **không mặc nhiên là cổ phiếu rẻ** — có thể do thị trường kỳ vọng lợi nhuận tương lai sụt giảm hoặc lợi nhuận kỳ hiện tại tăng đột biến do chu kỳ cước biển/bán tài sản không lặp lại.
   - `PE` cao có thể phản ánh kỳ vọng tăng trưởng mạnh hoặc nền lợi nhuận kỳ gốc đang ở đáy chu kỳ.
3. **`PB`:**
   - `PB` cao có thể phản ánh kỳ vọng khả năng sinh lời (`ROE`) cao và giá trị tài sản vô hình/lợi thế vị trí cảng biển nước sâu không ghi nhận hết trên bảng cân đối kế toán.
   - Trong ngành cảng biển và vận tải biển, tuổi đội tàu, thời gian khai thác cầu cảng và mức độ khấu hao lũy kế khác biệt lớn giữa các doanh nghiệp (`GMD`, `VSC`, `PVT`, `HAH`) và doanh nghiệp giao nhận ít tài sản (`TMS`).
4. **Đọc đồng bộ với khả năng sinh lời:** Đọc `PE` và `PB` cùng `ROE_PARENT` khi phù hợp (cùng phạm vi cổ đông công ty mẹ), hoặc đối chiếu `ROE` toàn doanh nghiệp kèm cảnh báo khác biệt phạm vi (toàn DN vs cổ đông công ty mẹ).

---

## 6. So sánh trung vị và tứ phân vị (Benchmarking)

1. Lập tập so sánh riêng cho **`PE`** và **`PB`** theo cùng năm/ngày tham chiếu (`price_date`), cùng kỳ `EPS`, cùng phạm vi vốn (`equity_parent_end` hợp nhất vs `equity_end` riêng), cùng cơ sở điều chỉnh cổ phiếu và **cùng phương pháp phân tích** (hồi cứu vs theo thông tin sẵn có tại thời điểm định giá).
2. **Không đưa `PE` hoặc `PB` được tính theo phương pháp hồi cứu vào cùng tập so sánh** với các chỉ tiêu tính theo thông tin sẵn có tại thời điểm định giá nếu cơ sở thông tin khác nhau; phải ghi rõ phương pháp trong metadata và thống nhất phương pháp trước khi tính trung vị.
3. `EPS` và `market_cap` phản ánh **quy mô**; không xếp hạng tốt/xấu máy móc chỉ dựa trên trị số tuyệt đối.
4. **Lọc quan sát hợp lệ:** Chỉ đưa vào tập benchmark các giá trị hữu hạn có `status = ok` từ dữ liệu thực. Tuyệt đối **không** đưa `PE` âm, `PB` âm, `N/A` hoặc dữ liệu mô phỏng (`SIM_MARKET_FULL`) vào phép tính trung vị.
5. Tính `industry_median`, `industry_q1`, `industry_q3` trên số chưa làm tròn bằng `MEDIAN` / `QUARTILE.INC` (Excel) hoặc `median()` / `quantile(..., interpolation="linear")` (Pandas).
6. Với 5 mã `GMD`, `VSC`, `TMS`, `PVT`, `HAH`, bắt buộc gọi là **trung vị mẫu so sánh**. Ghi rõ `peer_set_id`, `peer_count` và có/không bao gồm doanh nghiệp mục tiêu trong mẫu.

### Ví dụ giả định về `PE` năm 2025

| Doanh nghiệp | PE giả định (lần) |
|---|---:|
| GMD | 15 |
| VSC | 12 |
| TMS | 10 |
| PVT | 8 |
| HAH | 14 |

Sắp xếp tăng dần được `8 → 10 → 12 → 14 → 15`. Tính cả TMS trong mẫu (`peer_count = 5`), kết quả **Q1 = 10 lần**, **trung vị mẫu = 12 lần** và **Q3 = 14 lần**.  
TMS giả định thấp hơn trung vị mẫu **`−2 lần`** (`gap = 10 − 12 = −2`). Khi nhận xét, cần giải thích yếu tố lợi nhuận theo chu kỳ của từng phân khúc trước khi đánh giá mức định giá tương đối.

---

## 7. Xử lý ngoại lệ và ca kiểm thử

### 7.1. Thứ tự xét trạng thái

Áp dụng theo thứ tự từ trên xuống cho từng chỉ tiêu. Khi nhiều điều kiện cùng xảy ra, chọn mã trạng thái gặp trước và ghi rõ nguyên nhân ở `warning`. Mỗi kết quả `N/A` để trống `value`.

| Điều kiện / Dữ liệu | Trạng thái (`status`) và xử lý |
|---|---|
| Ô trống hoặc `NaN` biểu thị dữ liệu thiếu (thiếu `stock_price`, `shares_outstanding`, `eps`, `bv_equity`, hoặc thiếu `price_date`) | `missing_input`. Không suy đoán giá cổ phiếu vào ngày không giao dịch. |
| Thiếu tỷ giá để quy đổi `bv_equity` về VND, ngày giá không khớp ngày `shares_outstanding`, hoặc không khớp kỳ/phạm vi BCTC/phương pháp phân tích | `not_comparable`. `PB` trả `not_comparable` nếu thiếu tỷ giá quy đổi về VND; ghi rõ sự chênh lệch ngày, phạm vi hoặc phương pháp. |
| Giá trị vô hạn (`inf`, `-inf`) hoặc sai kiểu số (bao gồm `shares_outstanding` không phải số nguyên) | `invalid_input`. Ghi rõ trường lỗi và đối chiếu dữ liệu gốc. |
| `stock_price <= 0` hoặc `shares_outstanding <= 0` | `invalid_input`. Với `stock_price <= 0`, các chỉ tiêu phụ thuộc (`market_cap`, `PE`, `PB`) trả `invalid_input`; với `shares_outstanding <= 0`, `market_cap` và `PB` trả `invalid_input`. |
| `eps = 0` khi tính `PE` hoặc `bv_equity = 0` khi tính `PB` | `zero_denominator`. Chỉ tiêu phụ thuộc trả về `N/A`. |
| `eps < 0` khi tính `PE` hoặc `bv_equity < 0` khi tính `PB` | `invalid_denominator`. **Riêng mã `EPS`:** vẫn giữ giá trị `eps` âm (`status = ok`) nếu là số EPS công bố hợp lệ. |
| Không có doanh nghiệp so sánh hợp lệ | Giữ nguyên `value` và `status = ok`, ghi `peer_count = 0`, để trống median/Q1/Q3/`gap` và nêu lý do trong `warning`. |

### 7.2. Các ca kiểm thử bắt buộc (`tests/test_formulas.py`)

| Ca | Tình huống và dữ liệu kiểm thử | Kết quả kỳ vọng |
|---|---|---|
| 1 | `SIM_MARKET_FULL` đầy đủ dữ liệu & metadata thời điểm | `EPS = 2000`, `market_cap = 1200000000000`, `PE = 12`, `PB = 2`; tất cả `status = ok`. |
| 2 | `eps = -1000` (công bố hợp lệ) | `EPS = -1000` (`ok`); `PE = N/A` (`invalid_denominator`). |
| 3 | `eps = 0` | `EPS = 0` (`ok`); `PE = N/A` (`zero_denominator`). |
| 4 | `bv_equity = 0` hoặc âm (`-100 tỷ VND`) | `PB = N/A` với `zero_denominator` (nếu `= 0`) hoặc `invalid_denominator` (nếu `< 0`). |
| 5 | Sai đơn vị VND (ví dụ chưa quy đổi `bv_equity` từ tỷ VND sang VND) | **Kiểm tra trực tiếp hệ số `unit`, đồng tiền và giá trị gốc trên BCTC trước khi tính** (không dựa vào đối chiếu `PB` với `BVPS` vì cả hai cùng dùng VCSH sai đơn vị vẫn có thể khớp nhau nhưng sai về giá trị). |
| 6 | Ngày `price_date` không khớp ngày `shares_outstanding` | Gắn `not_comparable`, không tính vốn hóa hay `PB` từ hai ngày lệch nhau. |
| 7 | Thiếu `eps` công bố và không đủ dữ liệu hợp lệ để tự tính `EPS` | `EPS` và `PE` trả về `N/A` (`missing_input`); không tự lấy `LNST / số CP cuối kỳ`. **`market_cap` và `PB` vẫn tính bình thường** nếu đủ dữ liệu tương ứng. |
| 8 | Tập benchmark không có quan sát hợp lệ | Giữ nguyên `value` (`ok`), `peer_count = 0`, để trống median/Q1/Q3/`gap`, ghi lý do ở `warning`. |
| 9 | Thiếu `stock_price` (ô trống/`NaN`, tính độc lập của từng chỉ tiêu) | `market_cap`, `PE`, `PB` trả về `N/A` (`missing_input`). **`EPS` công bố hợp lệ vẫn giữ nguyên giá trị** (`status = ok`). |
| 10 | `stock_price = 0` hoặc âm | Các chỉ tiêu phụ thuộc (`market_cap`, `PE`, `PB`) trả `invalid_input`. |
| 11 | `shares_outstanding = 0` hoặc âm | `market_cap` và `PB` trả `invalid_input`. |
| 12 | `shares_outstanding` không phải số nguyên (ví dụ `50000000.5`) | Trả `invalid_input` cho các chỉ tiêu phụ thuộc. |
| 13 | Thiếu tỷ giá để quy đổi `bv_equity` về VND | `PB` trả `not_comparable`. |

---

## 8. Định dạng đầu ra `Ratio_Results`

Giữ một dòng cho mỗi khóa `company_id + year + metric`, đúng thứ tự 15 cột theo schema [data_dictionary.md](data_dictionary.md):  
`company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`.

Ví dụ trích ba dòng cho `SIM_MARKET_FULL` năm 2025:

| company_id | year | industry_icb_l3 | metric | value | unit | industry_median | industry_q1 | industry_q3 | peer_count | peer_set_id | gap | status | warning | source |
|---|---:|---|---|---:|---|---:|---:|---:|---:|---|---:|---|---|---|
| SIM_MARKET_FULL | 2025 | DEMO | EPS | 2000 | VND/share | | | | 0 | | | ok | Dữ liệu mô phỏng (retrospective); thiếu benchmark | SIM_MARKET_FULL; kỳ 2025; filed=2026-03-15 |
| SIM_MARKET_FULL | 2025 | DEMO | market_cap | 1200000000000 | VND | | | | 0 | | | ok | Dữ liệu mô phỏng (retrospective); thiếu benchmark | SIM_MARKET_FULL; price_date=2025-12-31 |
| SIM_MARKET_FULL | 2025 | DEMO | PE | 12 | times | | | | 0 | | | ok | Dữ liệu mô phỏng (retrospective); thiếu benchmark | SIM_MARKET_FULL; price_date=2025-12-31 |

> **Lưu ý schema:** Giữ đúng đơn vị cụ thể (`VND/share`, `VND`, `times`) và ghi `price_date`, nguồn giá, kỳ EPS, ngày công bố BCTC, phương pháp phân tích cùng cách xử lý sự kiện vốn trong trường `source` / metadata. Nếu cần bổ sung cột riêng vào schema chính thức, đề xuất cập nhật qua một PR riêng.

---

## 9. Nguồn và liên kết trong Skill

- Báo cáo tài chính đã kiểm toán, công bố thông tin số lượng cổ phiếu lưu hành và dữ liệu giao dịch thị trường có ghi rõ ngày (`price_date`).
- **Phân tích dữ liệu tài chính doanh nghiệp W7+8+9**, Học viện Ngân hàng — phần định giá và các chỉ số thị trường.
- [financial_formulas.md](financial_formulas.md) (mục B.9) và [data_dictionary.md](data_dictionary.md): nguồn chuẩn cho công thức, tên biến, đơn vị và trạng thái.
- [profitability_ratios.md](profitability_ratios.md): tham chiếu `ROE` toàn doanh nghiệp và `ROE_PARENT`.
- [industry_benchmark.md](industry_benchmark.md): tham chiếu quy tắc chọn tập so sánh ngành.
- **Thông điệp PR / Commit gợi ý trên GitHub:** `Complete market ratios analysis`.
