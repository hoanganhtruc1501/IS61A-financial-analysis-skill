# Chỉ tiêu đặc thù ngành Vận tải, Cảng biển và Logistics (Industry-Specific Ratios)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Mã phân ngành:** ICB L3: `502060` / `2770`  
**Phiên bản:** 1.1  
**Vai trò trong Skill:** Quy định các chỉ tiêu vận hành và tài chính đặc thù mở rộng của ngành cảng biển, vận tải biển và logistics lấy từ sheet `Transport_Operations` trong [input_template_v2.xlsx](../assets/input_template_v2.xlsx).

> **Lưu ý về dữ liệu:** Chỉ tiêu đặc thù phụ thuộc vào mức độ công bố trên Thuyết minh BCTC và Báo cáo thường niên. Nếu doanh nghiệp không công bố, giữ nguyên trạng thái `missing_input` (`N/A`), **không** tự suy diễn hoặc nội suy số liệu. Các ví dụ số học `SIM_*` trong tài liệu này là dữ liệu giả định phục vụ kiểm thử, tuyệt đối không gộp vào tập mẫu thật.

---

## 1. Mục tiêu phân tích chỉ tiêu đặc thù

1. Bổ sung góc nhìn **vận hành thực tế (operational KPIs)** bên cạnh các chỉ tiêu tài chính truyền thống để giải thích *tại sao* doanh thu, biên lợi nhuận gộp hay vòng quay tài sản biến động.
2. Đánh giá hiệu suất khai thác tài sản cốt lõi và biên lợi nhuận theo từng mảng kinh doanh đặc thù:
   - **Khai thác cảng biển (`GMD`, `VSC`):** Công suất bến bãi, sản lượng thông qua (TEU), doanh thu xếp dỡ trên mỗi TEU.
   - **Vận tải biển (`PVT`, `HAH`):** Quy mô đội tàu (DWT/TEU), giá cước bình quân trên TEU/DWT, tỷ trọng chi phí nhiên liệu (*bunker*).
   - **Logistics & Kho vận (`TMS`, `GMD`):** Diện tích kho bãi, doanh thu trên từng mét vuông kho, biên lợi nhuận từng mảng.

---

## 2. Danh mục biến đầu vào (sheet `Transport_Operations`)

Toàn bộ tên biến tuân thủ [data_dictionary.md](data_dictionary.md) (chữ thường, `snake_case`), được phân tách rõ thành hai nhóm:

### 2.1. Nhóm biến tính chỉ tiêu đặc thù

| Tên biến chuẩn | Ý nghĩa | Đơn vị | Áp dụng chính |
|---|---|---|---|
| `port_throughput_teu` | Sản lượng container thông qua cảng trong năm | `TEU` | Cảng biển (`GMD`, `VSC`) |
| `port_capacity_teu` | Công suất thiết kế cảng | `TEU` | Cảng biển (`GMD`, `VSC`) |
| `shipping_volume_teu` | Sản lượng vận tải container bằng đường biển | `TEU` | Vận tải container (`HAH`) |
| `fleet_capacity_dwt` | Tổng trọng tải đội tàu (Deadweight Tonnage) | `DWT` | Vận tải biển (`PVT`, `HAH`) |
| `fuel_expense` | Chi phí nhiên liệu (FO/DO/bunker) trong kỳ | `VND` | Vận tải biển & bộ |
| `warehouse_area_m2` | Tổng diện tích kho bãi khai thác | `m²` | Logistics (`TMS`, `GMD`) |
| `segment_revenue` | Doanh thu theo từng mảng hoạt động (gắn kèm `segment_name`: `port`, `shipping`, `warehouse`...) | `VND` | Tất cả 5 doanh nghiệp |
| `segment_profit` | Lợi nhuận gộp/hoạt động theo từng mảng tương ứng | `VND` | Tất cả 5 doanh nghiệp |

### 2.2. Nhóm biến mô tả bối cảnh / bổ trợ

| Tên biến chuẩn | Ý nghĩa | Đơn vị | Vai trò trong phân tích |
|---|---|---|---|
| `cargo_volume_ton` | Sản lượng hàng hóa vận tải (dầu/khí/hàng rời) | `tấn` | Diễn giải quy mô vận tải lỏng/rời (`PVT`) khi thuyết minh không công bố theo TEU |
| `fleet_vessels` | Số lượng tàu thuộc sở hữu/khai thác cuối kỳ | `tàu` | Mô tả quy mô, độ tuổi và chu kỳ đầu tư mở rộng đội tàu (`PVT`, `HAH`) |

---

## 3. Hệ thống chỉ tiêu đặc thù mở rộng (Industry-Specific KPIs)

