# Hướng dẫn hồi quy tài chính và CAPM

## 1. Mục tiêu và phạm vi

- Mô hình ưu tiên của IS61A: CAPM cho TMS (Transimex), đối chiếu GMD, VSC, PVT, HAH; kỳ lợi suất tháng 01/2021–12/2025 (tối đa 60 quan sát/doanh nghiệp).
- Ước lượng alpha, beta thị trường, R²; kiểm tra ý nghĩa thống kê và giả định hồi quy; so sánh beta và ước tính chi phí vốn chủ sở hữu.
- Không dùng 5 quan sát năm của Financials để chạy CAPM. Không diễn giải tương quan hay beta là quan hệ nhân quả, hoặc beta là toàn bộ rủi ro của doanh nghiệp.

## 2. Dữ liệu và nguồn

Dùng sheet `Market_Monthly` của `assets/input_template.xlsx`, theo `data_dictionary.md`. Khóa: `company_id + period_month`. Giá tháng 12/2020 là mốc để tính lợi suất tháng 01/2021, không phải quan sát hồi quy riêng.

| Trường | Quy tắc |
|---|---|
| company_id | TMS, GMD, VSC, PVT, HAH |
| period_month | YYYY-MM, không trùng khóa |
| price_date | Ngày giao dịch cuối cùng có giá hợp lệ trong tháng; ghi ngày thực tế |
| adjusted_close | Giá điều chỉnh dương; ghi phương pháp điều chỉnh cổ tức/chia tách |
| stock_return | Lợi suất tháng dạng thập phân; tính lại từ giá liền tháng nếu có |
| market_index_id | VN-Index hoặc chỉ số thị trường đã xác định trước; dùng cùng chỉ số cho cả mẫu |
| market_return | Lợi suất chỉ số theo tháng, cùng kỳ với cổ phiếu |
| risk_free_rate_annual | Lãi suất phi rủi ro năm dạng thập phân, nêu kỳ hạn và quy ước báo giá |
| risk_free_rate | Lãi suất tương ứng một tháng dạng thập phân |
| source | Nguồn và mã tham chiếu; truy vết chi tiết tại Sources |

- Nguồn ưu tiên: dữ liệu công bố của sở giao dịch/đơn vị cung cấp dữ liệu được phép sử dụng; lãi suất tham chiếu trái phiếu Chính phủ Việt Nam kỳ hạn 10 năm (proxy dài hạn, không phải lãi suất tháng quan sát trực tiếp). Ghi nguồn, ngày truy cập, phương pháp trích xuất và đơn vị. Không tự tạo giá, chỉ số hoặc lãi suất.
- Xác định giá cổ phiếu và chỉ số theo cùng cơ sở lợi suất nếu có thể. Nếu cổ phiếu dùng giá điều chỉnh bao gồm cổ tức nhưng VN-Index là chỉ số giá, ghi rõ khác biệt, không gọi cả hai là total return.
- Không sử dụng giá điều chỉnh để tính vốn hóa tại ngày định giá. Giá định giá và giá phục vụ hồi quy là hai mục đích khác nhau.
- Mỗi tháng, giá thị trường và lãi suất phải thống nhất giữa các doanh nghiệp; kiểm tra xung đột nguồn trước khi ghép. Đối với lãi suất tháng, chọn quan sát đã công bố và có thể biết tại đầu kỳ (hoặc cuối tháng trước), ghi ngày nguồn trong Sources; không sử dụng thông tin tương lai.

## 3. Tiền xử lý

