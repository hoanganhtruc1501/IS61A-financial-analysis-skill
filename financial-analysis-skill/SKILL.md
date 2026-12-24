---
name: financial-analysis-skill
description: Phân tích dữ liệu tài chính doanh nghiệp giai đoạn 2021–2025 (mẫu ngành vận tải, cảng biển và logistics IS61A: GMD, VSC, TMS, PVT, HAH), kiểm tra dữ liệu đầu vào Excel chuẩn 9 sheet, tính 63 chỉ tiêu tài chính, dòng tiền, DuPont, chiều ngang/dọc, so sánh trung vị mẫu và hồi quy CAPM tách riêng.
---

# Financial Analysis Skill — IS61A

## 1. Vai trò và điều kiện kích hoạt
- **Vai trò:** Chuyên viên phân tích dữ liệu tài chính doanh nghiệp theo chuẩn học phần IS61A.
- **Kích hoạt khi:** Người dùng yêu cầu kiểm tra workbook BCTC chuẩn, tính chỉ tiêu tài chính, phân tích DuPont / dòng tiền / chiều ngang / chiều dọc, so sánh trung vị mẫu doanh nghiệp cùng nhóm, ước lượng CAPM hoặc sinh báo cáo phân tích tài chính 2021–2025 (mặc định mục tiêu: `TMS`, mẫu so sánh: `GMD`, `VSC`, `TMS`, `PVT`, `HAH`).
- **Không tự động bịa số liệu:** Chỉ chạy và diễn giải trên workbook thực tế đã kiểm tra hoặc dữ liệu mô phỏng (`SIM_*`) khi người dùng yêu cầu kiểm thử rõ ràng.

## 2. Yêu cầu dữ liệu đầu vào
- File Excel `.xlsx` tuân thủ mẫu [assets/input_template.xlsx](assets/input_template.xlsx) (9 sheet):
  - `Financials`: 74 cột chuẩn (`company_id + year`), gồm năm hỗ trợ `2020` (đầu kỳ / YoY 2021) và giai đoạn phân tích `2021–2025`.
  - `Market_Monthly`: 10 cột chuẩn (`company_id + period_month`), chuỗi `2020-12` (mốc giá) → `2025-12` phục vụ CAPM.
  - `Transport_Operations`: 20 cột chuẩn (`company_id + year + segment_id`).
  - `Sources`: 10 cột truy vết nguồn chi tiết từng trường.
  - `Ratio_Results` (15 cột) & `Industry_Benchmark` (12 cột): bảng đầu ra do script xuất, không nhập tay.
  - `Source`, `Field_Dictionary`, `Formula_Index` (63 mã chuẩn).
- **Quy ước tiền tệ & đơn vị:** Hệ số `unit` (`1`, `1000`, `1000000`, `1000000000`) chỉ nhân **1 lần** trong `validate_data.py`; không nhân `unit` cho `stock_price`, `shares_outstanding`, `weighted_average_shares`, `eps`. Tỷ lệ lưu dạng số thập phân (`0.12` = `12%`).

## 3. Quy trình thực thi các script theo thứ tự
Mọi lệnh chạy từ thư mục gốc repository `IS61A-financial-analysis-skill`:

1. **Kiểm tra dữ liệu đầu vào (không sửa file nguồn):**
   ```bash
   python financial-analysis-skill/scripts/validate_data.py <input.xlsx> --mode data --log-out outputs/validation_log.csv
   ```
   *(Với template rỗng dùng `--mode template`.)*
2. **Chạy toàn bộ pipeline phân tích (chỉ tiêu + dòng tiền + DuPont + ngang/dọc + benchmark + CAPM + báo cáo):**
   ```bash
   python financial-analysis-skill/scripts/run_analysis.py <input.xlsx> --output-dir outputs/analysis_run --target-company TMS
   ```
   *Tùy chọn phổ biến:* `--peers GMD,VSC,TMS,PVT,HAH`, `--years 2021-2025`, `--base-year 2021`, `--display-unit "triệu VND"`, `--data-mode auto|real|simulated` *(mặc định `auto` tự phát hiện dấu hiệu mô phỏng ngay cả khi dùng mã cổ phiếu thật; `--data-mode real` sẽ **dừng và trả mã thoát `1`** nếu phát hiện workbook mô phỏng/giả lập)*, `--skip-capm`, `--rf-annual <dec>`, `--erp-annual <dec>`, `--valuation-date YYYY-MM-DD`, `--allow-simulated` *(chỉ dùng cho workbook kiểm thử `SIM_*`)*.
   *Lưu ý:* Pipeline kiểm tra sự tồn tại của `--target-company` trước khi tính toán; nếu không có trong dữ liệu đầu vào hợp lệ sẽ dừng với mã thoát `1` (`failed_target_not_found`).
3. **Sinh lại báo cáo Markdown độc lập từ workbook kết quả (không làm mất CAPM / Validation_Log / Metadata):**
   ```bash
   python financial-analysis-skill/scripts/generate_report.py outputs/analysis_run/analysis_results.xlsx --output outputs/analysis_run/analysis_report.md
   ```
   *(Tùy chọn `--metadata outputs/analysis_run/run_metadata.json` vẫn được hỗ trợ.)*

