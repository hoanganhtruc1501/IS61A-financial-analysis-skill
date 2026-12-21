# Phân tích cơ cấu vốn và khả năng trả nợ (Solvency Ratios)

**Học phần** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi** Vận tải, cảng biển và logistics. Mẫu gồm GMD, VSC, TMS, PVT và HAH trong giai đoạn 2021–2025.

[financial_formulas.md](financial_formulas.md) quy định cách tính. Tài liệu này hướng dẫn áp dụng các chỉ tiêu, kiểm tra dữ liệu và diễn giải kết quả. Số liệu trong các ví dụ là giả định phục vụ kiểm thử.

## 1. Mục tiêu phân tích

- Xác định tài sản được tài trợ bằng nợ phải trả, nợ vay chịu lãi và vốn chủ sở hữu (VCSH) ở mức nào. Theo dõi sự thay đổi đòn bẩy từng năm trong giai đoạn 2021–2025.
- Đánh giá mức EBIT bao phủ lãi vay và khả năng đáp ứng nghĩa vụ nợ khi xét thêm dòng tiền kinh doanh, lịch trả nợ gốc, lãi suất và tỷ giá.
- Đối chiếu với mẫu năm doanh nghiệp, có xét khác biệt giữa khai thác cảng, vận tải biển và giao nhận logistics. Gắn đề xuất về nguồn vốn, kỳ hạn nợ và dự trữ tiền với bằng chứng cụ thể.

## 2. Hệ thống 7 chỉ tiêu

| Mã chỉ tiêu | Tên chỉ tiêu | Công thức chuẩn | Đơn vị lưu |
|---|---|---|---|
| `liabilities_to_assets` | Nợ phải trả/Tổng tài sản | `total_liabilities / assets_end` | `ratio` |
| `liabilities_to_equity` | Nợ phải trả/VCSH | `total_liabilities / equity_end` | `times` |
| `debt_to_assets` | Nợ vay chịu lãi/Tổng tài sản | `total_debt / assets_end` | `ratio` |
| `debt_to_equity` | Nợ vay chịu lãi/VCSH | `total_debt / equity_end` | `times` |
| `interest_coverage` | Khả năng trả lãi vay | `ebit / interest_expense` | `times` |
| `net_debt` | Nợ vay ròng | `total_debt - cash` | `money` |
| `net_debt_to_ebitda` | Nợ vay ròng/EBITDA | `(total_debt - cash) / ebitda` | `times` |

`total_liabilities` bao gồm toàn bộ nợ phải trả, kể cả phải trả thương mại và các nghĩa vụ khác. `total_debt` chỉ gồm nợ vay chịu lãi theo định nghĩa đã xác minh. Hai nhóm tỷ số lần lượt phản ánh cơ cấu nguồn vốn theo toàn bộ nghĩa vụ và mức phụ thuộc vào nguồn vốn chịu lãi.

## 3. Dữ liệu đầu vào và quy tắc chuẩn hóa

### 3.1. Biến đầu vào

Tên biến và cách lưu theo [data_dictionary.md](data_dictionary.md). Mẫu [input_template.xlsx](../assets/input_template.xlsx) dùng sheet `Financials` cho đầu vào, `Formula_Index` để đối chiếu công thức và `Ratio_Results` cho kết quả.

| Nguồn thông tin | Biến | Phạm vi |
|---|---|---|
| BCĐKT và thuyết minh | `total_liabilities`, `assets_end`, `equity_end` | Tổng nợ phải trả, tổng tài sản và VCSH toàn doanh nghiệp cuối kỳ. VCSH hợp nhất bao gồm lợi ích cổ đông không kiểm soát (NCI). |
| BCĐKT và thuyết minh vay, thuê tài chính | `total_debt`, `short_term_debt`, `long_term_debt`, `lease_liabilities` | Số dư cuối kỳ. Khoản nợ thuê được xét theo định nghĩa nợ vay đã chốt và phạm vi công bố. |
| BCĐKT và thuyết minh tiền | `cash` | Tiền và tương đương tiền cuối kỳ. Đọc thuyết minh về hạn chế sử dụng khi đánh giá nguồn tiền trả nợ. |
| Báo cáo kết quả kinh doanh và thuyết minh | `ebit`, `interest_expense`, `ebitda`, `profit_before_tax` | Số phát sinh cả kỳ. Chi phí lãi vay thông thường ghi theo độ lớn dương, tách khỏi các khoản chi phí tài chính khác. |
| Báo cáo lưu chuyển tiền tệ và thuyết minh | `depreciation_amortization`, `operating_cash_flow`, `capex` | Khấu hao và phân bổ trong kỳ, CFO và chi đầu tư. Khấu hao trong kỳ khác với hao mòn lũy kế. CFO và CAPEX là dữ liệu bổ trợ để diễn giải. |

