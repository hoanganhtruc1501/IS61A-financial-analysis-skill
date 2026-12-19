# Chỉ tiêu đặc thù ngành Vận tải, Cảng biển và Logistics (Industry-Specific Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Mã phân ngành:** ICB L3: `502060` / `2770`  
**Phiên bản:** 1.0  
**Vai trò trong Skill:** Quy định các chỉ tiêu vận hành và tài chính đặc thù của ngành cảng biển, vận tải biển và logistics lấy từ sheet `Transport_Operations` trong `assets/input_template_v2.xlsx`.

> **Lưu ý về dữ liệu:** Chỉ tiêu đặc thù phụ thuộc vào mức độ công bố trên Thuyết minh BCTC và Báo cáo thường niên. Nếu doanh nghiệp không công bố, giữ nguyên trạng thái `missing_input` (`N/A`), **không** tự suy diễn hoặc nội suy số liệu.

---

## 1. Mục tiêu phân tích chỉ tiêu đặc thù

1. Bổ sung góc nhìn **vận hành thực tế (operational KPIs)** bên cạnh các chỉ tiêu tài chính truyền thống để giải thích *tại sao* doanh thu, biên lợi nhuận gộp hay vòng quay tài sản biến động.
2. Đánh giá hiệu suất khai thác tài sản cốt lõi của từng phân khúc:
   - **Khai thác cảng biển (`GMD`, `VSC`):** Công suất bến bãi, sản lượng thông qua (TEU).
   - **Vận tải biển (`PVT`, `HAH`):** Quy mô đội tàu (DWT/TEU), tỷ trọng chi phí nhiên liệu (*bunker*).
   - **Logistics & Kho vận (`TMS`):** Diện tích kho bãi, doanh thu trên từng mét vuông kho.

---

## 2. Danh mục biến đầu vào (sheet `Transport_Operations`)

Toàn bộ tên biến tuân thủ [data_dictionary.md](data_dictionary.md):

| Tên biến chuẩn | Ý nghĩa | Đơn vị | Áp dụng chính |
|---|---|---|---|
| `port_throughput_teu` | Sản lượng container thông qua cảng trong năm | `TEU` | Cảng biển (`GMD`, `VSC`) |
| `port_capacity_teu` | Công suất thiết kế cảng | `TEU` | Cảng biển (`GMD`, `VSC`) |
| `shipping_volume_teu` | Sản lượng vận tải container bằng đường biển | `TEU` | Vận tải container (`HAH`) |
| `cargo_volume_ton` | Sản lượng hàng hóa vận tải (dầu/khí/hàng rời) | `tấn` | Vận tải lỏng/rời (`PVT`) |
| `fleet_vessels` | Số lượng tàu thuộc sở hữu/khai thác cuối kỳ | `tàu` | Vận tải biển (`PVT`, `HAH`) |
| `fleet_capacity_dwt` | Tổng trọng tải đội tàu (Deadweight Tonnage) | `DWT` | Vận tải biển (`PVT`, `HAH`) |
| `fuel_expense` | Chi phí nhiên liệu (FO/DO/bunker) trong kỳ | `VND` | Vận tải biển & bộ |
| `warehouse_area_m2` | Tổng diện tích kho bãi khai thác | `m²` | Logistics (`TMS`, `GMD`) |
| `segment_revenue` | Doanh thu theo từng mảng hoạt động | `VND` | Tất cả 5 doanh nghiệp |
| `segment_profit` | Lợi nhuận gộp/hoạt động theo từng mảng | `VND` | Tất cả 5 doanh nghiệp |

---

## 3. Hệ thống chỉ tiêu đặc thù chuẩn

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị | Ý nghĩa & Diễn giải |
|---|---|---|---|---|
| `port_utilization_rate` | Hiệu suất khai thác cảng | `port_throughput_teu / port_capacity_teu` | `ratio` (`%`) | Đo mức độ lấp đầy công suất thiết kế. Mức > 90%–100% báo hiệu nhu cầu mở rộng bến/cầu cảng (CAPEX). |
| `revenue_per_teu` | Doanh thu bình quân trên mỗi TEU | `segment_revenue / port_throughput_teu` *(hoặc `shipping_volume_teu`)* | `VND/TEU` | Phản ánh năng lực định giá dịch vụ xếp dỡ / giá cước vận tải container. |
| `fuel_to_revenue` | Tỷ trọng chi phí nhiên liệu / Doanh thu | `fuel_expense / revenue` | `ratio` (`%`) | Đo lường mức độ nhạy cảm của doanh nghiệp trước biến động giá dầu thế giới. |
| `fuel_to_cogs` | Tỷ trọng chi phí nhiên liệu / Giá vốn | `fuel_expense / cogs` | `ratio` (`%`) | Đánh giá cấu trúc chi phí biến đổi cốt lõi của đội tàu/xe vận tải. |
| `revenue_per_dwt` | Doanh thu trên mỗi đơn vị trọng tải | `segment_revenue / fleet_capacity_dwt` | `VND/DWT` | Đo hiệu suất sinh lời trên quy mô trọng tải đội tàu (hữu ích khi so sánh `PVT`, `HAH`). |
| `revenue_per_m2_warehouse` | Doanh thu trên mỗi m² kho bãi | `segment_revenue / warehouse_area_m2` | `VND/m²` | Đánh giá hiệu quả khai thác kho vận (kho lạnh, kho ngoại quan, kho thường). |

---

## 4. Quy tắc xử lý ngoại lệ và lưu ý so sánh

1. **Không so sánh chéo sai phân khúc:** Không lấy `port_utilization_rate` của cảng biển để so với doanh nghiệp vận tải thuần (`PVT`, `HAH`) hay giao nhận (`TMS`). Khi so sánh, luôn ghi `status = not_applicable` cho các chỉ tiêu không thuộc mô hình kinh doanh của doanh nghiệp đó.
2. **Xử lý chia cho 0 / thiếu dữ liệu:** Áp dụng nguyên tắc `safe_divide`: mẫu số bằng `0` trả về `N/A` (`zero_denominator`); thiếu công bố từ Báo cáo thường niên trả về `N/A` (`missing_input`).
3. **Tính nhất quán của doanh thu mảng (`segment_revenue`):** Tử số và mẫu số phải cùng một mảng (ví dụ: chỉ lấy doanh thu mảng *khai thác cảng* chia cho `port_throughput_teu`, không lấy tổng doanh thu hợp nhất nếu doanh nghiệp có cả mảng logistics hay thương mại).

---

## 5. Liên kết trong Skill

- Mẫu dữ liệu đầu vào: `assets/input_template_v2.xlsx` (sheet `Transport_Operations`)
- Tài liệu liên quan: [data_dictionary.md](data_dictionary.md), [efficiency_ratios.md](efficiency_ratios.md), [industry_benchmark.md](industry_benchmark.md)