> **Phân loại trong Skill:** Toàn bộ 8 chỉ tiêu dưới đây thuộc nhóm **chỉ tiêu đặc thù mở rộng (industry-specific KPIs)** lấy từ sheet `Transport_Operations`, **chưa nằm trong 32 chỉ tiêu cốt lõi mặc định** của `scripts/financial_ratios.py`, và sẽ được tính bổ trợ khi doanh nghiệp có dữ liệu vận hành công bố hợp lệ.

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu / hiển thị | Ý nghĩa & Diễn giải |
|---|---|---|---|---|
| `port_utilization_rate` | Hiệu suất khai thác cảng | `port_throughput_teu / port_capacity_teu` | `ratio` (`%`) | Đo mức độ lấp đầy công suất thiết kế. Mức `> 90%–100%` báo hiệu nhu cầu mở rộng bến/cầu cảng (CAPEX). |
| `port_revenue_per_teu` | Doanh thu cảng bình quân / TEU | `segment_revenue_port / port_throughput_teu` *(lọc `segment_name = port`)* | `VND/TEU` | Phản ánh năng lực định giá dịch vụ xếp dỡ, nâng hạ và lưu bãi tại cảng biển. |
| `shipping_revenue_per_teu` | Doanh thu vận tải biển / TEU | `segment_revenue_shipping / shipping_volume_teu` *(lọc `segment_name = shipping`)* | `VND/TEU` | Phản ánh diễn biến giá cước vận tải container đường biển (tách biệt hoàn toàn với phí xếp dỡ cảng). |
| `fuel_to_revenue` | Tỷ trọng chi phí nhiên liệu / Doanh thu | `fuel_expense / revenue` | `ratio` (`%`) | Đo lường mức độ nhạy cảm của doanh nghiệp trước biến động giá dầu thế giới. |
| `fuel_to_cogs` | Tỷ trọng chi phí nhiên liệu / Giá vốn | `fuel_expense / cogs` | `ratio` (`%`) | Đánh giá cấu trúc chi phí biến đổi cốt lõi của đội tàu/xe vận tải. |
| `revenue_per_dwt` | Doanh thu trên mỗi đơn vị trọng tải | `segment_revenue_shipping / fleet_capacity_dwt` | `VND/DWT` | Đo hiệu suất tạo doanh thu trên quy mô trọng tải đội tàu (hữu ích khi so sánh `PVT`, `HAH`). |
| `revenue_per_m2_warehouse` | Doanh thu trên mỗi m² kho bãi | `segment_revenue_warehouse / warehouse_area_m2` | `VND/m²` | Đánh giá hiệu quả khai thác kho vận (kho lạnh, kho ngoại quan, kho thường). |
| `segment_margin` | Biên lợi nhuận theo mảng hoạt động | `segment_profit / segment_revenue` | `ratio` (`%`) | Đo hiệu quả sinh lời riêng của từng mảng (`port`, `shipping`, `warehouse`) ở doanh nghiệp đa mảng. |

---

## 4. Ví dụ tính toán giả định và chuẩn hóa đầu ra

### 4.1. Bộ số liệu giả định (`SIM_PORT_2025`, `SIM_SHIP_2025`, `SIM_LOG_2025`)

- **`SIM_PORT_2025` (Khai thác cảng):** `port_throughput_teu = 1.200.000` TEU; `port_capacity_teu = 1.500.000` TEU; `segment_revenue_port = 1.800` tỷ VND; `segment_profit_port = 630` tỷ VND.
  - `port_utilization_rate = 1.200.000 / 1.500.000 = 0.80` (`80,00%`)
  - `port_revenue_per_teu = 1.800.000.000.000 / 1.200.000 = 1.500.000` VND/TEU
  - `segment_margin (port) = 630 / 1.800 = 0.35` (`35,00%`)
- **`SIM_SHIP_2025` (Vận tải biển):** `shipping_volume_teu = 400.000` TEU; `fleet_capacity_dwt = 200.000` DWT; `segment_revenue_shipping = 2.400` tỷ VND; `revenue = 2.400` tỷ VND; `cogs = 1.800` tỷ VND; `fuel_expense = 540` tỷ VND.
  - `shipping_revenue_per_teu = 2.400.000.000.000 / 400.000 = 6.000.000` VND/TEU
  - `revenue_per_dwt = 2.400.000.000.000 / 200.000 = 12.000.000` VND/DWT
  - `fuel_to_revenue = 540 / 2.400 = 0.225` (`22,50%`)
  - `fuel_to_cogs = 540 / 1.800 = 0.30` (`30,00%`)
- **`SIM_LOG_2025` (Kho vận):** `warehouse_area_m2 = 50.000` m²; `segment_revenue_warehouse = 300` tỷ VND.
  - `revenue_per_m2_warehouse = 300.000.000.000 / 50.000 = 6.000.000` VND/m²

### 4.2. Bảng đầu ra mẫu khớp schema `Ratio_Results` (hoặc `Industry_KPI_Results`)

