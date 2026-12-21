# Phân tích DuPont 3 yếu tố (DuPont Analysis)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Vận tải, cảng biển và logistics. Mẫu gồm GMD, VSC, TMS, PVT và HAH trong giai đoạn 2021–2025.

[financial_formulas.md](financial_formulas.md) (mục B.8 và D.4) quy định công thức tính toán chuẩn. Tài liệu này hướng dẫn Skill sử dụng mô hình DuPont 3 yếu tố toàn doanh nghiệp để phân rã `ROE`, đánh giá động lực tạo lợi nhuận, kiểm tra chéo đẳng thức kế toán, đối chiếu với mẫu so sánh cùng ngành và đưa ra nhận định tài chính có căn cứ dữ liệu. Số liệu trong các ví dụ là giả định phục vụ kiểm thử.

---

## 1. Mục tiêu và phạm vi phân tích

- Giải thích sự thay đổi của `ROE` qua từng năm (2021–2025) đến từ **biên lợi nhuận ròng** (`ROS`), **hiệu suất sử dụng tài sản** (`ATO`) hay **đòn bẩy tài chính** (`EM`).
- Phân biệt rõ trường hợp `ROE` cao nhờ hoạt động kinh doanh hiệu quả (`ROS`, `ATO` cải thiện) với trường hợp `ROE` cao nhưng phụ thuộc nhiều vào vay nợ (`EM` lớn, rủi ro tài chính tăng).
- Không suy diễn quan hệ nhân quả cơ học chỉ từ đẳng thức kế toán; mọi nhận định nguyên nhân phải kiểm chứng bằng BCTC, thuyết minh, dòng tiền (`CFO`), công suất khai thác và dữ liệu vận hành đặc thù ngành.
- **Phạm vi mô hình đã chốt:** Áp dụng **DuPont 3 yếu tố toàn doanh nghiệp**. Tuyệt đối **không** thay `ROE` chuẩn bằng `ROE_PARENT` và **không** tự mở rộng sang mô hình DuPont 5 yếu tố khi chưa được duyệt.

---

## 2. Hệ thống mã chỉ tiêu

Nhóm phân tích DuPont bổ sung đúng **2 mã chỉ tiêu mới** (mục B.8) và tái sử dụng 4 mã đã có trong [financial_formulas.md](financial_formulas.md) (không tạo thêm bản sao cho `ROS`, `ATO`, `ROE`, `ROA`).

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu | Vai trò |
|---|---|---|---|---|
| `EM` | Hệ số nhân VCSH (*Equity Multiplier*) | `avg_assets / avg_equity` | `times` | Mã mới — đo lường đòn bẩy tổng tài sản bình quân trên VCSH bình quân. |
| `ROE_DUPONT` | ROE theo DuPont 3 yếu tố | `ROS * ATO * EM` | `ratio` | Mã mới — phân tách `ROE` theo 3 nhân tố chuẩn. |
| `ROS` | Biên lợi nhuận ròng | `net_income / revenue` | `ratio` | Tái sử dụng từ [profitability_ratios.md](profitability_ratios.md). |
| `ATO` | Vòng quay tổng tài sản | `revenue / avg_assets` | `times` | Tái sử dụng từ [efficiency_ratios.md](efficiency_ratios.md). |
| `ROA` | Sinh lời trên tài sản | `net_income / avg_assets` (đối chiếu `ROS * ATO` khi hợp lệ) | `ratio` | Tái sử dụng — độc lập với lỗi của DuPont; không để lỗi `ROS`/`ROE_DUPONT` làm mất `ROA` hợp lệ. |
| `ROE` | Sinh lời trên VCSH (trực tiếp) | `net_income / avg_equity` | `ratio` | Tái sử dụng — chỉ tiêu gốc để kiểm tra chéo với `ROE_DUPONT`. |

### Sơ đồ phân rã DuPont 3 yếu tố

