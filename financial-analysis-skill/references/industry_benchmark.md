# So sánh trung vị ngành (Industry Benchmarking)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Mã phân ngành** ICB L3 theo nguồn và phiên bản đã xác minh. Xem mục 2.3.  
**Phiên bản** 1.2  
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

- **Mặc định của Skill (`inclusive peer group`):** Bao gồm cả doanh nghiệp mục tiêu trong tập mẫu 5 doanh nghiệp khi tính `industry_median`, `industry_q1`, `industry_q3`. Doanh nghiệp mục tiêu chỉ đóng góp một quan sát khi đáp ứng điều kiện của tập so sánh ở mục 3.
- **Tùy chọn mở rộng (`exclusive peer group`):** Khi mở rộng sang tập toàn ngành (cỡ mẫu lớn), có thể tính bổ trợ sau khi loại doanh nghiệp mục tiêu. Dùng `peer_set_id` riêng cho từng tập đã áp dụng quy ước loại trừ và ghi rõ doanh nghiệp mục tiêu.

Mỗi dòng benchmark ghi `peer_set_id`, `peer_count`, `industry_icb_l3` và quy ước `inclusive` hoặc `exclusive`. ID `GROUP_5_LOGISTICS` nhận diện mẫu nhóm khi điều kiện so sánh đồng nhất. Tạo ID riêng khi đổi danh sách doanh nghiệp, phạm vi BCTC, phương pháp, định nghĩa phân khúc hoặc quy ước bao gồm doanh nghiệp mục tiêu. Lưu các điều kiện và danh sách doanh nghiệp trong `source` hoặc metadata được tham chiếu.

### 2.3. Chuẩn hóa ICB L3