1. Sắp xếp theo mã và tháng, kiểm tra trùng, ngày không hợp lệ, giá không dương, đơn vị và tỷ lệ phần trăm. Chuyển 5% thành 0.05, không chia 100 hai lần.
2. Tính lợi suất đơn: `Ri_t = P_t / P_(t-1) - 1`; `Rm_t = I_t / I_(t-1) - 1`. Không phối hợp log return và simple return. Nếu tháng liền trước thiếu, không lấy giá cách hai tháng thay thế cho lợi suất một tháng. Không tự forward-fill giá hoặc lãi suất.
3. Nếu lãi suất năm là lãi suất hiệu dụng, `Rf_t = (1 + Rf_annual)^(1/12) - 1`. Nếu là lãi suất danh nghĩa, chuyển đổi theo quy ước công bố và ghi rõ; không dùng lẫn hai phương pháp. Với lãi suất âm, chỉ sử dụng khi hợp lệ theo quy ước, không tự gán 0.
4. Tạo `stock_excess = stock_return - risk_free_rate` và `market_excess = market_return - risk_free_rate`. Ghép nội (inner join) các tháng có đủ ba tỷ suất; chỉ loại dòng thiếu/không hợp lệ có ghi lý do, không loại ngoại lệ chỉ vì làm beta thay đổi.
5. Mỗi doanh nghiệp cần tối thiểu 36 quan sát tháng hợp lệ (quy ước dự án); ưu tiên 60. Dưới 36: N/A, cảnh báo không đủ mẫu. Nếu biến thị trường không có phương sai hoặc mô hình không đủ hạng, N/A. So sánh các công ty trên tập tháng hợp lệ chung; nếu mẫu chung dưới 36, không xếp hạng trực tiếp beta khác kỳ; có thể báo mô hình riêng với giới hạn.
6. Lưu dữ liệu ước lượng và nhật ký loại dòng, mã doanh nghiệp, ngày bắt đầu/kết thúc, n trước/sau lọc; không ghi đè dữ liệu gốc.

## 4. Mô hình và ước lượng

Mô hình OLS có hệ số chặn:

`Ri_t - Rf_t = alpha_i + beta_i × (Rm_t - Rf_t) + epsilon_i`.

| Thành phần | Ý nghĩa |
|---|---|
| alpha | Phần lợi suất vượt mức theo tháng ngoài mức giải thích của mô hình; không mặc nhiên là kỹ năng đầu tư |
| beta | Độ nhạy lợi suất vượt mức với thị trường; không đơn vị |
| R² | Tỷ lệ biến thiên lợi suất vượt mức được mô hình giải thích trong mẫu |
| epsilon | Phần dư, rủi ro không được nhân tố thị trường giải thích |

Ước lượng riêng cho từng mã bằng Excel ToolPak, Python statsmodels hoặc R; không trộn kết quả khác mẫu. Ước lượng Python đề xuất: `sm.OLS(y, sm.add_constant(x)).fit()`. Kiểm tra cột const, biến phụ thuộc và độc lập đúng thứ tự. Lưu kết quả gốc, phiên bản thư viện, tham số và mã chạy.

Beta lớn hơn 1: độ nhạy thị trường cao hơn 1; 0–1: độ nhạy dương nhỏ hơn 1; beta âm: quan hệ ngược chiều trong mẫu. Beta = 1 không có nghĩa doanh nghiệp không có rủi ro riêng. Alpha âm/dương chỉ là ước lượng, xem CI và p-value. R² thấp không tự động phủ định CAPM; R² cao không chứng minh quan hệ nhân quả.

## 5. Thống kê mô tả và kiểm định