```text
                         ROE_DUPONT (= ROE)
                                 │
          ┌──────────────────────┼──────────────────────┐
          ▼                      ▼                      ▼
         ROS         ×          ATO         ×          EM
 (net_income / revenue) (revenue / avg_assets) (avg_assets / avg_equity)
          │                      │                      │
  Biên lợi nhuận ròng    Vòng quay tổng tài sản  Hệ số nhân VCSH
          └──────────┬───────────┘                      │
                     ▼                                  ▼
                    ROA                          Đòn bẩy tài chính
           (Hiệu quả hoạt động)             (Rủi ro cấu trúc vốn)
```

---

## 3. Dữ liệu đầu vào và quy tắc chuẩn hóa

### 3.1. Danh mục biến đầu vào và biến dẫn xuất

Tên biến và kiểu dữ liệu tuân thủ [data_dictionary.md](data_dictionary.md). Mẫu [input_template.xlsx](../assets/input_template.xlsx) dùng sheet `Financials` cho đầu vào, `Formula_Index` để đối chiếu công thức và `Ratio_Results` cho kết quả.

| Nguồn thông tin | Biến | Phạm vi |
|---|---|---|
| Báo cáo KQKD | `revenue`, `net_income` | Số phát sinh cả kỳ, toàn doanh nghiệp theo phạm vi BCTC đã chọn. |
| BCĐKT (đầu kỳ / cuối kỳ) | `assets_begin`, `assets_end` | Tổng tài sản đầu kỳ và cuối kỳ cùng phạm vi. |
| BCĐKT (đầu kỳ / cuối kỳ) | `equity_begin`, `equity_end` | VCSH toàn doanh nghiệp đầu kỳ và cuối kỳ (bao gồm NCI nếu hợp nhất). |
| Biến dẫn xuất bình quân | `avg_assets`, `avg_equity` | `(đầu kỳ + cuối kỳ) / 2`, tự động tính trong Python/Excel, không nhập tay. |

### 3.2. Phạm vi BCTC, kỳ và đơn vị

- **Ưu tiên BCTC hợp nhất năm đã kiểm toán.** Nếu dùng báo cáo riêng lẻ, ghi rõ phạm vi, lý do, tình trạng kiểm toán và nguồn. Không ghép số liệu hợp nhất với riêng lẻ trong cùng một chỉ tiêu.
- **Bắt buộc dùng số dư bình quân:** `avg_assets` và `avg_equity` phải tính từ đủ hai mốc đầu kỳ và cuối kỳ. Để tính năm **2021**, bắt buộc thu thập số dư cuối năm **2020** (tương đương đầu kỳ 2021). Không dùng số dư cuối kỳ thay thế ngầm cho số bình quân.
- **Phân biệt `EM` với `debt_to_equity`:** `EM` sử dụng tổng tài sản bình quân trên VCSH bình quân (bao gồm cả nợ phải trả không chịu lãi như phải trả người bán, người mua trả tiền trước). Trong khi đó `debt_to_equity = total_debt / equity_end` tại [solvency_ratios.md](solvency_ratios.md) chỉ tính nợ vay chịu lãi cuối kỳ trên VCSH cuối kỳ. Không dùng hệ số nợ vay thay thế cho `EM`.
- **Chuẩn hóa tiền tệ và làm tròn:** Quy đổi mọi đầu vào tiền tệ về cùng đơn vị chuẩn (`giá trị gốc × unit` đúng một lần). Giữ nguyên giá trị số thực chưa làm tròn trong toàn bộ quá trình tính trung gian và kiểm tra chéo; chỉ làm tròn **2 chữ số thập phân** khi hiển thị báo cáo. Không nhân `100` trước khi lưu `ratio`.

---

## 4. Ví dụ tính toán và kiểm tra chéo

### 4.1. Bộ dữ liệu mô phỏng `SIM_DUPONT_FULL`

