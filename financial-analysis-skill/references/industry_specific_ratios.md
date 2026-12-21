# Chỉ tiêu đặc thù ngành vận tải, cảng biển và logistics (Industry-Specific Ratios)

**Học phần** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi** GMD, VSC, TMS, PVT và HAH, giai đoạn 2021–2025. Mã ICB L3 theo nguồn và phiên bản đã xác minh.  
**Phiên bản** 1.2  
**Mẫu dữ liệu** [assets/input_template.xlsx](../assets/input_template.xlsx), sheet `Transport_Operations` và `Financials`.

Các chỉ tiêu vận hành bổ trợ cho phân tích doanh thu, biên lợi nhuận và hiệu suất tài sản. Số liệu `SIM_*` trong tài liệu là dữ liệu mô phỏng để đối chiếu, lưu riêng khỏi benchmark thực.

## 1. Mục tiêu phân tích

- **Khai thác cảng.** Đọc sản lượng container thông qua, công suất thiết kế và doanh thu cảng trên mỗi TEU để đánh giá mức khai thác hạ tầng.
- **Vận tải biển.** Đối chiếu sản lượng theo TEU hoặc tấn, quy mô đội tàu theo DWT hoặc TEU, và tỷ trọng chi phí nhiên liệu của phân khúc.
- **Logistics và doanh nghiệp đa mảng.** Đọc biên lợi nhuận theo mảng theo định nghĩa công bố và tỷ trọng tài sản cố định hữu hình của toàn doanh nghiệp.

## 2. Dữ liệu đầu vào và khóa phân khúc

Một dòng `Transport_Operations` đại diện cho `company_id + year + segment_id`. Giữ `segment_id` theo nguồn đã xác minh, cùng `segment_name`, ngày kết thúc kỳ và phạm vi. Đối chiếu các trường tại [data_dictionary.md](data_dictionary.md).

| Nguồn | Trường sử dụng | Phạm vi |
|---|---|---|
| BCTN hoặc công bố vận hành cảng | `port_throughput_teu`, `port_capacity_teu` | Sản lượng qua cảng và công suất thiết kế của cùng cơ sở. Công suất danh nghĩa thường được công bố theo TEU/năm. |
| BCTN hoặc báo cáo vận tải | `shipping_volume_teu`, `cargo_volume_ton` | Container vận chuyển và khối lượng hàng tính theo tấn, theo loại hàng và phạm vi công bố. |
| BCTN hoặc công bố đội tàu | `fleet_vessels`, `fleet_capacity_dwt`, `fleet_capacity_teu` | Số tàu, tổng trọng tải, tổng sức chở container của cùng đội tàu vào cùng ngày chốt. Số tàu của chỉ tiêu TEU/tàu phải đếm đúng tàu container thuộc tử số. |
| Thuyết minh phân khúc, BCTN | `segment_revenue`, `segment_profit`, `fuel_expense` | Doanh thu, loại lợi nhuận công bố và chi phí nhiên liệu của mảng. Ghi phạm vi doanh thu nội bộ hoặc bên ngoài và định nghĩa lợi nhuận. |
| Bảng cân đối kế toán, sheet `Financials` | `net_ppe_end`, `assets_end` | Giá trị còn lại của TSCĐ hữu hình và tổng tài sản của toàn doanh nghiệp vào cuối kỳ, cùng phạm vi. |
| BCTN hoặc công bố kho vận | `warehouse_area_m2` | Dữ liệu bổ trợ cho đề xuất mở rộng. Ghi diện tích khai thác và phạm vi kho được tính. |

Kiểm tra khóa trùng trước khi tính. Với hai dòng cùng khóa có số liệu khác nhau, xác minh nguồn và phiên bản trước khi chọn bản ghi. Ghi rõ ngày đo, loại hoạt động, địa điểm, phạm vi sở hữu hoặc thuê và thuyết minh điều chỉnh trong nguồn.

## 3. Chín chỉ tiêu chuẩn