- Xác minh nguồn phân ngành theo doanh nghiệp và năm. Lưu mã gốc `industry_icb_l3_raw`, phiên bản `icb_version`, `classification_source` (tài liệu hoặc URL, ngày tra cứu) và năm có hiệu lực.
- `502060` là mã Industrial Transportation trong hệ ICB hiện hành được nêu tại Data Dictionary. Một số nguồn Việt Nam dùng `2770` theo hệ cũ. Dùng một hệ chuẩn cho một tập benchmark. Chỉ ánh xạ mã cũ khi có bảng đối chiếu có nguồn và phạm vi phù hợp, rồi ghi mã gốc và quy tắc ánh xạ. Lưu mã `industry_icb_l3` dưới dạng chuỗi sau khi xác minh.
- Khi thiếu căn cứ phân ngành hoặc ánh xạ lịch sử, giữ `industry_icb_l3` trống cho doanh nghiệp đó và ghi lý do. [data_dictionary.md, mục 1](data_dictionary.md#1-phạm-vi-nhóm-và-phân-ngành)
- Với mẫu cố định `GROUP_5_LOGISTICS` (GMD, VSC, TMS, PVT, HAH trong giai đoạn 2021–2025), vẫn tính **trung vị mẫu so sánh** từ các quan sát hợp lệ nếu chưa xác minh đủ mã ICB L3. Kiểm tra thành viên, năm, chỉ tiêu và các điều kiện tương đồng ở mục 3. Nếu có quan sát đủ điều kiện nhưng thiếu mã, dùng khóa ICB trống cho cả tập cố định của năm và chỉ tiêu tương ứng để tránh tách các thành viên đã xác minh sang nhóm khác. Giữ mã ICB đã xác minh của từng doanh nghiệp trong dữ liệu nguồn và `Ratio_Results`.
- Để trống mã ICB của dòng thống kê mẫu cố định trong trường hợp trên. Ghi cảnh báo “Chưa xác minh đầy đủ ICB L3. Kết quả áp dụng cho mẫu cố định” và lưu danh sách thành viên cùng lý do thiếu mã trong `source` hoặc metadata. Chỉ dùng dữ liệu có mã ICB L3 đã xác minh để tính và diễn giải trung vị toàn ngành.

---

## 3. Quy trình 5 bước tính trung vị, tứ phân vị và xử lý cỡ mẫu

1. **Chuẩn hóa trước khi phân nhóm.** Kiểm tra cùng mã và định nghĩa chỉ tiêu, năm và độ dài kỳ, phạm vi BCTC, đơn vị, cách tính (ví dụ chỉ tiêu proxy và chỉ tiêu theo doanh thu bán chịu), năm gốc của chỉ số xu hướng hoặc khoảng năm của CAGR. Với chỉ tiêu phân khúc, kiểm tra cùng loại hoạt động, phạm vi phân khúc và quy tắc chọn hoặc tổng hợp kết quả đại diện. Sau đó nhóm theo `['industry_icb_l3', 'year', 'metric', 'peer_set_id']`. Trong thống kê phân khúc, dùng mã chỉ tiêu chuẩn làm `metric` và dùng `peer_set_id` để nhận diện loại hoạt động so sánh. Metadata ánh xạ kết quả từ mã kết hợp với `segment_id` sang đúng tập. [industry_specific_ratios.md](industry_specific_ratios.md)
   - Trong Pandas, chuẩn hóa các dạng mã ICB trống về cùng giá trị thiếu và dùng `groupby(["industry_icb_l3", "year", "metric", "peer_set_id"], dropna=False)` hoặc cơ chế tương đương. Chỉ cho phép khóa ICB trống sau khi đã kiểm tra điều kiện của mẫu cố định ở mục 2.3. Với tập toàn ngành, loại dòng có mã ICB chưa xác minh trước khi phân nhóm.
2. **Lọc và kiểm tra trùng doanh nghiệp.** Chỉ dùng bản ghi `status = ok` có `value` dạng số hữu hạn và thuộc dữ liệu thực. Giữ số 0 và số âm hợp lệ theo điều kiện từng chỉ tiêu. Ô thiếu hoặc không hợp lệ giữ trống. Loại dữ liệu mô phỏng, kể cả mã `SIM_*`, khỏi benchmark thật. Trong kiểm thử độc lập, được tính trên tập chỉ gồm dữ liệu mô phỏng đã gắn nhãn với peer_set_id riêng (ví dụ SIM_BENCH_ATO); không trộn với tập thực tế hoặc xuất vào báo cáo thực tế.
   - Mỗi `company_id` chỉ được tính một lần trong cùng khóa benchmark. Sau khi chọn đúng phạm vi, kỳ và phương pháp, giữ một bản ghi có nguồn xác minh. Nếu bản ghi trùng có số liệu bất nhất, đối chiếu BCTC hoặc phiên bản điều chỉnh. Loại khỏi tập và ghi cảnh báo nếu chưa xác định được bản ghi đại diện.
   - Khi một doanh nghiệp có nhiều phân khúc, chọn một đại diện theo quy tắc đã ghi hoặc tính lại từ tử số và mẫu số của các phân khúc cùng định nghĩa, đủ dữ liệu và không chồng lấn. `peer_count` là số doanh nghiệp duy nhất có kết quả hợp lệ sau bước này.
3. **Tính thống kê phân vị trên số chưa làm tròn.** Chọn thống kê cần tính theo số doanh nghiệp hợp lệ ở bước 5.

| Công cụ | Công thức `industry_median` | Công thức `industry_q1` (25%) | Công thức `industry_q3` (75%) |
|---|---|---|---|
| **Excel** | `MEDIAN(range)` | `QUARTILE.INC(range, 1)` | `QUARTILE.INC(range, 3)` |
| **Python Pandas** | `s.median()` | `s.quantile(0.25, interpolation="linear")` | `s.quantile(0.75, interpolation="linear")` |

4. **Tính độ chênh lệch (`gap`):** `gap = value - industry_median` (chỉ tính khi chỉ tiêu của doanh nghiệp có `status == "ok"` và có `industry_median`).
   - Với chỉ tiêu tỷ lệ (`ratio`): diễn giải bằng **điểm phần trăm (đpt)** (ví dụ: `+2,50 đpt`).
   - Với chỉ tiêu vòng quay / hệ số (`times`): diễn giải bằng **lần** (ví dụ: `+0,40 lần`).
   - Với chỉ tiêu số ngày (`days`), trình bày bằng **ngày** (ví dụ `-5,2 ngày`).
   - Với chỉ tiêu tiền (`money` hoặc `VND`), tính `gap` trên giá trị đã chuẩn hóa về cùng đơn vị tiền. Ví dụ `gap = -5000000000` VND hiển thị −5.000 triệu VND nếu báo cáo chia cho `1000000`.
   - Với chỉ số xu hướng (`index`), dùng **điểm chỉ số** cùng năm gốc. Ví dụ `150 - 125 = 25` điểm chỉ số. Với `VND/TEU`, `VND/ton`, `DWT/vessel` và `TEU/vessel`, giữ đơn vị của chỉ tiêu.
5. **Quy tắc xử lý ngưỡng cỡ mẫu (`peer_count`) và gắn cờ cảnh báo (`warning`):**

| Số doanh nghiệp hợp lệ (`peer_count`) | `industry_median` | `industry_q1`, `industry_q3` | Diễn giải phân vị | Cảnh báo cỡ mẫu (`warning`) |
|---|---|---|---|---|
| 0 | Để trống | Để trống | Không | Thiếu dữ liệu nhóm so sánh phù hợp |
| 1–2 | Tính và lưu | Để trống | Không | Cỡ mẫu rất nhỏ (peer_count < 3), hạn chế ý nghĩa thống kê |
| 3–4 | Tính và lưu | Tính và lưu | Có, kèm cảnh báo cỡ mẫu nhỏ | Cỡ mẫu so sánh nhỏ (peer_count < 5) |
| Từ 5 trở lên | Tính và lưu | Tính và lưu | Có | — |

- Khi `peer_count = 0`, để trống `gap` và giữ `value`, `status = ok` đối với chỉ tiêu của doanh nghiệp đã tính hợp lệ. Với 1–2 doanh nghiệp, vẫn có thể tính `gap` theo bước 4.
- Với mẫu `inclusive` chỉ còn chính doanh nghiệp mục tiêu, `industry_median` bằng giá trị của doanh nghiệp và `gap = 0`. Ghi thêm “Mẫu chỉ có doanh nghiệp mục tiêu. Trung vị không cung cấp thông tin so sánh với doanh nghiệp khác” trong `warning` của kết quả. Giữ các cảnh báo đang áp dụng, kể cả cảnh báo thiếu mã ICB.

---

## 4. Khung diễn giải theo vị trí phân vị và ví dụ kiểm chứng

### 4.1. Quy tắc diễn giải theo 4 vùng phân vị (*Quartile Positioning*)

Chỉ áp dụng bảng khi `peer_count >= 3` và có đủ hai tứ phân vị. Kèm cảnh báo cỡ mẫu nhỏ khi có 3–4 doanh nghiệp. Các vùng dùng ngưỡng phân vị nội suy, không khẳng định đúng 25% số doanh nghiệp hoặc thứ hạng cố định, nhất là khi mẫu nhỏ hoặc giá trị trùng.

| Vùng phân vị | Điều kiện | Ý nghĩa vị thế tương đối |
|---|---|---|
| **Nhóm trên (`> Q3`)** | `value > industry_q3` | Nằm trên ngưỡng Q3 của mẫu so sánh |
| **Trên trung vị (`Median–Q3`)** | `industry_median <= value <= industry_q3` | Cao hơn hoặc bằng mức trung vị mẫu so sánh |
| **Dưới trung vị (`Q1–Median`)** | `industry_q1 <= value < industry_median` | Thấp hơn mức trung vị mẫu so sánh |
| **Nhóm dưới (`< Q1`)** | `value < industry_q1` | Nằm dưới ngưỡng Q1 của mẫu so sánh |

### 4.2. Phân loại 3 nhóm chiều diễn giải chỉ tiêu

Vị trí `> Q3` hay `< Q1` không tự động đồng nghĩa "tốt" hay "xấu" mà phải gắn với chiều bản chất của từng nhóm chỉ tiêu:

1. **Nhóm cao hơn thường thuận lợi hơn:** `ROE`, `ROA`, `ROS`, `gross_margin`, `ebit_margin`, `ATO`, `interest_coverage`, `ocf_margin` *(vẫn cần kiểm tra chất lượng lợi nhuận, đòn bẩy và đặc thù mô hình)*.
2. **Nhóm thấp hơn thường thuận lợi hơn:** `DSO`, `DIO`, `CCC`, `debt_to_equity`, `liabilities_to_assets`, `net_debt_to_ebitda`, `fuel_cost_ratio` *(vẫn cần kiểm tra ngữ cảnh mở rộng đầu tư hoặc chiến lược tín dụng)*.
3. **Nhóm cần xem trong vùng hợp lý / phụ thuộc mô hình:** `current_ratio`, `quick_ratio`, `DPO`, `fixed_asset_turnover` *(quá cao có thể gây ứ đọng vốn hoặc do tài sản đã khấu hao hết; quá thấp có thể tiềm ẩn rủi ro thanh khoản hoặc quá tải công suất)*.

### 4.3. Ví dụ kiểm chứng giả định (`SIM_BENCH_ATO`)

Giả sử chỉ tiêu **`ATO` năm 2025** (đơn vị: `times`) của 5 doanh nghiệp (tập mẫu `inclusive`):
- Dữ liệu sắp xếp tăng dần: `VSC (0,60)`, `GMD (0,70)`, `PVT (0,80)`, `HAH (1,00)`, `TMS (1,20)`.
- `peer_count = 5`, `industry_q1 = 0,70`, `industry_median = 0,80`, `industry_q3 = 1,00`.
- `gap` của `TMS` = `1,20 - 0,80 = +0,40 lần` (nằm ở vùng **Nhóm trên `> Q3`**).

> **Nguyên tắc diễn giải:** Dù `TMS` nằm trên `Q3` của `ATO`, cần xem xét đặc thù mô hình kinh doanh (giao nhận logistics ít TSCĐ như `TMS` so với khai thác cảng/đội tàu thâm dụng tài sản như `GMD`, `VSC`, `PVT`, `HAH`) trước khi kết luận về hiệu quả vận hành.

---

## 5. Schema đầu ra và quy tắc ghép

Dùng các sheet trong [input_template.xlsx](../assets/input_template.xlsx) và quy ước tại [data_dictionary.md](data_dictionary.md).

| Bảng | Khóa | Các cột theo thứ tự mẫu Excel |
|---|---|---|
| `Ratio_Results` (15 cột) | `company_id + year + metric` | `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source` |
| `Industry_Benchmark` (12 cột) | `year + industry_icb_l3 + metric + peer_set_id` | `year`, `industry_icb_l3`, `metric`, `peer_set_id`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `status`, `warning`, `source` |

- `Ratio_Results.source` trỏ tới nguồn số liệu và phương pháp tính chỉ tiêu. `Industry_Benchmark.source` trỏ tới danh sách quan sát hợp lệ, nguồn phân ngành, tiêu chí tập so sánh và phương pháp phân vị. Lưu các số chưa làm tròn.
- Ghép benchmark bằng đủ bốn thành phần khóa. Kiểm tra mỗi khóa benchmark có đúng một dòng trước khi ghép. Với mẫu cố định dùng khóa ICB trống, dùng cùng khóa ICB trống tạm thời ở cả hai phía khi ghép và đối chiếu đủ năm, mã chỉ tiêu, `peer_set_id`. Xử lý khóa trống như các khóa tương ứng chỉ trong trường hợp này và giữ nguyên mã ICB doanh nghiệp khi xuất `Ratio_Results`. Với mã kết quả có hậu tố phân khúc, lấy mã chuẩn và `peer_set_id` đã xác minh từ metadata ánh xạ. Khi có nhiều tập phù hợp, xuất tập được chọn theo chính sách của báo cáo hoặc báo cáo bổ trợ riêng để giữ khóa `Ratio_Results`.
- Phạm vi BCTC hoặc phương pháp khác chỉ làm bản ghi không đủ điều kiện của tập đó. Nếu chỉ tiêu riêng đã tính hợp lệ thì giữ `value` và `status = ok`. Có thể ghép với tập tương đồng khác. Nếu không có tập phù hợp, lưu `peer_count = 0`, các thống kê và `gap` để trống, ghi lý do ở `warning`. Nếu xuất một dòng `Industry_Benchmark` cho tập đã xác định nhưng không có quan sát hợp lệ, dùng `status = missing_input` ở dòng thống kê đó.
- Dùng `not_comparable` ở kết quả riêng khi chính các đầu vào của phép tính bất tương đồng và chưa chuẩn hóa được.

Ví dụ trích một dòng `Ratio_Results` minh họa, dùng mã mô phỏng và để trống mã ICB chưa xác minh. Thống kê lấy từ ví dụ mục 4.3.

| company_id | year | industry_icb_l3 | metric | value | unit | industry_median | industry_q1 | industry_q3 | peer_count | peer_set_id | gap | status | warning | source |
|---|---:|---|---|---:|---|---:|---:|---:|---:|---|---:|---|---|---|
| SIM_BENCH_TMS | 2025 | | ATO | 1.20 | times | 0.80 | 0.70 | 1.00 | 5 | SIM_BENCH_ATO | 0.40 | ok | Dữ liệu mô phỏng | Mục 4.3 |

---

## 6. Xử lý ngoại lệ và các ca kiểm thử bắt buộc

| Ca | Tình huống kiểm thử | Kết quả kỳ vọng |
|---:|---|---|
| 1 | Cả 5 doanh nghiệp đều hợp lệ (`status = ok`) | Tính đủ `Q1`, `industry_median`, `Q3`, `gap`, `peer_count = 5` |
| 2 | 1 doanh nghiệp có `status = missing_input` hoặc `zero_denominator` | Loại khỏi tập tính trung vị. `peer_count = 4`, tính và lưu trung vị cùng hai tứ phân vị. Diễn giải kèm cảnh báo cỡ mẫu nhỏ. |
| 3 | Hai doanh nghiệp hợp lệ có ATO bằng 0,60 và 1,00 lần | `peer_count = 2`, `industry_median = 0.80`, `industry_q1` và `industry_q3` trống. Ghi cảnh báo cỡ mẫu rất nhỏ và bỏ diễn giải phân vị. |
| 4 | Có bản ghi giả định `SIM_*` trong file đầu vào | Loại `SIM_*` khỏi tập benchmark dữ liệu thực. Chỉ dùng các dòng mô phỏng trong tập kiểm thử riêng. |
| 5 | Chỉ tiêu mục tiêu hợp lệ từ BCTC riêng, tập so sánh dùng BCTC hợp nhất | Giữ `value` và `status = ok`. Tách khỏi tập đang xét, ghi cảnh báo khác phạm vi và thử tập tương đồng. Nếu thiếu tập phù hợp, `peer_count = 0`, bỏ trống các thống kê và `gap`. |
| 6 | Không có doanh nghiệp đủ điều kiện (`peer_count = 0`) | Giữ `value` và `status = ok` của kết quả hợp lệ. Để trống thống kê và `gap`, ghi cảnh báo thiếu mẫu. |
| 7 | ATO của một doanh nghiệp xuất hiện hai lần trong cùng khóa | Tính doanh nghiệp một lần sau đối chiếu nguồn. Với ví dụ mục 4.3 và một dòng GMD trùng, `peer_count = 5` và trung vị vẫn bằng 0,80. |
| 8 | Giá trị hợp lệ của `net_debt` là âm hoặc bằng 0 | Giữ cả hai khi tính phân vị. Loại ô thiếu, sai định dạng hoặc không hữu hạn. |
| 9 | Cùng mã và năm nhưng khác `peer_set_id` | Tính và ghép theo hai khóa riêng. Thống kê của tập này không điền sang tập kia. |
| 10 | Mẫu cố định năm 2025 gồm đủ năm quan sát ATO trong ví dụ mục 4.3, một số hoặc toàn bộ doanh nghiệp chưa xác minh ICB L3 | Tạo một nhóm ICB trống cho mẫu cố định và ghép đúng kết quả. `peer_count = 5`, trung vị 0,80 lần, Q1 = 0,70 lần và Q3 = 1,00 lần. Ghi cảnh báo về ICB và dùng nhãn trung vị mẫu so sánh. |
| 11 | Tập toàn ngành có một dòng chưa xác minh ICB L3 | Loại dòng đó trước khi nhóm và tính `peer_count`. Khi toàn bộ dòng đều chưa xác minh, không công bố trung vị toàn ngành. |
| 12 | Mẫu `inclusive` chỉ còn doanh nghiệp mục tiêu với ATO bằng 0,80 lần | `peer_count = 1`, `industry_median = 0.80`, hai tứ phân vị trống và `gap = 0`. Cảnh báo rằng trung vị không cung cấp thông tin so sánh với doanh nghiệp khác. |

---

## 7. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): chuẩn mực so sánh trung vị, phân vị ngành và kiểm soát tính so sánh được.
- **FinTech AI Session 1** & **Example Session1** (*Lumen Electronics*): phương pháp trình bày bảng đối chiếu benchmark và diễn giải vị thế doanh nghiệp.
- Tham chiếu khi đối chiếu triển khai với đặc tả trên. [scripts/industry_benchmark.py](../scripts/industry_benchmark.py)
- Tài liệu liên quan: [data_dictionary.md](data_dictionary.md), [financial_formulas.md](financial_formulas.md), [efficiency_ratios.md](efficiency_ratios.md), [assets/report_template.md](../assets/report_template.md).