Năm 2025, đơn vị **tỷ VND**. Số liệu lấy thống nhất theo bộ giả định trong [financial_formulas.md](financial_formulas.md).

| Nhóm | Giá trị |
|---|---|
| Báo cáo KQKD | `revenue = 1200`, `net_income = 120` |
| Tài sản bình quân | `assets_begin = 1400`, `assets_end = 1600` → `avg_assets = 1500` |
| VCSH bình quân | `equity_begin = 550`, `equity_end = 650` → `avg_equity = 600` |

### 4.2. Kết quả kỳ vọng

| Mã chỉ tiêu | Thay số | Giá trị lưu chưa làm tròn | Đơn vị lưu | Kết quả hiển thị |
|---|---:|---:|---|---:|
| `ROS` | `120 / 1200` | `0.10` | `ratio` | `10,00%` |
| `ATO` | `1200 / 1500` | `0.80` | `times` | `0,80` lần |
| `EM` | `1500 / 600` | `2.50` | `times` | `2,50` lần |
| `ROA` | `120 / 1500` (đối chiếu `0.10 × 0.80`) | `0.08` | `ratio` | `8,00%` |
| `ROE_DUPONT` | `0.10 × 0.80 × 2.50` | `0.20` | `ratio` | `20,00%` |
| `ROE` (trực tiếp) | `120 / 600` | `0.20` | `ratio` | `20,00%` |

Tách riêng `SIM_DUPONT_FULL` khỏi dữ liệu so sánh của 5 doanh nghiệp thật.

### 4.3. Kiểm tra chéo đồng nhất công thức (Mục D.4)

Khi các chỉ tiêu thành phần đều hợp lệ, cùng phạm vi BCTC và chưa làm tròn trung gian, kiểm tra bằng Python:

```python
import math

assert math.isclose(ROA, ROS * ATO, rel_tol=1e-10, abs_tol=1e-10)
assert math.isclose(ROE, ROS * ATO * EM, rel_tol=1e-10, abs_tol=1e-10)
```

ROA trực tiếp vẫn được tính khi `net_income` là giá trị hữu hạn và `avg_assets > 0`. Nếu `net_income` âm, giữ nguyên `ROA` âm (đồng bộ với `profitability_ratios.md`). Khi `revenue = 0` hoặc `revenue < 0`, `ROS` và `ROE_DUPONT` không hợp lệ nhưng `ROA` trực tiếp vẫn được tính theo quy tắc trên. Khi các thành phần DuPont đều hợp lệ, kiểm tra `ROA` trực tiếp có khớp với `ROS × ATO` và `ROE` trực tiếp có khớp với `ROS × ATO × EM` hay không. Nếu không khớp trong phạm vi sai số cho phép, cần rà soát dữ liệu và công thức (sai khác phạm vi BCTC, làm tròn trung gian, lệch kỳ số dư đầu/cuối hoặc lỗi ánh xạ biến).

---

## 5. Phương pháp diễn giải biến động ROE

### 5.1. Trình tự nhận xét (`WHAT → WHY → SO WHAT → WHAT NEXT`)

1. **WHAT:** Lập bảng `ROS`, `ATO`, `EM`, `ROA`, `ROE` theo từng năm **2021–2025**; nêu rõ mức chỉ tiêu, biến động qua từng năm (`ratio` bằng **điểm phần trăm**, `times` bằng **lần**) và vị trí so với mẫu so sánh.
2. **WHY:** Xác định nhân tố nào dẫn dắt sự thay đổi của `ROE` và kiểm chứng bằng dữ liệu thực tế ngành vận tải, cảng biển và logistics:
   - **`ROS`:** kiểm chứng giá cước vận tải/xếp dỡ, chi phí nhiên liệu (`fuel_cost_ratio` theo công thức chuẩn hiện hành; lưu ý `industry_specific_ratios.md` dùng `fuel_to_revenue`, `fuel_to_cogs` với mẫu số khác nên không coi là cùng một chỉ tiêu), khấu hao, chi phí lãi vay, chênh lệch tỷ giá, lợi nhuận công ty liên kết và đối chiếu chất lượng lợi nhuận qua `CFO` (`ocf_to_net_income`).
   - **`ATO`:** kiểm chứng công suất và sản lượng khai thác tàu/cảng/kho (`port_utilization` theo công thức chuẩn hiện hành; lưu ý `industry_specific_ratios.md` dùng `port_utilization_rate` nên không tự đổi tên trong DuPont), tiến độ đưa tài sản đầu tư mới (cầu cảng, đội tàu) vào khai thác thương mại.
   - **`EM`:** kiểm chứng cơ cấu tài trợ dự án, nợ vay chịu lãi (`debt_to_equity`, `net_debt_to_ebitda`), phát hành vốn cổ phần hoặc giữ lại lợi nhuận.
