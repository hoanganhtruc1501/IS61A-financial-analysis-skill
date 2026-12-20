# So sánh trung vị ngành (Industry Benchmarking)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Mã phân ngành:** ICB L3: `502060` / `2770`  
**Phiên bản:** 1.1  
**Vai trò trong Skill:** Quy định phương pháp chuẩn để tính trung vị (`industry_median`), tứ phân vị (`Q1`, `Q3`), độ chênh lệch (`gap`), quy tắc lọc dữ liệu hợp lệ, xử lý cỡ mẫu nhỏ và cách diễn giải vị thế doanh nghiệp so với nhóm so sánh.

> **Lưu ý về dữ liệu:** Các ví dụ số học trong tài liệu này là **số liệu giả định/mô phỏng** phục vụ kiểm thử công thức và mã Python (`scripts/industry_benchmark.py`). Tuyệt đối không gộp dữ liệu giả định (`SIM_*`) vào mẫu ngành thật.

---

## 1. Mục tiêu phân tích Benchmark

1. Xác định vị thế tương đối của từng doanh nghiệp (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`) so với nhóm doanh nghiệp cùng ngành trong giai đoạn **2021–2025**.
2. Giảm thiểu sai lệch do giá trị ngoại lai (*outliers*) bằng cách sử dụng **trung vị (`median`)** và **khoảng tứ phân vị (`Q1`–`Q3`)** thay vì trung bình cộng.
3. Phân biệt rõ giữa **trung vị mẫu so sánh** (tập 5 doanh nghiệp của nhóm) và **trung vị toàn ngành** (toàn bộ doanh nghiệp niêm yết cùng mã ICB L3).
4. Kiểm soát tính so sánh được (*comparability*): không trộn lẫn BCTC hợp nhất và riêng lẻ, không trộn năm đủ 12 tháng với kỳ báo cáo bất thường.

---

## 2. Phân biệt tập so sánh, quy ước mẫu và siêu dữ liệu bắt buộc

### 2.1. Phân biệt tập so sánh

| Khái niệm | Định nghĩa | Quy định đặt tên |
|---|---|---|
| **Trung vị mẫu so sánh** | Tính trên tập tối đa 5 doanh nghiệp của nhóm (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`) | Bắt buộc gọi là **trung vị mẫu so sánh** (`peer_set_id = GROUP_5_LOGISTICS`) |
| **Trung vị toàn ngành** | Tính trên toàn bộ doanh nghiệp niêm yết cùng mã ICB L3 đã xác minh | Chỉ dùng khi mở rộng đủ tập doanh nghiệp toàn ngành |

### 2.2. Quy ước bao gồm doanh nghiệp mục tiêu (*Target Company*)

- **Mặc định của Skill (`inclusive peer group`):** Bao gồm cả doanh nghiệp mục tiêu trong tập mẫu 5 doanh nghiệp khi tính `industry_median`, `industry_q1`, `industry_q3`. Quy ước này đảm bảo đồng bộ hoàn toàn với `scripts/industry_benchmark.py` (thực hiện `groupby` trên toàn bộ 5 mã) và phù hợp với cỡ mẫu nhỏ (5 doanh nghiệp).
- **Tùy chọn mở rộng (`exclusive peer group`):** Khi mở rộng sang tập toàn ngành (cỡ mẫu lớn), có thể tính bổ trợ loại trừ doanh nghiệp mục tiêu để đối chiếu thêm, nhưng phải ghi chú rõ trong báo cáo.

Mỗi dòng kết quả benchmark phải ghi đầy đủ siêu dữ liệu: `peer_set_id`, `peer_count` (số doanh nghiệp hợp lệ thực tế), `industry_icb_l3` và ghi rõ quy ước mẫu (`inclusive` hay `exclusive`).

---

## 3. Quy trình 5 bước tính trung vị, tứ phân vị và xử lý cỡ mẫu

1. **Chuẩn hóa điều kiện đầu vào:** Nhóm dữ liệu theo đúng bộ khóa `['industry_icb_l3', 'year', 'metric']`. Đảm bảo cùng đơn vị tiền tệ chuẩn, cùng phạm vi BCTC (`consolidated` hoặc `separate`) và cùng phương pháp proxy.
2. **Lọc quan sát hợp lệ:** Chỉ đưa vào tập tính toán các bản ghi thỏa mãn đồng thời:
   - `status == "ok"`
   - `value` là số hữu hạn (`np.isfinite(value)`)
   - Không phải mã mô phỏng (`~company_id.startswith("SIM_")`)
   - **Tuyệt đối không** thay `N/A` bằng `0`.
3. **Tính thống kê phân vị trên số chưa làm tròn:**