### 3.2. Chọn nguồn và dẫn xuất biến

- **Nợ vay chịu lãi.** Ưu tiên `total_debt` công bố theo đúng định nghĩa. Khi thiếu, tính `short_term_debt + long_term_debt` nếu đủ cả hai khoản và đã xác nhận cùng phạm vi, cùng ngày, cùng chính sách nợ thuê và không chồng lấn kỳ hạn. Rà soát nợ dài hạn đến hạn đã chuyển sang ngắn hạn và phần nghĩa vụ thuê đã nằm trong số dư công bố để tránh cộng trùng. Ghi chính sách tính nợ thuê và nguồn đối chiếu.
- **EBIT.** Ưu tiên số công bố có định nghĩa nhất quán. Khi cần dẫn xuất và đủ dữ liệu hợp lệ, dùng `profit_before_tax + interest_expense`. Cách cộng lại lãi vay có thể bao gồm khoản thu nhập hoặc chi phí ngoài hoạt động. Ghi phương pháp để người đọc phân biệt với lợi nhuận thuần từ hoạt động kinh doanh.
- **EBITDA.** Ưu tiên số công bố có định nghĩa nhất quán. Khi thiếu, dùng `ebit + depreciation_amortization` nếu đủ dữ liệu hợp lệ. Nếu thiếu một thành phần bắt buộc của phép dẫn xuất, chỉ tiêu phụ thuộc được ghi `N/A` và `missing_input`.

### 3.3. Phạm vi BCTC, kỳ và đơn vị

Ưu tiên BCTC hợp nhất năm đã kiểm toán. Nếu phải sử dụng báo cáo riêng lẻ, lưu phạm vi, lý do, tình trạng kiểm toán và nguồn. Giữ nguyên phạm vi và ngày khóa sổ giữa các khoản mục. Sử dụng VCSH toàn doanh nghiệp cho các chỉ tiêu chuẩn và số dư cuối kỳ cho các chỉ tiêu cơ cấu vốn. EBIT, lãi vay và EBITDA lấy theo cả kỳ. Tách riêng kỳ bất thường khỏi chuỗi benchmark năm đủ 12 tháng nếu chưa có cơ sở chuẩn hóa.

Chuẩn hóa các đầu vào tiền tệ về VND trước khi tính. Nhân hệ số `unit` của dữ liệu nguồn đúng một lần. Nếu nguồn dùng đồng tiền khác, quy đổi theo tỷ giá có căn cứ và lưu nguồn, ngày, phương pháp quy đổi theo [Data Dictionary](data_dictionary.md).

Python và Excel dùng cùng một đơn vị lưu cố định là **VND** cho `net_debt` và các thống kê so sánh của chỉ tiêu này. Giữ giá trị chưa làm tròn. Báo cáo nhóm trình bày nợ vay ròng theo **triệu VND**, lấy giá trị lưu chia cho `1000000`. Trình bày `ratio` dưới dạng phần trăm và `times` bằng số lần. Quy ước ghi đơn vị và hệ số quy đổi trong đầu ra nằm ở mục 9.

## 4. Định nghĩa, ví dụ và cách đọc từng chỉ tiêu

### 4.1. Nợ phải trả/Tổng tài sản

**`liabilities_to_assets = total_liabilities / assets_end`** (`ratio`). Cần tổng nợ phải trả hợp lệ và tổng tài sản cuối kỳ dương. Ví dụ `950 / 1.600 = 0,59375`, hiển thị **59,38%**. Tỷ lệ tăng có thể do vay để đầu tư, phải trả thương mại tăng hoặc tài sản và VCSH thu hẹp. Kiểm tra nguồn vốn mua tàu hoặc mở rộng cầu cảng, cơ cấu kỳ hạn, dòng tiền và biến động tài sản trước khi kết luận về khả năng trả nợ.

### 4.2. Nợ phải trả/VCSH