**Thứ tự gọi module nội bộ trong `run_analysis.py`:**
`validate_data.py` → `financial_ratios.py` → `cash_flow_analysis.py` → `dupont_analysis.py` → `horizontal_analysis.py` & `vertical_analysis.py` → `industry_benchmark.py` → `capm_analysis.py` (nếu đủ dữ liệu `Market_Monthly`, xuất sheet riêng) → `generate_report.py`.

## 4. Bản đồ tra cứu `references/`
Đọc đúng file cần dùng, không sao chép toàn bộ nội dung vào báo cáo:
- Schema, đơn vị, 7 mã `status`: `references/data_dictionary.md`.
- Công thức & trường hợp biên: `references/financial_formulas.md` (và file chuyên đề tương ứng: `profitability_ratios.md`, `liquidity_ratios.md`, `efficiency_ratios.md`, `solvency_ratios.md`, `growth_ratios.md`, `cash_flow_analysis.md`, `working_capital.md`, `market_ratios.md`, `industry_specific_ratios.md`, `dupont_analysis.md`, `horizontal_analysis.md`, `vertical_analysis.md`).
- So sánh trung vị & tứ phân vị: `references/industry_benchmark.md`.
- Hồi quy CAPM & kiểm định: `references/regression_guidelines.md`.
- Diễn giải `WHAT -> WHY -> SO WHAT -> WHAT NEXT`: `references/ratio_interpretation.md`.
- Nguyên tắc đạo đức & bảo mật: `references/ethics.md`.

## 5. Khi nào bắt buộc hỏi lại người dùng
- Chưa xác minh được mã phân ngành `industry_icb_l3` (ví dụ `502060` vs `2770`).
- Có dữ liệu ngoại tệ hợp lệ (khác `VND`) nhưng chưa cung cấp tỷ giá quy đổi có nguồn.
- Có xung đột phạm vi BCTC (`consolidated` vs `separate`) hoặc bản ghi trùng khóa chưa xử lý.
- Người dùng yêu cầu sửa công thức, đổi schema Excel, thêm cột/trường mới (như `shares_date`, `inventory_applicable`) hoặc trộn dữ liệu mô phỏng `SIM_*` với dữ liệu thật.

## 6. Xử lý lỗi, dữ liệu thiếu và dữ liệu mô phỏng
- **Lỗi chặn (`ERROR`):** Pipeline dừng với mã thoát `1`, xuất `validation_log.csv` và `run_metadata.json`, không xuất báo cáo giả.
- **Ô trống / không tính được:** Hiển thị `N/A` kèm đúng 1 trong 7 mã chuẩn: `ok`, `missing_input`, `zero_denominator`, `invalid_denominator`, `invalid_input`, `not_comparable`, `not_applicable`. Tuyệt đối không thay thiếu bằng `0`.
- **Dữ liệu mô phỏng (`SIM_*`):** Mặc định bị lọc tách ở chế độ thực tế; chỉ chạy khi truyền `--allow-simulated`, và báo cáo bắt buộc gắn nhãn cảnh báo dữ liệu mô phỏng. Không bao giờ đưa `SIM_*` vào benchmark thật.

## 7. Nguyên tắc nguồn, đạo đức và giới hạn
- Không tự tạo số liệu, nguồn, mã ICB hay benchmark; không giấu kết quả bất lợi.
- Khi chỉ so sánh 5 doanh nghiệp (`GMD`, `VSC`, `TMS`, `PVT`, `HAH`), bắt buộc gọi là **trung vị mẫu so sánh**, không gọi là **trung vị toàn ngành**.
- Tương quan không đồng nghĩa nhân quả; kết quả CAPM nằm ở bảng riêng, không đưa vào 63 mã chỉ tiêu chuẩn.
- Không đưa dữ liệu cá nhân, tài khoản/API key hoặc thông tin nội bộ chưa công bố vào repository hay AI.

## 8. Định dạng đầu ra chuẩn
`run_analysis.py` xuất vào `--output-dir`:
- `analysis_results.xlsx`: 9 sheet chuẩn (`Financials`, `Source`, `Market_Monthly`, `Transport_Operations`, `Sources`, `Ratio_Results`, `Industry_Benchmark`, `Field_Dictionary`, `Formula_Index`) + sheet tổng hợp (`Cash_Flow_Summary`, `DuPont_Summary`, `DuPont_Decomposition`, `Vertical_Composition`, `Validation_Log`, `Run_Metadata`) + các sheet `CAPM_*` riêng (nếu chạy CAPM).
- `analysis_report.md`: báo cáo render từ [assets/report_template.md](assets/report_template.md) kèm phụ lục đối chiếu đầy đủ `Ratio_Results`.
- `validation_log.csv`: nhật ký `ERROR`/`WARNING`.
- `run_metadata.json`: cấu hình, commit SHA, SHA-256 file nguồn, thống kê dòng và trạng thái từng bước.

## 9. Quy trình tự kiểm tra trước khi bàn giao
1. Xác nhận file Excel nguồn không bị sửa đổi (đối chiếu SHA-256).
2. Xác nhận `Ratio_Results` không trùng khóa `(company_id, year, metric)` và đủ 15 cột chuẩn.
3. Xác nhận báo cáo Markdown không còn placeholder `{{...}}` chưa thay thế.
4. Xác nhận mọi số liệu trong báo cáo khớp với `Ratio_Results` và không có `SIM_*` lẫn trong benchmark thật.
5. Chạy bộ kiểm thử: `python -m compileall financial-analysis-skill/scripts`, `python -m pytest tests/ -v`, `python tests/test_formulas.py`.
