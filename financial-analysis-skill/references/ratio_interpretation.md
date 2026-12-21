# Hướng dẫn diễn giải chỉ tiêu tài chính (Ratio Interpretation)

**Học phần:** IS61A — Phân tích dữ liệu kinh doanh  
**Phạm vi:** GMD, VSC, TMS, PVT, HAH; ngành vận tải, cảng biển và logistics; giai đoạn 2021–2025.  
**Phiên bản:** 1.0  
**Vai trò:** Chuyển kết quả tính toán đã kiểm tra thành nhận định, giải thích có căn cứ và đề xuất quản trị. Tài liệu này không định nghĩa lại công thức, không thay đổi schema, không tự tạo ngưỡng ngành.

> Công thức và điều kiện tính lấy từ [financial_formulas.md](financial_formulas.md) và tài liệu chuyên sâu tương ứng; tên biến và đơn vị từ [data_dictionary.md](data_dictionary.md); tập so sánh từ [industry_benchmark.md](industry_benchmark.md). Mọi số liệu minh họa SIM_* bên dưới là giả định, không phải BCTC thực tế của năm doanh nghiệp.

## 1. Mục tiêu và quy trình diễn giải

1. **Kiểm tra đầu vào:** xác định doanh nghiệp, kỳ, chỉ tiêu, phạm vi BCTC, đơn vị, nguồn và phương pháp; kiểm tra khóa duy nhất, tình trạng kiểm toán và điều chỉnh hồi tố. Ưu tiên BCTC hợp nhất năm đã kiểm toán; nếu dùng BCTC riêng phải ghi rõ. Không trộn phạm vi trong một công thức.
2. **Đọc kết quả:** chỉ diễn giải định lượng giá trị hữu hạn có `status = ok`. Hiển thị N/A khi phép tính không hợp lệ, nêu lý do. Giữ dấu âm hoặc số 0 hợp lệ; không thay ô trống bằng 0.
3. **So sánh theo thời gian:** dùng năm liền trước và chuỗi 2021–2025 cùng định nghĩa. Không dùng năm gần nhất thay năm bị thiếu; cần dữ liệu 2020 cho YoY 2021 và các số dư bình quân đầu kỳ. Chỉ kết luận xu hướng khi có đủ quan sát; chỉ một lần tăng không chứng minh xu hướng dài hạn.
4. **So sánh ngang:** xác minh benchmark cùng chỉ tiêu, kỳ, phạm vi, phương pháp, đơn vị, nhóm phân khúc và năm gốc nếu áp dụng. Nêu giá trị doanh nghiệp, trung vị, chênh lệch, số quan sát, thành viên thực sự được dùng và giới hạn mẫu.
5. **Giải thích:** phân rã tử/mẫu, liên kết các chỉ tiêu khác, phân tích ngang/dọc, BCTC, thuyết minh và bằng chứng vận hành. Phân biệt kết quả đã quan sát với giả thuyết nguyên nhân.
6. **Tổng hợp:** nêu điểm mạnh, rủi ro, hạn chế, đề xuất có điều kiện và KPI theo dõi. Không bỏ qua kết quả trái chiều; không dùng nhận xét tự động thay cho kiểm tra nguồn.

## 2. Chuẩn trình bày và so sánh

### 2.1. Đơn vị và chiều biến động

| Đơn vị lưu | Hiển thị | Cách diễn giải chênh lệch |
|---|---|---|
| `ratio` | Nhân 100 để hiện % | `(value - reference) * 100` điểm phần trăm (đpt), không gọi là % tăng trưởng |
| `times` | Lần | Chênh lệch số lần |
| `days` | Ngày | Chênh lệch ngày |
| `money` hoặc `VND` | VND, hoặc triệu VND nhất quán theo báo cáo | Chênh lệch tiền cùng đồng tiền và hệ số hiển thị |
| `index` | Điểm chỉ số | Chênh lệch điểm chỉ số, cùng năm gốc |
| `VND/share`, `VND/TEU`, `VND/ton`, `DWT/vessel`, `TEU/vessel` | Đúng đơn vị từng chỉ tiêu | Chênh lệch cùng đơn vị; không trộn đơn vị vận hành |

Ví dụ: ROA từ 8% lên 10% là tăng 2 đpt (giá trị lưu tăng 0,02). Tăng tương đối 25% là phép tính khác và chỉ dùng khi cơ sở phù hợp. DSO từ 60 xuống 50 ngày giảm 10 ngày. Không làm tròn trước khi tính, ghép benchmark hay đánh giá dấu; làm tròn ở lớp hiển thị. Khi số hiển thị trùng nhau nhưng số gốc khác, tăng số chữ số hiển thị hoặc ghi chênh lệch nhỏ; không tạo ngưỡng trọng yếu mặc định.