**`liabilities_to_equity = total_liabilities / equity_end`** (`times`). Cần tổng nợ phải trả hợp lệ và VCSH toàn doanh nghiệp cuối kỳ dương. Ví dụ `950 / 650` xấp xỉ **1,46 lần**. Hệ số cho biết mỗi đồng VCSH tương ứng bao nhiêu đồng nghĩa vụ nợ. Khi hệ số tăng, kiểm tra cơ cấu nợ, lỗ lũy kế, cổ tức và tăng vốn. VCSH bằng 0 hoặc âm làm hệ số `N/A` theo mục 8.1.

### 4.3. Nợ vay chịu lãi/Tổng tài sản

**`debt_to_assets = total_debt / assets_end`** (`ratio`). Cần nợ vay chịu lãi đã xác minh và tổng tài sản cuối kỳ dương. Ví dụ `500 / 1.600 = 0,3125`, hiển thị **31,25%**. Với đầu tư tàu, cảng hoặc kho bãi, đọc thêm tỷ trọng vay dài hạn, chính sách nợ thuê, đồng tiền vay, lãi suất và thời điểm tài sản bắt đầu tạo doanh thu.

### 4.4. Nợ vay chịu lãi/VCSH

**`debt_to_equity = total_debt / equity_end`** (`times`). Cần nợ vay chịu lãi hợp lệ và VCSH toàn doanh nghiệp cuối kỳ dương, cùng phạm vi và ngày báo cáo. Ví dụ `500 / 650` xấp xỉ **0,77 lần**. Phân biệt nợ vay tăng với VCSH giảm. Đối chiếu ROE, hệ số nhân VCSH (EM), tiến độ đầu tư, khả năng trả lãi, lịch đáo hạn và CFO. Khi EM tăng, kiểm tra cả biến động tài sản và VCSH để xác định vai trò của nợ vay.

### 4.5. Khả năng trả lãi vay

**`interest_coverage = ebit / interest_expense`** (`times`). Cần EBIT hợp lệ và chi phí lãi vay trong kỳ dương. Ví dụ `175 / 25 = 7,00` lần. Giữ EBIT âm và hệ số âm khi mẫu số hợp lệ. Khi lãi vay bằng 0, trả `N/A` với mã `zero_denominator` và ghi rõ nguyên nhân. Hệ số dưới 1 lần cho thấy EBIT trong kỳ chưa đủ bao phủ lãi vay theo cách tính đang dùng. Đánh giá khả năng chi trả thực tế cần thêm CFO, FCF, lịch trả nợ gốc, lãi suất thả nổi và thuyết minh về lãi vay vốn hóa hoặc thu nhập ngoài hoạt động.

### 4.6. Nợ vay ròng

**`net_debt = total_debt - cash`** (`money`). Cần nợ vay chịu lãi và tiền, tương đương tiền hợp lệ, cùng ngày và cùng đơn vị. Ví dụ `500 − 150 = 350` tỷ VND. Nợ vay hoặc tiền bằng 0 vẫn dùng được nếu số 0 đã xác nhận. Nợ vay ròng âm thể hiện vị thế tiền ròng. Tử số sử dụng tiền và tương đương tiền theo BCTC, giữ đầu tư tài chính ngắn hạn ở khoản mục riêng. Khi đánh giá nguồn tiền sẵn có, kiểm tra tiền hạn chế sử dụng và chênh lệch quy mô doanh nghiệp.

### 4.7. Nợ vay ròng/EBITDA

**`net_debt_to_ebitda = (total_debt - cash) / ebitda`** (`times`). Cần nợ vay ròng hợp lệ và EBITDA dương. Ví dụ `350 / 225` xấp xỉ **1,56 lần**. EBITDA bằng 0 hoặc âm làm tỷ số `N/A`. Nếu nợ vay ròng âm và EBITDA dương, giữ hệ số âm và ghi rõ vị thế tiền ròng. Đây là thước đo đòn bẩy tương đối. Ước tính thời gian trả nợ cần dòng tiền, CAPEX, thay đổi vốn lưu động, thuế và lịch trả nợ.

## 5. Ví dụ tính toán và đối chiếu chéo

### 5.1. Dữ liệu mô phỏng `SIM_SOLV_FULL`

Năm 2025, đơn vị tỷ VND. Dữ liệu lấy theo bộ giả định trong [financial_formulas.md](financial_formulas.md).

| Nhóm | Giá trị |
|---|---|
| Tài sản và nguồn vốn cuối kỳ | `assets_end = 1600`, `total_liabilities = 950`, `equity_end = 650`, `total_debt = 500`, `cash = 150` |
| Kết quả kinh doanh trong kỳ | `profit_before_tax = 150`, `interest_expense = 25`, `ebit = 175`, `depreciation_amortization = 50`, `ebitda = 225` |
| Dữ liệu dòng tiền bổ trợ | `operating_cash_flow = 180`, `capex = 240` |