Gắn công thức phân khúc với dòng dữ liệu phù hợp bằng `segment_id`. Đối chiếu công thức, tên trường và đơn vị theo [financial_formulas.md, mục B.11](financial_formulas.md#11-chỉ-tiêu-đặc-thù-vận-tải-cảng-biển-và-logistics).

| Mã chỉ tiêu chuẩn | Công thức | Đơn vị lưu | Điều kiện và cách đọc |
|---|---|---|---|
| `port_utilization` | `port_throughput_teu / port_capacity_teu` | `ratio` | Công suất dương, đồng nhất kỳ, cảng và phạm vi. Kết quả cao là tín hiệu cần kiểm tra cơ sở công suất và vận hành. |
| `port_revenue_per_teu` | `segment_revenue / port_throughput_teu` | `VND/TEU` | Sản lượng dương. Doanh thu và sản lượng cùng mảng khai thác cảng. |
| `shipping_revenue_per_teu` | `segment_revenue / shipping_volume_teu` | `VND/TEU` | Sản lượng dương. Doanh thu và sản lượng cùng mảng vận tải container. |
| `revenue_per_ton` | `segment_revenue / cargo_volume_ton` | `VND/ton` | Khối lượng dương. Doanh thu và số tấn cùng loại hàng, phạm vi và kỳ. |
| `fuel_cost_ratio` | `fuel_expense / segment_revenue` | `ratio` | Doanh thu phân khúc dương. Chi phí nhiên liệu và doanh thu cùng mảng, kỳ và phạm vi. |
| `segment_margin` | `segment_profit / segment_revenue` | `ratio` | Doanh thu phân khúc dương. Ghi rõ lợi nhuận gộp, lợi nhuận hoạt động hoặc định nghĩa khác theo công bố. |
| `fixed_asset_intensity` | `net_ppe_end / assets_end` | `ratio` | Tổng tài sản dương, cùng ngày và phạm vi BCTC. Đọc cùng tuổi tài sản, đầu tư và thuê. |
| `fleet_dwt_per_vessel` | `fleet_capacity_dwt / fleet_vessels` | `DWT/vessel` | Số tàu dương, cùng đội tàu, ngày chốt và phạm vi sở hữu hoặc thuê. |
| `fleet_teu_per_vessel` | `fleet_capacity_teu / fleet_vessels` | `TEU/vessel` | Số tàu dương và chỉ đếm đội tàu container mà tử số đo sức chở. |

Chỉ tiêu cường độ CAPEX dùng mã `capex_to_revenue` đã quy định ở nhóm dòng tiền.

### 3.1. Đề xuất mở rộng chờ duyệt

`fuel_to_cogs`, `revenue_per_dwt` và `revenue_per_m2_warehouse` là đề xuất nghiệp vụ. Chờ nhóm duyệt định nghĩa, phạm vi nguồn và công thức trước khi đưa vào danh mục chuẩn, `Ratio_Results` hoặc benchmark chính thức.

## 4. Ví dụ và schema đầu ra

### 4.1. Đối chiếu đủ chín công thức

Số liệu mô phỏng lấy từ mục A.2 của [financial_formulas.md](financial_formulas.md). Các dòng cảng, vận tải container, vận tải hàng theo tấn và toàn doanh nghiệp là tình huống độc lập. Quy đổi khoản mục tiền về VND trước khi tính, áp dụng hệ số `unit` của nguồn đúng một lần.

| Mã chỉ tiêu | Phép tính minh họa | Kết quả |
|---|---|---:|
| `port_utilization` | 180.000 TEU / 240.000 TEU cùng kỳ | 75% |
| `port_revenue_per_teu` | 360 tỷ VND / 180.000 TEU qua cảng | 2.000.000 VND/TEU |
| `shipping_revenue_per_teu` | 360 tỷ VND / 120.000 TEU vận chuyển | 3.000.000 VND/TEU |
| `revenue_per_ton` | 360 tỷ VND / 900.000 tấn | 400.000 VND/tấn |
| `fuel_cost_ratio` | 60 tỷ VND / 360 tỷ VND doanh thu mảng | 16,67% |
| `segment_margin` | 54 tỷ VND / 360 tỷ VND doanh thu cùng mảng | 15% |
| `fixed_asset_intensity` | 1.000 tỷ VND TSCĐ hữu hình / 1.600 tỷ VND tổng tài sản | 62,5% |
| `fleet_dwt_per_vessel` | 500.000 DWT / 10 tàu trong cùng đội | 50.000 DWT/tàu |
| `fleet_teu_per_vessel` | 14.000 TEU sức chở / 10 tàu container tương ứng | 1.400 TEU/tàu |

### 4.2. Khóa đầu ra, đơn vị và truy vết

- Trước khi xuất, một kết quả phân khúc có khóa `company_id + year + segment_id + metric_code`, trong đó `metric_code` là mã chuẩn ở mục 3. Để giữ khóa `company_id + year + metric` và 15 cột của `Ratio_Results`, mã xuất của chỉ tiêu phân khúc dùng dạng `metric_code__segment_id`, ví dụ `segment_margin__PORT_A` và `segment_margin__PORT_B`. Lưu mã chuẩn, `segment_id` gốc và ánh xạ trong `source` hoặc metadata được tham chiếu. Ghép mã theo cách bảo toàn định danh, đối chiếu trùng trước khi xuất. `fixed_asset_intensity` dùng mã nguyên ở cấp doanh nghiệp.
- Khi benchmark, chỉ dùng các phân khúc thực sự tương đồng về hoạt động, phương pháp và phạm vi. Ánh xạ về cùng mã chỉ tiêu chuẩn và đúng `peer_set_id`. Mỗi doanh nghiệp đóng góp tối đa một giá trị đại diện cho mỗi tập, năm và chỉ tiêu. [industry_benchmark.md](industry_benchmark.md)
- `ratio` lưu dạng thập phân và hiển thị theo phần trăm. Các chỉ tiêu tiền trên đơn vị vận hành giữ VND trên TEU hoặc tấn. Giá trị lưu và thống kê dùng số chưa làm tròn.
- Ghi nguồn theo doanh nghiệp, năm, `segment_id` (nếu áp dụng), tên báo cáo, mục hoặc trang, đường dẫn, định nghĩa, kỳ, đơn vị gốc và hệ số quy đổi. Dùng khóa `record_key` gồm doanh nghiệp, năm và phân khúc để truy từng trường trong sheet `Sources`. Với tỷ trọng TSCĐ hữu hình, truy về dòng `Financials` tương ứng.

| company_id | year | industry_icb_l3 | metric | value | unit | industry_median | industry_q1 | industry_q3 | peer_count | peer_set_id | gap | status | warning | source |
|---|---:|---|---|---:|---|---:|---:|---:|---:|---|---:|---|---|---|
| SIM_PORT_2025 | 2025 | | port_utilization__PORT_A | 0.75 | ratio | | | | 0 | | | ok | Dữ liệu mô phỏng | Mục 4.1, Transport_Operations / PORT_A |
| SIM_PORT_2025 | 2025 | | segment_margin__PORT_A | 0.15 | ratio | | | | 0 | | | ok | Dữ liệu mô phỏng | Mục 4.1, Transport_Operations / PORT_A |
| SIM_FLEET_2025 | 2025 | | fleet_teu_per_vessel__FLEET_A | 1400 | TEU/vessel | | | | 0 | | | ok | Dữ liệu mô phỏng | Mục 4.1, Transport_Operations / FLEET_A |
| SIM_CO_2025 | 2025 | | fixed_asset_intensity | 0.625 | ratio | | | | 0 | | | ok | Dữ liệu mô phỏng | Mục 4.1, Financials |

## 5. Kiểm soát chất lượng và ca kiểm thử

### 5.1. Quy tắc áp dụng

1. Xác định chỉ tiêu có phù hợp hoạt động hay không. Dùng `not_applicable` cho hoạt động không phát sinh. Nếu chỉ tiêu áp dụng nhưng thiếu trường, hoặc ô trống được đọc thành NaN, dùng `missing_input`. Số cung cấp sai kiểu, lỗi chuyển đổi hoặc giá trị không hữu hạn ngoài trường hợp đánh dấu thiếu dùng `invalid_input`. Giữ số gốc và ghi lý do ở `warning`.
2. Chỉ chia khi mẫu số dương. Dùng `zero_denominator` nếu mẫu số bằng 0 và `invalid_denominator` nếu âm. Kiểm tra sản lượng, sức chở, số tàu và chi phí nhiên liệu có dấu hoặc giá trị bất thường. Giữ số 0 hợp lệ và lợi nhuận phân khúc âm hợp lệ.
3. Xác minh tử số và mẫu số cùng phạm vi, kỳ và định nghĩa. Với cảng, so TEU thông qua với công suất của cùng cơ sở, cùng kỳ. Nếu kỳ đo ngắn hơn năm, chỉ dùng công suất kỳ đã công bố hoặc có phương pháp quy đổi có căn cứ. Với đội tàu, kiểm tra cùng loại tàu, ngày chốt và chính sách sở hữu hoặc thuê. Dùng `not_comparable` khi bản thân phép tính thiếu tính tương đồng và chưa chuẩn hóa được.
4. Chỉ benchmark `segment_margin` trên cùng định nghĩa `segment_profit`, chẳng hạn cùng lợi nhuận gộp hoặc cùng lợi nhuận hoạt động, và cùng cơ sở ghi nhận doanh thu. Khi chỉ tiêu riêng đã tính hợp lệ nhưng nhóm so sánh khác định nghĩa, giữ `value` và `status = ok`, tách khỏi tập đó và ghi cảnh báo.
5. Khi `port_utilization` vượt 100% hoặc tăng mạnh, giữ giá trị hợp lệ và xác minh kỳ đo, cơ sở công suất, mùa vụ, điểm nghẽn và thay đổi hạ tầng. Để đánh giá phương án mở rộng, xem thêm nhu cầu dài hạn, thời gian chờ tàu, kế hoạch khai thác và hiệu quả đầu tư.

#### Kiểm tra dữ liệu khi triển khai Python

Áp dụng sau khi kiểm tra chỉ tiêu có phù hợp với hoạt động và nhận diện dữ liệu thiếu hoặc sai kiểu. Khi không thể tính, để trống `value`, ghi trường và lý do trong `warning`, giữ dữ liệu gốc và nguồn để đối chiếu. Các chỉ tiêu có đủ dữ liệu và độc lập với trường bị lỗi vẫn được tính.

| Trường hợp | Xử lý | Trạng thái của chỉ tiêu bị ảnh hưởng |
|---|---|---|
| Sản lượng âm trong `shipping_volume_teu`, `cargo_volume_ton` hoặc `port_throughput_teu` | Kiểm tra số liệu công bố, kỳ và định nghĩa sản lượng. Giữ dấu gốc trong dữ liệu nguồn và chỉ sửa giá trị dùng để tính khi có căn cứ xác minh. | `invalid_input` khi trường là tử số, như với `port_utilization`. `invalid_denominator` khi trường là mẫu số, như với các chỉ tiêu doanh thu trên TEU hoặc tấn. |
| `fuel_expense` âm bất thường | Xác minh quy ước trình bày chi phí và bút toán điều chỉnh. Chỉ chuẩn hóa dấu khi nguồn xác nhận dấu âm là quy ước trình bày chi phí. Ghi quy tắc và nguồn xác minh. | `fuel_cost_ratio` dùng `invalid_input` nếu khoản chi phí vẫn âm sau chuẩn hóa hoặc chưa xác minh được cách xử lý dấu. |
| `fleet_vessels` có phần lẻ | Sau khi kiểm tra kiểu số và tính hữu hạn, kiểm tra giá trị có biểu diễn số nguyên. Ví dụ, `10.0` là 10 tàu, còn `3.5` cần đối chiếu nguồn. Giữ nguyên giá trị gốc, tránh làm tròn hoặc ép kiểu làm mất phần lẻ. | `fleet_dwt_per_vessel` và `fleet_teu_per_vessel` dùng `invalid_denominator` khi chỉ tiêu áp dụng và số tàu có phần lẻ. |
| Khoản mục ngoại tệ cần quy đổi nhưng thiếu tỷ giá đã xác minh | Giữ nguyên giá trị, đồng tiền và đơn vị gốc. Trì hoãn phép tính cần quy đổi về VND hoặc cần đưa các khoản mục khác đồng tiền về cùng cơ sở. Khi có tỷ giá phù hợp, ghi nguồn, ngày và phương pháp. Tỷ lệ giữa hai khoản cùng đồng tiền có thể tính sau khi đưa đơn vị về cùng cơ sở vì hệ số quy đổi tiền tệ triệt tiêu. | `missing_input` cho chỉ tiêu cần quy đổi. Ghi rõ thiếu tỷ giá xác minh trong `warning`. |

### 5.2. Các ca kiểm thử kỳ vọng

| Ca | Tình huống | Kết quả kỳ vọng |
|---:|---|---|
| 1 | Đủ dữ liệu theo mục 4.1 | Chín công thức khớp các kết quả minh họa. |
| 2 | Thiếu chi phí nhiên liệu hoặc ô trống đọc thành NaN | `fuel_cost_ratio` có `status = missing_input` và `value` trống. |
| 3 | Giá trị có sẵn sai kiểu hoặc vô cực | `invalid_input`, cảnh báo đúng trường. |
| 4 | Công suất thiết kế bằng 0 hoặc số tàu âm | `port_utilization` dùng `zero_denominator`, chỉ tiêu trên mỗi tàu có mẫu số âm dùng `invalid_denominator`. |
| 5 | Áp chỉ tiêu cảng cho hoạt động vận tải thuần | `not_applicable`. |
| 6 | Sản lượng và công suất khác cảng hoặc kỳ, hoặc dùng tổng doanh thu cho sản lượng của một mảng | `not_comparable` cho phép tính không đồng nhất. |
| 7 | Cùng công ty và năm có `PORT_A`, `PORT_B`, đều có biên lợi nhuận hợp lệ | Hai khóa đầu ra phân biệt. Benchmark kiểm soát một doanh nghiệp chỉ được tính một lần trong cùng tập và chỉ tiêu. |
| 8 | Hai biên lợi nhuận hợp lệ nhưng một bên dùng lợi nhuận gộp, một bên dùng lợi nhuận hoạt động | Giữ kết quả riêng và tách hai tập benchmark. |
| 9 | Công suất sử dụng 110% đã xác minh | Giữ `value = 1.10`, ghi thông tin nguồn và bối cảnh để đánh giá quyết định đầu tư. |
| 10 | `shipping_volume_teu = -120000`, `segment_revenue` hợp lệ | `shipping_revenue_per_teu` có `status = invalid_denominator`, `value` trống và cảnh báo sản lượng âm. |
| 11 | `port_throughput_teu = -180000`, `port_capacity_teu = 240000`, doanh thu cảng hợp lệ | `port_utilization` có `status = invalid_input`. `port_revenue_per_teu` có `status = invalid_denominator`. Cả hai để trống `value`. |
| 12 | `fuel_expense = -60000000000` VND, doanh thu mảng dương, chưa xác minh được quy ước dấu | `fuel_cost_ratio` có `status = invalid_input`, `value` trống. Giữ chi phí âm trong dữ liệu nguồn và cảnh báo cần đối chiếu. |
| 13 | `fleet_vessels = 3.5`, sức chở và trọng tải đã xác minh | Hai chỉ tiêu trên mỗi tàu có `status = invalid_denominator`, `value` trống và cảnh báo số tàu có phần lẻ. |
| 14 | `segment_revenue` bằng USD và sản lượng TEU hợp lệ, chưa có tỷ giá sang VND đã xác minh | Chỉ tiêu doanh thu VND/TEU có `status = missing_input`, `value` trống và cảnh báo thiếu tỷ giá. |
| 15 | `fuel_expense` và `segment_revenue` lần lượt bằng 60 và 360 nghìn USD của cùng phân khúc và kỳ | `fuel_cost_ratio` có `status = ok`, lưu `60 / 360` và hiển thị 16,67%. |

## 6. Tài liệu tham khảo và liên kết trong Skill

- **Bộ Công Thương**, Báo cáo Logistics Việt Nam 2021–2025. Bối cảnh hạ tầng cảng, đội tàu, nhiên liệu và kho vận.
- **BCTC kiểm toán, BCTN và công bố vận hành** của GMD, VSC, TMS, PVT và HAH. Ghi rõ năm và trang khi sử dụng số quan sát thực.
- **Phân tích dữ liệu TCDN W7+8+9**, Học viện Ngân hàng. Khung đối chiếu hiệu quả hoạt động và chỉ tiêu ngành.
- Công thức, định nghĩa và quy tắc so sánh. [financial_formulas.md](financial_formulas.md) · [data_dictionary.md](data_dictionary.md) · [efficiency_ratios.md](efficiency_ratios.md) · [industry_benchmark.md](industry_benchmark.md)