| Công cụ | Công thức `industry_median` | Công thức `industry_q1` (25%) | Công thức `industry_q3` (75%) |
|---|---|---|---|
| **Excel** | `MEDIAN(range)` | `QUARTILE.INC(range, 1)` | `QUARTILE.INC(range, 3)` |
| **Python Pandas** | `s.median()` | `s.quantile(0.25, interpolation="linear")` | `s.quantile(0.75, interpolation="linear")` |

4. **Tính độ chênh lệch (`gap`):** `gap = value - industry_median` (chỉ tính khi chỉ tiêu của doanh nghiệp có `status == "ok"` và có `industry_median`).
   - Với chỉ tiêu tỷ lệ (`ratio`): diễn giải bằng **điểm phần trăm (đpt)** (ví dụ: `+2,50 đpt`).
   - Với chỉ tiêu vòng quay / hệ số (`times`): diễn giải bằng **lần** (ví dụ: `+0,40 lần`).
   - Với chỉ tiêu số ngày (`days`): diễn giải bằng **ngày** (ví dụ: `-5,2 ngày`).
5. **Quy tắc xử lý ngưỡng cỡ mẫu (`peer_count`) và gắn cờ cảnh báo (`warning`):**

| Ngưỡng `peer_count` | Quy tắc tính toán & diễn giải | Nội dung cảnh báo chuẩn (`warning`) |
|---|---|---|
| `peer_count == 0` | Giữ nguyên `value` của doanh nghiệp; để trống toàn bộ cột benchmark (`industry_median`, `industry_q1`, `industry_q3`, `gap` = `N/A`) | `"Thiếu dữ liệu nhóm so sánh"` |
| `peer_count == 1` hoặc `2` | Có thể tính `industry_median` nhưng **không diễn giải khoảng tứ phân vị `Q1`–`Q3` như một phân phối ngành chuẩn** | `"Cỡ mẫu rất nhỏ (peer_count < 3), hạn chế ý nghĩa thống kê"` |
| `3 <= peer_count < 5` | Tính đầy đủ `Q1`, `industry_median`, `Q3` và `gap`, kèm lưu ý cỡ mẫu nhỏ | `"Cỡ mẫu so sánh nhỏ (peer_count < 5)"` |
| `peer_count >= 5` | Tính đầy đủ và diễn giải theo 4 vùng phân vị (vẫn lưu ý đặc thù phân khúc của từng doanh nghiệp) | *(Không có cảnh báo cỡ mẫu)* |

---

## 4. Khung diễn giải theo vị trí phân vị và ví dụ kiểm chứng

### 4.1. Quy tắc diễn giải theo 4 vùng phân vị (*Quartile Positioning*)

| Vùng phân vị | Điều kiện | Ý nghĩa vị thế tương đối |
|---|---|---|
| **Nhóm trên (`> Q3`)** | `value > industry_q3` | Thuộc nhóm 25% cao nhất trong mẫu so sánh |
| **Trên trung vị (`Median–Q3`)** | `industry_median <= value <= industry_q3` | Cao hơn hoặc bằng mức trung vị mẫu so sánh |
| **Dưới trung vị (`Q1–Median`)** | `industry_q1 <= value < industry_median` | Thấp hơn mức trung vị mẫu so sánh |
| **Nhóm dưới (`< Q1`)** | `value < industry_q1` | Thuộc nhóm 25% thấp nhất trong mẫu so sánh |

### 4.2. Phân loại 3 nhóm chiều diễn giải chỉ tiêu

Vị trí `> Q3` hay `< Q1` không tự động đồng nghĩa "tốt" hay "xấu" mà phải gắn với chiều bản chất của từng nhóm chỉ tiêu:

1. **Nhóm cao hơn thường thuận lợi hơn:** `ROE`, `ROA`, `ROS`, `gross_margin`, `ebit_margin`, `ATO`, `interest_coverage`, `ocf_margin` *(vẫn cần kiểm tra chất lượng lợi nhuận, đòn bẩy và đặc thù mô hình)*.
2. **Nhóm thấp hơn thường thuận lợi hơn:** `DSO`, `DIO`, `CCC`, `debt_to_equity`, `liabilities_to_assets`, `net_debt_to_ebitda`, `fuel_to_revenue` *(vẫn cần kiểm tra ngữ cảnh mở rộng đầu tư hoặc chiến lược tín dụng)*.
3. **Nhóm cần xem trong vùng hợp lý / phụ thuộc mô hình:** `current_ratio`, `quick_ratio`, `DPO`, `fixed_asset_turnover` *(quá cao có thể gây ứ đọng vốn hoặc do tài sản đã khấu hao hết; quá thấp có thể tiềm ẩn rủi ro thanh khoản hoặc quá tải công suất)*.

### 4.3. Ví dụ kiểm chứng giả định (`SIM_BENCH_ATO`)