3. **SO WHAT:** Đánh giá chất lượng và tính bền vững của `ROE` (ví dụ `ROE` tăng nhờ cải thiện `ROS` và `ATO` thường bền vững hơn `ROE` tăng chủ yếu do đẩy mạnh `EM`).
4. **WHAT NEXT:** Đề xuất hạng mục cần kiểm tra thêm hoặc giải pháp phù hợp về quản trị chi phí, công suất tài sản và cấu trúc kỳ hạn nợ.

### 5.2. Ví dụ phân rã định lượng biến động (thay thế liên hoàn)

Giả sử dữ liệu mô phỏng qua 2 năm:
- **Năm trước:** `ROS = 0.08`, `ATO = 0.75`, `EM = 2.40` → `ROE = 0.08 × 0.75 × 2.40 = 0.144` (`14,40%`).
- **Năm sau:** `ROS = 0.10`, `ATO = 0.80`, `EM = 2.50` → `ROE = 0.10 × 0.80 × 2.50 = 0.200` (`20,00%`).
- **Tổng biến động `ROE`:** `20,00% − 14,40% = +5,60 điểm phần trăm`.

Khi cần phân rã định lượng đóng góp của từng nhân tố theo **phương pháp thay thế liên hoàn**, áp dụng thứ tự đề xuất **`ROS → ATO → EM`**:

| Bước | Phép tính đóng góp | Mức đóng góp (điểm %) |
|---|---|---:|
| 1. Ảnh hưởng của `ROS` | `(0.10 − 0.08) × 0.75 × 2.40` | `+3,60` điểm % |
| 2. Ảnh hưởng của `ATO` | `0.10 × (0.80 − 0.75) × 2.40` | `+1,20` điểm % |
| 3. Ảnh hưởng của `EM` | `0.10 × 0.80 × (2.50 − 2.40)` | `+0,80` điểm % |
| **Tổng cộng** | **`ΔROE = ΔROS + ΔATO + ΔEM`** | **`+5,60` điểm %** |

> **Lưu ý:** Kết quả phân rã định lượng thay thế liên hoàn **phụ thuộc vào thứ tự thay thế**; luôn ghi rõ thứ tự `ROS → ATO → EM` khi trình bày. Đây là **phân tích bổ trợ**, không tự tạo thêm mã chỉ tiêu chuẩn mới trong `data_dictionary.md` khi chưa được duyệt.

---

## 6. So sánh trung vị và tứ phân vị (Benchmarking)