### 2.2. Trung vị và phân vị mẫu

- Mặc định mẫu cố định include doanh nghiệp mục tiêu nếu đủ điều kiện (inclusive), tối đa 5 mã, `peer_set_id = GROUP_5_LOGISTICS` khi cùng điều kiện; đổi tập thì ghi ID riêng. Gọi là **trung vị mẫu so sánh**, không gọi trung vị toàn ngành khi chưa đủ quần thể niêm yết cùng mã ICB L3.
- Với mẫu cố định thiếu ICB đã xác minh, vẫn có thể tính theo quy tắc khóa ICB tạm trống tại industry_benchmark.md; giữ mã gốc đã xác minh của từng doanh nghiệp, cảnh báo hạn chế. Không tự gán 502060 hay 2770 hoặc suy rộng ra toàn ngành.
- `gap = value - industry_median`, dương là cao hơn về mặt số học, âm là thấp hơn, bằng 0 là bằng trung vị. Dấu gap không phải điểm đánh giá tốt/xấu. Tập dùng số hữu hạn, hợp lệ, chưa làm tròn, không trùng doanh nghiệp, không có dữ liệu mô phỏng trong benchmark thật.

| peer_count | Thống kê hợp lệ | Cách nhận xét |
|---|---|---|
| 0 | Không có median, Q1, Q3, gap | Giữ value hợp lệ và status ok; nêu thiếu mẫu tương đồng |
| 1–2 | Median và gap nếu đủ điều kiện; Q1/Q3 trống | Chỉ mô tả chênh lệch, cảnh báo cỡ mẫu rất nhỏ (<3); nếu chỉ còn chính DN thì median=value, gap=0, không có thông tin đối chiếu DN khác |
| 3–4 | Median, Q1, Q3, gap | Diễn giải vị trí kèm cảnh báo cỡ mẫu nhỏ (<5) |
| >=5 | Median, Q1, Q3, gap | Diễn giải theo vùng phân vị; vẫn lưu ý tính đại diện và phân khúc |

Khi có đủ Q1 và Q3 và peer_count >= 3, áp dụng: value > Q3: trên Q3; median <= value <= Q3: bằng hoặc trên trung vị; Q1 <= value < median: dưới trung vị trong khoảng Q1–median; value < Q1: dưới Q1. Đây là vùng theo ngưỡng phân vị nội suy, không khẳng định chính xác thứ hạng hay tỷ lệ doanh nghiệp thuộc từng vùng khi mẫu nhỏ hoặc trùng giá trị. Không phân vị khi thiếu thống kê. Khi thành viên mẫu thay đổi theo năm, ghi rõ trước khi nhận xét xu hướng của gap.

## 3. Hướng dẫn đọc 63 công thức chuẩn theo nhóm

Bảng dưới phân loại chiều nhận xét thành **cao thường thuận lợi**, **thấp thường thuận lợi** hoặc **phụ thuộc bối cảnh**. Các chiều chỉ là gợi ý điều tra, không phải chuẩn cứng. Không gán điểm tổng hợp hoặc tự kết luận tốt/xấu chỉ vì vượt trung vị. Mã phân khúc/khoản mục có hậu tố phải ánh xạ về mã chuẩn và đúng phạm vi theo tài liệu chuyên sâu, không bỏ hậu tố khi khóa kết quả cần phân biệt bản ghi.

### 3.1. Khả năng sinh lời (7) — [profitability_ratios.md](profitability_ratios.md)

| Mã chỉ tiêu | Chiều đọc thường gặp | Cần kiểm tra trước khi kết luận |
|---|---|---|
| `gross_margin` | Cao | Giá cước, cơ cấu dịch vụ, giá vốn, nhiên liệu, khấu hao khai thác |
| `ebit_margin` | Cao | Chi phí bán hàng/quản lý, thu nhập ngoài hoạt động, phương pháp xác định EBIT |
| `ebitda_margin` | Cao | Khấu hao, tài sản thuê; EBITDA không đồng nghĩa CFO |
| `ROS` | Cao | Chi phí tài chính, thuế, thu nhập bất thường, lợi nhuận toàn DN |
| `ROA` | Cao | LNST và tài sản bình quân; đầu tư mới chưa tạo doanh thu, ATO |
| `ROE` | Cao có điều kiện | LNST toàn DN và VCSH bình quân toàn DN; đòn bẩy, thay đổi vốn, CFO |
| `ROE_PARENT` | Cao có điều kiện | LNST và VCSH thuộc công ty mẹ; không thay thế ROE toàn DN |