### 5.2. Kết quả kỳ vọng

| Mã chỉ tiêu | Thay số | Giá trị lưu (số hoặc phân số biểu diễn giá trị chưa làm tròn) | Hiển thị |
|---|---:|---:|---:|
| `liabilities_to_assets` | 950 / 1.600 | 0.59375 | 59,38% |
| `liabilities_to_equity` | 950 / 650 | 19/13 | 1,46 lần |
| `debt_to_assets` | 500 / 1.600 | 0.3125 | 31,25% |
| `debt_to_equity` | 500 / 650 | 10/13 | 0,77 lần |
| `interest_coverage` | 175 / 25 | 7 | 7,00 lần |
| `net_debt` | 500 − 150 (tỷ VND) | 350000000000 VND | 350.000 triệu VND |
| `net_debt_to_ebitda` | 350 / 225 | 14/9 | 1,56 lần |

Lưu các phân số dưới dạng số theo độ chính xác của Excel hoặc Python. Trong ví dụ, 500 tỷ trừ 150 tỷ cho giá trị lưu `350000000000` VND. Báo cáo nhóm trình bày 350.000 triệu VND sau khi chia cho `1000000`. Tách `SIM_SOLV_FULL` khỏi dữ liệu so sánh của doanh nghiệp thật.

### 5.3. Kiểm tra liên kết

- `assets_end = total_liabilities + equity_end` cho kết quả `1600 = 950 + 650`. Kiểm tra `total_debt <= total_liabilities` khi hai trường có cùng phạm vi và nợ vay chịu lãi là tập con của tổng nợ phải trả.
- `net_debt + cash = total_debt` cho kết quả `350 + 150 = 500`. Khi các biến đủ điều kiện, `net_debt_to_ebitda × ebitda ≈ net_debt`.
- Với cùng phương pháp dẫn xuất, kiểm tra `ebit = 150 + 25 = 175` và `ebitda = 175 + 50 = 225`. Khi chỉ tiêu lấy trực tiếp từ nguồn công bố với định nghĩa khác, ưu tiên đối chiếu thuyết minh.
- Khi BCĐKT cân đối và VCSH dương, `liabilities_to_equity = liabilities_to_assets / (1 − liabilities_to_assets)`. Khi mẫu số hợp lệ, `debt_to_equity = debt_to_assets × (assets_end / equity_end)`. Dùng tài sản và VCSH cuối kỳ cho phép đối chiếu này. EM của DuPont dùng số dư bình quân.
- Đọc thêm CFO và CAPEX. Trong ví dụ này, `FCF = 180 − 240 = −60` tỷ VND. Xem lịch đáo hạn và mục đích đầu tư trước khi kết luận về khả năng trả nợ.

## 6. Phương pháp diễn giải theo đặc thù ngành

### 6.1. Trình tự nhận xét

1. **WHAT.** Nêu mức chỉ tiêu, biến động giữa các năm và vị trí so với mẫu.
2. **WHY.** Chỉ ra tử số hoặc mẫu số thay đổi. Kiểm chứng bằng BCTC, thuyết minh, báo cáo thường niên và thông tin về dự án.
3. **SO WHAT.** Giải thích hệ quả đối với đòn bẩy, khả năng thanh toán và rủi ro khi thu tiền, giải ngân và đáo hạn lệch nhau.
4. **WHAT NEXT.** Nêu dữ liệu cần kiểm tra tiếp hoặc biện pháp phù hợp với kết quả, chẳng hạn điều chỉnh kỳ hạn vay cho khớp tiến độ khai thác, quản lý nguồn tiền hoặc xem lại cơ cấu đồng tiền vay.

Dùng biến động giá cước, nhiên liệu, tiến độ đầu tư tàu và cảng, vay ngoại tệ và chênh lệch mô hình sở hữu hoặc thuê tài sản làm giả thuyết cần kiểm chứng. Đánh giá chỉ tiêu theo từng mô hình và điều khoản tín dụng cụ thể.

### 6.2. Bằng chứng cần đối chiếu

