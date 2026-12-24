# Changelog

Tất cả các thay đổi đáng chú ý của dự án **IS61A — Financial Analysis Skill** được ghi nhận tại đây.

## [1.0.0] - 2026-12-24 (branch: `work/integration-skill`)

### Added
- Triển khai hoàn chỉnh `financial-analysis-skill/scripts/run_analysis.py`:
  - Điều phối quy trình đầu-cuối: kiểm tra dữ liệu bằng `validate_data.py`, tách lỗi chặn/cảnh báo, lọc tách bản ghi mô phỏng (`SIM_*`) trong chế độ thực tế, gọi lần lượt `financial_ratios.py`, `cash_flow_analysis.py`, `dupont_analysis.py`, `horizontal_analysis.py`, `vertical_analysis.py`, `industry_benchmark.py`, và `capm_analysis.py` (xuất sheet riêng).
  - Ngăn nhân đôi hệ số `unit` (`apply_unit_multiplier=False` sau `validate_workbook()`), kiểm tra không trùng khóa `(company_id, year, metric)`, bảo vệ file nguồn không bị ghi đè.
  - Xuất `analysis_results.xlsx`, `analysis_report.md`, `validation_log.csv` và `run_metadata.json` (kèm SHA-256 workbook nguồn và git commit SHA).
- Hoàn thiện `financial-analysis-skill/scripts/generate_report.py`:
  - Giữ tương thích ngược hàm `generate_report(rows, output)`.
  - Bổ sung `generate_full_report(...)` và CLI độc lập để render `assets/report_template.md` không còn placeholder `{{...}}`, trình bày `N/A` + `status` khi thiếu dữ liệu, áp dụng cấu trúc `WHAT -> WHY -> SO WHAT -> WHAT NEXT`, kèm phụ lục đối chiếu đầy đủ `Ratio_Results`.
- Bổ sung bộ kiểm thử tích hợp `tests/test_integration_pipeline.py` (luồng đầy đủ, thiếu dữ liệu có điều kiện, workbook lỗi, bất biến file nguồn, tách `SIM_*`, tính nhất quán chạy lại).

### Changed
- Cập nhật `financial-analysis-skill/SKILL.md`: hoàn thiện YAML frontmatter, yêu cầu đầu vào, lệnh thực thi đã kiểm chứng, bản đồ `references/`, quy tắc hỏi lại người dùng, xử lý lỗi/thiếu dữ liệu, đạo đức và checklist tự kiểm tra.
- Cập nhật `README.md` tại thư mục gốc repository với kiến trúc, hướng dẫn cài đặt Python 3.10–3.12, cách chạy CLI và kiểm thử.
- Không chỉnh sửa schema Excel, công thức tài chính hay mã nguồn của các thành viên khác.

## [0.2.0] - 2026-12 (commit `fc75c28`, `f096459` trên `main`)

### Fixed & Updated
- Sửa khóa chỉ tiêu vận tải ổn định và cú pháp kiểm thử phân tích nâng cao (`fc75c28`, `f096459`).
- Hoàn thiện các module chuyên đề bởi các thành viên: `validate_data.py`, `financial_ratios.py`, `cash_flow_analysis.py`, `dupont_analysis.py`, `horizontal_analysis.py`, `vertical_analysis.py`, `industry_benchmark.py`, `capm_analysis.py`.
- Chuẩn hóa `assets/README.md` (cờ `--log-out` và hướng dẫn từ gốc repo).

## [0.1.0] - Khởi tạo

### Added
- Cấu trúc dự án IS61A, `assets/input_template.xlsx` (9 sheet, 74 cột `Financials`, 63 mã `Formula_Index`), `assets/report_template.md`, 18 tài liệu `references/`, `requirements.txt` và các bộ test nền.