Giữ ROA, ROE, ROS âm nếu mẫu số và phạm vi hợp lệ; nếu VCSH không phù hợp hoặc đổi dấu phải áp dụng điều kiện công thức chuyên sâu, không gọi ROE bất thường là hiệu quả cao.

### 3.2. Thanh khoản (4) — [liquidity_ratios.md](liquidity_ratios.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `current_ratio` | Phụ thuộc | Cơ cấu tài sản/nợ ngắn hạn, kỳ hạn và chất lượng phải thu |
| `quick_ratio` | Phụ thuộc | Tài sản ngắn hạn trừ tồn kho, tính thu hồi phải thu; không dùng công thức khác |
| `cash_ratio` | Phụ thuộc | Tiền thực sự sẵn dùng, tiền hạn chế, nợ đến hạn |
| `working_capital` | Phụ thuộc | Quy mô DN, chu kỳ thu/chi, CFO; âm là tín hiệu kiểm tra chứ không tự kết luận mất khả năng thanh toán |

Hệ số dưới 1 có thể báo hiệu áp lực nhưng không chứng minh vỡ nợ; quá cao cũng có thể phản ánh vốn nhàn rỗi. Không tự đặt 1, 1,5 hoặc 2 làm chuẩn bắt buộc toàn ngành.

### 3.3. Hiệu quả hoạt động (5) — [efficiency_ratios.md](efficiency_ratios.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `ATO` | Cao thường thuận lợi | Doanh thu, tài sản bình quân, mua/bán tài sản, mô hình ít/nhiều tài sản |
| `fixed_asset_turnover` | Phụ thuộc | Tuổi tài sản, khấu hao, thuê, công suất, đầu tư chưa khai thác |
| `inventory_turnover` | Cao có điều kiện | Vật tư, nhiên liệu, tồn kho an toàn, gián đoạn cung ứng |
| `receivables_turnover` | Cao có điều kiện | Chính sách tín dụng, thu hồi, nợ quá hạn; proxy doanh thu |
| `payables_turnover` | Phụ thuộc | Thời hạn nhà cung cấp, chiết khấu, áp lực tiền; proxy giá vốn |

### 3.4. Cơ cấu vốn và trả nợ (7) — [solvency_ratios.md](solvency_ratios.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `liabilities_to_assets` | Thấp thường giảm rủi ro | Tổng nợ phải trả, tài sản, cơ cấu kỳ hạn |
| `liabilities_to_equity` | Thấp thường giảm rủi ro | VCSH cuối kỳ, nợ thương mại và nợ vay; không đồng nhất với D/E nợ vay |
| `debt_to_assets` | Thấp thường giảm rủi ro | Nợ chịu lãi, tài sản bảo đảm, đầu tư |
| `debt_to_equity` | Thấp thường giảm rủi ro | Nợ chịu lãi, vốn chủ, chi phí vốn và khả năng tạo tiền |
| `interest_coverage` | Cao | EBIT, lãi vay, dòng tiền; không phát sinh lãi vay không đồng nghĩa vô hạn |
| `net_debt` | Thấp có điều kiện | Quy mô DN, nợ vay và tiền; âm có thể phản ánh tiền lớn hơn nợ vay |
| `net_debt_to_ebitda` | Thấp có điều kiện | EBITDA dương, nợ ròng, kỳ hạn; EBITDA <=0 không diễn giải là trả nợ tốt |

### 3.5. Tăng trưởng (6) — [growth_ratios.md](growth_ratios.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `revenue_growth` | Cao có điều kiện | Giá, sản lượng, tỷ giá, hợp nhất mới, chất lượng doanh thu |
| `net_income_growth` | Cao có điều kiện | LNST tuyệt đối, biên lợi nhuận, lợi nhuận một lần |
| `asset_growth` | Phụ thuộc | CAPEX, mua bán DN, hiệu quả sử dụng tài sản |
| `equity_growth` | Phụ thuộc | LNST giữ lại, cổ tức, phát hành, thay đổi sở hữu |
| `ocf_growth` | Cao có điều kiện | CFO tuyệt đối, thu hồi công nợ, chiếm dụng vốn và tính lặp lại |
| `revenue_cagr` | Cao có điều kiện | Cùng năm gốc/cuối và số khoảng năm; 2021–2025 có 4 khoảng; không đồng nhất CAGR với YoY |

Kỳ trước bằng 0 hoặc âm: không dùng tỷ lệ tăng trưởng thông thường; trình bày giá trị hai kỳ, chênh lệch tuyệt đối nếu đủ dữ liệu và chuyển dấu (lỗ sang lãi hoặc ngược lại). Không suy ra tốc độ khi thiếu kỳ gốc.

