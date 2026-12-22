# Hướng dẫn sử dụng thư mục `assets/` — IS61A Financial Analysis Skill

> **Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), giai đoạn **2021–2025** (thêm năm `2020` và mốc `2020-12` hỗ trợ). Nhánh làm việc: `work/assets-validation`. Toàn bộ số liệu ví dụ dưới đây là dữ liệu mô phỏng phục vụ kiểm thử, không phải BCTC thực tế.

---

## 1. Danh mục 9 sheet trong `assets/input_template.xlsx`

| Sheet | Vai trò | Số cột | Khóa nghiệp vụ | Lưu ý nhập liệu |
| :--- | :--- | :---: | :--- | :--- |
| `Financials` | BCTC & định giá năm | 74 | `company_id + year` | Có sẵn 30 dòng khung (5 mã × `2020–2025`). Không đổi tên/thứ tự cột. |
| `Market_Monthly` | Chuỗi tháng phục vụ CAPM | 10 | `company_id + period_month` | Có sẵn 305 dòng khung (`2020-12` → `2025-12`). `2020-12` chỉ làm mốc giá. |
| `Transport_Operations` | Dữ liệu vận hành theo phân khúc | 20 | `company_id + year + segment_id` | Có sẵn 25 dòng khung (`2021–2025`). Điền `segment_id` trước khi tính. |
| `Sources` | Truy vết nguồn chi tiết từng ô | 10 | `dataset + record_key + field_name` | Lưu URL/tài liệu, trang, ngày truy cập, đơn vị gốc và phép biến đổi. |
| `Ratio_Results` | Đầu ra kết quả chỉ tiêu | 15 | `company_id + year + metric` | **Không nhập tay**; do script Python xuất. |
| `Industry_Benchmark` | Đầu ra thống kê mẫu so sánh | 12 | `year + industry_icb_l3 + metric + peer_set_id` | **Không nhập tay**; do script Python xuất. |
| `Source` | Quy ước nhập liệu chung | 2 | `field` | Ghi chú chính sách (khác với `Sources` 10 cột). |
| `Field_Dictionary` | Từ điển trường (141 dòng) | 9 | `sheet + field` | Tham chiếu mức `B` / `C` / `T` / `K`, kiểu dữ liệu và đơn vị. |
| `Formula_Index` | Danh mục công thức (63 dòng) | 9 | `metric` | Tra cứu 63 mã chỉ tiêu thuộc 11 nhóm. |

---

## 2. Cách nhập liệu chuẩn

1. **Sao lưu file gốc:** Không sửa trực tiếp dữ liệu nguồn; thao tác trên bản sao của nhánh `work/assets-validation`.
2. **Dòng hỗ trợ đầu kỳ:**
   * `Financials` năm `2020` (tô xanh nhạt) chỉ dùng lấy số dư đầu kỳ và YoY cho `2021`.
   * `Market_Monthly` mốc `2020-12` (tô xanh nhạt) chỉ làm giá tham chiếu tính lợi suất `2021-01`; không tính là quan sát hồi quy.
3. **Phạm vi BCTC:** Ưu tiên BCTC hợp nhất năm đã kiểm toán (`statement_scope = consolidated`). Nếu dùng `separate`, ghi rõ lý do và không trộn hai phạm vi trong cùng phép tính.
4. **Phân biệt dữ liệu thật và mô phỏng:** Tuyệt đối không dán mã `SIM_*` (ví dụ `SIM_A`, `SIM_FULL`) vào 3 sheet đầu vào của workbook thật; Conditional Formatting sẽ tô đỏ cảnh báo.
5. **Không sửa schema khi chưa duyệt:** Không thêm/bớt sheet hay đổi tên cột; nếu phát sinh thay đổi schema phải báo Nhóm trưởng để đồng bộ.

---

## 3. Ví dụ dữ liệu mô phỏng (chỉ minh họa định dạng)

* **`Financials` (1 dòng năm, `unit = 1` = `VND`):** `company_id = SIM_FULL`, `year = 2025`, `currency = VND`, `unit = 1`, `statement_scope = consolidated`, `revenue = 1200000000000`, `net_income = 120000000000`, `operating_cash_flow = 180000000000`, `capex = 240000000000`, `stock_price = 24000`, `shares_outstanding = 50000000`.
* **`Market_Monthly` (1 dòng tháng):** `company_id = SIM_CAPM`, `period_month = 2025-03`, `price_date = 2025-03-31`, `adjusted_close = 25500`, `stock_return = 0.02`, `market_index_id = VN-Index`, `market_return = 0.02`, `risk_free_rate_annual = 0.04`, `risk_free_rate = 0.003274`.
* **`Ratio_Results` (1 dòng kết quả):** `company_id = SIM_BENCH_TMS`, `year = 2025`, `metric = ATO`, `value = 1.20`, `unit = times`, `industry_median = 0.80`, `industry_q1 = 0.70`, `industry_q3 = 1.00`, `peer_count = 5`, `peer_set_id = SIM_BENCH_ATO`, `gap = 0.40`, `status = ok`.

---

## 4. Quy tắc đơn vị, `N/A` và nguồn truy vết

* **Đơn vị:** Đơn vị tiền tệ chuẩn hóa theo `references/data_dictionary.md` là **`VND`**. Nhân `unit` (`1`, `1000`, `1000000`, `1000000000`) **đúng 1 lần** cho các cột tiền tệ; **không** nhân `unit` BCTC cho `stock_price`, `shares_outstanding`, `weighted_average_shares`, `eps`. Tỷ lệ (`ratio`) lưu dạng số thập phân (`0.12` = `12%`). Khi trình bày báo cáo có thể quy đổi sang triệu/tỷ VND.
* **`N/A` và 7 mã `status`:** Ô trống là thiếu dữ liệu — **không điền `0`**. Theo `references/data_dictionary.md`, khi không tính được thì để trống `value` và ghi `warning` cùng 1 trong 7 mã chuẩn (đã bao gồm `invalid_input`): `ok`, `missing_input`, `zero_denominator`, `invalid_denominator`, `invalid_input`, `not_comparable`, `not_applicable`.
* **Nguồn:** Ghi nguồn chính ở cột `source` và chi tiết từng trường tại sheet `Sources`. Không đưa dữ liệu cá nhân, tài khoản/API key hoặc tài liệu nội bộ chưa công bố lên GitHub hay công cụ AI.

---

## 5. Cách sử dụng mẫu báo cáo (`assets/report_template.md`)

* `assets/report_template.md` là khung báo cáo dùng cho `scripts/generate_report.py` và biên soạn báo cáo.
* Các token dạng `{{...}}` là placeholder chờ điền tự động (trên GitHub Preview, backtick quanh `{{...}}` chỉ làm nổi bật biến, không phải lỗi bảng).
* Không tự ý chèn số liệu `TMS` thật chưa xác minh vào file template; giữ `N/A` kèm `status`/`warning` khi thiếu dữ liệu.

---

## 6. Cài đặt, kiểm thử `validate_data.py` và bàn giao cho Thành viên 4 (Huy)

### 6.1. Cài đặt thư viện Python

Đảm bảo đã cài **Python 3.10+** (phù hợp với cú pháp kiểu dữ liệu như `str | Path` trong `scripts/validate_data.py`) và chạy từ thư mục `financial-analysis-skill/`:

```bash
pip install pandas openpyxl
