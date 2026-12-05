"""Report generation utilities: CSV, Excel (openpyxl), JSON, and text summaries."""

import csv
import io
import json
from typing import Any

from openpyxl import Workbook


def generate_json_summary(data: dict[str, Any]) -> str:
    """Serialize report data to a formatted JSON string."""
    return json.dumps(data, indent=2, ensure_ascii=False)


def generate_text_summary(data: dict[str, Any]) -> str:
    """Generate a plain-text human-readable report summary."""
    lines: list[str] = []
    lines.append("B2B Lead & Competitor Analysis Report")
    lines.append("=" * 40)
    for key, value in data.items():
        if isinstance(value, list):
            lines.append(f"\n{key}:")
            for item in value:
                lines.append(f"  - {item}")
        elif isinstance(value, dict):
            lines.append(f"\n{key}:")
            for sub_key, sub_value in value.items():
                lines.append(f"  {sub_key}: {sub_value}")
        else:
            lines.append(f"{key}: {value}")
    return "\n".join(lines)


def export_to_csv(rows: list[dict[str, Any]], filename: str) -> str:
    """Export a list of dict rows to a CSV file. Returns the filename."""
    if not rows:
        raise ValueError("No rows to export")

    fieldnames = list(rows[0].keys())
    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return filename


def export_to_excel(sheet_data: dict[str, list[dict[str, Any]]], filename: str) -> str:
    """Export multiple sheets to an Excel file.

    sheet_data maps sheet_name -> list of row dicts.
    Returns the filename.
    """
    wb = Workbook()
    first = True
    for sheet_name, rows in sheet_data.items():
        if first:
            ws = wb.active
            ws.title = sheet_name[:31] or "Sheet1"
            first = False
        else:
            ws = wb.create_sheet(title=sheet_name[:31] or "Sheet")

        if not rows:
            continue

        fieldnames = list(rows[0].keys())
        ws.append(fieldnames)
        for row in rows:
            ws.append([row.get(field) for field in fieldnames])

    wb.save(filename)
    return filename