### 3.6. Dòng tiền (5) — [cash_flow_analysis.md](cash_flow_analysis.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `ocf_margin` | Cao thường thuận lợi | Dòng tiền kinh doanh so với doanh thu, chu kỳ thu tiền |
| `ocf_to_net_income` | Phụ thuộc | LNST dương đúng phạm vi, chất lượng lợi nhuận, vốn lưu động và khoản phi tiền; >1 không mặc nhiên tốt |
| `ocf_to_debt` | Cao có điều kiện | CFO, nợ vay, lịch đáo hạn; tỷ lệ không phải số năm trả hết nợ chắc chắn |
| `FCF` | Cao có điều kiện | CFO và chi đầu tư; âm vì CAPEX mở rộng không mặc nhiên xấu; kiểm tra nguồn tài trợ |
| `capex_to_revenue` | Phụ thuộc | Đầu tư duy trì/mở rộng, công suất, thời điểm đưa tài sản vào hoạt động |

CFO, CFI, CFF đọc cùng hoạt động, kiểm tra cầu nối tiền đầu/cuối kỳ và biến động tỷ giá thật. Không đồng nhất FCF đơn giản với dòng tiền định giá FCFF/FCFE. Nếu FCF chưa quy đổi được VND, chỉ lưu riêng để đối chiếu đồng tiền gốc, không đưa vào value chuẩn/benchmark VND; xem quy tắc ngoại tệ trong tài liệu chuyên sâu.

### 3.7. Vốn lưu động và CCC (9) — [working_capital.md](working_capital.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `DSO`, `DSO_CREDIT` | Thấp thường thuận lợi | Chính sách bán chịu, tuổi nợ; phân biệt proxy doanh thu và số bán chịu thật |
| `DIO` | Thấp có điều kiện | Tồn kho nhiên liệu, phụ tùng, an toàn khai thác |
| `DPO`, `DPO_CREDIT` | Phụ thuộc | Điều khoản thanh toán, nợ quá hạn, quan hệ nhà cung cấp |
| `CCC`, `CCC_CREDIT` | Thấp thường thuận lợi | DSO + DIO − DPO theo đúng hệ tính, cùng kỳ và phạm vi; CCC âm hợp lệ |
| `receivables_turnover_credit` | Cao có điều kiện | Doanh thu bán chịu thật, phải thu thương mại bình quân |
| `payables_turnover_credit` | Phụ thuộc | Giá trị mua chịu thật, phải trả thương mại bình quân |

Quy ước 365 ngày chỉ cho kỳ đủ năm. Không gộp proxy với CREDIT; nếu các thành phần khác phạm vi BCTC thì không tính CCC tương ứng dù từng thành phần hợp lệ. Không kết luận rút ngắn CCC từ kéo dài DPO là tốt nếu chưa kiểm tra nợ quá hạn và rủi ro cung ứng.

### 3.8. DuPont (2) — [dupont_analysis.md](dupont_analysis.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `EM` | Phụ thuộc | Tài sản bình quân/VCSH bình quân; mức đòn bẩy và sức chịu đựng lãi vay |
| `ROE_DUPONT` | Cao có điều kiện | ROS × ATO × EM cùng phạm vi toàn DN, đối chiếu ROE trực tiếp trên số chưa làm tròn |

Đọc riêng từng cấu phần. Nếu ROE tăng cùng EM nhưng ROS và ATO giảm, dấu hiệu tăng ROE gắn với đòn bẩy; cần kiểm tra nợ, lãi vay và CFO. Nếu cần định lượng đóng góp biến động, dùng đúng phương pháp phân rã tại tài liệu DuPont, ghi thứ tự hoặc quy ước; không cộng ba tỷ lệ thay cho phép nhân.

### 3.9. Thị trường (4) — [market_ratios.md](market_ratios.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `EPS` | Cao có điều kiện | EPS cơ bản công bố, pha loãng và biến động số cổ phiếu, lợi nhuận bất thường |
| `market_cap` | Phụ thuộc | Giá chưa điều chỉnh và số cổ phiếu cùng ngày chốt; quy mô không phải hiệu quả |
| `PE` | Phụ thuộc | EPS > 0, triển vọng tăng trưởng, rủi ro; thấp không tự động là rẻ, không đánh giá P/E âm/bằng 0 khi EPS không dương |
| `PB` | Phụ thuộc | Giá trị sổ sách thuộc cổ đông phù hợp, ROE, chất lượng tài sản và kỳ định giá |

Ghi ngày giá, kỳ EPS/BCTC, ngày công bố; không dùng thông tin công bố sau ngày phân tích nếu yêu cầu đánh giá tại thời điểm đó. Chỉ diễn giải định giá tương đối, không khuyến nghị mua/bán dựa riêng vào hệ số. Không tự tạo EV/EBITDA ngoài danh mục chuẩn. CAPM/hồi quy dùng [regression_guidelines.md](regression_guidelines.md), không mặc định Beta là chỉ tiêu sinh lời hay bằng chứng nhân quả.