| Nhóm chỉ tiêu | Câu hỏi khi chỉ tiêu thay đổi | Dữ liệu cần kiểm tra |
|---|---|---|
| `liabilities_to_assets`, `liabilities_to_equity` | Tổng nợ thay đổi do vay, phải trả thương mại hay nghĩa vụ khác? Tài sản hoặc VCSH thay đổi thế nào? | BCĐKT, biến động VCSH, thuyết minh khoản phải trả, công trình dở dang và nguồn tài trợ. |
| `debt_to_assets`, `debt_to_equity` | Khoản vay mới, trả nợ gốc, biến động tỷ giá, thuê tài chính hay tăng vốn giải thích biến động? Tài sản được tài trợ đã tạo dòng tiền chưa? | Thuyết minh dư nợ và đồng tiền vay, lãi suất, lịch đáo hạn, dòng tiền tài chính, tiến độ đầu tư, ROE và EM. |
| `interest_coverage` | EBIT giảm hay chi phí lãi tăng? EBIT có khoản ngoài hoạt động lớn hay lãi vay đã được vốn hóa? | Báo cáo kết quả kinh doanh, thuyết minh lãi vay và phần vốn hóa, CFO, FCF và điều khoản tín dụng. |
| `net_debt` | Nợ vay tăng hay tiền giảm? Bao nhiêu tiền thực sự sẵn có khi nợ đến hạn? | Thuyết minh tiền và vay, hạn chế sử dụng tiền, CAPEX, lưu chuyển tiền tệ và lịch đáo hạn. |
| `net_debt_to_ebitda` | Nợ ròng tăng hay EBITDA giảm? Khác biệt định nghĩa EBITDA có ảnh hưởng đến so sánh không? | Phương pháp tính EBITDA, tiến độ khai thác, CFO, FCF, nhu cầu vốn lưu động, CAPEX và lịch trả nợ. |

## 7. So sánh trung vị và tứ phân vị

1. Lập tập so sánh riêng theo mã chỉ tiêu, năm, phạm vi BCTC, kỳ đủ năm, chính sách nợ thuê và định nghĩa nợ vay, EBIT, EBITDA. Dùng VND để tính benchmark cho `net_debt`.
2. Chỉ dùng giá trị hữu hạn, `status = ok` và dữ liệu thực. Giữ giá trị âm hợp lệ của `interest_coverage`, `net_debt` và `net_debt_to_ebitda`.
3. Tính trung vị và Q1/Q3 từ giá trị chưa làm tròn. Excel dùng `MEDIAN`, `QUARTILE.INC(..., 1)` và `QUARTILE.INC(..., 3)`. Pandas dùng `median()` và `quantile(..., interpolation="linear")`.
4. Lưu `peer_set_id`, danh sách doanh nghiệp, `peer_count` hợp lệ và thông tin doanh nghiệp mục tiêu có được tính trong mẫu. Với GMD, VSC, TMS, PVT và HAH, dùng tên **trung vị mẫu so sánh**. Chỉ sử dụng trung vị toàn ngành khi đã xác minh phân ngành ICB L3 và có tập niêm yết đủ đại diện.
5. Tính `gap = value - industry_median`. Diễn giải `ratio` bằng điểm phần trăm (chênh lệch 0,03 là 3 điểm phần trăm), `times` bằng lần và `money` bằng cùng đơn vị tiền. Khi thiếu benchmark hợp lệ, giữ `value` và `status = ok`, ghi `peer_count = 0` nếu không còn quan sát, để trống median, Q1, Q3 và `gap`, đồng thời ghi nguyên nhân trong `warning`.

### 7.1. Ví dụ giả định về `debt_to_equity` năm 2025

| Doanh nghiệp | Nợ vay chịu lãi/VCSH (lần) |
|---|---:|
| GMD | 0,60 |
| VSC | 0,85 |
| TMS | 0,70 |
| PVT | 1,10 |
| HAH | 1,25 |

Dãy đã sắp xếp là 0,60 → 0,70 → 0,85 → 1,10 → 1,25. Tính cả TMS trong mẫu (`peer_count = 5`), kết quả **Q1 = 0,70 lần**, **trung vị = 0,85 lần** và **Q3 = 1,10 lần**.

TMS thấp hơn trung vị mẫu 0,15 lần (`gap = 0,70 − 0,85 = −0,15`). Để đánh giá TMS có khả năng trả nợ tốt hơn hay không, cần xem kỳ hạn nợ, CFO, mức lãi vay và khác biệt giữa mô hình giao nhận với sở hữu tàu hoặc hạ tầng cảng.

## 8. Xử lý ngoại lệ và ca kiểm thử

### 8.1. Thứ tự xét trạng thái

