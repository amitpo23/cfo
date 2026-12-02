"""P&L Excel built from the get_pnl answer (period_payload) — one source.

The workbook carries exactly the books figures Moshko's get_pnl and the /pnl
screen show, for the same quarter-snapped window: one row per bucket and a
total row. A figure period_payload does not know is written as 'חסר' (with its
reason), never 0, and a total over a range with a missing bucket stays 'חסר'.
Tax is not computed, so there is no tax figure — only 'מס לא חושב'.
"""
from __future__ import annotations

import io

MISSING_HE = "חסר"
TAX_NOT_COMPUTED_HE = "מס לא חושב"
_KEYS = ("revenue", "costs", "net")
_HEADERS = ["תקופה", "מתאריך", "עד תאריך", "הכנסות", "הוצאות", "רווח לפני מס", "הערה"]


def _cells(books: dict) -> tuple[list, str | None]:
    values, reasons = [], []
    for key in _KEYS:
        figure = (books or {}).get(key) or {}
        amount = figure.get("amount")
        values.append(MISSING_HE if amount is None else amount)
        if amount is None and figure.get("missing_label"):
            reasons.append(figure["missing_label"])
    return values, (reasons[0] if reasons else None)


def export_pnl_payload_excel(pnl: dict, *, title: str = "דוח רווח והפסד") -> bytes:
    """Write a get_pnl result (moshko_analysis_tools.get_pnl) to xlsx bytes."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        raise ValueError("openpyxl required for Excel export")

    period = pnl["period"]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "רווח והפסד"
    ws.sheet_view.rightToLeft = True
    currency_format = '₪#,##0.00'
    subtotal_fill = PatternFill(start_color='D9E2F3', end_color='D9E2F3', fill_type='solid')

    ws.append([title])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"לתקופה {period['start']} עד {period['end']}"])
    ws.append([])
    ws.append(_HEADERS)
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)

    def _write(label, start, end, books, *, bold=False):
        values, reason = _cells(books)
        ws.append([label, start, end, *values, reason])
        row = ws[ws.max_row]
        for cell in row[3:6]:
            if not isinstance(cell.value, str):
                cell.number_format = currency_format
        if bold:
            for cell in row:
                cell.font = Font(bold=True)
                cell.fill = subtotal_fill

    for bucket in pnl.get("books_by_period") or []:
        _write(bucket.get("label"), bucket.get("start"), bucket.get("end"), bucket.get("books"))
    _write('סה"כ', period["start"], period["end"], pnl.get("books"), bold=True)
    ws.append(["מס", TAX_NOT_COMPUTED_HE])
    ws.append([])

    notes = [pnl.get("basis_he"), pnl.get("period_note_he"),
             (pnl.get("partial_banner") or {}).get("text_he"),
             (pnl.get("profit_claim") or {}).get("reason_he"),
             (pnl.get("coverage") or {}).get("warning_he")]
    for note in filter(None, notes):
        ws.append(["הערה", note])

    for col, width in zip("ABCDEFG", (14, 12, 12, 15, 15, 15, 40)):
        ws.column_dimensions[col].width = width

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