### 3.10. Phân tích ngang và dọc (5) — [horizontal_analysis.md](horizontal_analysis.md), [vertical_analysis.md](vertical_analysis.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `horizontal_change` | Phụ thuộc khoản mục | Chênh lệch tuyệt đối cùng đơn vị và hai năm liền nhau |
| `horizontal_growth` | Phụ thuộc khoản mục | Mốc trước dương; không thay bằng năm gần nhất có dữ liệu |
| `trend_index` | Phụ thuộc khoản mục | Năm gốc cố định 2021, giá trị gốc dương, gốc=100; 150 điểm là cao hơn gốc 50% |
| `vertical_is` | Phụ thuộc khoản mục | Tỷ trọng so doanh thu thuần, hiệu quả chi phí và quy ước dấu |
| `vertical_bs` | Phụ thuộc khoản mục | Tỷ trọng trên tổng tài sản cuối kỳ, cấu trúc tài sản/nguồn vốn |

So cùng khoản mục và năm gốc, tránh đếm trùng tổng với thành phần. Với khoản mục có dấu, giữ giá trị âm hoặc tỷ trọng trên 100% đã xác minh và giải thích, không cắt về 0/100%. Đọc tỷ trọng song song mức tuyệt đối; tỷ trọng giảm không nhất thiết giá trị tuyệt đối giảm.

### 3.11. Đặc thù vận tải (9) — [industry_specific_ratios.md](industry_specific_ratios.md)

| Mã chỉ tiêu | Chiều đọc | Cần kiểm tra |
|---|---|---|
| `port_utilization` | Phụ thuộc | Cùng cảng/kỳ/công suất; trên 100% có thể hợp lệ, cần xác minh cơ sở và điểm nghẽn |
| `port_revenue_per_teu` | Phụ thuộc | Doanh thu cảng và TEU thông qua cùng phân khúc, cơ cấu dịch vụ |
| `shipping_revenue_per_teu` | Phụ thuộc | Doanh thu vận tải container và TEU vận chuyển cùng phân khúc, giá cước |
| `revenue_per_ton` | Phụ thuộc | Hàng hóa cùng loại, tuyến và kỳ; không tự quy đổi TEU sang tấn |
| `fuel_cost_ratio` | Thấp có điều kiện | Giá nhiên liệu, tiêu hao, loại tàu, phụ phí, doanh thu mảng |
| `segment_margin` | Cao có điều kiện | Cùng loại lợi nhuận (gộp/hoạt động...), doanh thu nội bộ/ngoài, phương pháp phân bổ |
| `fixed_asset_intensity` | Phụ thuộc | TSCĐ hữu hình cuối kỳ, mô hình thuê/sở hữu, đầu tư, tuổi tài sản toàn DN |
| `fleet_dwt_per_vessel` | Phụ thuộc | Cùng đội tàu, loại tàu, phạm vi thuê/sở hữu và ngày đo |
| `fleet_teu_per_vessel` | Phụ thuộc | Chỉ đúng đội tàu container và ngày chốt; không lấy số tàu toàn đội khác phạm vi |

Chỉ benchmark phân khúc tương đồng. Một DN có nhiều phân khúc hợp lệ phải chọn đại diện hoặc tính lại từ tử/mẫu không chồng lấn theo quy tắc benchmark, không lấy trung bình đơn giản các tỷ lệ. Mỗi DN đóng góp tối đa một quan sát một tập/năm/chỉ tiêu. Không suy ra TMS ít tài sản hoặc GMD/VSC/PVT/HAH có một mô hình duy nhất khi chưa đối chiếu BCTN và thuyết minh năm tương ứng.

## 4. Liên kết chỉ tiêu thay vì đọc riêng lẻ