Áp dụng theo thứ tự bảng cho từng chỉ tiêu. Nếu nhiều lỗi cùng xuất hiện, chọn trạng thái đầu tiên phù hợp và ghi thông tin cần thiết trong `warning`. Với `N/A`, để trống `value`. Chỉ tiêu độc lập vẫn được tính khi đủ điều kiện.

| Điều kiện | Trạng thái và xử lý |
|---|---|
| Thiếu trường bắt buộc sau khi đã xem khả năng dẫn xuất | `missing_input`. Ghi tên trường hoặc thành phần bị thiếu, giữ riêng số 0 đã được công bố. |
| Các đầu vào của phép tính khác phạm vi, kỳ hoặc đơn vị và chưa thể chuẩn hóa | `not_comparable`. Với chỉ tiêu đã tính hợp lệ theo phạm vi riêng, giữ kết quả và tách tập benchmark. |
| Đầu vào sai định dạng hoặc không hữu hạn | `invalid_input`. Ghi trường lỗi và đối chiếu dữ liệu gốc. |
| Mẫu số bằng 0 (`assets_end`, `equity_end`, `interest_expense` hoặc `ebitda`, tùy chỉ tiêu) | `zero_denominator`. Với lãi vay bằng 0, ghi rõ không phát sinh lãi vay theo phạm vi số liệu dùng. |
| Mẫu số âm | `invalid_denominator`. Áp dụng cho VCSH cuối kỳ, tổng tài sản, chi phí lãi vay hoặc EBITDA khi trường đó là mẫu số. |
| `total_debt`, `total_liabilities`, `cash` âm bất thường hoặc thành phần dẫn xuất vi phạm định nghĩa | `invalid_input` với chỉ tiêu bị ảnh hưởng. Kiểm tra quy ước dấu, phân loại và thuyết minh. Chi phí lãi vay âm ở mẫu số áp dụng dòng `invalid_denominator`. |
| Nợ vay vượt tổng nợ phải trả | Trước hết kiểm tra cùng phạm vi, đơn vị, chính sách nợ thuê và cộng trùng. Nếu xác nhận hai đầu vào cùng phạm vi nhưng mâu thuẫn và chưa xác định được số hợp lệ, báo `invalid_input` cho chỉ tiêu dùng khoản mục bị ảnh hưởng. Giữ số gốc để đối chiếu. |
| Dữ liệu đạt điều kiện | `ok`. Giữ EBIT âm với lãi vay dương, nợ vay ròng âm, tỷ lệ nợ vay ròng/EBITDA âm khi EBITDA dương và số 0 hợp lệ của nợ vay hoặc tiền. |

### 8.2. Kiểm tra chéo và dung sai

Kiểm tra các đẳng thức tại mục 5.3 trên số chưa làm tròn, có đủ thành phần và cùng phạm vi. Dùng `math.isclose` với sai số tương đối và tuyệt đối phù hợp quy mô và đơn vị. Với tỷ số trên dữ liệu mẫu, có thể dùng `rel_tol=1e-10`. Với số tiền lấy từ BCTC, chọn sai số tuyệt đối theo độ chính xác công bố để xử lý chênh lệch do làm tròn. Ghi chú chênh lệch cần xác minh thay vì điều chỉnh số gốc cho khớp.

### 8.3. Các ca kiểm thử bắt buộc

Ca 2–8 dùng `SIM_SOLV_FULL` của Ca 1 làm nền. Khi đổi VCSH, điều chỉnh tổng nợ phải trả để giữ BCĐKT cân đối. Khi đổi một đầu vào, tính lại mọi biến dẫn xuất và chỉ tiêu phụ thuộc. Các khoản tiền trong cột dữ liệu minh họa dùng tỷ VND và được quy đổi về VND khi lưu kết quả.

- **Ca dùng số công bố trực tiếp.** Ghi rõ nguồn và phương pháp xác định trong `source` cho từng giá trị sử dụng. Với ca mô phỏng, ghi nguồn là bộ công bố giả định `SIM_SOLV_FULL` và nêu khoản mục nào được cấp trực tiếp.
- **Ca dùng số dẫn xuất.** Để trống trường EBIT hoặc EBITDA công bố tương ứng để kiểm tra nhánh tính từ đầu vào. Tính lại EBIT bằng lợi nhuận trước thuế cộng chi phí lãi vay và EBITDA bằng EBIT cộng khấu hao, phân bổ. Ví dụ, khi EBIT là −25 và khấu hao là 50, EBITDA dẫn xuất là 25. Dùng 25 để tính lại `net_debt_to_ebitda`.

