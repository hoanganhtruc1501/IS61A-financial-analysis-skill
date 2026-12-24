# IS61A — Financial Analysis Skill

Bộ **AI Skill kết hợp pipeline Python** phân tích dữ liệu tài chính doanh nghiệp giai đoạn **2021–2025** (năm `2020` và mốc giá `2020-12` hỗ trợ số dư đầu kỳ / YoY / lợi suất đầu kỳ), phục vụ học phần **IS61A**.

- **Doanh nghiệp mục tiêu:** Công ty cổ phần Transimex (`TMS`)
- **Mẫu so sánh cố định:** `GMD`, `VSC`, `TMS`, `PVT`, `HAH` (*trung vị mẫu so sánh — không gọi là trung vị toàn ngành*)
- **Cấu trúc chuẩn:** 9 sheet Excel, 74 cột `Financials`, 63 mã tài chính trong `Formula_Index` (kết quả CAPM nằm trong bảng riêng)

---

## Cấu trúc thư mục

```text
IS61A-financial-analysis-skill/
├── README.md
├── CHANGELOG.md
├── requirements.txt
├── financial-analysis-skill/
│   ├── SKILL.md                        # Hướng dẫn vận hành AI Skill
│   ├── assets/
│   │   ├── input_template.xlsx         # Workbook mẫu chuẩn 9 sheet
│   │   ├── report_template.md          # Mẫu báo cáo Markdown có placeholder {{...}}
│   │   └── README.md                   # Hướng dẫn nhập liệu & validator
│   ├── references/                     # 18 tài liệu từ điển, công thức, diễn giải, đạo đức
│   └── scripts/
│       ├── validate_data.py            # Kiểm tra schema, chuẩn hóa unit (1 lần), tie-out
│       ├── financial_ratios.py         # Tính chỉ tiêu tài chính chuẩn & vận tải
│       ├── cash_flow_analysis.py       # 5 chỉ tiêu dòng tiền & đối chiếu LCTT
│       ├── dupont_analysis.py          # DuPont 3 nhân tố & phân rã thay thế liên hoàn
│       ├── horizontal_analysis.py      # Phân tích chiều ngang & chỉ số xu hướng
│       ├── vertical_analysis.py        # Phân tích chiều dọc (common-size)
│       ├── industry_benchmark.py       # Benchmark trung vị / tứ phân vị mẫu so sánh
│       ├── capm_analysis.py            # Hồi quy CAPM, kiểm định & chi phí vốn Ke
│       ├── generate_report.py          # Render báo cáo Markdown từ report_template.md
│       └── run_analysis.py             # Bộ điều phối pipeline đầu-cuối (CLI)
└── tests/
    ├── sample_data.xlsx                # Dữ liệu mô phỏng kiểm thử
    ├── expected_results.xlsx           # Kết quả kỳ vọng đối chiếu
    ├── test_validate_data.py           # Kiểm thử validator
    ├── test_formulas.py                # Kiểm thử công thức & 58 chỉ tiêu
    ├── test_advanced_analysis.py       # Kiểm thử ngang/dọc/benchmark/CAPM
    ├── test_capm.py                    # CAPM với dữ liệu mô phỏng độc lập
    ├── test_integration.py             # Đối chiếu 63 mã sau khi xuất Excel
    └── test_integration_pipeline.py    # Kiểm thử tích hợp đầu-cuối
```

---

## Cài đặt môi trường

Khuyến nghị **Python 3.10–3.12** (đảm bảo tương thích `numpy<2` và `statsmodels<0.15`):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## Hướng dẫn sử dụng

Chạy từ thư mục gốc repository:

### 1. Kiểm tra file mẫu hoặc dữ liệu đầu vào
```bash
python financial-analysis-skill/scripts/validate_data.py financial-analysis-skill/assets/input_template.xlsx --mode template
python financial-analysis-skill/scripts/validate_data.py <input.xlsx> --mode data --log-out outputs/validation_log.csv
```

### 2. Chạy pipeline phân tích đầu-cuối
```bash
python financial-analysis-skill/scripts/run_analysis.py <input.xlsx> --output-dir outputs/analysis_run --target-company TMS
```
*Lưu ý chế độ dữ liệu:* `--data-mode auto` (mặc định) tự nhận diện dữ liệu mô phỏng kể cả khi dùng mã cổ phiếu thật; `--data-mode real` sẽ từ chối và dừng với mã thoát `1` nếu phát hiện dấu hiệu mô phỏng/giả lập (`failed_simulated_in_real_mode`); dùng `--data-mode simulated` khi chạy workbook kiểm thử/demo.

Chạy bộ dữ liệu mô phỏng có 9 sheet và 74 cột trong `Financials`. Chọn SIM_B để đối chiếu cả 63 mã năm 2025 với `tests/expected_results.xlsx`.

```bash
python financial-analysis-skill/scripts/run_analysis.py tests/sample_data.xlsx --output-dir outputs/acceptance --target-company SIM_B --peers SIM_A,SIM_B --data-mode simulated
```

Xem [ma trận kiểm thử](tests/test_cases.md), [báo cáo](tests/test_report.md) và [nhật ký](tests/test_log.txt). Dữ liệu mô phỏng chỉ phục vụ kiểm thử.

Đầu ra trong `--output-dir`:
- `analysis_results.xlsx`: 9 sheet chuẩn + sheet tổng hợp (`Cash_Flow_Summary`, `DuPont_Summary`, `DuPont_Decomposition`, `Vertical_Composition`, `Validation_Log`, `Run_Metadata`) + các sheet `CAPM_*` (nếu có dữ liệu thị trường).
- `analysis_report.md`: Báo cáo phân tích tài chính theo `assets/report_template.md` kèm phụ lục đối chiếu `Ratio_Results`.
- `validation_log.csv`: Nhật ký lỗi chặn (`ERROR`) và cảnh báo (`WARNING`).
- `run_metadata.json`: Cấu hình chạy, commit SHA, SHA-256 workbook nguồn và thống kê kết quả.

### 3. Chạy kiểm thử tự động
```bash
python -m compileall financial-analysis-skill/scripts
python -m pytest tests/ --collect-only -q
python -m pytest tests/ -v
python tests/test_formulas.py
python -m unittest tests.test_validate_data -v
```

---

## Phân công nhóm (IS61A)

- **Lượng:** `assets/` (`input_template.xlsx`, `report_template.md`, `assets/README.md`) và `validate_data.py`.
- **Công:** `financial_ratios.py`, `cash_flow_analysis.py`, `dupont_analysis.py`.
- **Trung:** `horizontal_analysis.py`, `vertical_analysis.py`, `industry_benchmark.py`, `capm_analysis.py`.
- **Huy:** Kiểm thử độc lập (`tests/`).
- **Nhóm trưởng / Tích hợp:** `run_analysis.py`, `generate_report.py`, `SKILL.md`, `README.md`, `CHANGELOG.md`, `tests/test_integration_pipeline.py`.

---

## Nguyên tắc dữ liệu & đạo đức

- Không thay dữ liệu thiếu bằng `0`; giữ `N/A` kèm 7 mã `status` chuẩn.
- Không đưa dữ liệu mô phỏng (`SIM_*`) vào phân tích/benchmark thực tế (mặc định pipeline tự lọc tách `SIM_*`).
- Không ghi đè workbook Excel nguồn.
- Không gọi trung vị mẫu 5 doanh nghiệp là trung vị toàn ngành.
- Xem thêm tại [financial-analysis-skill/references/ethics.md](financial-analysis-skill/references/ethics.md).