| Tín hiệu quan sát | Giả thuyết cần kiểm tra (không phải nguyên nhân đã chứng minh) | Bằng chứng cần truy |
|---|---|---|
| Doanh thu tăng nhưng ROS hoặc CFO giảm | Tăng giá vốn, phải thu, tồn kho, chi phí/lợi nhuận bất thường | KQKD, BCLCTT, thuyết minh công nợ, phân tích ngang/dọc |
| ROE tăng nhưng ROA giảm | EM tăng, mua lại cổ phiếu hoặc thay đổi vốn; hiệu quả thực giảm | DuPont, BCTC, giao dịch vốn, nợ vay và lãi vay |
| Current ratio tăng nhưng CFO âm | Tài sản ngắn hạn tăng chủ yếu ở tồn kho hoặc phải thu khó thu | Tuổi nợ, dự phòng, tồn kho, CFO |
| FCF âm nhưng CFO dương | Đầu tư tài sản vượt dòng tiền kinh doanh | CAPEX, dự án, kế hoạch công suất, nguồn vay và kỳ hạn |
| DSO và CCC tăng | Thu hồi chậm hoặc tồn kho kéo dài; xem đóng góp DPO | Hợp đồng, tuổi nợ, tồn kho, điều khoản thanh toán |
| EBIT margin giảm cùng fuel_cost_ratio tăng | Áp lực nhiên liệu hoặc biến động giá cước/cơ cấu | Sản lượng, giá nhiên liệu, phụ phí, hợp đồng và phân khúc |
| ATO thấp cùng fixed_asset_intensity cao | Đầu tư lớn/chưa khai thác đầy đủ hoặc đặc thù tài sản | Tuổi tài sản, thời điểm khai thác, công suất, doanh thu mảng |
| PE/PB thấp hơn mẫu | Khác kỳ vọng thị trường, rủi ro hoặc chất lượng lợi nhuận | EPS, ROE, triển vọng, thời điểm giá, dữ liệu công bố |

Chỉ nâng giả thuyết thành nhận định nguyên nhân khi có bằng chứng thích hợp; nếu chưa có, dùng “có thể”, “cần kiểm tra”, nêu rõ dữ liệu cần bổ sung. Tương quan không chứng minh nhân quả.

## 5. Ví dụ diễn giải có kiểm chứng

### 5.1. Bộ số liệu minh họa SIM_RI_FULL (financial_formulas.md, A.2)

Số liệu giả định tính theo tỷ VND (lớp hiển thị): revenue=1.200; net_income=120; avg_assets=1.500; avg_equity=600; CFO=180; capex=240; total_debt=500; EBITDA=225; cash=150. Kỳ trước revenue=1.000, net_income=100, CFO=150. Không sử dụng các số này làm kết quả của doanh nghiệp thật.

| Chỉ tiêu | Kết quả | Diễn giải đúng |
|---|---:|---|
| ROS | 10% | Mỗi 100 đồng doanh thu tạo 10 đồng LNST |
| ROA | 8% | Mỗi 100 đồng tài sản bình quân tạo 8 đồng LNST |
| ATO, EM, ROE_DUPONT | 0,80 lần; 2,50 lần; 20% | 0,10 × 0,80 × 2,50 = 0,20, khớp ROE trực tiếp 120/600 |
| revenue_growth, net_income_growth, ocf_growth | 20%; 20%; 20% | Ba chỉ tiêu tăng cùng tốc độ; chưa đủ để khẳng định tăng trưởng bền vững |
| ocf_to_net_income | 1,50 lần | CFO lớn hơn LNST; cần kiểm tra yếu tố thời điểm và khoản phi tiền |
| FCF | −60 tỷ VND | CFO 180 không đủ bù CAPEX 240; cần xem nguồn tài trợ và dự án, không tự kết luận hoạt động chính thua lỗ |
| net_debt_to_ebitda | 1,56 lần (hiển thị) | (500 − 150)/225 = 1,555555…; không đồng nghĩa chắc chắn trả hết nợ sau 1,56 năm |

### 5.2. Benchmark giả định (SIM_BENCH_ATO)

Với ATO lần lượt 0,60; 0,70; 0,80; 1,00; 1,20 lần, trung vị 0,80, Q1=0,70, Q3=1,00 và peer_count=5. Giá trị 1,20 cao hơn trung vị 0,40 lần và ở trên Q3. Có thể mô tả hiệu suất doanh thu/tài sản cao hơn mẫu giả định; chưa đủ chứng minh quản lý tốt hơn nếu cơ cấu tài sản và mô hình kinh doanh khác nhau. Nếu chỉ còn hai giá trị 0,60 và 1,00 thì trung vị vẫn 0,80 nhưng Q1/Q3 trống và không nhận xét “nhóm trên Q3”.

### 5.3. Ví dụ Lumen Electronics (dữ liệu mô phỏng đã dùng trong tài liệu gốc)

Doanh thu 2025 tăng 20% nhưng CFO giảm khoảng 90,5% so với 2024. ROS từ 11,1% xuống 10,0%, giảm 1,1 đpt (xem financial_formulas.md, D.2). Đây là tín hiệu tăng trưởng doanh thu không đi kèm tăng trưởng dòng tiền và biên ròng. Cần kiểm tra phải thu, tồn kho, khoản phi tiền và khả năng chuyển lợi nhuận thành tiền; không khẳng định nguyên nhân nếu chưa có dữ liệu đối chiếu.