| Ca | Dữ liệu hoặc điều kiện kiểm thử | Kết quả kỳ vọng |
|---|---|---|
| 1 | `SIM_SOLV_FULL` đủ dữ liệu | Bảy kết quả ở mục 5.2 đều có `status = ok`. |
| 2 | `equity_end = 0`, `total_liabilities = 1600` | `liabilities_to_equity` và `debt_to_equity` là `N/A` với `zero_denominator`. `liabilities_to_assets = 1`. Các chỉ tiêu còn lại vẫn tính theo đầu vào mới. |
| 3 | `equity_end = -50`, `total_liabilities = 1650` | Hai chỉ tiêu chia VCSH là `N/A` với `invalid_denominator`. `liabilities_to_assets = 1.03125` (103,125%) vẫn phản ánh BCĐKT có VCSH âm. |
| 4a | **Công bố trực tiếp.** `interest_expense = 0`. EBIT và EBITDA công bố giả định lần lượt là 175 và 225. | `interest_coverage` là `N/A` với `zero_denominator`. `net_debt_to_ebitda = 350 / 225 = 14/9` lần. |
| 4b | **Dẫn xuất.** `interest_expense = 0`, `profit_before_tax = 150`, `depreciation_amortization = 50`. Để trống EBIT và EBITDA công bố. | EBIT = 150, EBITDA = 200. `interest_coverage` là `N/A` với `zero_denominator`. `net_debt_to_ebitda = 350 / 200 = 1,75` lần. |
| 5a / 5b | **Công bố trực tiếp.** Thử riêng EBITDA công bố giả định bằng `0` và `-100`. | `net_debt_to_ebitda` là `N/A` với mã lần lượt là `zero_denominator` và `invalid_denominator`. Nợ vay ròng lưu `350000000000` VND. |
| 5c / 5d | **Dẫn xuất.** Để trống EBIT và EBITDA công bố. Thử `profit_before_tax` lần lượt bằng `-75` và `-175`, với lãi vay 25 và khấu hao, phân bổ 50. | EBIT lần lượt là −50 và −150. EBITDA lần lượt là 0 và −100. `net_debt_to_ebitda` là `N/A` với mã lần lượt là `zero_denominator` và `invalid_denominator`. `interest_coverage` lần lượt là −2 và −6 lần. |
| 6 | `total_debt = 100`, `cash = 150` | `net_debt` lưu `-50000000000` VND, hiển thị −50.000 triệu VND. `net_debt_to_ebitda = -2/9` lần (xấp xỉ −0,22 lần). Cả hai có `status = ok`, ghi chú vị thế tiền ròng. |
| 7a | **Công bố trực tiếp.** EBIT và EBITDA công bố giả định lần lượt là `-25` và `25`, với `interest_expense = 25`. | `interest_coverage = -1` lần và `net_debt_to_ebitda = 350 / 25 = 14` lần. Cả hai có `status = ok`. |
| 7b | **Dẫn xuất.** Để trống EBIT và EBITDA công bố. Dùng `profit_before_tax = -50`, lãi vay 25 và khấu hao, phân bổ 50. | EBIT = −50 + 25 = −25 và EBITDA = −25 + 50 = 25. `interest_coverage = -1` lần và `net_debt_to_ebitda = 14` lần, đều có `status = ok`. |
| 8 | Thiếu `cash` | `net_debt` và `net_debt_to_ebitda` là `N/A` với `missing_input`. Năm chỉ tiêu độc lập với tiền vẫn tính. |
| 9 | Thiếu `total_debt`, có `short_term_debt = 200` và `long_term_debt = 300` đã xác minh cùng phạm vi và không trùng | Dẫn xuất `total_debt = 500`. Các chỉ tiêu phụ thuộc khớp Ca 1. Bỏ một thành phần trong biến thể thứ hai thì các chỉ tiêu phụ thuộc `total_debt` là `N/A` với `missing_input`. |
| 10 | Không có dữ liệu benchmark hợp lệ, hoặc tập so sánh có BCTC khác phạm vi hay định nghĩa nợ khác nhau | Giữ giá trị chỉ tiêu hợp lệ. Tách quan sát khác phạm vi hay định nghĩa. Nếu không còn quan sát hợp lệ, ghi `peer_count = 0`, giữ `status = ok`, để trống trung vị, Q1, Q3 và `gap`, kèm cảnh báo. |