1. Lập tập so sánh **riêng cho từng chỉ tiêu** `ROS`, `ATO`, `EM` và `ROE`/`ROE_DUPONT` theo từng năm, cùng phạm vi BCTC, kỳ đủ năm và phương pháp tính.
2. **Tuyệt đối không lấy tích các trung vị** (`median(ROS) × median(ATO) × median(EM)`) để làm trung vị của `ROE`, vì đẳng thức DuPont không bảo toàn qua phép lấy trung vị.
3. Chỉ đưa vào tập benchmark các giá trị hữu hạn có `status = ok` từ dữ liệu thực; **loại bỏ** dữ liệu mô phỏng (`SIM_DUPONT_FULL`, `SIM_A`) và các trường hợp VCSH đầu/cuối đổi dấu (loại `ROE`, `EM` và `ROE_DUPONT`).
4. Tính trung vị và Q1/Q3 trên số chưa làm tròn:
   - **Excel:** `MEDIAN`, `QUARTILE.INC(..., 1)` và `QUARTILE.INC(..., 3)`.
   - **Python Pandas:** `median()` và `quantile(..., interpolation="linear")`.
5. Lưu đầy đủ `peer_set_id`, danh sách mã, `peer_count` hợp lệ và nêu rõ doanh nghiệp mục tiêu có được tính trong mẫu hay không. Với 5 mã GMD, VSC, TMS, PVT, HAH, bắt buộc gọi là **trung vị mẫu so sánh**.
6. Tính `gap = value - industry_median`. Diễn giải `ROS`, `ROE`, `ROE_DUPONT` bằng **điểm phần trăm**; diễn giải `ATO`, `EM` bằng **lần**. Khi không có quan sát hợp lệ, giữ nguyên `value` và `status = ok`, ghi `peer_count = 0`, để trống median/Q1/Q3/`gap` và nêu lý do ở `warning`.

### Ví dụ giả định về `ROE` năm 2025

| Doanh nghiệp | ROE giả định (%) |
|---|---:|
| GMD | 12% |
| VSC | 15% |
| TMS | 20% |
| PVT | 18% |
| HAH | 22% |

Sắp xếp tăng dần được `12% → 15% → 18% → 20% → 22%`. Tính cả TMS trong mẫu (`peer_count = 5`), kết quả **Q1 = 15%**, **trung vị mẫu = 18%** và **Q3 = 20%**.  
TMS giả định cao hơn trung vị mẫu **`+2 điểm phần trăm`** (`gap = 0.20 − 0.18 = +0.02`). Khi diễn giải, cần đọc đồng bộ `EM`, `ATO`, `ROS` và mô hình kinh doanh giao nhận ít tài sản so với nhóm sở hữu cảng biển/tàu biển.

---

## 7. Xử lý ngoại lệ và ca kiểm thử

### 7.1. Thứ tự xét trạng thái

Áp dụng theo thứ tự từ trên xuống cho từng chỉ tiêu (thống nhất với `efficiency_ratios.md` và giữ `ROA` độc lập với lỗi của DuPont). Khi nhiều điều kiện cùng xảy ra, chọn mã trạng thái gặp trước và ghi rõ nguyên nhân trong `warning`. Mỗi kết quả `N/A` để trống `value`.