## 6. Ngoại lệ, cảnh báo và quy tắc trả kết quả

| status | Cách viết trong báo cáo |
|---|---|
| `ok` | Diễn giải số hữu hạn hợp lệ; có thể có warning (ví dụ thiếu benchmark) |
| `missing_input` | N/A — thiếu trường/kỳ bắt buộc; nêu tên trường |
| `zero_denominator` | N/A — mẫu số bằng 0 khi công thức áp dụng |
| `invalid_denominator` | N/A — mẫu số không đạt điều kiện (ví dụ âm) |
| `invalid_input` | N/A — dữ liệu có nhưng sai kiểu, không hữu hạn hoặc không đạt điều kiện công thức |
| `not_comparable` | N/A cho phép tính mà đầu vào khác phạm vi/kỳ/phương pháp hoặc tiền tệ chưa thể chuẩn hóa; xem quy tắc chuyên sâu |
| `not_applicable` | N/A — chỉ tiêu không phù hợp mô hình hoạt động đã xác minh; không đánh đồng với thiếu dữ liệu |

Không biến thành công cụ sửa số liệu nguồn. Không đổi status chỉ vì giá trị thấp, âm hợp lệ, ngoại lai hoặc không có mẫu benchmark. Kết quả riêng hợp lệ nhưng không có tập phù hợp: giữ value và ok, peer_count=0, các thống kê và gap trống, nêu lý do trong warning. Không ghi 0 vào value khi N/A. Điều kiện cụ thể và thứ tự ưu tiên lỗi dùng tài liệu chuyên sâu; nếu có mâu thuẫn, báo nhóm xác minh trước khi kết luận. Không loại ngoại lai hợp lệ tùy tiện để làm đẹp kết quả.

## 7. Mẫu đầu ra cho Skill và báo cáo

Đọc bảng `Ratio_Results` (15 cột) theo đúng thứ tự chuẩn: `company_id, year, industry_icb_l3, metric, value, unit, industry_median, industry_q1, industry_q3, peer_count, peer_set_id, gap, status, warning, source`. Khóa `company_id + year + metric`; benchmark ghép theo khóa và metadata tại industry_benchmark.md. Không bổ sung cột tự ý. Lưu câu diễn giải ở lớp báo cáo (tham chiếu [report_template.md](../assets/report_template.md) nếu có sẵn), không ghi chuỗi nhận xét vào value.

Mỗi nhận định trọng yếu có cấu trúc:

- **Phát hiện:** [DN/kỳ] [chỉ tiêu] đạt [giá trị + đơn vị], [biến động kỳ trước], [trung vị và gap nếu hợp lệ; peer_set_id, peer_count].
- **Ý nghĩa:** giải thích kinh tế theo bản chất chỉ tiêu, đúng phạm vi.
- **Bằng chứng và giả thuyết:** nêu tử/mẫu và chỉ tiêu liên quan, nguồn báo cáo/năm/trang hoặc khóa dữ liệu; tách điều đã xác minh khỏi điều cần kiểm tra.
- **Rủi ro/hạn chế:** tình trạng dữ liệu, thay đổi tập mẫu, mô hình kinh doanh, phương pháp proxy và warning.
- **Đề xuất quản trị:** hành động cụ thể, KPI, mốc theo dõi và đơn vị chịu trách nhiệm; mục tiêu phải có căn cứ hoặc ghi rõ là đề xuất kịch bản, không tự tạo mục tiêu như sự kiện đã được duyệt.

Ví dụ minh họa: “SIM_RI_FULL năm 2025 có FCF −60 tỷ VND, do CFO 180 tỷ thấp hơn CAPEX 240 tỷ theo phép tính; cần xác minh tỷ trọng CAPEX mở rộng, khả năng vay và tiến độ khai thác. Chưa có benchmark phù hợp nên không xếp hạng vị thế. Đề xuất theo dõi FCF và lịch giải ngân dự án theo quý.”

Khi trình bày báo cáo 2021–2025, dùng bảng/biểu đồ cho số liệu cùng đơn vị, biểu đồ đường để đọc xu hướng, cột để đối chiếu mẫu; không nối qua năm thiếu dữ liệu, không sử dụng hai trục gây hiểu sai. Ghi nguồn BCTC/BCTN/thuyết minh, phạm vi và ngày tra cứu. Tổng hợp điểm mạnh, điểm yếu, xu hướng và vị thế; ưu tiên vấn đề có ảnh hưởng kinh tế và bằng chứng, không chọn lọc câu chuyện thuận lợi. Tuân thủ nguyên tắc đạo đức trong [SKILL.md](../SKILL.md) và [ethics.md](ethics.md).

## 8. Ca kiểm thử kỳ vọng cho lớp diễn giải