Kiểm tra thêm từ Ca 1 với nợ vay âm, tiền âm, một giá trị không hữu hạn và `assets_end = 0`, mỗi lần chỉ đổi trường được kiểm tra. Ba biến thể đầu dùng `invalid_input` cho chỉ tiêu chịu ảnh hưởng, còn tổng tài sản bằng 0 dùng `zero_denominator` cho chỉ tiêu chia tổng tài sản. Thử riêng các số 0 hợp lệ của `total_debt` và `cash`, cùng trường hợp `interest_expense` âm để xác nhận quy tắc mẫu số.

Khi triển khai các ca này trong bộ kiểm thử, thêm dữ liệu `SIM_SOLV_FULL` và biến thể vào `tests/sample_data.xlsx`, ghi kết quả kỳ vọng trong `tests/expected_results.xlsx`, và đối chiếu bằng `tests/test_formulas.py`. Giữ `SIM_A` hiện có. Mục này mô tả dữ liệu thử và kết quả cần kiểm tra.

## 9. Định dạng đầu ra `Ratio_Results`

Giữ một dòng cho mỗi khóa `company_id + year + metric`. Dùng thứ tự trường theo mẫu Excel: `company_id`, `year`, `industry_icb_l3`, `metric`, `value`, `unit`, `industry_median`, `industry_q1`, `industry_q3`, `peer_count`, `peer_set_id`, `gap`, `status`, `warning`, `source`.

Với `net_debt`, `unit = money` là mã loại đơn vị trong `Ratio_Results`. Ghi thông tin tiền tệ và quy đổi trong trường `source` của dòng đầu ra hoặc trong bản ghi nguồn mà trường này tham chiếu. Ghi rõ `currency = VND`, `storage_unit = VND`, `vnd_per_storage_unit = 1`, `display_unit = triệu VND` và `vnd_per_display_unit = 1000000`. Áp dụng cùng hệ số cho trung vị, Q1, Q3 và `gap` của chỉ tiêu này khi trình bày báo cáo.

Ví dụ dưới đây trích bốn dòng cho `SIM_SOLV_FULL` năm 2025. `value` của nợ vay ròng trong đầu ra được lưu bằng VND.

| company_id | year | metric | value | unit | status |
|---|---:|---|---:|---|---|
| SIM_SOLV_FULL | 2025 | liabilities_to_assets | 0.59375 | ratio | ok |
| SIM_SOLV_FULL | 2025 | debt_to_equity | 0.7692307692307692 | times | ok |
| SIM_SOLV_FULL | 2025 | interest_coverage | 7 | times | ok |
| SIM_SOLV_FULL | 2025 | net_debt | 350000000000 | money | ok |

Với ví dụ mô phỏng, để trống các trường thống kê so sánh, ghi `peer_count = 0`, ghi cảnh báo dữ liệu mô phỏng và nguồn ví dụ. Với dữ liệu thực, ghi dòng hoặc trang BCTC, định nghĩa nợ chịu lãi, chính sách nợ thuê, phương pháp EBIT/EBITDA và đơn vị tiền theo từng kết quả hoặc bản ghi nguồn liên kết. Khi `value` không tính được, để trống ô và điền `status`, `warning`.

## 10. Nguồn và liên kết trong Skill

- **Phân tích dữ liệu tài chính doanh nghiệp W7+8+9**, Học viện Ngân hàng. Tham chiếu phần cơ cấu vốn, khả năng thanh toán, dòng tiền và đánh giá hiệu quả tài chính.
- **FinTech AI Session 1** và **Example Session1**, tình huống Lumen Electronics. Tham chiếu cách đối chiếu lợi nhuận, dòng tiền và bằng chứng khi diễn giải.
- [financial_formulas.md](financial_formulas.md) và [data_dictionary.md](data_dictionary.md). Nguồn chuẩn cho công thức, tên biến, đơn vị và trạng thái.
- [liquidity_ratios.md](liquidity_ratios.md) và [cash_flow_analysis.md](cash_flow_analysis.md). Tham chiếu thanh khoản, CFO và FCF.
- [dupont_analysis.md](dupont_analysis.md) và [profitability_ratios.md](profitability_ratios.md). Tham chiếu đòn bẩy, VCSH bình quân và ROE.
- [industry_benchmark.md](industry_benchmark.md). Tệp liên quan đến tập so sánh ngành. Khi tệp chưa có hướng dẫn, áp dụng quy tắc tại mục 7 ở trên và mục benchmark của [financial_formulas.md](financial_formulas.md).