| Điều kiện | Trạng thái và xử lý |
|---|---|
| Thiếu đầu vào bắt buộc (`revenue`, `net_income`, hoặc bất kỳ mốc đầu/cuối nào của tài sản, VCSH) | `missing_input`. Chỉ tiêu phụ thuộc (bao gồm `EM` và `ROE_DUPONT`) trả về `N/A`. Không thay số đầu kỳ thiếu bằng `0` hoặc lấy số cuối kỳ thay ngầm. |
| Các đầu vào trong phép tính khác phạm vi BCTC, khác kỳ hoặc đơn vị chưa chuẩn hóa | `not_comparable`. Giữ kết quả nếu từng chỉ tiêu hợp lệ ở phạm vi riêng và tách tập benchmark. |
| Đầu vào sai định dạng hoặc không hữu hạn | `invalid_input`. Ghi rõ trường lỗi và đối chiếu BCTC gốc. |
| `avg_assets = 0` hoặc âm (với `EM` = `avg_assets / avg_equity`) | `invalid_input` cho `EM` (nếu `avg_equity` hợp lệ); xử lý riêng cho `ATO`/`ROA` theo quy tắc mẫu số bên dưới. |
| Mẫu số bình quân âm (`avg_assets < 0`, `avg_equity < 0`, hoặc `revenue < 0` ở mẫu số `ROS`) | `invalid_denominator` (riêng `EM`: `avg_equity` âm → `invalid_denominator`; `avg_assets` âm → `invalid_input`). `ROA` trực tiếp vẫn được tính khi `net_income` là giá trị hữu hạn và `avg_assets > 0`; nếu `net_income` âm, giữ nguyên `ROA` âm. |
| Mẫu số bình quân bằng `0`, số dư hợp lệ (`avg_assets = 0`, `avg_equity = 0`, hoặc `revenue = 0`) | `zero_denominator` (riêng `EM`: `avg_equity = 0` → `zero_denominator`; `avg_assets = 0` → `invalid_input`). Với `revenue = 0`, `ROS` và `ROE_DUPONT` trả về `N/A`; `ROA` trực tiếp vẫn tính nếu `net_income` hữu hạn và `avg_assets > 0`. |
| Bình quân dương nhưng có số dư thành phần âm bất thường (ví dụ `assets_begin < 0` hoặc `assets_end < 0` khi `avg_assets > 0`) | `invalid_input`. Kiểm tra theo quy tắc hiệu quả hoạt động trước khi xuất hoặc benchmark; không để lỗi của DuPont làm mất kết quả `ROA` trực tiếp hợp lệ. |
| VCSH đầu/cuối kỳ đổi dấu dù `avg_equity > 0` | Để trống value chuẩn; nếu cần trình bày kết quả số học thì ghi riêng ngoài bảng chuẩn kèm cảnh báo; **loại `ROE`, `EM` và `ROE_DUPONT` khỏi benchmark** với `not_comparable` theo `financial_formulas.md` D.3. Không diễn giải cơ học `ROE` dương là sinh lời tốt. |
| Thành phần của `ROE_DUPONT` không hợp lệ (`ROS`, `ATO` hoặc `EM` lỗi) | `ROE_DUPONT` phải trả về `N/A` và **kế thừa trạng thái lỗi theo thứ tự ưu tiên đã quy định**. |
| Dữ liệu đạt điều kiện (bao gồm `net_income < 0` với mẫu số hợp lệ dương) | `ok`. Giữ nguyên dấu âm cho `ROS`, `ROA`, `ROE`, `ROE_DUPONT`. |

### 7.2. Các ca kiểm thử bắt buộc (`tests/test_formulas.py`)

Ca 2–9 dùng lại dữ liệu `SIM_DUPONT_FULL` của Ca 1 làm nền và chỉ thay đổi các trường được nêu.

| Ca | Tình huống và dữ liệu kiểm thử | Kết quả kỳ vọng |
|---|---|---|
| 1 | `SIM_DUPONT_FULL` đầy đủ dữ liệu | `ROS = 0.10`, `ATO = 0.80`, `EM = 2.50`, `ROA = 0.08`, `ROE_DUPONT = 0.20`, `ROE = 0.20`; tất cả `status = ok`. |
| 2 | `net_income = -120` | Giữ dấu âm: `ROS = -0.10`, `ROA = -0.08`, `ROE = -0.20`, `ROE_DUPONT = -0.20`; đều `status = ok`. |
| 3 | `revenue = 0` | `ROS` và `ROE_DUPONT` trả về `N/A` (`zero_denominator`); `ATO = 0` nếu đã xác nhận hợp lệ; `ROA = 0.08` (`ok`) và `ROE = 0.20` (`ok`). |
| 4 | Thiếu `assets_begin` hoặc `equity_begin` | Các chỉ tiêu dùng số bình quân bị ảnh hưởng (bao gồm `EM` và `ROE_DUPONT`) trả về `N/A` (`missing_input`). |
| 5 | `equity_begin = equity_end = 0` hoặc âm (`-600`) | `EM`, `ROE`, `ROE_DUPONT` trả về `N/A` với `zero_denominator` (nếu `= 0`) hoặc `invalid_denominator` (nếu `< 0`). |
| 6 | `equity_begin = -200`, `equity_end = 1400` (`avg_equity = 600 > 0`) | Gắn cảnh báo VCSH đổi dấu; **loại `ROE`, `EM` và `ROE_DUPONT` khỏi benchmark** (`not_comparable`). |
| 7 | Ghép BCTC hợp nhất với BCTC riêng lẻ | Gắn `not_comparable`, không tính hoặc không đưa chung vào tập benchmark. |
| 8 | Kiểm tra nhân chưa làm tròn | `math.isclose(ROE, ROS * ATO * EM, rel_tol=1e-10, abs_tol=1e-10)` trả về `True`. |
| 9 | Doanh thu âm (`revenue < 0`, ví dụ `-1200`) | `ROS`: `invalid_denominator`; `ATO`: `invalid_input` (nếu `avg_assets` hợp lệ); `ROE_DUPONT`: `N/A` (kế thừa trạng thái lỗi theo thứ tự ưu tiên); `ROA` (khi `net_income` hữu hạn và `avg_assets > 0`) và `ROE` trực tiếp vẫn tính nếu dữ liệu riêng của chúng hợp lệ. |

Khi triển khai tự động, bổ sung `SIM_DUPONT_FULL` vào `tests/sample_data.xlsx`, kết quả kỳ vọng vào `tests/expected_results.xlsx` và đối chiếu bằng `tests/test_formulas.py`. Giữ nguyên dữ liệu `SIM_A` hiện có.

---

## 8. Định dạng đầu ra `Ratio_Results`

Giữ một dòng cho mỗi khóa `company_id + year + metric`, đúng thứ tự 15 cột theo schema [data_dictionary.md](data_dictionary.md) và mẫu Excel:  
`company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`.

Ví dụ trích hai dòng mã mới cho `SIM_DUPONT_FULL` năm 2025 (lưu số thực thuần túy, không nhân `100`):

| company_id | year | industry_icb_l3 | metric | value | unit | industry_median | industry_q1 | industry_q3 | peer_count | peer_set_id | gap | status | warning | source |
|---|---:|---|---|---:|---|---:|---:|---:|---:|---|---:|---|---|---|
| SIM_DUPONT_FULL | 2025 | DEMO | EM | 2.5 | times | | | | 0 | | | ok | Dữ liệu mô phỏng; thiếu benchmark | SIM_DUPONT_FULL |
| SIM_DUPONT_FULL | 2025 | DEMO | ROE_DUPONT | 0.20 | ratio | | | | 0 | | | ok | Khớp ROE trực tiếp (0.20); thiếu benchmark | SIM_DUPONT_FULL |

---

## 9. Nguồn và liên kết trong Skill

- **Phân tích dữ liệu tài chính doanh nghiệp W7+8+9**, Học viện Ngân hàng — phần phân tích DuPont và cây nhân tố DuPont.
- [financial_formulas.md](financial_formulas.md) (mục B.8 và D.4) và [data_dictionary.md](data_dictionary.md): nguồn chuẩn cho công thức, tên biến, đơn vị và trạng thái.
- [profitability_ratios.md](profitability_ratios.md), [efficiency_ratios.md](efficiency_ratios.md), [solvency_ratios.md](solvency_ratios.md) và [industry_specific_ratios.md](industry_specific_ratios.md): tham chiếu `ROS`, `ATO`, `ROE`, `ROA`, phân biệt `EM` với `debt_to_equity`, và ghi nhận khác biệt tên/mẫu số chỉ tiêu đặc thù ngành.
- [industry_benchmark.md](industry_benchmark.md): tham chiếu quy tắc chọn tập so sánh ngành.
- **Thông điệp PR / Commit gợi ý trên GitHub:** `Complete three-factor DuPont analysis`.
````[cite: 18, 19]