- Thống kê mô tả trước hồi quy: n, mean, standard deviation, min, max (có thể thêm median), đối với Ri, Rm, Rf và hai biến excess; ma trận tương quan; biểu đồ phân tán stock_excess theo market_excess, đường hồi quy và biểu đồ phần dư.
- VIF: với CAPM chỉ có một biến giải thích (không tính const), VIF = 1 theo quy ước; đa cộng tuyến giữa nhiều biến độc lập không phát sinh. Không suy luận đa cộng tuyến từ tương quan giữa y và x. Nếu mở rộng nhiều nhân tố, tính VIF từng biến, xem ngưỡng đã quy định trước (ví dụ 5 để cảnh báo).
- Kiểm định t alpha = 0 và beta = 0; báo hệ số, SE, t-stat, p-value hai phía, CI 95%. Có thể kiểm định beta = 1 nếu cần so với thị trường. Báo F-test chung và p-value, R², R² hiệu chỉnh và n.
- Kiểm định phương sai sai số thay đổi Breusch–Pagan (H0: phương sai không đổi); kiểm định tự tương quan Breusch–Godfrey lag 1 (H0: không tự tương quan đến bậc đã chọn). Có thể bổ sung Ljung–Box hoặc kiểm định phân phối phần dư, ghi rõ phương pháp và giới hạn cỡ mẫu. Durbin–Watson chỉ là thông tin bổ sung.
- Mức ý nghĩa dự án 5%; p < 0.05 bác bỏ H0; p ≥ 0.05 không đủ bằng chứng bác bỏ, không chứng minh H0 đúng. Không chọn lại kỳ, ngưỡng hoặc kiểm định để đạt p mong muốn.
- Báo OLS gốc. Nếu phát hiện phương sai thay đổi, báo thêm sai số chuẩn HC3; nếu tự tương quan hoặc có cả hai, dùng HAC/Newey–West với maxlags xác định trước, ví dụ 3 tháng và ghi rõ. Báo rõ loại covariance, p-value và CI tương ứng; không pha trộn SE của các phương pháp. Nếu kiểm định không thực hiện được, N/A và lý do, không ghi p = 0.

## 6. So sánh beta và tính chi phí vốn chủ sở hữu

So sánh beta TMS với GMD, VSC, PVT, HAH dựa trên cùng kỳ và chỉ số. Báo CI 95%, n, R²; trung vị 5 DN nếu gồm TMS, hoặc trung vị 4 DN đối chiếu nếu loại TMS: đặt tên đúng, không gọi là toàn ngành. Thứ tự điểm beta không đồng nghĩa chênh lệch có ý nghĩa thống kê.

CAPM chi phí vốn theo năm: `Ke = Rf_annual + beta × ERP_annual`, với `ERP_annual = E(Rm)_annual - Rf_annual` nếu hai đầu vào cùng cơ sở năm. Dùng Rf tại ngày định giá và kỳ hạn/đơn vị thống nhất; ghi giả định ERP, nguồn, ngày tham chiếu. Nếu dùng ERP lịch sử từ mẫu tháng, có thể ước tính `ERP_annual = 12 × mean(market_excess)` (quy ước số học, công bố rõ đây là ước lượng lịch sử, không phải dự báo chắc chắn). Không nhân beta với 12; không nhân alpha với 12 rồi coi là lợi suất hiệu dụng. Không tự động dùng alpha trong Ke. Nếu thiếu ERP hoặc Rf hợp lệ, Ke = N/A; không tự thay bằng tỷ lệ ngành.

Ví dụ GIẢ ĐỊNH: beta = 1.20; Rf năm = 4%; E(Rm) năm = 10%; ERP = 6%; Ke = 4% + 1.20 × 6% = 11.2%. Ví dụ này không phải kết quả TMS hay các doanh nghiệp đối chiếu.

## 7. Kết quả và hồ sơ tái lập

Xuất riêng kết quả hồi quy, không thêm vào 63 mã chỉ tiêu chuẩn của Formula_Index hoặc tự thay cấu trúc Ratio_Results. Tên bảng đề xuất cho giai đoạn scripts/assets:

| Bảng | Trường tối thiểu |
|---|---|
| CAPM_Input | company_id, period_month, stock_return, market_return, risk_free_rate, stock_excess, market_excess, source |
| CAPM_Descriptive | company_id, variable, n, mean, std, min, max |
| CAPM_Correlation | company_id, variable_1, variable_2, correlation, n |
| CAPM_Regression | company_id, term, coefficient, std_error, t_stat, p_value, ci_low, ci_high, covariance, r_squared, adj_r_squared, n_obs, start_month, end_month, status, warning |
| CAPM_Diagnostics | company_id, test, statistic, p_value, lag, null_hypothesis, conclusion, status |
| CAPM_Comparison | company_id, beta, ci_low, ci_high, n_obs, peer_set_id, sample_start, sample_end, r_squared, status |
| CAPM_Cost_of_Equity | company_id, beta, risk_free_rate_annual, equity_risk_premium_annual, cost_of_equity, valuation_date, source, status, warning |

Thêm F-stat, F-p-value, VIF và cấu hình mô hình vào hồ sơ gốc/metadata. Giá trị tỷ lệ lưu dạng thập phân, trình bày %; beta và R² ghi riêng, không định dạng beta thành %. Bảng N/A giữ ô trống giá trị và lý do theo quy ước đầu ra, không gán 0. Báo cáo gồm hình/bảng nguồn, diễn giải thống kê và kinh tế, cảnh báo sai lệch mẫu, sự kiện thị trường, cách đo lường, giả định và giới hạn dự báo. Lưu mã, môi trường, dữ liệu đầu vào, dữ liệu ước lượng, kết quả gốc, nguồn và nhật ký bằng tên/version rõ ràng; không công bố dữ liệu không có quyền chia sẻ.

## 8. Phương án mở rộng hồi quy nhân tố/panel

Không phải mô hình chính của bài. Chỉ triển khai khi có câu hỏi nghiên cứu, giả thuyết, biến, định nghĩa và dữ liệu phù hợp. Giữ ngưỡng dự án tối thiểu 30 quan sát hợp lệ, kiểm tra bậc tự do và cấu trúc panel; mẫu 5 DN × 5 năm chỉ có tối đa 25 quan sát, không đạt ngưỡng này. Không gộp năm và tháng. Với mô hình nhiều biến, kiểm tra tương quan, VIF, nội sinh, hiệu ứng doanh nghiệp/thời gian, phương sai sai số và tự tương quan; lựa chọn covariance phù hợp số cụm, báo hạn chế nếu ít cụm. Không kết luận nhân quả nếu không có thiết kế nhận dạng.

## 9. Checklist kiểm thử và nghiệm thu

- [ ] Tính Ri, Rm, Rf và excess với số mô phỏng có kết quả kỳ vọng độc lập.
- [ ] Ghép đúng tháng, loại giá mốc 12/2020 khỏi hồi quy; chặn trùng khóa và lợi suất vượt khoảng trống.
- [ ] Kiểm tra dữ liệu % và thập phân, thiếu giá/nguồn/lãi suất, phương sai market_excess bằng 0.
- [ ] Kiểm tra 35/36/60 quan sát và mẫu chung không đủ; beta = 0, beta âm, beta = 1, beta > 1 với dữ liệu mô phỏng.
- [ ] So sánh hệ số, R², n và SE OLS với Excel/R/Python trên cùng bộ dữ liệu; kiểm thử covariance và chẩn đoán.
- [ ] Kiểm tra Ke ví dụ 11.2%, thiếu ERP/Rf, đầu vào khác đơn vị, và tránh annualize beta.
- [ ] Xác minh nguồn, không có kết quả mô phỏng bị gắn nhãn thực tế; lưu bản gốc và báo giới hạn.

## 10. Tài liệu nội bộ liên quan

- [data_dictionary.md](data_dictionary.md), [financial_formulas.md](financial_formulas.md), [market_ratios.md](market_ratios.md), [industry_benchmark.md](industry_benchmark.md), [ethics.md](ethics.md).
- Tài liệu học phần IS61A và hướng dẫn hồi quy kinh tế lượng của giảng viên; đối chiếu tài liệu thư viện được sử dụng tại thời điểm viết script.

Trạng thái: đặc tả phương pháp và tiêu chí nghiệm thu; không phải kết quả hồi quy thực tế, không xác nhận scripts đã chạy.
