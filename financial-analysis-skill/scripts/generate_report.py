"""Khung đầu ra báo cáo Markdown; tích hợp với run_analysis.py sau khi thống nhất schema."""
from pathlib import Path
from typing import Iterable, Mapping

COLUMNS = ("year", "metric", "value", "unit", "industry_median", "peer_count", "gap", "source")

def generate_report(rows: Iterable[Mapping], output: str | Path) -> Path:
    """Ghi bảng kết quả đã kiểm chứng; không tự tính hay suy đoán số liệu."""
    def cell(value):
        return "N/A" if value is None else str(value).replace("|", r"\|").replace("\n", " ")
    lines = ["# Kết quả phân tích tài chính", "", "| " + " | ".join(COLUMNS) + " |",
             "| " + " | ".join(["---"] * len(COLUMNS)) + " |"]
    lines += ["| " + " | ".join(cell(row.get(k)) for k in COLUMNS) + " |" for row in rows]
    path = Path(output)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
