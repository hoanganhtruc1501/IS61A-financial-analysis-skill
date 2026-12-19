# So sánh trung vị ngành (Industry Benchmarking)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Mã phân ngành:** ICB L3: `502060` / `2770`  
**Phiên bản:** 1.0  
**Vai trò trong Skill:** Quy định phương pháp chuẩn để tính trung vị (`industry_median`), tứ phân vị (`Q1`, `Q3`), độ chênh lệch (`gap`), quy tắc lọc dữ liệu hợp lệ và cách diễn giải vị thế doanh nghiệp so với nhóm so sánh.

> **Lưu ý về dữ liệu:** Các ví dụ số học trong tài liệu này là **số liệu giả định/mô phỏng** phục vụ kiểm thử công thức và mã Python (`scripts/industry_benchmark.py`). Tuyệt đối không gộp dữ liệu giả định (`SIM_*`) vào mẫu ngành thật.

---

## 1. Mục tiêu phân tích Benchmark

1. Xác định vị thế tương đối của từng doanh nghiệp (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`) so với nhóm doanh nghiệp cùng ngành trong giai đoạn **2021–2025**.
2. Giảm thiểu sai lệch do giá trị ngoại lai (*outliers*) bằng cách sử dụng **trung vị (`median`)** và **khoảng tứ phân vị (`Q1`–`Q3`)** thay vì trung bình cộng.
3. Phân biệt rõ giữa **trung vị mẫu so sánh** (tập 5 doanh nghiệp của nhóm) và **trung vị toàn ngành** (toàn bộ doanh nghiệp niêm yết cùng mã ICB L3).
4. Kiểm soát tính so sánh được (*comparability*): không trộn lẫn BCTC hợp nhất và riêng lẻ, không trộn năm đủ 12 tháng với kỳ báo cáo bất thường.

---

## 2. Phân biệt tập so sánh và siêu dữ liệu bắt buộc

| Khái niệm | Định nghĩa | Quy định đặt tên |
|---|---|---|
| **Trung vị mẫu so sánh** | Tính trên tập tối đa 5 doanh nghiệp của nhóm (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`) | Bắt buộc gọi là **trung vị mẫu so sánh** (`peer_set_id = GROUP_5_LOGISTICS`) |
| **Trung vị toàn ngành** | Tính trên toàn bộ doanh nghiệp niêm yết cùng mã ICB L3 đã xác minh | Chỉ dùng khi mở rộng đủ tập doanh nghiệp toàn ngành |

Mỗi dòng kết quả benchmark phải ghi đầy đủ siêu dữ liệu: `peer_set_id`, `peer_count` (số doanh nghiệp hợp lệ thực tế), `industry_icb_l3` và ghi chú **có hay không bao gồm doanh nghiệp mục tiêu** trong mẫu tính trung vị.

---

## 3. Quy trình 5 bước tính trung vị và tứ phân vị

1. **Chuẩn hóa điều kiện đầu vào:** Nhóm dữ liệu theo đúng bộ khóa `['industry_icb_l3', 'year', 'metric']`. Đảm bảo cùng đơn vị tiền tệ chuẩn, cùng phạm vi BCTC và cùng phương pháp proxy.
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
5. **Gắn cờ cảnh báo cỡ mẫu (`warning`):**
   - `peer_count == 0`: `"Thiếu dữ liệu nhóm so sánh"` (giữ nguyên `value` của doanh nghiệp, để trống các cột benchmark).
   - `0 < peer_count < 5`: `"Cỡ mẫu so sánh nhỏ (peer_count < 5)"`.

---

## 4. Ví dụ kiểm chứng giả định (`SIM_BENCH_ATO`)

Giả sử chỉ tiêu **`ATO` năm 2025** (đơn vị: `times`) của 5 doanh nghiệp:
- Dữ liệu sắp xếp tăng dần: `VSC (0,60)`, `GMD (0,70)`, `PVT (0,80)`, `HAH (1,00)`, `TMS (1,20)`.
- `peer_count = 5`, `industry_q1 = 0,70`, `industry_median = 0,80`, `industry_q3 = 1,00`.
- `gap` của `TMS` = `1,20 - 0,80 = +0,40 lần` (nằm trên ngưỡng `Q3`).

> **Nguyên tắc diễn giải:** Nằm trên `Q3` hoặc dưới `Q1` không tự động kết luận là "tốt" hay "xấu". Với nhóm vận tải và cảng biển, cần xét đến đặc thù mô hình kinh doanh (giao nhận ít TSCĐ như `TMS` vs. khai thác cảng/tàu thâm dụng tài sản như `GMD`, `VSC`, `PVT`, `HAH`).

---

## 5. Xử lý ngoại lệ và các ca kiểm thử bắt buộc

| Ca | Tình huống kiểm thử | Kết quả kỳ vọng |
|---:|---|---|
| 1 | Cả 5 doanh nghiệp đều hợp lệ (`status = ok`) | Tính đủ `Q1`, `median`, `Q3`, `gap`, `peer_count = 5` |
| 2 | 1 doanh nghiệp có `status = missing_input` hoặc `zero_denominator` | Loại khỏi tập tính trung vị; `peer_count = 4`, gắn cảnh báo cỡ mẫu nhỏ |
| 3 | Có bản ghi giả định `SIM_*` trong file đầu vào | Tự động loại `SIM_*` khi `exclude_simulated = True` |
| 4 | Không có doanh nghiệp nào hợp lệ cho năm đó (`peer_count = 0`) | Giữ nguyên `value` hợp lệ của doanh nghiệp mục tiêu; các cột benchmark để `N/A` |
| 5 | Khác phạm vi BCTC (`consolidated` vs `separate`) | Không gộp chung vào một tập benchmark (`not_comparable`) |

---

## 6. Liên kết trong Skill

- Mã thực thi: `scripts/industry_benchmark.py`
- Định nghĩa dữ liệu & công thức: [data_dictionary.md](data_dictionary.md), [financial_formulas.md](financial_formulas.md)
