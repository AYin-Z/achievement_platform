from __future__ import annotations

from io import BytesIO
from typing import Iterable, Sequence
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

_INVALID_SHEET_NAME = re.compile(r"[\[\]\:\*\?\/\\]")


def _safe_sheet_name(name: str) -> str:
    cleaned = _INVALID_SHEET_NAME.sub("_", name or "Sheet")
    cleaned = cleaned.strip() or "Sheet"
    return cleaned[:31]


def _autosize_columns(worksheet) -> None:
    for column_cells in worksheet.columns:
        values = [cell.value for cell in column_cells if cell.value is not None]
        if not values:
            continue
        max_length = max(len(str(value)) for value in values)
        column_letter = column_cells[0].column_letter
        worksheet.column_dimensions[column_letter].width = min(max_length + 2, 40)


def build_excel_workbook(
    sheets: Sequence[tuple[str, Sequence[str], Iterable[Sequence[object]]]]
) -> BytesIO:
    """Build an in-memory Excel workbook from a list of sheets."""

    workbook = Workbook()
    workbook.remove(workbook.active)

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    center_alignment = Alignment(vertical="center", wrap_text=True)

    for sheet_name, headers, rows in sheets:
        worksheet = workbook.create_sheet(title=_safe_sheet_name(sheet_name))
        worksheet.append(list(headers))

        for row in rows:
            worksheet.append(list(row))

        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_alignment

        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = center_alignment

        worksheet.freeze_panes = "A2"
        _autosize_columns(worksheet)

    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream

