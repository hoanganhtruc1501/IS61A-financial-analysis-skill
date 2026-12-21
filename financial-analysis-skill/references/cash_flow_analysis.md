# Phân tích dòng tiền (Cash Flow Analysis)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** Ngành vận tải, cảng biển và logistics (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`); giai đoạn 2021–2025  
**Phiên bản:** 1.3  
**Vai trò trong Skill:** [financial_formulas.md](financial_formulas.md) (Mục B.6, A.2, D.4) quy định công thức chuẩn; tài liệu này hướng dẫn Skill sử dụng 5 chỉ tiêu dòng tiền và 3 luồng tiền gốc (`CFO`, `CFI`, `CFF`) để đánh giá năng lực tạo tiền, chất lượng lợi nhuận, khả năng tự tài trợ đầu tư và hỗ trợ trả nợ của doanh nghiệp vận tải.

> **Lưu ý về dữ liệu:** Toàn bộ con số trong tài liệu này là số liệu giả định/mô phỏng (`SIM_CF_FULL`, `SIM_A`, mẫu giả định `TMS`) dùng để thiết kế kiểm thử công thức và minh họa quy trình; **không phải** số liệu BCTC thực tế của `GMD`, `VSC`, `TMS`, `PVT` hay `HAH` và tuyệt đối không được gộp vào tập dữ liệu ngành thật.

---

## 1. Mục tiêu phân tích dòng tiền

1. Đánh giá cách doanh nghiệp tạo tiền từ hoạt động kinh doanh cốt lõi (`CFO`), sử dụng hoặc thu hồi tiền từ hoạt động đầu tư (`CFI`) và huy động hoặc hoàn trả vốn qua hoạt động tài chính (`CFF`) trong giai đoạn **2021–2025**.
2. Kiểm tra **chất lượng lợi nhuận** (*earnings quality*): đối chiếu mức độ chuyển hóa lợi nhuận sau thuế (`net_income`) thành dòng tiền hoạt động kinh doanh (`operating_cash_flow`).
3. Đánh giá khả năng **tự tài trợ đầu tư tài sản cố định** (`CAPEX`) thông qua dòng tiền tự do đơn giản (`FCF`) và đánh giá năng lực **hỗ trợ trả nợ** (`ocf_to_debt`).
4. Phân biệt rạch ròi ba khái niệm thường bị đánh đồng trong phân tích tài chính:
   - **Lợi nhuận kế toán (`net_income`):** Ghi nhận theo cơ sở dồn tích, chịu ảnh hưởng bởi chính sách khấu hao, dự phòng, doanh thu chưa thu tiền và thu nhập/chi phí phi tiền mặt.
   - **EBITDA:** Lợi nhuận trước lãi vay, thuế, khấu hao và phân bổ; hữu ích khi so sánh doanh nghiệp thâm dụng tài sản nhưng **bỏ qua** biến động vốn lưu động, tiền lãi vay thực trả, thuế thực nộp và nhu cầu tái đầu tư `CAPEX`, do đó **không đồng nghĩa với dòng tiền thực**.
   - **Dòng tiền thực (`operating_cash_flow`, `FCF`):** Phản ánh lượng tiền thực thu – thực chi sau khi tính đến biến động vốn lưu động và (đối với `FCF`) chi tiêu đầu tư tài sản cố định, quyết định trực tiếp sức khỏe thanh khoản và khả năng trả nợ.

---

## 2. Hệ thống 5 chỉ tiêu dòng tiền chính thức và đại lượng bổ trợ

### 2.1. Danh mục 5 chỉ tiêu chính thức

Giữ nguyên chính xác tên mã (phân biệt chữ hoa/chữ thường) theo [financial_formulas.md](financial_formulas.md) Mục B.6 để đồng bộ giữa tài liệu, Excel và mã Python:

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức theo biến chuẩn | Đơn vị lưu |
|---|---|---|---|
| `ocf_margin` | Biên dòng tiền kinh doanh (*Operating Cash Flow Margin*) | `operating_cash_flow / revenue` | `ratio` |
| `ocf_to_net_income` | Dòng tiền kinh doanh / LNST (*OCF to Net Income*) | `operating_cash_flow / net_income` | `times` |
| `ocf_to_debt` | Dòng tiền kinh doanh / Nợ vay (*OCF to Debt*) | `operating_cash_flow / total_debt` | `ratio` |
| `FCF` | Dòng tiền tự do đơn giản (*Free Cash Flow*) | `operating_cash_flow - capex` | `money` |
| `capex_to_revenue` | Cường độ chi đầu tư (*CAPEX to Revenue*) | `capex / revenue` | `ratio` |

### 2.2. Các đại lượng dòng tiền bổ trợ từ dữ liệu nguồn

Ngoài 5 chỉ tiêu tính toán trên, Skill đọc trực tiếp các biến gốc sau từ bảng `Financials` theo [data_dictionary.md](data_dictionary.md) Mục 6 (**không tạo mã chỉ tiêu mới** và không nhân bản khóa trong `Ratio_Results`):

- `operating_cash_flow` (`CFO` / `OCF`): Lưu chuyển tiền thuần từ hoạt động kinh doanh.
- `investing_cash_flow` (`CFI`): Lưu chuyển tiền thuần từ hoạt động đầu tư.
- `financing_cash_flow` (`CFF`): Lưu chuyển tiền thuần từ hoạt động tài chính.
- `net_cash_flow`: Lưu chuyển tiền thuần trong kỳ.
- `cash_begin`, `cash_end`: Tiền và tương đương tiền đầu kỳ và cuối kỳ theo BCLCTT (đối chiếu với `cash` trên BCĐKT).
- `fx_effect_on_cash`: Ảnh hưởng của thay đổi tỷ giá hối đoái quy đổi ngoại tệ lên tiền.

---

## 3. Thu thập, chuẩn hóa dữ liệu và quy ước dấu

### 3.1. Danh mục biến đầu vào chuẩn

| Tên biến chuẩn | Ý nghĩa | Nguồn BCTC | Quy ước dấu bắt buộc |
|---|---|---|---|
| `operating_cash_flow` | Lưu chuyển tiền thuần từ HĐKD (`CFO`/`OCF`) | BCLCTT năm | Giữ nguyên dấu công bố: thu vào dương (`+`), chi ra âm (`-`) |
| `investing_cash_flow` | Lưu chuyển tiền thuần từ HĐĐT (`CFI`) | BCLCTT năm | Giữ nguyên dấu công bố: thu vào dương (`+`), chi ra âm (`-`) |
| `financing_cash_flow` | Lưu chuyển tiền thuần từ HĐTC (`CFF`) | BCLCTT năm | Giữ nguyên dấu công bố: thu vào dương (`+`), chi ra âm (`-`) |
| `capex` | Tiền chi mua sắm, xây dựng TSCĐ và tài sản dài hạn khác theo phạm vi CAPEX | BCLCTT / Thuyết minh | Lưu **độ lớn dương** (`>= 0`) đối với khoản chi đầu tư thông thường |
| `net_cash_flow` | Lưu chuyển tiền thuần trong kỳ | BCLCTT năm | Giữ nguyên dấu công bố |
| `cash_begin`, `cash_end` | Tiền và tương đương tiền đầu kỳ và cuối kỳ | BCLCTT năm | Số dư tiền (`>= 0`) |
| `fx_effect_on_cash` | Ảnh hưởng chênh lệch tỷ giá quy đổi tiền | BCLCTT năm | Giữ nguyên dấu công bố (`+` hoặc `-`) |
| `revenue` | Doanh thu thuần | KQKD cùng phạm vi | Mẫu số của `ocf_margin`, `capex_to_revenue` |
| `net_income` | Lợi nhuận sau thuế toàn doanh nghiệp | KQKD cùng phạm vi | Mẫu số của `ocf_to_net_income` |
| `total_debt` | Tổng nợ vay chịu lãi cuối kỳ | BCĐKT / Thuyết minh | Mẫu số của `ocf_to_debt` (cùng quy ước nợ vay và nợ thuê tài chính tại [solvency_ratios.md](solvency_ratios.md)) |

### 3.2. Quy tắc chuẩn hóa bắt buộc

- **Phạm vi và kỳ báo cáo:** Ưu tiên sử dụng BCLCTT năm, KQKD, BCĐKT và thuyết minh `CAPEX` / dư nợ chịu lãi cuối kỳ từ **BCTC hợp nhất năm đã kiểm toán** cùng phạm vi (`statement_scope = consolidated`, `audited = true`). Nếu doanh nghiệp chỉ có BCTC riêng lẻ, ghi rõ phạm vi, lý do và tình trạng kiểm toán; tuyệt đối không ghép số liệu hợp nhất với riêng lẻ trong cùng một công thức hay gộp chung tập benchmark không tương đồng. Chỉ so sánh các **kỳ kế toán đủ 12 tháng**; kỳ bất thường phải tách khỏi so sánh và gắn cảnh báo. Nếu sử dụng số liệu trình bày lại/điều chỉnh hồi tố, đánh dấu `restated = true` và lưu vết phiên bản báo cáo trong `Sources`.
- **Quy ước `capex` và cấm thay thế bằng `CFI`:** Tuyệt đối **không lấy trị tuyệt đối của `investing_cash_flow` thay cho `capex`**, vì `CFI` còn bao gồm tiền thu thanh lý TSCĐ, chi/thu gửi tiết kiệm có kỳ hạn, chi đầu tư góp vốn vào đơn vị khác và tiền thu lãi/cổ tức. Nếu thiếu dữ liệu `capex` trong nguồn, bắt buộc để trống (`N/A`, `missing_input`), **không tự coi `capex = 0`**.
- **Chuẩn hóa đơn vị (`currency`, `unit`) và quy đổi tiền tệ:** Công thức chuẩn hóa hệ số đơn vị là `normalized_amount = amount * unit`. Phép nhân này **chỉ đưa số liệu về đơn vị cơ sở của đồng tiền gốc**, chưa tự động chuyển đổi ngoại tệ (như `USD`) sang `VND`. Do đó áp dụng chặt chẽ các quy tắc đồng bộ với [data_dictionary.md](data_dictionary.md) (đặc biệt khi bộ kiểm thử `SIM_A` có dữ liệu bằng `USD`):
  - Nếu `currency = VND`: nhân với hệ số `unit` **đúng một lần**; tuyệt đối không nhân lần thứ hai.
  - Nếu `currency` khác `VND`: cần thêm **tỷ giá có nguồn xác minh** (ghi rõ nguồn tỷ giá, ngày áp dụng và phương pháp quy đổi trong `Sources`) để chuyển đổi số tiền tuyệt đối (như `FCF`) sang `VND` trước khi lưu chuẩn vào `Ratio_Results`.
  - **Quy tắc xử lý `FCF` khi báo cáo bằng ngoại tệ nhưng thiếu tỷ giá xác minh:** Tuyệt đối **không tự tạo tỷ giá khi thiếu dữ liệu**. Giá trị `FCF` bằng ngoại tệ chưa quy đổi **chỉ được trình bày riêng bằng đồng tiền gốc** (ghi rõ `currency` gốc và lý do chưa quy đổi), **không được lưu vào `Ratio_Results` như một giá trị `VND` và không được đưa vào benchmark `VND`** (trong `Ratio_Results` có đơn vị lưu chuẩn là `VND`, để trống `value` với `status = not_comparable` và ghi chú giá trị gốc cùng lý do thiếu tỷ giá tại `warning`). Riêng 4 chỉ tiêu tỷ số (`ocf_margin`, `ocf_to_net_income`, `ocf_to_debt`, `capex_to_revenue`) không phụ thuộc đơn vị tiền tệ miễn tử số và mẫu số dùng cùng đồng tiền gốc nên vẫn tính và lưu bình thường (`status = ok`).
  - Thống nhất với [solvency_ratios.md](solvency_ratios.md): đối với dữ liệu báo cáo bằng `VND` (hoặc sau khi quy đổi hợp lệ sang `VND` bằng tỷ giá xác minh), Python và Excel sử dụng **VND** làm đơn vị lưu cố định cho `FCF` (mã `unit = money`) và các thống kê benchmark của `FCF`. Khi trình bày báo cáo theo **triệu VND**, chia giá trị lưu cho `1.000.000` và áp dụng cùng hệ số quy đổi cho `industry_median`, `industry_q1`, `industry_q3` và `gap`.
  - Không làm tròn giá trị trung gian trước khi tính toán hay so sánh; `ratio` lưu số thập phân (`0.15` → hiển thị `15,00%`), `times` lưu số lần.
- **Đồng bộ với [input_template.xlsx](../assets/input_template.xlsx):** File `input_template.xlsx` đã được đồng bộ với `data_dictionary.md` và `financial_formulas.md` (từ commit `2e2ca8e`), bao gồm **74 trường dữ liệu** trong sheet `Financials` (thuộc bộ mẫu **9 sheet Excel** và **63 công thức tham chiếu**). Tất cả các biến đầu vào phục vụ 5 chỉ tiêu dòng tiền và đối chiếu 3 luồng tiền đều đã được thiết lập sẵn. Nếu phát hiện thiếu trường cần mở rộng (hoặc cần cập nhật đồng bộ mô tả schema ở cuối `data_dictionary.md`), báo trưởng nhóm xử lý đồng bộ, không tự sửa ngoài phạm vi file phụ trách.

---

## 4. Đặc tả chi tiết 5 chỉ tiêu dòng tiền

### 4.1. `ocf_margin` — Biên dòng tiền kinh doanh
- **Công thức:** `ocf_margin = operating_cash_flow / revenue`
- **Đơn vị:** `ratio` (lưu thập phân, hiển thị `%`).
- **Ý nghĩa kinh tế:** Cho biết mỗi 100 đồng doanh thu thuần tạo ra bao nhiêu đồng tiền thực từ hoạt động kinh doanh cốt lõi. Đọc song song với `ROS` và `ebitda_margin` để nhận diện khoảng cách giữa biên lợi nhuận kế toán và biên tạo tiền thực tế.
- **Điều kiện & ngoại lệ:** Yêu cầu `revenue > 0`. Nếu `operating_cash_flow < 0` và `revenue > 0`, giữ nguyên giá trị âm (`status = ok`). Nếu `revenue = 0` → `zero_denominator`; nếu `revenue < 0` → `invalid_denominator`.

### 4.2. `ocf_to_net_income` — Tỷ lệ chuyển đổi lợi nhuận thành dòng tiền
- **Công thức:** `ocf_to_net_income = operating_cash_flow / net_income`
- **Đơn vị:** `times` (số lần).
- **Ý nghĩa kinh tế:** Thước đo cốt lõi về **chất lượng lợi nhuận**. Tỷ số duy trì quanh hoặc trên `1,00 lần` qua nhiều năm cho thấy lợi nhuận kế toán được hậu thuẫn tốt bằng tiền mặt (đặc biệt ở ngành cảng biển – vận tải có khấu hao lớn). Tỷ số liên tục thấp hơn `1,00` (hoặc `CFO` âm trong khi `LNST` dương) cảnh báo lợi nhuận bị kẹt trong phải thu, hàng tồn kho hoặc đến từ thu nhập phi tiền mặt.
- **Điều kiện & ngoại lệ:** Chỉ tính tỷ số khi `net_income > 0`. Nếu `net_income = 0` → `zero_denominator`; nếu `net_income < 0` → `invalid_denominator` (không tính tỷ số để tránh hiểu nhầm dấu dương khi cả `CFO` và `LNST` đều âm; trình bày đối chiếu số tuyệt đối riêng). Nếu `net_income > 0` và `operating_cash_flow < 0`, giữ nguyên tỷ số âm (`status = ok`).

### 4.3. `ocf_to_debt` — Tỷ lệ dòng tiền kinh doanh trên nợ vay chịu lãi
- **Công thức:** `ocf_to_debt = operating_cash_flow / total_debt`
- **Đơn vị:** `ratio` (lưu thập phân, hiển thị `%`).
- **Ý nghĩa kinh tế:** Đo lường mức độ dòng tiền cốt lõi tạo ra trong kỳ so với tổng dư nợ vay chịu lãi cuối kỳ, bổ trợ trực tiếp cho `interest_coverage` và `net_debt_to_ebitda` tại [solvency_ratios.md](solvency_ratios.md) để đánh giá sức chịu đựng nghĩa vụ trả nợ thực tế bằng tiền mặt.
- **Điều kiện & ngoại lệ:** Yêu cầu `total_debt > 0` (cùng quy ước nợ vay chịu lãi, không tính trùng nợ thuê tài chính). Nếu `total_debt = 0` → `zero_denominator` (ghi chú doanh nghiệp không phát sinh dư nợ vay chịu lãi cuối kỳ); nếu `total_debt < 0` → `invalid_denominator`. Giữ nguyên dấu âm nếu `operating_cash_flow < 0` và `total_debt > 0`.

### 4.4. `FCF` — Dòng tiền tự do đơn giản
- **Công thức:** `FCF = operating_cash_flow - capex`

$$
\mathrm{FCF} = \mathrm{CFO} - \mathrm{CAPEX}
$$

- **Đơn vị:** `money` (lưu cố định theo **VND** trong `Ratio_Results` đối với doanh nghiệp báo cáo bằng `VND` hoặc sau khi quy đổi bằng tỷ giá có nguồn xác minh; trình bày báo cáo theo **triệu VND** bằng cách chia cho `1.000.000`). Nếu doanh nghiệp báo cáo bằng ngoại tệ nhưng thiếu tỷ giá xác minh, giá trị `FCF` chưa quy đổi **chỉ được trình bày riêng bằng đồng tiền gốc**, không được lưu như một giá trị `VND` trong `Ratio_Results` và không đưa vào benchmark `VND`.
- **Ý nghĩa kinh tế:** Phản ánh phần tiền còn lại từ hoạt động kinh doanh sau khi chi đầu tư mua sắm, xây dựng TSCĐ — nguồn tiền sẵn có để trả nợ gốc, tích lũy dự trữ thanh khoản hoặc chi trả cổ tức mà không cần huy động thêm vốn ngoài.
- **Phân biệt định nghĩa:** `FCF` trong Skill là **dòng tiền tự do đơn giản** (`operating_cash_flow - capex`), **khác** với `FCFF` (*Free Cash Flow to the Firm*) và `FCFE` (*Free Cash Flow to Equity*) trong các mô hình định giá chiết khấu dòng tiền (vốn đòi hỏi điều chỉnh lá chắn thuế lãi vay hoặc dòng vay/trả nợ ròng).
- **Điều kiện & ngoại lệ:** Yêu cầu có đủ cả `operating_cash_flow` và `capex` (`capex >= 0`) cùng đồng tiền và phạm vi. `FCF` có thể âm và giữ nguyên dấu âm (`status = ok`). Nếu thiếu `capex` (ô trống hoặc `NaN`) → `N/A` (`missing_input`); nếu `capex < 0` → `N/A` (`invalid_input`, kiểm tra lại quy ước dấu); nếu `capex = 0` đã xác nhận hợp lệ theo BCTC → `FCF = operating_cash_flow` (`ok`).

### 4.5. `capex_to_revenue` — Cường độ chi đầu tư
- **Công thức:** `capex_to_revenue = capex / revenue`
- **Đơn vị:** `ratio` (lưu thập phân, hiển thị `%`).
- **Ý nghĩa kinh tế:** Đo mức độ thâm dụng vốn đầu tư mới so với quy mô doanh thu trong kỳ. Trong ngành vận tải, cảng biển và logistics, chỉ tiêu này thường tăng đột biến theo chu kỳ đầu tư mở rộng cầu cảng, đóng mới/mua thêm tàu hoặc xây dựng trung tâm kho bãi.
- **Điều kiện & ngoại lệ:** Yêu cầu `revenue > 0` và `capex >= 0` cùng phạm vi. Thiếu `capex` → `missing_input`; `capex < 0` → `invalid_input`; `revenue = 0` → `zero_denominator`; `revenue < 0` → `invalid_denominator`.

---

## 5. Ví dụ tính toán và đối chiếu (`SIM_CF_FULL`)

### 5.1. Bộ số liệu giả định (`SIM_CF_FULL`, năm 2025)

Sử dụng bộ số liệu giả định thống nhất với [financial_formulas.md](financial_formulas.md) Mục A.2 (`currency = VND`, đơn vị minh họa: **tỷ VND**; khi lưu vào hệ thống nhân hệ số `unit` để quy về **VND**):
- Dòng tiền: `operating_cash_flow = 180`; `investing_cash_flow = -250`; `financing_cash_flow = 100`; `net_cash_flow = 30`; `capex = 240`; `cash_begin = 120`; `cash_end = 150`; `fx_effect_on_cash = 0`.
- KQKD & BCĐKT cùng phạm vi: `revenue = 1.200`; `net_income = 120`; `total_debt = 500`.

### 5.2. Bảng tính 5 chỉ tiêu dòng tiền

| Mã chỉ tiêu | Phép tính | Giá trị lưu chuẩn | Mã `unit` | Giá trị trình bày báo cáo |
|---|---|---:|---|---|
| `ocf_margin` | `180 / 1.200` | `0.15` | `ratio` | `15,00%` |
| `ocf_to_net_income` | `180 / 120` | `1.50` | `times` | `1,50 lần` |
| `ocf_to_debt` | `180 / 500` | `0.36` | `ratio` | `36,00%` |
| `FCF` | `180.000.000.000 - 240.000.000.000` | `-60000000000` *(VND)* | `money` | `-60.000 triệu VND` *(tức `-60 tỷ VND`)* |
| `capex_to_revenue` | `240 / 1.200` | `0.20` | `ratio` | `20,00%` |

### 5.3. Đối chiếu cân đối lưu chuyển tiền tệ (theo Mục D.4)

Kiểm tra độc lập cả hai đẳng thức đối chiếu dòng tiền từ dữ liệu đầu vào `SIM_CF_FULL`:

$$
\mathrm{NetCF} = \mathrm{CFO} + \mathrm{CFI} + \mathrm{CFF}
$$

- **Đẳng thức 1 — Lưu chuyển tiền thuần trong kỳ:** `180 + (-250) + 100 = 30` (tỷ VND), khớp hoàn toàn với `net_cash_flow = 30` tỷ VND công bố trong đầu vào.
- **Đẳng thức 2 — Tiền và tương đương tiền cuối kỳ:** `cash_begin + net_cash_flow + fx_effect_on_cash = 120 + 30 + 0 = 150` (tỷ VND), khớp hoàn toàn với `cash_end = 150` tỷ VND công bố.

*(Ghi chú: Trong ví dụ giả định này, `FCF = -60.000 triệu VND` do doanh nghiệp đang chi `CAPEX = 240 tỷ VND` lớn hơn `CFO = 180 tỷ VND` và được bù đắp bằng dòng tiền tài chính `CFF = +100 tỷ VND`; điều này minh họa rõ rằng `FCF` âm và `CFI` âm không tự động phản ánh hoạt động cốt lõi yếu kém.)*

---

## 6. Diễn giải 3 dòng tiền và đặc thù ngành vận tải, cảng biển, logistics

### 6.1. Nguyên tắc diễn giải tổng hợp 3 luồng tiền (`CFO` – `CFI` – `CFF`)

Không bao giờ đọc đơn lẻ từng dòng tiền mà luôn kết hợp đồng thời dấu và độ lớn của `CFO`, `CFI`, `CFF` trong bối cảnh vòng đời và chiến lược doanh nghiệp:

| Luồng tiền / Dấu | Hàm ý tài chính và điểm cần kiểm tra đặc thù ngành vận tải |
|---|---|
| **`CFO > 0`** | Nền tảng tạo tiền dương, có thể hỗ trợ trả nợ và tái đầu tư. Tuy nhiên, **phải kiểm tra** biến động phải thu (`DSO`) và phải trả (`DPO`) xem dòng tiền dương đến từ thu tiền khách hàng thật sự hay do kéo dài thời gian chiếm dụng vốn nhà cung cấp (xem [working_capital.md](working_capital.md)). |
| **`CFO < 0`** | Hoạt động kinh doanh đang hút tiền; thường gắn với tăng mạnh vốn lưu động (phải thu khách hàng/hãng tàu kéo dài, tăng ký quỹ/trả trước) hoặc biên lợi nhuận suy giảm. Cần rà soát ngay chất lượng công nợ và dự trữ thanh khoản tại [liquidity_ratios.md](liquidity_ratios.md). |
| **`CFI < 0`** | Thường phản ánh hoạt động chi đầu tư mở rộng tài sản dài hạn (đóng mới/mua tàu biển, mở rộng cầu cảng, mua cẩu xếp dỡ, mở rộng kho bãi hoặc M&A cảng). **Không tự động kết luận xấu** nếu tài sản mới đi kèm kế hoạch khai thác rõ ràng. |
| **`CFI > 0`** | Doanh nghiệp thu hồi vốn đầu tư (thanh lý tàu cũ, thoái vốn công ty con/liên kết, thu hồi tiền gửi có kỳ hạn hoặc nhận cổ tức). Cần phân biệt tái cơ cấu đội tàu chủ động với việc bán tài sản để bù đắp thiếu hụt dòng tiền kinh doanh. |
| **`CFF > 0`** | Doanh nghiệp huy động thêm vốn từ bên ngoài (vay nợ ngân hàng/trái phiếu dài hạn hoặc phát hành cổ phiếu tăng vốn) để tài trợ đầu tư hoặc bù đắp thiếu hụt tiền. Cần kiểm tra cùng cấu trúc nợ và chi phí lãi vay tại [solvency_ratios.md](solvency_ratios.md). |
| **`CFF < 0`** | Doanh nghiệp đang trả nợ gốc vay, trả nợ thuê tài chính hoặc chi trả cổ tức bằng tiền mặt cho cổ đông. Cần đối chiếu với độ lớn `CFO` và số dư tiền mặt để xác định mức độ tự chủ tài chính thực tế. |

### 6.2. Khung nhận diện 8 cấu hình dòng tiền phổ biến (theo tài liệu TCDN W7+8+9)

| Cấu hình (`CFO` / `CFI` / `CFF`) | Trạng thái điển hình theo dấu | Trọng tâm chẩn đoán bắt buộc (độ lớn & đặc thù ngành vận tải) |
|---|---|---|
| `+` / `-` / `-` | Hoạt động cốt lõi tạo tiền dương, đồng thời có dòng tiền chi đầu tư và trả nợ/cổ tức | Không mặc định đây là cấu hình lành mạnh nhất. Phải kiểm tra xem dòng tiền kinh doanh có đủ trang trải nhu cầu đầu tư, nghĩa vụ trả nợ và chi trả cổ tức hay không; đồng thời đánh giá số dư tiền mặt cuối kỳ. |
| `+` / `-` / `+` | Mở rộng quy mô bằng kết hợp nội lực và vốn ngoài | Rất phổ biến khi doanh nghiệp cảng biển – vận tải đóng tàu mới hoặc M&A cảng; trọng tâm là hiệu quả dự án, sức chịu nợ và lịch trả nợ. |
| `+` / `+` / `-` | Tái cơ cấu / thu hẹp bảng cân đối để trả nợ | Xác minh nguồn tiền `CFI > 0` (thanh lý tàu cũ hay bán tài sản cốt lõi) và tác động đến công suất tương lai. |
| `+` / `+` / `+` | Tích lũy tiền mặt lớn | Kiểm tra mục đích dự trữ (chuẩn bị dự án cảng/tàu lớn hay vốn nhàn rỗi chưa sử dụng hiệu quả). |
| `-` / `-` / `+` | Thiếu tiền trong giai đoạn mở rộng hoặc bị kẹt vốn lưu động | Kiểm tra tốc độ tiêu tiền (*burn rate*), biến động `DSO`/`CCC` và năng lực tiếp tục huy động vốn. |
| `-` / `+` / `+` | Phải bán tài sản và vay thêm để bù thiếu hụt `CFO` | Tín hiệu cảnh báo mạnh về chất lượng lợi nhuận và dòng tiền cốt lõi. |
| `-` / `+` / `-` | Bán tài sản để bù `CFO` đồng thời vẫn phải trả nợ | Rủi ro thanh khoản và nguy cơ thu hẹp năng lực khai thác tăng cao. |
| `-` / `-` / `-` | Cả 3 dòng tiền đều âm (rút dần dự trữ tiền mặt) | Nếu kéo dài nhiều năm, doanh nghiệp đối mặt áp lực thanh khoản nghiêm trọng; kiểm tra ngay số dư tiền và hạn mức tín dụng. |

> **Cảnh báo bắt buộc khi đọc 8 cấu hình dòng tiền:** Chỉ biết dấu (`+`/`-`) của ba dòng tiền là **chưa đủ** để kết luận doanh nghiệp có đủ tiền tự tài trợ hay an toàn thanh khoản. Ví dụ giả định: một doanh nghiệp có `CFO = +100 tỷ`, `CFI = -300 tỷ`, `CFF = -200 tỷ` — dù mang cấu hình `+ / - / -`, tổng lưu chuyển tiền thuần vẫn **âm `400 tỷ`** (`100 - 300 - 200 = -400 tỷ`). Do đó, Skill phải luôn đánh giá đồng thời **độ lớn từng dòng tiền**, **số dư tiền mặt**, **nhu cầu đầu tư (`CAPEX`)** và **nghĩa vụ trả nợ** trước khi đưa ra nhận định.

### 6.3. Diễn giải `FCF` âm và chênh lệch giữa `LNST` với `CFO`

- **Tại sao `FCF` âm không tự động là xấu trong ngành vận tải:** Đặc thù ngành vận tải biển, cảng biển và logistics là **thâm dụng tài sản cố định** với chu kỳ đầu tư tập trung (mua một tàu hoặc mở rộng một bến cảng có thể khiến `CAPEX` một năm vượt xa `CFO`). Khi `FCF < 0`, Skill bắt buộc đối chiếu 4 yếu tố trước khi kết luận:
  1. **Cấu trúc `CAPEX`:** Phân tách `CAPEX` duy trì (sửa chữa lớn, lên đà tàu, thay thế thiết bị) với `CAPEX` mở rộng (đóng tàu mới, xây cảng mới) nếu BCTN/thuyết minh có công bố.
  2. **Tiến độ đưa tài sản vào khai thác:** Tài sản dở dang khi nào vận hành và tạo `CFO` mới.
  3. **Nguồn tài trợ:** Được tài trợ bằng nợ dài hạn/vốn chủ sở hữu khớp kỳ hạn hay phải dùng nợ ngắn hạn tài trợ tài sản dài hạn.
  4. **Lịch đáo hạn nợ và bộ đệm tiền mặt:** Đọc kèm `cash_ratio`, `current_ratio` ([liquidity_ratios.md](liquidity_ratios.md)) và `net_debt_to_ebitda`, `interest_coverage` ([solvency_ratios.md](solvency_ratios.md)).
- **Giải thích chênh lệch `LNST – CFO` có căn cứ:** Thực hiện cầu nối từ lợi nhuận sang dòng tiền (`LNTT` + `Khấu hao & phân bổ` ± `Dự phòng / Lãi lỗ tỷ giá chưa thực hiện / Lãi lỗ hoạt động đầu tư` ± `Thay đổi phải thu` ± `Thay đổi tồn kho` ± `Thay đổi phải trả` − `Lãi vay & Thuế TNDN đã nộp`). Như minh họa từ case Lumen Electronics (LNST tăng `8,1%` nhưng `OCF` giảm `90,5%` do `DSO` và `DIO` tăng mạnh) và case HBC (`LNST > 0` nhiều năm nhưng `CFO < 0` do phải thu tăng sâu), Skill phải **trích dẫn đúng dòng thuyết minh/BCLCTT** giải thích chênh lệch; **không quy kết nguyên nhân** (như "khách hàng mất khả năng thanh toán" hay "gian lận doanh thu") khi chưa có chứng cứ từ thuyết minh tuổi nợ hoặc báo cáo kiểm toán.

---

## 7. Phương pháp so sánh cùng ngành và quy tắc trực quan hóa

### 7.1. Nguyên tắc so sánh, chính sách mẫu và quy ước tính tứ phân vị

- **Điều kiện tương đồng & chống đếm trùng:** Chỉ so sánh các quan sát hữu hạn có `status = ok` theo **cùng năm**, **cùng mã chỉ tiêu**, **cùng kỳ đủ 12 tháng**, **cùng phạm vi BCTC**, **cùng đồng tiền đã chuẩn hóa** và **cùng định nghĩa** `CFO`, `CAPEX`, `total_debt`. Mỗi khóa `company_id + year + metric` chỉ được xuất hiện **đúng một lần** trong tập so sánh (không đếm một doanh nghiệp hai lần).
- **Giữ giá trị âm và bằng `0` hợp lệ:** Khi tính trung vị và tứ phân vị, **giữ nguyên** các giá trị âm hoặc bằng `0` hợp lệ về mặt kinh tế (như `FCF < 0`, `ocf_margin < 0`, `ocf_to_debt < 0`, `ocf_to_net_income < 0` khi `LNST > 0`, hoặc `capex_to_revenue = 0` đã xác nhận). Không tự ý winsorize và không loại quan sát chỉ vì kết quả bất lợi; chỉ loại `N/A`, giá trị không hữu hạn, dữ liệu mô phỏng và các bản ghi không tương đồng.
- **So sánh `FCF` tuyệt đối:** Vì `FCF` có đơn vị là tiền tệ (`money`), không xếp hạng doanh nghiệp chỉ dựa vào độ lớn tuyệt đối của `FCF` khi quy mô doanh thu và tài sản chênh lệch lớn; luôn lưu chuẩn theo **VND** (với dữ liệu ngoại tệ chỉ quy đổi sang `VND` khi có tỷ giá xác minh; giá trị `FCF` ngoại tệ chưa quy đổi chỉ được trình bày riêng bằng đồng tiền gốc, tuyệt đối không đưa vào tập benchmark `VND`; chia cùng hệ số `1.000.000` cho cả `FCF`, `industry_median`, `industry_q1`, `industry_q3`, `gap` khi trình bày theo triệu VND), đồng thời đọc kèm `ocf_margin` và `capex_to_revenue`.
- **Phân biệt tập so sánh và xác minh mã ngành:** Trung vị tính trên 5 doanh nghiệp nhóm chọn (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`) phải gọi là **trung vị mẫu so sánh**, không mặc định là trung vị toàn ngành. Mã `industry_icb_l3` phải được xác minh nguồn và phiên bản phân ngành (`502060` hoặc `2770`), không tự điền và không trộn phiên bản. Luôn ghi rõ `peer_set_id`, danh sách mã, `peer_count` và có/không bao gồm doanh nghiệp mục tiêu trong tập tính.
- **Quy ước tính tứ phân vị (nhất quán Excel & Python, tính trên giá trị chưa làm tròn):**

| Công cụ | Phương pháp tính trung vị và tứ phân vị (`industry_median`, `industry_q1`, `industry_q3`) |
|---|---|
| Excel | `MEDIAN`, `QUARTILE.INC(..., 1)` và `QUARTILE.INC(..., 3)` |
| Python Pandas | `median()`, `quantile(0.25, interpolation="linear")` và `quantile(0.75, interpolation="linear")` |

*(Lưu ý: Quy ước này được thống nhất chính thức trên toàn bộ Skill tại [industry_benchmark.md](industry_benchmark.md).)*

### 7.2. Ví dụ so sánh trung vị biên dòng tiền (`ocf_margin`) giả định

Giả sử `ocf_margin` năm 2025 hoàn toàn giả định của 5 mã trong mẫu so sánh (`peer_count = 5`, bao gồm doanh nghiệp mục tiêu):
- Giá trị giả định: `8%`, `10%`, `15%` (`TMS`), `12%`, `18%`.
- Sắp xếp tăng dần: `0.08`, `0.10`, `0.12`, `0.15`, `0.18`.
- Kết quả thống kê mẫu so sánh:
  - **Trung vị mẫu so sánh (`industry_median`):** `0.12` (`12,00%`)
  - **Tứ phân vị (`industry_q1` / `industry_q3`):** `0.10` (`10,00%`) / `0.15` (`15,00%`)
  - **Chênh lệch (`gap`) của `TMS` giả định:** `0.15 - 0.12 = +0.03` → `TMS` giả định cao hơn trung vị mẫu so sánh **+3 điểm phần trăm** (nằm tại ngưỡng `Q3` của mẫu).

### 7.3. Quy tắc thiết kế biểu đồ dòng tiền

- **Biểu đồ cột nhóm `CFO` / `CFI` / `CFF` theo năm:** Bắt buộc giữ rõ **trục 0** (hiển thị đầy đủ cả phần cột dương phía trên và phần cột âm phía dưới), sắp xếp trục ngang theo đúng thứ tự năm (`2021 → 2025`), ghi rõ đơn vị tiền tệ và nhãn số trực tiếp.
- **Không coi dữ liệu thiếu là `0`:** Ô thiếu dữ liệu phải để khoảng trống (ngắt nét hoặc không vẽ cột) kèm chú thích `N/A`, tuyệt đối không vẽ cột bằng `0`.
- **Tránh lệch thang đo:** Không gộp `revenue` quy mô lớn và `CFO`/`FCF` quy mô nhỏ (hoặc `ratio %`) lên cùng một trục tung nếu khiến biến động dòng tiền bị nén khó đọc; ưu tiên tách biểu đồ hoặc dùng biểu đồ kết hợp có nhãn trục rõ ràng.

---

## 8. Quy tắc xử lý ngoại lệ và danh mục ca kiểm thử

### 8.1. Thứ tự ưu tiên kiểm tra lỗi và bảng xử lý ngoại lệ chuẩn

Hệ thống sử dụng thống nhất đúng **7 mã `status` chuẩn**: `ok`, `missing_input`, `zero_denominator`, `invalid_denominator`, `invalid_input`, `not_comparable`, `not_applicable`.

**Quy ước phân biệt `NaN` / dữ liệu thiếu với dữ liệu không hợp lệ (nhất quán Python & Excel):**

| Trường hợp | Mã `status` chuẩn |
|---|---|
| Ô trống hoặc `NaN` đại diện dữ liệu thiếu sau khi đọc Excel | `missing_input` |
| Giá trị vô hạn (`inf`, `-inf`), sai kiểu số hoặc dữ liệu có sẵn nhưng không hợp lệ (ví dụ `capex < 0`) | `invalid_input` |

**Thứ tự ưu tiên kiểm tra khi đồng thời phát sinh nhiều lỗi trên cùng một chỉ tiêu:**
1. **Ô trống hoặc `NaN` (thiếu biến đầu vào bắt buộc)** → `missing_input`
2. **Các biến trong cùng một công thức lấy từ hai phạm vi BCTC khác nhau, khác kỳ đủ 12 tháng, khác đồng tiền chưa có tỷ giá xác minh, hoặc `FCF` ngoại tệ thiếu tỷ giá quy đổi sang chuẩn lưu `VND`** → `not_comparable`
3. **Giá trị vô hạn (`inf`, `-inf`), sai kiểu số hoặc dữ liệu có sẵn nhưng vi phạm quy ước dấu nguồn (như `capex < 0`)** → `invalid_input`
4. **Điều kiện mẫu số (`= 0` hoặc `< 0`)** → `zero_denominator` / `invalid_denominator`
5. **Điều kiện tử số, đối chiếu chéo và khả năng so sánh benchmark** → tính kết quả (`ok`) và ghi chú chi tiết vào `warning` (và tách khỏi tập benchmark không tương đồng nếu có).

**Phân biệt rạch ròi giữa tính toán chỉ tiêu với khả năng so sánh (benchmark):**
- Nếu **các biến trong cùng một công thức** lấy từ hai phạm vi BCTC khác nhau (ví dụ `operating_cash_flow` lấy từ BCTC hợp nhất nhưng `total_debt` lấy từ BCTC riêng): chỉ tiêu đó (`ocf_to_debt`) trả về `N/A` với `status = not_comparable`; các chỉ tiêu độc lập khác vẫn được tính bình thường nếu các biến của chúng đủ dữ liệu và cùng phạm vi hợp lệ.
- Nếu **một chỉ tiêu đã tính hợp lệ** trên cùng một phạm vi BCTC (và đúng đơn vị lưu chuẩn đối với `FCF`) nhưng khác phạm vi với các doanh nghiệp trong mẫu so sánh (ví dụ doanh nghiệp chỉ có BCTC riêng trong khi mẫu so sánh dùng BCTC hợp nhất): **giữ nguyên kết quả `value` và `status = ok`**, đồng thời **tách khỏi tập benchmark không tương đồng** và ghi chú lý do tại `warning`.
- Riêng trường hợp **doanh nghiệp báo cáo bằng ngoại tệ nhưng thiếu tỷ giá xác minh khi lưu `FCF` vào `Ratio_Results` (chuẩn lưu `VND`)**: giá trị `FCF` bằng ngoại tệ chưa quy đổi **chỉ được trình bày riêng bằng đồng tiền gốc**, tuyệt đối không được lưu vào `Ratio_Results` như một giá trị `VND` (để trống `value` chuẩn `VND` với `status = not_comparable`, ghi `peer_count = 0` vào cột `peer_count` và ghi chú giá trị gốc/lý do thiếu tỷ giá tại `warning`) và không được đưa vào benchmark `VND`; 4 chỉ tiêu tỷ số (`ocf_margin`, `ocf_to_net_income`, `ocf_to_debt`, `capex_to_revenue`) cùng đồng tiền gốc vẫn giữ `status = ok`.

| Tình huống ngoại lệ | Quy tắc xử lý đầu ra | Mã `status` chuẩn | Ghi chú / Cảnh báo (`warning`) |
|---|---|---|---|
| Ô trống hoặc `NaN` ở biến đầu vào bắt buộc (ví dụ thiếu `capex`, `operating_cash_flow`, `revenue`...) | Để trống `value` cho các chỉ tiêu phụ thuộc; **không ảnh hưởng** chỉ tiêu độc lập | `missing_input` | Không thay ô thiếu bằng `0`. Thiếu `capex` chỉ làm `FCF` và `capex_to_revenue` trả `N/A`. |
| Các biến trong **cùng công thức** khác phạm vi BCTC (`consolidated` vs `separate`), khác kỳ đủ 12 tháng hoặc khác đồng tiền thiếu tỷ giá xác minh | Để trống `value` cho chỉ tiêu bị trộn phạm vi/đồng tiền; chỉ tiêu độc lập đủ dữ liệu cùng phạm vi vẫn tính | `not_comparable` | Không ghép số liệu hợp nhất với riêng lẻ hoặc trộn đồng tiền chưa quy đổi hợp lệ trong cùng phép tính. |
| Doanh nghiệp báo cáo bằng ngoại tệ (`currency != VND`) nhưng thiếu tỷ giá xác minh đối với chỉ tiêu `FCF` | **Trình bày riêng** giá trị `FCF` theo đồng tiền gốc; trong `Ratio_Results` chuẩn `VND` để trống `value` (không lưu như giá trị `VND`), ghi `peer_count = 0` vào cột `peer_count` và không đưa vào benchmark `VND` | `not_comparable` *(cho `FCF` chuẩn `VND`)*; `ok` *(cho 4 chỉ tiêu tỷ số cùng đồng tiền gốc)* | Ghi rõ đồng tiền gốc, giá trị `FCF` gốc (nếu tính được) và lý do thiếu tỷ giá xác minh tại `warning`. |
| Chỉ tiêu **đã tính hợp lệ** (đúng chuẩn lưu) nhưng khác phạm vi BCTC với mẫu so sánh | **Giữ nguyên `value`**, tách khỏi tập benchmark không tương đồng; để trống cột benchmark và ghi `peer_count = 0` vào cột `peer_count` nếu không có peer tương đồng | `ok` | Ghi rõ trong `warning` lý do tách khỏi tập benchmark không tương đồng. |
| Giá trị vô hạn (`inf`, `-inf`), sai kiểu số hoặc dữ liệu có sẵn nhưng không hợp lệ (như `capex < 0`) | Để trống `value` cho chỉ tiêu phụ thuộc | `invalid_input` | Với `capex < 0`, ghi rõ vi phạm quy ước `capex >= 0` và yêu cầu rà soát lại dấu dòng chi đầu tư trên BCLCTT gốc. |
| `revenue`, `net_income` hoặc `total_debt` làm mẫu số bằng `0` | Để trống `value` (`N/A`) | `zero_denominator` | Ghi rõ tên biến mẫu số bằng `0`; với `total_debt = 0`, ghi chú DN không có dư nợ vay chịu lãi cuối kỳ. |
| `revenue`, `net_income` hoặc `total_debt` làm mẫu số âm (`< 0`) | Để trống `value` (`N/A`) | `invalid_denominator` | Với `net_income < 0`, không tính `ocf_to_net_income` để tránh đảo dấu sai bản chất; so sánh số tuyệt đối `CFO` và `LNST` riêng. |
| `operating_cash_flow < 0`, mẫu số dương hợp lệ | Giữ nguyên kết quả âm cho `ocf_margin`, `ocf_to_net_income`, `ocf_to_debt` và `FCF` | `ok` | Hoạt động kinh doanh âm tiền; giữ nguyên dấu âm để phản ánh đúng áp lực dòng tiền. |
| `capex = 0` (đã xác nhận hợp lệ theo BCTC) | Cho phép tính `FCF = operating_cash_flow` và `capex_to_revenue = 0.0` | `ok` | Ghi chú xác nhận doanh nghiệp không phát sinh chi `CAPEX` trong kỳ. |
| Chênh lệch đối chiếu `net_cash_flow` hoặc `cash_end` vượt dung sai độ chính xác nguồn | Giữ nguyên dữ liệu gốc (tuyệt đối **không tự sửa số**); gắn cảnh báo chất lượng dữ liệu | `ok` *(kèm cảnh báo đối chiếu)* | Kiểm tra `net_cash_flow ≈ CFO + CFI + CFF` và `cash_end ≈ cash_begin + net_cash_flow + fx_effect_on_cash` trong dung sai làm tròn nguồn; ghi rõ mức chênh lệch vào `warning` để rà soát BCTC gốc. |
| Chỉ tiêu tính được hợp lệ nhưng không có doanh nghiệp so sánh hợp lệ | **Giữ nguyên `value` và `status = ok`**; ghi **`peer_count = 0` vào chính cột `peer_count`**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` | `ok` | Ghi rõ lý do thiếu benchmark tại cột `warning`; không đánh dấu bản thân chỉ tiêu là không hợp lệ. |

### 8.2. Danh mục ca kiểm thử bắt buộc (Thiết kế kiểm thử)

| Mã ca test | Kịch bản đầu vào (đơn vị giả định: tỷ VND, lưu VND chuẩn) | Kết quả kỳ vọng |
|---|---|---|
| `TC_CF_01` | **Ví dụ chuẩn (`SIM_CF_FULL`):** `CFO = 180`, `CFI = -250`, `CFF = 100`, `net_cash_flow = 30`, `capex = 240`, `revenue = 1.200`, `net_income = 120`, `total_debt = 500`, `cash_begin = 120`, `cash_end = 150`, `fx = 0` | `ocf_margin = 0.15` (`ok`); `ocf_to_net_income = 1.50` (`ok`); `ocf_to_debt = 0.36` (`ok`); `FCF = -60000000000` VND (`-60.000 triệu VND`, `ok`); `capex_to_revenue = 0.20` (`ok`); đối chiếu độc lập cả hai đẳng thức BCLCTT đều khớp (`180 + (-250) + 100 = 30 = net_cash_flow` và `120 + 30 + 0 = 150 = cash_end`). |
| `TC_CF_02` | **`CFO` âm (`CFO = -50`):** giữ nguyên `revenue = 1.200`, `net_income = 120`, `total_debt = 500`, `capex = 240` | `ocf_margin = -0.041667` (`-4,17%`, `ok`); `ocf_to_net_income = -0.416667` (`-0,42 lần`, `ok`); `ocf_to_debt = -0.10` (`-10,00%`, `ok`); `FCF = -290000000000` VND (`-290.000 triệu VND`, `ok`). |
| `TC_CF_03` | **`LNST` âm hoặc bằng `0`:** `CFO = 180`, `net_income = -30` hoặc `0` | `ocf_to_net_income = N/A` với `invalid_denominator` (nếu `< 0`) hoặc `zero_denominator` (nếu `= 0`); các chỉ tiêu còn lại giữ nguyên kết quả hợp lệ. |
| `TC_CF_04` | **Nợ vay bằng `0`:** `CFO = 180`, `total_debt = 0` | `ocf_to_debt = N/A` với `status = zero_denominator` và cảnh báo không có dư nợ vay chịu lãi cuối kỳ. |
| `TC_CF_05` | **Thiếu `capex` (ô trống / `NaN`):** `CFO = 180`, `revenue = 1.200`, `capex = NaN` | `FCF = N/A` (`missing_input`), `capex_to_revenue = N/A` (`missing_input`); `ocf_margin = 0.15` (`ok`) và các chỉ tiêu khác vẫn tính đủ. |
| `TC_CF_06` | **`capex = 0` hợp lệ:** `CFO = 180`, `revenue = 1.200`, `capex = 0` (đã xác nhận BCTC) | `FCF = 180000000000` VND (`180.000 triệu VND`, `ok`), `capex_to_revenue = 0.0` (`ok`). |
| `TC_CF_07` | **`capex` âm bất thường (hoặc giá trị `inf` / sai kiểu số):** `CFO = 180`, `revenue = 1.200`, `capex = -240` | `FCF = N/A` (`invalid_input`), `capex_to_revenue = N/A` (`invalid_input`), gắn cảnh báo rà soát quy ước dấu `capex`. |
| `TC_CF_08` | **Chênh lệch đối chiếu tiền cuối kỳ:** `cash_begin = 120`, `net_cash_flow = 30`, `fx = 0`, nhưng `cash_end = 158` | Gắn cảnh báo lệch đối chiếu `cash_end` (`+8 tỷ VND`) vượt dung sai nguồn; tuyệt đối không tự động sửa `cash_end` thành `150`. |
| `TC_CF_09a` | **Trộn phạm vi BCTC trong cùng công thức:** `operating_cash_flow` lấy từ BCTC hợp nhất, `total_debt` lấy từ BCTC riêng lẻ; các biến còn lại (`revenue`, `net_income`, `capex`) cùng BCTC hợp nhất | `ocf_to_debt = N/A` với `status = not_comparable`; 4 chỉ tiêu độc lập còn lại (`ocf_margin`, `ocf_to_net_income`, `FCF`, `capex_to_revenue`) vẫn tính bình thường (`ok`). |
| `TC_CF_09b` | **Chỉ tiêu hợp lệ nhưng khác phạm vi với mẫu so sánh:** toàn bộ biến của doanh nghiệp đều lấy từ BCTC riêng lẻ hợp lệ (`VND`), trong khi tập peer dùng BCTC hợp nhất | Giữ nguyên `value` và `status = ok` cho cả 5 chỉ tiêu; tách khỏi tập benchmark không tương đồng, ghi `peer_count = 0` vào cột `peer_count`, để trống cột benchmark và ghi lý do vào `warning`. |
| `TC_CF_10` | **Không có peer hợp lệ:** `SIM_CF_FULL` đủ dữ liệu nhưng tập so sánh không có quan sát hợp lệ | Giữ nguyên `value` và `status = ok` cho cả 5 chỉ tiêu; ghi **`peer_count = 0` vào cột `peer_count`**; để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` và ghi cảnh báo thiếu benchmark ở `warning`. |

*Đối chiếu bổ sung với `SIM_A` hiện có trong `tests/sample_data.xlsx` (`currency = USD`, `unit = 1`, `2025`: `revenue = 24.000.000 USD`, `net_income = 2.400.000 USD`, `operating_cash_flow = 200.000 USD`, thiếu `total_debt` và `capex`): `ocf_margin = 0.008333` (`0,83%`, `ok`), `ocf_to_net_income = 0.083333` (`0,08 lần`, `ok`), trong khi `ocf_to_debt`, `FCF`, `capex_to_revenue` trả về `N/A` (`missing_input`). Nếu sau này mở rộng `SIM_A` có `capex` bằng `USD` nhưng thiếu tỷ giá quy đổi xác minh sang `VND`, giá trị `FCF` bằng `USD` chưa quy đổi **chỉ được trình bày riêng bằng đồng tiền gốc `USD`**, tuyệt đối không được lưu vào `Ratio_Results` như một giá trị `VND` và không được đưa vào tập benchmark `VND`.*

> **Lưu ý triển khai kiểm thử:** Khi phát triển mã Python, bổ sung bộ `SIM_CF_FULL` cùng các ca biên vào `tests/sample_data.xlsx`, giá trị kỳ vọng vào `tests/expected_results.xlsx` và mã kiểm thử vào `tests/test_formulas.py`; **giữ nguyên dữ liệu `SIM_A` hiện có** không ghi đè. Bảng trên là tài liệu thiết kế kiểm thử, **chưa phải** xác nhận mã Python đã chạy kiểm thử thành công.

---

## 9. Chuẩn hóa định dạng đầu ra (`Ratio_Results`)

Kết quả tính toán 5 chỉ tiêu dòng tiền được ghi vào bảng `Ratio_Results` theo đúng schema tại [data_dictionary.md](data_dictionary.md) (tương thích với `scripts/generate_report.py`).

### 9.1. Ví dụ bảng đầu ra chuẩn (`SIM_CF_FULL`, năm 2025)

| company_id | year | metric | value | unit | status | warning |
|---|---:|---|---:|---|---|---|
| SIM_CF_FULL | 2025 | ocf_margin | 0.15 | ratio | ok | |
| SIM_CF_FULL | 2025 | ocf_to_net_income | 1.50 | times | ok | |
| SIM_CF_FULL | 2025 | ocf_to_debt | 0.36 | ratio | ok | |
| SIM_CF_FULL | 2025 | FCF | -60000000000 | money | ok | Đơn vị lưu: VND (trình bày báo cáo: -60.000 triệu VND); FCF đơn giản, khác FCFF/FCFE |
| SIM_CF_FULL | 2025 | capex_to_revenue | 0.20 | ratio | ok | |

### 9.2. Quy ước schema 15 cột chuẩn, đơn vị cố định của `FCF` và tránh nhân bản khóa

- **Đầy đủ 15 cột chuẩn của `Ratio_Results` (đúng thứ tự):** `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`. Không tự ý thêm cột ngoài schema; mọi đề xuất thay đổi schema phải thống nhất qua nhóm.
- **Thống nhất đơn vị lưu trữ cố định cho `FCF` (đồng bộ với [solvency_ratios.md](solvency_ratios.md)):**

| Nội dung | Quy định |
|---|---|
| Giá trị lưu | `-60000000000` |
| Đơn vị lưu thực tế | `VND` |
| Mã `unit` | `money` |
| Giá trị trình bày báo cáo | `-60.000 triệu VND` |

Python và Excel sử dụng **VND** làm đơn vị lưu cố định cho `FCF` và các thống kê benchmark của `FCF`. Khi doanh nghiệp báo cáo bằng ngoại tệ nhưng **thiếu tỷ giá có nguồn xác minh**, không tự tạo tỷ giá; **giá trị `FCF` bằng ngoại tệ chưa quy đổi chỉ được trình bày riêng bằng đồng tiền gốc, không được lưu vào `Ratio_Results` như một giá trị `VND`** (để trống `value` chuẩn `VND` với `status = not_comparable`, ghi chú đồng tiền gốc/giá trị gốc và lý do thiếu tỷ giá ở cột `warning`) **và không được đưa vào benchmark `VND`**. Khi trình bày báo cáo theo **triệu VND**, chia giá trị lưu chuẩn `VND` cho `1.000.000` và áp dụng cùng hệ số quy đổi cho `industry_median`, `industry_q1`, `industry_q3` và `gap`. Trong dữ liệu máy đọc, lưu giá trị số chưa làm tròn, không lưu chuỗi kèm dấu phân cách hay chữ `"lần"`, `"%"`, `"VND"`. Luôn ghi đầy đủ nguồn BCLCTT và mục thuyết minh `CAPEX`/nợ vay vào cột `source`.
- **Trạng thái độc lập với benchmark và quy ước `peer_count = 0`:** Khi bản thân chỉ tiêu tính được hợp lệ nhưng không có doanh nghiệp so sánh hợp lệ, giữ nguyên `value` và `status = ok`, ghi trực tiếp **`peer_count = 0` vào chính cột `peer_count`** của `Ratio_Results`, để trống `industry_median`, `industry_q1`, `industry_q3`, `gap` và ghi giải thích nguyên nhân vào cột `warning` (không chỉ ghi `peer_count = 0` trong `warning`).
- **Không nhân bản khóa với 3 dòng tiền gốc:** Các đại lượng nguồn `operating_cash_flow` (`CFO`), `investing_cash_flow` (`CFI`), `financing_cash_flow` (`CFF`), `net_cash_flow`, `cash_begin`, `cash_end` và `fx_effect_on_cash` được đọc trực tiếp từ bảng dữ liệu gốc `Financials` (hoặc bảng phụ chuyên biệt phục vụ biểu đồ 3 luồng tiền), **không chèn thêm thành mã mới** vào `Ratio_Results` để bảo toàn khóa duy nhất `company_id + year + metric`.

---

## 10. Tài liệu tham khảo và liên kết trong Skill

- **Phân tích dữ liệu TCDN W7+8+9** (Học viện Ngân hàng — Bộ môn Công nghệ Tài chính): trang PDF 26 (Data Quality Checklist), trang PDF 29 (Growth ≠ Quality of Growth), trang PDF 37–41 (phân tích 3 dòng tiền `CFO`–`CFI`–`CFF`, 8 tình huống cấu hình dòng tiền và chất lượng lợi nhuận), trang PDF 43 (Benchmarking), trang PDF 44–45 (case HBC và cầu nối từ lợi nhuận sang `CFO`).
- **FinTech AI Session 1** (Workshop *Phân tích dữ liệu với AI trong FinTech*, Dr. Tuan Truong): trang PDF 19 (phân biệt lợi nhuận kế toán dồn tích với dòng tiền thực), trang PDF 22 (tình huống Lumen Electronics 2024–2025: doanh thu tăng `20%` nhưng `OCF` giảm `90,5%`), trang PDF 51 (KPI biên dòng tiền `OCF`).
- **Example Session1** (*Financial Data Analysis Blueprint — Lumen Electronics*): Mục 1.1 (bối cảnh suy giảm `OCF`), Mục 4 (KPI Plan cho `OCF` và biên `OCF`), Mục 6 (Phát hiện 1 về tăng trưởng doanh thu không đi kèm tăng trưởng dòng tiền và 5 tháng `OCF` âm năm 2025).
- [data_dictionary.md](data_dictionary.md): Mục 6 (Báo cáo lưu chuyển tiền tệ), Mục 9.2 (schema `Ratio_Results` & `Industry_Benchmark`), Mục 10 (chuẩn hóa, đơn vị, quy ước dấu và đối chiếu dòng tiền).
- [financial_formulas.md](financial_formulas.md): Mục A.2 (bộ dữ liệu giả định), Mục B.6 (5 công thức dòng tiền), Mục C (so sánh trung vị), Mục D.4 (kiểm tra liên kết và đối chiếu cân đối dòng tiền).
- Tài liệu liên kết trong `references/`: [liquidity_ratios.md](liquidity_ratios.md), [solvency_ratios.md](solvency_ratios.md), [working_capital.md](working_capital.md), [industry_benchmark.md](industry_benchmark.md).