Giả sử chỉ tiêu **`ATO` năm 2025** (đơn vị: `times`) của 5 doanh nghiệp (tập mẫu `inclusive`):
- Dữ liệu sắp xếp tăng dần: `VSC (0,60)`, `GMD (0,70)`, `PVT (0,80)`, `HAH (1,00)`, `TMS (1,20)`.
- `peer_count = 5`, `industry_q1 = 0,70`, `industry_median = 0,80`, `industry_q3 = 1,00`.
- `gap` của `TMS` = `1,20 - 0,80 = +0,40 lần` (nằm ở vùng **Nhóm trên `> Q3`**).

> **Nguyên tắc diễn giải:** Dù `TMS` nằm trên `Q3` của `ATO`, cần xem xét đặc thù mô hình kinh doanh (giao nhận logistics ít TSCĐ như `TMS` so với khai thác cảng/đội tàu thâm dụng tài sản như `GMD`, `VSC`, `PVT`, `HAH`) trước khi kết luận về hiệu quả vận hành.

---

## 5. Chuẩn hóa định dạng đầu ra benchmark (`Ratio_Results`)

Kết quả benchmark được ghép trực tiếp vào bảng `Ratio_Results` theo đúng schema 14 cột chuẩn tại [data_dictionary.md](data_dictionary.md) (giữ số thực chưa làm tròn ở tầng lưu trữ). Dưới đây là bảng minh họa từ ví dụ giả định **`SIM_BENCH_ATO`** (năm 2025):

| company_id | year | industry_icb_l3 | metric | value | unit | industry_median | industry_q1 | industry_q3 | peer_count | peer_set_id | gap | status | warning |
|---|---:|---|---|---:|---|---:|---:|---:|---:|---|---:|---|---|
| GMD | 2025 | 502060 | ATO | 0.70 | times | 0.80 | 0.70 | 1.00 | 5 | GROUP_5_LOGISTICS | -0.10 | ok | |
| VSC | 2025 | 502060 | ATO | 0.60 | times | 0.80 | 0.70 | 1.00 | 5 | GROUP_5_LOGISTICS | -0.20 | ok | |
| TMS | 2025 | 502060 | ATO | 1.20 | times | 0.80 | 0.70 | 1.00 | 5 | GROUP_5_LOGISTICS | 0.40 | ok | |
| PVT | 2025 | 502060 | ATO | 0.80 | times | 0.80 | 0.70 | 1.00 | 5 | GROUP_5_LOGISTICS | 0.00 | ok | |
| HAH | 2025 | 502060 | ATO | 1.00 | times | 0.80 | 0.70 | 1.00 | 5 | GROUP_5_LOGISTICS | 0.20 | ok | |

---

## 6. Xử lý ngoại lệ và các ca kiểm thử bắt buộc

| Ca | Tình huống kiểm thử | Kết quả kỳ vọng |
|---:|---|---|
| 1 | Cả 5 doanh nghiệp đều hợp lệ (`status = ok`) | Tính đủ `Q1`, `industry_median`, `Q3`, `gap`, `peer_count = 5` |
| 2 | 1 doanh nghiệp có `status = missing_input` hoặc `zero_denominator` | Loại khỏi tập tính trung vị; `peer_count = 4`, gắn cảnh báo `"Cỡ mẫu so sánh nhỏ (peer_count < 5)"` |
| 3 | Chỉ có 1 hoặc 2 doanh nghiệp hợp lệ (`peer_count < 3`) | Có thể tính `industry_median` nhưng không diễn giải `Q1`–`Q3` như phân phối chuẩn; gắn cảnh báo `"Cỡ mẫu rất nhỏ (peer_count < 3), hạn chế ý nghĩa thống kê"` |
| 4 | Có bản ghi giả định `SIM_*` trong file đầu vào | Tự động loại `SIM_*` khỏi tập benchmark khi `exclude_simulated = True` |
| 5 | Doanh nghiệp mục tiêu có phạm vi BCTC khác tập so sánh (`separate` vs `consolidated`) | Gắn `status = not_comparable` ở bước đối chiếu benchmark (không gộp vào tập tính trung vị), hoặc lọc riêng theo phạm vi `consolidated` |
| 6 | Không có doanh nghiệp nào hợp lệ cho năm đó (`peer_count = 0`) | Giữ nguyên `value` hợp lệ của doanh nghiệp mục tiêu; các cột benchmark để `N/A`, cảnh báo `"Thiếu dữ liệu nhóm so sánh"` |

---

## 7. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): chuẩn mực so sánh trung vị, phân vị ngành và kiểm soát tính so sánh được.
- **FinTech AI Session 1** & **Example Session1** (*Lumen Electronics*): phương pháp trình bày bảng đối chiếu benchmark và diễn giải vị thế doanh nghiệp.
- Mã thực thi: [scripts/industry_benchmark.py](../scripts/industry_benchmark.py)
- Tài liệu liên quan: [data_dictionary.md](data_dictionary.md), [financial_formulas.md](financial_formulas.md), [efficiency_ratios.md](efficiency_ratios.md), [assets/report_template.md](../assets/report_template.md).