| company_id | year | industry_icb_l3 | metric | value | unit | status | warning | source |
|---|---:|---|---|---:|---|---|---|---|
| SIM_PORT_2025 | 2025 | 502060 | port_utilization_rate | 0.80 | ratio | ok | | SIM_OPS_TEST |
| SIM_PORT_2025 | 2025 | 502060 | port_revenue_per_teu | 1500000 | VND/TEU | ok | | SIM_OPS_TEST |
| SIM_PORT_2025 | 2025 | 502060 | segment_margin | 0.35 | ratio | ok | segment_name=port | SIM_OPS_TEST |
| SIM_SHIP_2025 | 2025 | 502060 | shipping_revenue_per_teu | 6000000 | VND/TEU | ok | | SIM_OPS_TEST |
| SIM_SHIP_2025 | 2025 | 502060 | fuel_to_revenue | 0.225 | ratio | ok | | SIM_OPS_TEST |
| SIM_SHIP_2025 | 2025 | 502060 | port_utilization_rate | | ratio | not_applicable | Không thuộc phân khúc cảng biển | SIM_OPS_TEST |
| SIM_LOG_2025 | 2025 | 502060 | revenue_per_m2_warehouse | 6000000 | VND/m2 | ok | | SIM_OPS_TEST |

---

## 5. Quy tắc xử lý ngoại lệ và các ca kiểm thử bắt buộc

### 5.1. Quy tắc kiểm soát chất lượng

1. **Không so sánh chéo sai phân khúc:** Không lấy `port_utilization_rate` hoặc `port_revenue_per_teu` của cảng biển để so với doanh nghiệp vận tải thuần (`PVT`, `HAH`) hay giao nhận (`TMS`). Ghi `status = not_applicable` cho các chỉ tiêu không thuộc mô hình kinh doanh của doanh nghiệp đó.
2. **Xử lý chia cho 0 / thiếu dữ liệu:** Áp dụng nguyên tắc `safe_divide`: mẫu số bằng `0` trả về `N/A` (`zero_denominator`); mẫu số âm trả về `N/A` (`invalid_denominator`); thiếu công bố từ Báo cáo thường niên trả về `N/A` (`missing_input`).
3. **Tính nhất quán của doanh thu mảng (`segment_revenue`):** Tử số và mẫu số phải cùng một mảng (`segment_name`). Tuyệt đối không lấy tổng doanh thu hợp nhất chia cho sản lượng của một mảng riêng lẻ nếu doanh nghiệp hoạt động đa mảng.

### 5.2. Các ca kiểm thử bắt buộc

| Ca | Tình huống kiểm thử | Kết quả kỳ vọng |
|---:|---|---|
| 1 | Đầy đủ dữ liệu vận hành cảng (`SIM_PORT_2025`) | Tính đúng `port_utilization_rate`, `port_revenue_per_teu`, `segment_margin` (`status = ok`) |
| 2 | Doanh nghiệp không công bố `fuel_expense` trên BCTC/BCTN | `fuel_to_revenue = N/A`, `fuel_to_cogs = N/A`, `status = missing_input` |
| 3 | Công suất thiết kế cảng `port_capacity_teu = 0` | `port_utilization_rate = N/A`, `status = zero_denominator` |
| 4 | Trọng tải đội tàu `fleet_capacity_dwt < 0` (lỗi nhập liệu) | `revenue_per_dwt = N/A`, `status = invalid_denominator` |
| 5 | Tính `port_utilization_rate` cho doanh nghiệp vận tải thuần (`SIM_SHIP_2025`) | Trả về `N/A`, `status = not_applicable` |
| 6 | Lấy tổng doanh thu hợp nhất thay cho `segment_revenue_port` ở doanh nghiệp đa mảng | Không so sánh trực tiếp (`status = not_comparable`), ghi cảnh báo lệch phạm vi mảng |

---

## 6. Tài liệu tham khảo và liên kết trong Skill

- **Bộ Công Thương (2021–2025):** *Báo cáo Logistics Việt Nam 2021–2025* (phân tích đặc thù hạ tầng cảng biển, vận tải biển, chi phí nhiên liệu và kho vận tại Việt Nam).
- **Báo cáo tài chính kiểm toán & Báo cáo thường niên giai đoạn 2021–2025** của 5 doanh nghiệp mẫu: `GMD`, `VSC`, `TMS`, `PVT`, `HAH`.
- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): khung phân tích hiệu quả hoạt động và chỉ tiêu đặc thù ngành.
- **Mẫu dữ liệu đầu vào:** [assets/input_template_v2.xlsx](../assets/input_template_v2.xlsx) (sheet `Transport_Operations`).
- **Tài liệu liên quan trong `references/`:** [data_dictionary.md](data_dictionary.md), [financial_formulas.md](financial_formulas.md), [efficiency_ratios.md](efficiency_ratios.md), [industry_benchmark.md](industry_benchmark.md).