| Mã | Đầu vào/kịch bản giả định | Kết quả cần đạt |
|---|---|---|
| TC_RI_01 | ROS năm trước=0,08; hiện tại=0,10 | Tăng 2 đpt; không ghi tăng 2% |
| TC_RI_02 | ATO=1,20; median=0,80; Q1=0,70; Q3=1,00; peer_count=5 | +0,40 lần, trên Q3; không khẳng định DN quản trị tốt nhất |
| TC_RI_03 | Mẫu 2 DN, median=0,80, Q1/Q3 trống | Mô tả gap, cảnh báo cỡ mẫu rất nhỏ; không diễn giải phân vị |
| TC_RI_04 | Inclusive chỉ còn DN mục tiêu ATO=0,80 | median=0,80, gap=0, cảnh báo không có thông tin so sánh DN khác |
| TC_RI_05 | ROA=0,08, status=ok, peer_count=0 | Giữ 8%, không tạo median, gap hoặc xếp hạng |
| TC_RI_06 | ROE mẫu số âm, status=invalid_denominator | N/A, nêu vốn chủ không đạt điều kiện; không gọi là sinh lời cao |
| TC_RI_07 | CFO kỳ trước −20, kỳ này +10 (tỷ VND) | Chênh lệch +30, chuyển âm sang dương; tốc độ tăng trưởng N/A theo điều kiện mẫu số |
| TC_RI_08 | DSO/DIO/DPO hợp lệ riêng nhưng khác phạm vi, CCC not_comparable | Giữ thông tin riêng; CCC N/A, không cộng trừ các phạm vi |
| TC_RI_09 | FCF −60 tỷ; CFO 180; CAPEX 240 | Mô tả chênh lệch hợp lệ, không suy ra phá sản hay kinh doanh lỗ |
| TC_RI_10 | port_utilization=1,10 đã xác minh | Hiện 110%, không cắt về 100%; giải thích cần kiểm tra điều kiện công suất |
| TC_RI_11 | Mẫu cố định 5 DN, chưa xác minh đủ ICB | Dùng nhãn trung vị mẫu so sánh, cảnh báo ICB; không gọi toàn ngành |
| TC_RI_12 | Chỉ tiêu riêng từ BCTC riêng hợp lệ, mẫu chỉ có hợp nhất | Giữ status ok; không ghép benchmark không tương đồng |
| TC_RI_13 | Lumen: revenue_growth=0,20, ocf_growth≈−0,90476 | Nêu hai chiều biến động; chỉ đề xuất kiểm tra công nợ, không khẳng định nguyên nhân |
| TC_RI_14 | Có năm 2021 và 2023, thiếu 2022 | Không mô tả YoY 2023 bằng cách dùng 2021; chỉ mô tả khoảng hai năm nếu ghi rõ |
| TC_RI_15 | Dữ liệu SIM_* | Ghi nhãn mô phỏng, không xuất như kết quả DN thực hoặc đưa vào benchmark thật |
| TC_RI_16 | Hai segment_margin có định nghĩa lợi nhuận khác nhau | Giữ kết quả riêng hợp lệ; không so trực tiếp hoặc gộp vào cùng tập |

Đây là các ca thiết kế kiểm thử cho việc sinh báo cáo, chưa phải chứng nhận đã chạy kiểm thử. Khi triển khai scripts/generate_report.py, đối chiếu cả số, đơn vị, warning và nội dung nhận xét; không chỉ so sánh chuỗi văn bản cứng.

## 9. Nguồn tham chiếu và kiểm tra hoàn thiện

- Phân tích dữ liệu TCDN W7+8+9; FinTech AI Session 1; Example Session1 (Lumen Electronics); Data Storytelling — các tài liệu học phần đã được dẫn tại hệ thống references.
- [financial_formulas.md](financial_formulas.md), [data_dictionary.md](data_dictionary.md), [industry_benchmark.md](industry_benchmark.md) và các file nhóm chỉ tiêu nêu ở mục 3.
- BCTC đã kiểm toán, báo cáo thường niên, thuyết minh, công bố vận hành và dữ liệu thị trường công khai của từng DN là nguồn cần đối chiếu khi sử dụng số liệu thực; tài liệu này không tự cung cấp số liệu thực hoặc nguồn chưa xác minh.

Checklist trước khi xuất báo cáo: kiểm tra mã đúng chữ hoa/thường; phạm vi và kỳ; tính hợp lệ; đơn vị; số chưa làm tròn; mẫu so sánh; phân biệt dữ liệu thật/mô phỏng; tách phát hiện/giả thuyết; dẫn nguồn; nêu hạn chế và vấn đề bất lợi; đề xuất có căn cứ.
