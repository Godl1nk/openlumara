# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-30 07:49 +08:00 harness:Antigravity
"""Read, create and edit Microsoft Excel (.xlsx) and PowerPoint (.pptx) documents."""

import base64
import csv
import io
import json
import math
import re
from contextlib import closing
from html import escape

import openpyxl
from openpyxl.chart import AreaChart, BarChart, LineChart, PieChart, Reference, ScatterChart, Series
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import column_index_from_string, get_column_letter
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor as PptxRGB
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt as PptxPt

from . import charts, formats, formulas
from .formats import DocumentError

EXCEL_FORMAT_PRESETS = {
    "currency": "$#,##0.00;($#,##0.00);\"-\"",
    "currency_int": "$#,##0;($#,##0);\"-\"",
    "percent": "0.0%",
    "int": "#,##0",
    "decimal": "#,##0.00",
    "date": "yyyy-mm-dd",
}

PPTX_THEMES = {
    "navy": {"cover": (0x0F, 0x17, 0x2A), "bg": (0xFF, 0xFF, 0xFF), "card": (0xF8, 0xFA, 0xFC), "border": (0xE2, 0xE8, 0xF0), "accent": (0x25, 0x63, 0xEB), "accent2": (0x0E, 0xA5, 0xE9), "ink": (0x0F, 0x17, 0x2A), "body": (0x1E, 0x29, 0x3B), "muted": (0x64, 0x74, 0x8B), "cover_text": (0xFF, 0xFF, 0xFF), "cover_sub": (0xCB, 0xD5, 0xE1), "font": "Calibri"},
    "midnight": {"cover": (0x09, 0x0D, 0x16), "bg": (0x0F, 0x17, 0x2A), "card": (0x1E, 0x29, 0x3B), "border": (0x33, 0x41, 0x55), "accent": (0x38, 0xBD, 0xF8), "accent2": (0x81, 0x8C, 0xF8), "ink": (0xF8, 0xFA, 0xFC), "body": (0xE2, 0xE8, 0xF0), "muted": (0x94, 0xA3, 0xB8), "cover_text": (0xF8, 0xFA, 0xFC), "cover_sub": (0x94, 0xA3, 0xB8), "font": "Calibri"},
    "forest": {"cover": (0x0F, 0x2E, 0x26), "bg": (0xFB, 0xFC, 0xFA), "card": (0xF0, 0xF7, 0xF4), "border": (0xD1, 0xE3, 0xDC), "accent": (0x05, 0x96, 0x69), "accent2": (0x0D, 0x94, 0x88), "ink": (0x0F, 0x2E, 0x26), "body": (0x1F, 0x3A, 0x33), "muted": (0x52, 0x70, 0x66), "cover_text": (0xFF, 0xFF, 0xFF), "cover_sub": (0xA7, 0xF3, 0xD0), "font": "Calibri"},
    "terracotta": {"cover": (0x2B, 0x1B, 0x17), "bg": (0xFF, 0xFB, 0xF7), "card": (0xFA, 0xF1, 0xE8), "border": (0xEC, 0xD9, 0xC8), "accent": (0xC2, 0x41, 0x0C), "accent2": (0xD9, 0x77, 0x06), "ink": (0x2B, 0x1B, 0x17), "body": (0x43, 0x2E, 0x27), "muted": (0x7C, 0x63, 0x58), "cover_text": (0xFF, 0xFB, 0xF7), "cover_sub": (0xFD, 0xBA, 0x74), "font": "Georgia"},
    "editorial": {"cover": (0x1C, 0x19, 0x17), "bg": (0xF9, 0xF7, 0xF2), "card": (0xF1, 0xEC, 0xE3), "border": (0xDF, 0xD7, 0xC8), "accent": (0x99, 0x1B, 0x1B), "accent2": (0xB4, 0x53, 0x09), "ink": (0x1C, 0x19, 0x17), "body": (0x33, 0x2E, 0x2A), "muted": (0x78, 0x71, 0x6C), "cover_text": (0xFA, 0xF8, 0xF5), "cover_sub": (0xD6, 0xD3, 0xD1), "font": "Georgia"},
    "minimal": {"cover": (0x11, 0x11, 0x11), "bg": (0xFF, 0xFF, 0xFF), "card": (0xF5, 0xF5, 0xF5), "border": (0xE5, 0xE5, 0xE5), "accent": (0x18, 0x18, 0x1B), "accent2": (0x52, 0x52, 0x5B), "ink": (0x11, 0x11, 0x11), "body": (0x27, 0x27, 0x2A), "muted": (0x71, 0x71, 0x7A), "cover_text": (0xFF, 0xFF, 0xFF), "cover_sub": (0xA1, 0xA1, 0xAA), "font": "Calibri"},
}

PPTX_ACTIONS = ("replace", "replace_all", "append", "insert_after", "replace_slide", "move", "delete", "note")

MAX_PREVIEW_ROWS = 400
MAX_PREVIEW_COLS = 40
MAX_READ_ROWS = 120
MAX_READ_COLS = 24
RANGE_REF_RE = re.compile(r"\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?$")
CELL_JSON_EXAMPLES = {
    "set_cells": '{"B2":150,"C2":"=B2*1.1"}',
    "format_cells": '{"formats":{"B":"currency"},"total_row":true}',
    "add_chart": '{"type":"line","title":"Trend"}',
    "insert_rows": '{"row":3,"rows":[["Item",100]]}',
}


# ---------------------------------------------------------------------------
# Excel (.xlsx)
# ---------------------------------------------------------------------------

def open_xlsx(content, *, data_only=False, read_only=False):
    formats.check_package(content, "Excel .xlsx")
    try:
        return openpyxl.load_workbook(io.BytesIO(content), data_only=data_only, read_only=read_only)
    except Exception as error:
        raise DocumentError("This file could not be opened as an Excel .xlsx workbook.") from error


def _format_cell_value(value, formula=None):
    if value is None:
        if isinstance(formula, str) and formula.startswith("="):
            return formula
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float):
        if not math.isfinite(value):
            return ""
        if abs(value) < 1e-12:
            return "0"
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def _sheet_rows(book, name, max_rows, max_cols):
    """What each cell shows, and the formulas behind them as {"row,column": formula}, counted from 0."""
    written, _ = book.rows(name, max_rows)
    rows = []
    found = {}
    for row_index, cells in enumerate(written[:max_rows]):
        row = []
        for col_index, raw in enumerate(cells[:max_cols]):
            if isinstance(raw, str) and raw.startswith("="):
                found[f"{row_index},{col_index}"] = raw
            row.append(_format_cell_value(book.cell(name, row_index + 1, col_index + 1), raw)[:300])
        while row and row[-1] == "":
            row.pop()
        rows.append(row)
    while rows and not rows[-1]:
        rows.pop()
    width = max(map(len, rows), default=0)
    return [row + [""] * (width - len(row)) for row in rows], found


def _chart_text(part):
    rich = part and part.title and part.title.tx and part.title.tx.rich
    return "".join(run.t for paragraph in rich.p for run in paragraph.r or []).strip() if rich else ""


def _chart_values(book, sheet, source):
    """The cells that a part of a chart points at."""
    reference = source and (getattr(source, "numRef", None) or getattr(source, "strRef", None))
    found = book.result(sheet, reference.f) if reference else None
    return found if isinstance(found, list) else [] if found is None else [found]


def _numbers(values):
    """Excel draws empty cells and words as zero."""
    return [float(value) if isinstance(value, (int, float)) and math.isfinite(value) else 0.0 for value in values]


def _render_embedded_xlsx_charts(worksheet, book):
    kinds = ("pie", "scatter", "area", "line", "bar")
    sheet = worksheet.title
    rendered = []
    for index, chart in enumerate(worksheet._charts[:4], 1):
        class_name = type(chart).__name__.lower()
        kind = next((kind for kind in kinds if kind in class_name), "line")
        if kind == "bar" and chart.type == "bar":
            kind = "hbar"
        payload = {"series": []}
        for number, series in enumerate(chart.series, 1):
            label = series.tx and (series.tx.v or next(iter(_chart_values(book, sheet, series.tx)), None))
            entry = {"name": str(label or f"Series {number}")}
            values = _numbers(_chart_values(book, sheet, series.yVal if kind == "scatter" else series.val))
            if kind == "scatter":
                entry.update(x=_numbers(_chart_values(book, sheet, series.xVal)), y=values)
                if len(entry["x"]) != len(values):
                    continue
            else:
                entry["values"] = values
                labels = _chart_values(book, sheet, series.cat)
                if len(labels) == len(values):
                    payload.setdefault("labels", [_format_cell_value(label) for label in labels])
            if values:
                payload["series"].append(entry)
        if not payload["series"]:
            continue
        title = _chart_text(chart) or f"{sheet} Chart {index}"
        try:
            png = charts.render_chart(title, kind, payload, x_label=_chart_text(getattr(chart, "x_axis", None)),
                                      y_label=_chart_text(getattr(chart, "y_axis", None)))
        except (DocumentError, ValueError):
            continue
        rendered.append({"title": title, "data_url": "data:image/png;base64," + base64.b64encode(png).decode("ascii")})
    return rendered


def _rows_to_text(sheet_name, rows, formulas_at, total_rows, total_cols):
    header = f"Sheet: {sheet_name} ({total_rows} rows x {total_cols} cols)"
    if not rows:
        return header + "\n[Empty sheet]"
    lines = [header]
    for row_idx, row in enumerate(rows):
        rendered_cells = []
        for col_idx, cell in enumerate(row):
            formula = formulas_at.get(f"{row_idx},{col_idx}")
            if formula and cell != formula:
                rendered_cells.append(f"{cell} [{formula}]")
            else:
                rendered_cells.append(cell.replace("\n", " "))
        lines.append(f"{row_idx + 1}\t" + "\t".join(rendered_cells))
    return "\n".join(lines)


def _find_in_xlsx(saved, written, query, start, limit):
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    names = written.sheetnames
    units = []
    for number in range(start, len(names) + 1):
        name = names[number - 1]
        found = []
        rows = zip(saved[name].iter_rows(max_row=5000, values_only=True), written[name].iter_rows(max_row=5000, values_only=True))
        for row_index, (values, raw) in enumerate(rows, 1):
            for col_index, cell in enumerate(zip(values, raw), 1):
                text = _format_cell_value(*cell)
                if pattern.search(text):
                    found.append(f"{get_column_letter(col_index)}{row_index}: {text[:120]}")
            if len(found) >= 5:
                break
        if found:
            units.append({"location": number, "text": f"{name} — " + " | ".join(found[:5])})
        if len(units) == limit:
            break
    more = len(units) == limit and units[-1]["location"] < len(names)
    return {"units": units, "next": units[-1]["location"] + 1 if more else None}


def read_xlsx(content, start=1, limit=4, query="", offset=0, rich=False):
    load_charts = rich and not query and len(content) <= 8 * 1024 * 1024
    with closing(open_xlsx(content, data_only=True, read_only=True)) as saved, \
            closing(open_xlsx(content, read_only=not load_charts)) as written:
        names = written.sheetnames
        result = {"total": len(names), "location_name": "sheet", "sheets": names}
        if query:
            return {**_find_in_xlsx(saved, written, query, start, limit), **result}
        start = min(len(names), start)
        stop = min(len(names) + 1, start + (1 if rich else min(limit, 4)))
        max_rows, max_cols = (MAX_PREVIEW_ROWS, MAX_PREVIEW_COLS) if rich else (MAX_READ_ROWS, MAX_READ_COLS)
        book = formulas.Workbook(saved, written)
        units = []
        for number in range(start, stop):
            name = names[number - 1]
            rows, found = _sheet_rows(book, name, max_rows, max_cols)
            total_rows = saved[name].max_row or len(rows)
            total_cols = saved[name].max_column or (len(rows[0]) if rows else 0)
            text = _rows_to_text(name, rows, {} if rich else found, total_rows, total_cols)
            first = offset if number == start else 0
            end = first + (12000 if rich else 5000)
            units.append({"location": number, "text": text[first:end], **({"next_offset": end} if end < len(text) else {})})
            if rich:
                result.update(rows=rows, formulas=found, sheet_rows_total=total_rows, sheet_cols_total=total_cols,
                              columns=[get_column_letter(index + 1) for index in range(len(rows[0]) if rows else 0)],
                              embedded_charts=_render_embedded_xlsx_charts(written[name], book) if load_charts else [])
        return {**result, "units": units, "next": stop if stop <= len(names) else None,
                "outline": [{"location": number, "title": name[:120]} for number, name in enumerate(names, 1)]}


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:55 +08:00 harness:Claude
def calculated_sheets(content):
    """(sheet number, text) as read_xlsx gives it to the model, with the results of formulas but without the formulas."""
    with closing(open_xlsx(content, data_only=True, read_only=True)) as saved, closing(open_xlsx(content, read_only=True)) as written:
        book = formulas.Workbook(saved, written)
        sheets = []
        for number, name in enumerate(written.sheetnames[:24], 1):
            rows, _ = _sheet_rows(book, name, MAX_READ_ROWS, MAX_READ_COLS)
            columns = saved[name].max_column or (len(rows[0]) if rows else 0)
            sheets.append((number, _rows_to_text(name, rows, {}, saved[name].max_row or len(rows), columns)))
        return sheets


def _coerce_excel_value(raw):
    if isinstance(raw, (int, float, bool)) or raw is None:
        return raw
    text = str(raw).strip()
    if not text:
        return ""
    if text.startswith("="):
        return text
    if re.fullmatch(r"-?[0-9]+", text):
        return int(text)
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", text):
        return float(text)
    return str(raw)


def _safe_sheet_name(raw, existing):
    cleaned = re.sub(r"[\[\]:*?/\\]", " ", str(raw or "Sheet")).strip()[:31] or "Sheet"
    candidate = cleaned
    suffix = 2
    while candidate in existing:
        tag = f" {suffix}"
        candidate = cleaned[:31 - len(tag)] + tag
        suffix += 1
    existing.add(candidate)
    return candidate


def _style_worksheet(worksheet, row_count, col_count):
    header_fill = PatternFill("solid", fgColor="1E3A5F")
    zebra_fill = PatternFill("solid", fgColor="F8FAFC")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=11, color="1E293B")
    thin = Side(style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for row_index in range(1, row_count + 1):
        for col_index in range(1, col_count + 1):
            cell = worksheet.cell(row=row_index, column=col_index)
            cell.border = border
            if row_index == 1:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            else:
                cell.font = body_font
                if row_index % 2 == 0:
                    cell.fill = zebra_fill
                cell.alignment = Alignment(vertical="center")

    if row_count >= 2:
        worksheet.freeze_panes = "A2"

    for col_index in range(1, col_count + 1):
        letter = get_column_letter(col_index)
        longest = 10
        for row_index in range(1, min(row_count, 200) + 1):
            val = worksheet.cell(row=row_index, column=col_index).value
            if val is not None:
                text = str(val)
                longest = max(longest, min(42, len(text) + 3))
        worksheet.column_dimensions[letter].width = longest

    worksheet.page_setup.orientation = worksheet.ORIENTATION_LANDSCAPE
    worksheet.page_setup.fitToWidth = 1
    worksheet.page_setup.fitToHeight = 0
    worksheet.sheet_properties.pageSetUpPr.fitToPage = True


def _parse_col_spec(value, default_col, col_count):
    if isinstance(value, int):
        return max(1, min(col_count, value))
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z]{1,3}", value.strip()):
        return max(1, min(col_count, column_index_from_string(value.strip().upper())))
    return default_col


def _add_excel_chart(worksheet, spec, row_count, col_count):
    if not isinstance(spec, dict) or row_count < 2 or col_count < 2:
        return
    kind = str(spec.get("type") or "bar").strip().lower()
    chart_map = {
        "bar": BarChart,
        "hbar": BarChart,
        "stacked_bar": BarChart,
        "line": LineChart,
        "pie": PieChart,
        "area": AreaChart,
        "scatter": ScatterChart,
    }
    chart_cls = chart_map.get(kind, BarChart)
    chart = chart_cls()
    if kind == "hbar":
        chart.type = "bar"
    elif kind == "stacked_bar":
        chart.grouping = "stacked"
        chart.overlap = 100
    chart.title = str(spec.get("title") or worksheet.title)[:80]
    chart.style = 10
    chart.width = 18
    chart.height = 11

    cat_col = _parse_col_spec(spec.get("x_column"), 1, col_count)
    min_col = _parse_col_spec(spec.get("y_column") or spec.get("data_min_col"), 2 if cat_col == 1 else 1, col_count)
    max_col = _parse_col_spec(spec.get("y_column") or spec.get("data_max_col"), col_count, col_count)
    min_row = max(1, int(spec.get("data_min_row", 1)))
    max_row = min(row_count, int(spec.get("data_max_row", row_count)))

    if isinstance(spec.get("categories"), str):
        cat_match = RANGE_REF_RE.search(spec["categories"])
        if cat_match:
            cat_col = max(1, min(col_count, formulas.column_number(cat_match[1])))
            min_row = max(1, int(cat_match[2]) - 1)
            max_row = min(row_count, int(cat_match[4] or cat_match[2]))
    if isinstance(spec.get("data"), str):
        data_match = RANGE_REF_RE.search(spec["data"])
        if data_match:
            min_col = max(1, min(col_count, formulas.column_number(data_match[1])))
            max_col = max(min_col, min(col_count, formulas.column_number(data_match[3] or data_match[1])))
            min_row = max(1, int(data_match[2]))
            max_row = min(row_count, int(data_match[4] or data_match[2]))

    if min_col > max_col or min_row >= max_row:
        return

    data_ref = Reference(worksheet, min_col=min_col, max_col=max_col, min_row=min_row, max_row=max_row)
    cats_ref = Reference(worksheet, min_col=cat_col, min_row=min_row + 1, max_row=max_row)

    if kind == "scatter":
        chart.scatterStyle = "smooth" if spec.get("smooth", True) else "line"
        for col in range(min_col, max_col + 1):
            y_ref = Reference(worksheet, min_col=col, min_row=min_row, max_row=max_row)
            chart.series.append(Series(y_ref, cats_ref, title_from_data=True))
    else:
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        if kind == "line":
            for ser in chart.series:
                ser.smooth = bool(spec.get("smooth", True))

    if kind != "pie":
        chart.x_axis.delete = False
        chart.y_axis.delete = False
        chart.x_axis.tickLblPos = "low"
        chart.y_axis.tickLblPos = "nextTo"
        x_header = worksheet.cell(row=min_row, column=cat_col).value
        y_header = worksheet.cell(row=min_row, column=min_col).value if min_col == max_col else None
        chart.x_axis.title = str(spec.get("x_label") or x_header or "")[:60] or None
        chart.y_axis.title = str(spec.get("y_label") or y_header or "")[:60] or None
        if min_col == max_col:
            chart.legend = None
        else:
            chart.legend.position = "b"

    anchor = spec.get("anchor") or f"{get_column_letter(col_count + 2)}2"
    worksheet.add_chart(chart, anchor)


def _parse_excel_spec(text):
    stripped = str(text or "").strip()
    if not stripped:
        raise DocumentError("Provide spreadsheet JSON, Markdown tables, or CSV rows.")

    if stripped.startswith(("{", "[")):
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError as error:
            raise DocumentError(
                f"Invalid JSON for Excel workbook: {error.msg} (line {error.lineno}, col {error.colno})."
            ) from error
        if isinstance(parsed, dict) and isinstance(parsed.get("sheets"), list) and parsed["sheets"]:
            return parsed["sheets"]
        if isinstance(parsed, dict) and parsed and all(isinstance(val, list) for val in parsed.values()):
            return [{"name": key, "rows": val} for key, val in parsed.items()]
        if isinstance(parsed, list) and parsed and isinstance(parsed[0], list):
            return [{"name": "Sheet1", "rows": parsed}]
        raise DocumentError("Excel JSON must be {\"sheets\": [{\"name\": \"...\", \"rows\": [[...]]}]} or a 2D array.")

    blocks = formats.parse_markdown_blocks(stripped)
    sheets = []
    pending_title = None
    for kind, payload in blocks:
        if kind == "heading":
            pending_title = payload[1]
        elif kind == "table":
            sheets.append({"name": pending_title or f"Sheet{len(sheets) + 1}", "rows": payload})
            pending_title = None
    if sheets:
        return sheets

    delimiter = "\t" if "\t" in stripped.splitlines()[0] and "," not in stripped.splitlines()[0] else ","
    rows = [row for row in csv.reader(io.StringIO(stripped), delimiter=delimiter) if any(cell.strip() for cell in row)]
    if not rows:
        raise DocumentError("No rows found for the Excel workbook.")
    return [{"name": "Sheet1", "rows": rows}]


def _resolve_excel_format(fmt):
    if not fmt:
        return None
    key = str(fmt).strip()
    return EXCEL_FORMAT_PRESETS.get(key.lower(), key)


def _apply_cell_style(cell, style_spec):
    if not isinstance(style_spec, dict):
        return
    fmt = _resolve_excel_format(style_spec.get("format") or style_spec.get("number_format"))
    if fmt:
        cell.number_format = fmt
    if any(k in style_spec for k in ("bold", "italic", "font_color", "size")):
        base = cell.font
        color = str(style_spec.get("font_color") or "").lstrip("#").upper()
        cell.font = Font(
            name=base.name or "Calibri",
            size=style_spec.get("size") or base.size or 11,
            bold=style_spec["bold"] if "bold" in style_spec else base.bold,
            italic=style_spec["italic"] if "italic" in style_spec else base.italic,
            color=color if re.fullmatch(r"[0-9A-F]{6}", color) else base.color,
        )
    fill_hex = str(style_spec.get("fill") or "").lstrip("#").upper()
    if re.fullmatch(r"[0-9A-F]{6}", fill_hex):
        cell.fill = PatternFill("solid", fgColor=fill_hex)
    align = str(style_spec.get("align") or "").strip().lower()
    if align in {"left", "center", "right"}:
        cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=bool(style_spec.get("wrap", False)))


def _set_cell(cell, value):
    """A plain value, or {"value": ..., "bold": true, ...}."""
    if not isinstance(value, dict):
        cell.value = _coerce_excel_value(value)
        return
    if "value" in value:
        cell.value = _coerce_excel_value(value["value"])
    _apply_cell_style(cell, value)


def _iter_range_cells(worksheet, target, row_count):
    ref = str(target or "").strip().upper()
    if re.fullmatch(r"[A-Z]{1,3}", ref):
        col_idx = column_index_from_string(ref)
        for row_idx in range(2, max(2, row_count) + 1):
            yield worksheet.cell(row=row_idx, column=col_idx)
        return
    if re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,5}", ref):
        yield worksheet[ref]
        return
    if re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,5}:[A-Z]{1,3}[1-9][0-9]{0,5}", ref):
        for row in worksheet[ref]:
            for cell in row:
                yield cell
        return
    raise DocumentError(f"Invalid Excel range or column reference: {target!r}.")


def _apply_sheet_options(worksheet, spec, row_count, col_count):
    if spec.get("total_row") and row_count >= 2:
        thin_top = Side(style="thin", color="1E3A5F")
        double_bottom = Side(style="double", color="1E3A5F")
        total_fill = PatternFill("solid", fgColor="EEF2F7")
        for col_idx in range(1, col_count + 1):
            cell = worksheet.cell(row=row_count, column=col_idx)
            cell.fill = total_fill
            cell.font = Font(name="Calibri", size=11, bold=True, color="0F172A")
            cell.border = Border(left=cell.border.left, right=cell.border.right, top=thin_top, bottom=double_bottom)

    for target, fmt in (spec.get("formats") or {}).items():
        resolved = _resolve_excel_format(fmt)
        if not resolved:
            continue
        for cell in _iter_range_cells(worksheet, target, row_count):
            cell.number_format = resolved

    for target, style_obj in (spec.get("styles") or {}).items():
        for cell in _iter_range_cells(worksheet, target, row_count):
            _apply_cell_style(cell, style_obj)

    for merge_ref in (spec.get("merges") or [])[:40]:
        if isinstance(merge_ref, str) and re.fullmatch(r"[A-Za-z]{1,3}\d+:[A-Za-z]{1,3}\d+", merge_ref.strip()):
            worksheet.merge_cells(merge_ref.strip().upper())

    if "freeze_panes" in spec:
        fp = spec["freeze_panes"]
        worksheet.freeze_panes = str(fp).upper() if isinstance(fp, str) and fp.strip() else None

    if spec.get("auto_filter") and row_count >= 2 and col_count >= 1:
        worksheet.auto_filter.ref = f"A1:{get_column_letter(col_count)}{row_count}"

    for col_key, width in (spec.get("column_widths") or {}).items():
        if re.fullmatch(r"[A-Za-z]{1,3}", str(col_key)) and isinstance(width, (int, float)):
            worksheet.column_dimensions[str(col_key).upper()].width = max(4, min(80, float(width)))

    for rule_spec in (spec.get("conditional_formats") or [])[:20]:
        if not isinstance(rule_spec, dict):
            continue
        rng = str(rule_spec.get("range") or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{1,3}\d+:[A-Z]{1,3}\d+", rng):
            continue
        kind = str(rule_spec.get("type") or "color_scale").strip().lower()
        if kind == "data_bar":
            color = str(rule_spec.get("color") or "3B82F6").lstrip("#").upper()
            worksheet.conditional_formatting.add(rng, DataBarRule(start_type="min", end_type="max", color=color))
        else:
            worksheet.conditional_formatting.add(
                rng,
                ColorScaleRule(start_type="min", start_color="FEE2E2", mid_type="percentile", mid_value=50,
                               mid_color="FEF9C3", end_type="max", end_color="DCFCE7"),
            )


def _populate_sheet(worksheet, sheet_spec):
    rows, chart_spec = sheet_spec.get("rows") or [], sheet_spec.get("chart")
    if not isinstance(rows, list):
        raise DocumentError("Worksheet 'rows' must be a list of rows.")
    max_cols = 0
    cell_overrides = []
    capped_rows = rows[:5000]
    for row_idx, row in enumerate(capped_rows, 1):
        if not isinstance(row, list):
            row = [row]
        values = []
        for col_idx, cell in enumerate(row[:60], 1):
            if isinstance(cell, dict):
                values.append(_coerce_excel_value(cell.get("value", "")))
                cell_overrides.append((row_idx, col_idx, cell))
            else:
                values.append(_coerce_excel_value(cell))
        max_cols = max(max_cols, len(values))
        worksheet.append(values)
    row_count = len(capped_rows)
    if row_count and max_cols:
        _style_worksheet(worksheet, row_count, max_cols)
        for row_idx, col_idx, cell_spec in cell_overrides:
            _apply_cell_style(worksheet.cell(row=row_idx, column=col_idx), cell_spec)
        _apply_sheet_options(worksheet, sheet_spec, row_count, max_cols)
        extra_charts = sheet_spec.get("charts")
        chart_list = ([chart_spec] if chart_spec else []) + (extra_charts[:6] if isinstance(extra_charts, list) else [])
        for c_idx, c_spec in enumerate(chart_list):
            if isinstance(c_spec, dict) and "anchor" not in c_spec and c_idx > 0:
                c_spec = {**c_spec, "anchor": f"{get_column_letter(max_cols + 2)}{2 + c_idx * 18}"}
            _add_excel_chart(worksheet, c_spec, row_count, max_cols)


def audit_xlsx(content):
    """The formulas of a workbook that end in an error."""
    warnings = []
    with closing(open_xlsx(content, data_only=True, read_only=True)) as saved, closing(open_xlsx(content, read_only=True)) as written:
        book = formulas.Workbook(saved, written)
        for name in written.sheetnames[:24]:
            rows, found = _sheet_rows(book, name, MAX_PREVIEW_ROWS, MAX_PREVIEW_COLS)
            for place, formula in found.items():
                row, column = map(int, place.split(","))
                if rows[row][column] in formulas.ERRORS:
                    warnings.append(f"{name}!{get_column_letter(column + 1)}{row + 1} evaluated to {rows[row][column]} ({formula})")
    return warnings[:12]


def create_xlsx(text):
    sheets_spec = _parse_excel_spec(text)
    workbook = openpyxl.Workbook()
    workbook.calculation.fullCalcOnLoad = True
    used_names = set()
    for index, sheet_spec in enumerate(sheets_spec[:24]):
        if not isinstance(sheet_spec, dict):
            raise DocumentError("Each Excel sheet specification must be an object.")
        title = _safe_sheet_name(sheet_spec.get("name") or f"Sheet{index + 1}", used_names)
        worksheet = workbook.active if index == 0 else workbook.create_sheet(title=title)
        worksheet.title = title
        _populate_sheet(worksheet, sheet_spec)
    return formats.saved_bytes(workbook)


def edit_xlsx(content, action, location, find, text):
    if action == "rewrite":
        return create_xlsx(text)
    with closing(open_xlsx(content)) as workbook:
        workbook.calculation.fullCalcOnLoad = True
        spec = formats.json_object(action, text, CELL_JSON_EXAMPLES[action]) if action in CELL_JSON_EXAMPLES else {}
        names = workbook.sheetnames
        worksheet = workbook[spec["sheet"] if spec.get("sheet") in names else names[min(len(names), max(1, location)) - 1]]
        size = worksheet.max_row, worksheet.max_column

        if action == "set_cells":
            cells = spec["cells"] if isinstance(spec.get("cells"), dict) else spec
            for coord, value in cells.items():
                if not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]{0,5}", coord):
                    raise DocumentError(f"Invalid Excel cell coordinate: {coord!r}.")
                _set_cell(worksheet[coord.upper()], value)
        elif action == "format_cells":
            _apply_sheet_options(worksheet, spec, *size)
        elif action == "add_chart":
            _add_excel_chart(worksheet, spec, *size)
        elif action == "insert_rows":
            if not isinstance(spec.get("rows"), list) or not spec["rows"]:
                raise DocumentError('insert_rows requires {"row": N, "rows": [[...]]}.')
            row_at = max(1, int(spec.get("row", 2)))
            new_rows = spec["rows"][:500]
            worksheet.insert_rows(row_at, amount=len(new_rows))
            for row_index, values in enumerate(new_rows, row_at):
                for col_index, value in enumerate((values if isinstance(values, list) else [values])[:60], 1):
                    _set_cell(worksheet.cell(row=row_index, column=col_index), value)
        elif action == "add_sheet":
            used_names = set(names)
            for sheet in _parse_excel_spec(text)[:10]:
                title = _safe_sheet_name(sheet.get("name") or f"Sheet{len(used_names) + 1}", used_names)
                _populate_sheet(workbook.create_sheet(title=title), sheet)
        elif action == "append":
            for row in (_parse_excel_spec(text)[0].get("rows") or [])[:2000]:
                worksheet.append([_coerce_excel_value(cell) for cell in (row if isinstance(row, list) else [row])[:60]])
        elif action == "delete_sheet":
            if len(names) <= 1:
                raise DocumentError("Cannot delete the only sheet in a workbook.")
            del workbook[worksheet.title]
        elif action == "delete":
            wanted = re.fullmatch(r"(\d+)(?::(\d+))?", find.strip() or text.strip())
            if not wanted:
                raise DocumentError("For Excel delete, pass row number (e.g. find='5') or range (e.g. find='5:8'), or use delete_sheet.")
            first, last = int(wanted[1]), int(wanted[2] or wanted[1])
            if not 1 <= first <= last <= size[0]:
                raise DocumentError("Choose rows within the sheet.")
            worksheet.delete_rows(first, last - first + 1)
        elif action in {"replace", "replace_all"}:
            if not find:
                raise DocumentError("Enter the exact text to replace.")
            matches = [cell for sheet in ([worksheet] if location else workbook.worksheets) for row in sheet.iter_rows() for cell in row
                       if isinstance(cell.value, str) and find in cell.value]
            if not matches:
                raise DocumentError("Text was not found in the Excel workbook.")
            if action == "replace" and len(matches) > 1:
                raise DocumentError("More than one cell matches. Specify sheet location or use replace_all.")
            for cell in matches:
                cell.value = _coerce_excel_value(cell.value.replace(find, text))
        else:
            raise DocumentError("Excel actions: set_cells, format_cells, add_chart, insert_rows, append, add_sheet, delete, delete_sheet, replace, replace_all, rewrite.")

        return formats.saved_bytes(workbook)


# ---------------------------------------------------------------------------
# PowerPoint (.pptx)
# ---------------------------------------------------------------------------

def open_pptx(content):
    formats.check_package(content, "PowerPoint .pptx")
    try:
        return Presentation(io.BytesIO(content))
    except Exception as error:
        raise DocumentError("This file could not be opened as a PowerPoint .pptx presentation.") from error


def _slide_extract(slide, index):
    title = ""
    if slide.shapes.title and slide.shapes.title.text.strip():
        title = slide.shapes.title.text.strip()
    lines = []
    tables = []
    for shape in slide.shapes:
        if shape.has_text_frame:
            text = "\n".join(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())
            if text:
                if not title:
                    title = text.splitlines()[0][:120]
                if text != title:
                    lines.append(text)
        elif shape.has_table:
            rows = [[cell.text.strip() for cell in row.cells] for row in shape.table.rows]
            tables.append(rows)
            lines.extend(" | ".join(row) for row in rows)
    notes = ""
    if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
        notes = slide.notes_slide.notes_text_frame.text.strip()
    parts = [f"Slide {index}: {title or f'Slide {index}'}"]
    parts.extend(lines)
    if notes:
        parts.append(f"[Speaker Notes] {notes}")
    return {
        "title": title or f"Slide {index}",
        "lines": lines,
        "tables": tables,
        "notes": notes,
        "text": "\n".join(parts),
    }


def _slides_html(slide_entries):
    blocks = []
    for index, entry in slide_entries:
        parts = [f'<section class="docs-slide-card"><h2>Slide {index}: {escape(entry["title"])}</h2>']
        for line in entry["lines"]:
            parts.append(f"<p>{escape(line)}</p>")
        for rows in entry["tables"]:
            if rows:
                head = "<thead><tr>" + "".join(f"<th>{escape(cell)}</th>" for cell in rows[0]) + "</tr></thead>"
                body = "<tbody>" + "".join(
                    "<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>"
                    for row in rows[1:]
                ) + "</tbody>"
                parts.append(f"<table>{head}{body}</table>")
        if entry["notes"]:
            parts.append(f'<blockquote><strong>Notes:</strong> {escape(entry["notes"])}</blockquote>')
        parts.append("</section>")
        blocks.append("".join(parts))
    return "".join(blocks)


def read_pptx(content, start=1, limit=6, query="", offset=0, rich=False):
    slides = open_pptx(content).slides
    total = len(slides)
    if not total:
        raise DocumentError("This PowerPoint presentation has no slides.")
    extracted = [_slide_extract(slide, idx) for idx, slide in enumerate(slides, 1)]
    result = formats.read_units(
        total,
        lambda index: extracted[index]["text"],
        start,
        limit,
        query,
        offset,
        rich,
        whole_document_search=True,
    )
    result["location_name"] = "slide"
    if not query and start == 1:
        result["outline"] = [
            {"location": idx, "pdf_page": idx, "title": entry["title"][:120]}
            for idx, entry in enumerate(extracted[:40], 1)
        ]
    if rich and not query:
        chosen = [(unit["location"], extracted[unit["location"] - 1]) for unit in result["units"]]
        result["html"] = _slides_html(chosen)
    return result


def _parse_pptx_slides(text):
    stripped = str(text or "").strip()
    if not stripped:
        raise DocumentError("Provide slide content in Markdown (separated by ---) or JSON.")

    if stripped.startswith(("{", "[")):
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError as error:
            raise DocumentError(
                f"Invalid JSON for PowerPoint deck: {error.msg} (line {error.lineno}, col {error.colno})."
            ) from error
        if isinstance(parsed, dict) and isinstance(parsed.get("slides"), list) and parsed["slides"]:
            return parsed["slides"], str(parsed.get("theme") or "").strip().lower()
        if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
            return parsed, ""
        raise DocumentError('PowerPoint JSON must be {"theme": "navy", "slides": [{...}]} or a list of slide objects.')

    meta, body = formats.parse_frontmatter(stripped)
    theme_name = str(meta.get("theme") or "").strip().lower()
    raw_chunks = re.split(r"(?m)^\s*---+\s*$", body or stripped)
    slides = []
    for chunk_index, chunk in enumerate(raw_chunks):
        chunk = chunk.strip()
        if not chunk:
            continue
        slide = {"title": "", "subtitle": "", "bullets": [], "paragraphs": [], "table": None, "image_id": "", "notes": ""}
        for kind, payload in formats.parse_markdown_blocks(chunk):
            if kind == "heading":
                level, heading_text = payload
                if not slide["title"]:
                    slide["title"] = heading_text
                    if chunk_index == 0 and level == 1:
                        slide["layout"] = "title"
                else:
                    slide["bullets"].append(heading_text)
            elif kind == "bullets" or kind == "numbered":
                slide["bullets"].extend(payload)
            elif kind == "table" and slide["table"] is None:
                slide["table"] = payload
            elif kind == "image" and not slide["image_id"]:
                slide["image_id"] = payload[1]
            elif kind == "quote":
                note_text = re.sub(r"^notes?\s*:\s*", "", payload, flags=re.IGNORECASE)
                slide["notes"] = (slide["notes"] + "\n" + note_text).strip()
            elif kind == "paragraph":
                sub_match = re.match(r"^subtitle\s*:\s*(.+)$", payload, flags=re.IGNORECASE)
                if sub_match and not slide["subtitle"]:
                    slide["subtitle"] = sub_match[1].strip()
                elif slide.get("layout") == "title" and not slide["subtitle"] and not slide["bullets"]:
                    slide["subtitle"] = payload
                else:
                    slide["paragraphs"].append(payload)
        if slide["bullets"] or slide["table"] or slide["image_id"]:
            slide.pop("layout", None)  # a cover only has room for a title and subtitle
        if not slide["title"] and slide["paragraphs"]:
            slide["title"] = slide["paragraphs"].pop(0)[:100]
        if slide["title"] or slide["bullets"] or slide["paragraphs"] or slide["table"] or slide["image_id"]:
            slides.append(slide)
    if not slides:
        raise DocumentError("No slides could be parsed from the input.")
    return slides, theme_name


def _style_text(font, name, size, color, bold=None):
    font.name = name
    font.size = PptxPt(size)
    font.color.rgb = PptxRGB(*color)
    if bold is not None:
        font.bold = bold


def _add_pptx_runs(paragraph, text, font_name, font_size, color, bullet_color=None):
    _style_text(paragraph.font, font_name, font_size, color)
    if bullet_color:
        lead = paragraph.add_run()
        lead.text = "•  "
        lead.font.bold = True
        lead.font.color.rgb = PptxRGB(*bullet_color)
    for kind, val, link in formats.parse_inline_runs(str(text)):
        run = paragraph.add_run()
        run.text = val
        if link:
            run.hyperlink.address = link
        if kind == "bold":
            run.font.bold = True
        elif kind == "italic":
            run.font.italic = True


def _add_pptx_lines(frame, text, *style):
    for index, line in enumerate(str(text).split("\n")):
        _add_pptx_runs(frame.add_paragraph() if index else frame.paragraphs[0], line, *style)


def _add_pptx_native_chart(slide, spec, left, top, width, height, theme):
    categories = spec.get("categories") or spec.get("labels") or []
    raw_series = spec.get("series") or []
    if not raw_series and isinstance(spec.get("values"), list):
        raw_series = [{"name": str(spec.get("title") or "Series 1"), "values": spec["values"]}]
    if not categories or not raw_series:
        return

    chart_data = CategoryChartData()
    chart_data.categories = [str(cat) for cat in categories[:24]]
    added = 0
    for idx, ser in enumerate(raw_series[:6], 1):
        if not isinstance(ser, dict) or not isinstance(ser.get("values"), list):
            continue
        nums = []
        for raw_val in ser["values"][:len(chart_data.categories)]:
            try:
                nums.append(float(raw_val))
            except (TypeError, ValueError):
                nums.append(0.0)
        if nums:
            chart_data.add_series(str(ser.get("name") or f"Series {idx}"), nums)
            added += 1
    if not added:
        return

    kind = str(spec.get("type") or "bar").strip().lower()
    type_map = {
        "bar": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "hbar": XL_CHART_TYPE.BAR_CLUSTERED,
        "stacked_bar": XL_CHART_TYPE.COLUMN_STACKED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
        "area": XL_CHART_TYPE.AREA,
        "pie": XL_CHART_TYPE.PIE,
    }
    chart_shape = slide.shapes.add_chart(type_map.get(kind, XL_CHART_TYPE.COLUMN_CLUSTERED), left, top, width, height, chart_data)
    chart = chart_shape.chart
    chart.has_legend = added > 1 or kind == "pie"
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
    if spec.get("title"):
        chart.has_title = True
        chart.chart_title.text_frame.text = str(spec["title"])[:80]
        chart.chart_title.text_frame.paragraphs[0].font.size = PptxPt(14)
        chart.chart_title.text_frame.paragraphs[0].font.color.rgb = PptxRGB(*theme["ink"])


def _slide_texts(slide_spec, key):
    return [str(item) for item in slide_spec.get(key) or [] if str(item).strip()]


def _slide_visual(slide_spec, image_resolver):
    """(chart, picture): a slide shows one of them, or neither."""
    chart = slide_spec.get("chart") if isinstance(slide_spec.get("chart"), dict) else None
    image_id = str(slide_spec.get("image_id") or "").strip()
    return chart, image_resolver(image_id) if image_id and image_resolver else None


def _add_picture(slide, picture, left, top, width, max_height):
    shape = slide.shapes.add_picture(io.BytesIO(picture), left, top, width=width)
    if shape.height > max_height:
        shape.width = int(shape.width * max_height / shape.height)
        shape.height = max_height


class StyledSlide:
    """One slide drawn from scratch in a theme. Positions are inches on a 13.333 x 7.5 slide and scale to the deck's own size."""

    def __init__(self, prs, spec, number, theme_name):
        self.theme = PPTX_THEMES.get(str(spec.get("theme") or theme_name).lower(), PPTX_THEMES["navy"])
        layouts = prs.slide_layouts
        self.slide = prs.slides.add_slide(layouts[6] if len(layouts) > 6 else layouts[-1])
        self.scale = prs.slide_width.inches / 13.333, prs.slide_height.inches / 7.5
        self.spec, self.number = spec, number
        self.bullets, self.paragraphs = _slide_texts(spec, "bullets"), _slide_texts(spec, "paragraphs")

    def place(self, left, top, width, height):
        across, down = self.scale
        return Inches(left * across), Inches(top * down), Inches(width * across), Inches(height * down)

    def background(self, color):
        fill = self.slide.background.fill
        fill.solid()
        fill.fore_color.rgb = PptxRGB(*self.theme[color])

    def shape(self, color, *place, border=None):
        shape = self.slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if border else MSO_SHAPE.RECTANGLE, *self.place(*place))
        shape.fill.solid()
        shape.fill.fore_color.rgb = PptxRGB(*self.theme[color])
        if border:
            shape.line.color.rgb = PptxRGB(*self.theme[border])
        else:
            shape.line.fill.background()

    def frame(self, *place, wrap=True):
        frame = self.slide.shapes.add_textbox(*self.place(*place)).text_frame
        if wrap:
            frame.word_wrap = True
        return frame

    def write(self, paragraph, text, size, color, bold=None):
        paragraph.text = text
        _style_text(paragraph.font, self.theme["font"], size, self.theme[color], bold)
        return paragraph

    def write_list(self, frame, paragraphs, bullets, size, paragraph_size=None, started=False):
        for index, text in enumerate(paragraphs + bullets):
            paragraph = frame.add_paragraph() if index or started else frame.paragraphs[0]
            is_bullet = index >= len(paragraphs)
            paragraph.space_after = PptxPt(8 if is_bullet or not paragraph_size else 9)
            _add_pptx_runs(paragraph, text, self.theme["font"], size if is_bullet else paragraph_size or size, self.theme["body"],
                           self.theme["accent"] if is_bullet else None)

    def cover(self, layout):
        spec = self.spec
        self.background("cover")
        self.shape("accent", 0.85, 2.15, 1.2, 0.08)
        if layout == "section" and spec.get("kicker"):
            self.write(self.frame(0.85, 1.65, 11.6, 0.45, wrap=False).paragraphs[0], str(spec["kicker"]).upper()[:60], 13, "accent2", True)
        self.write(self.frame(0.85, 2.4, 11.6, 2.0).paragraphs[0], str(spec.get("title") or "Presentation"),
                   40 if layout == "title" else 36, "cover_text", True)
        subtitle = str(spec.get("subtitle") or "\n".join(self.paragraphs)).strip()
        if subtitle:
            _add_pptx_lines(self.frame(0.85, 4.45, 11.2, 1.4), subtitle, self.theme["font"], 19, self.theme["cover_sub"])
        if spec.get("footer"):
            self.write(self.frame(0.85, 6.75, 11.2, 0.4, wrap=False).paragraphs[0], str(spec["footer"])[:100], 12, "muted")

    def quote(self):
        self.shape("accent", 1.1, 2.15, 0.12, 3.0)
        text = str(self.spec.get("quote") or "\n".join(self.paragraphs or self.bullets)).strip()
        paragraph = self.write(self.frame(1.55, 2.15, 10.4, 2.7).paragraphs[0], f"“{text}”", 25 if len(text) < 160 else 20, "ink")
        paragraph.font.italic = True
        if self.spec.get("attribution"):
            self.write(self.frame(1.55, 4.95, 10.0, 0.5, wrap=False).paragraphs[0], f"— {self.spec['attribution']}", 15, "muted", True)

    def metrics(self, metrics, has_more):
        gap = 0.28
        width = (11.83 - gap * (len(metrics) - 1)) / max(1, len(metrics))
        height = 2.25 if has_more else 3.4
        for index, metric in enumerate(metrics):
            left = 0.75 + index * (width + gap)
            self.shape("card", left, 1.55, width, height, border="border")
            self.shape("accent2" if index % 2 else "accent", left, 1.55, width, 0.07)
            frame = self.frame(left + 0.2, 1.8, width - 0.4, height - 0.35)
            self.write(frame.paragraphs[0], str(metric.get("value") or "")[:24], 32 if len(metrics) <= 3 else 26, "ink", True)
            for text, size, color, bold in ((str(metric.get("label") or "")[:60], 13, "muted", None),
                                            (str(metric.get("delta") or "")[:36], 12.5, "accent", True)):
                if text:
                    self.write(frame.add_paragraph(), text, size, color, bold).space_before = PptxPt(6)
        if self.paragraphs or self.bullets:
            self.write_list(self.frame(0.75, 4.1, 11.8, 2.7), self.paragraphs, self.bullets, 16)

    def two_columns(self):
        for index, column in enumerate((self.spec.get("left") or {}, self.spec.get("right") or {})):
            left = 0.75 + index * 6.08
            self.shape("card", left, 1.55, 5.75, 5.25, border="border")
            frame = self.frame(left + 0.28, 1.78, 5.2, 4.8)
            if not isinstance(column, dict):
                column = {"bullets": column if isinstance(column, list) else [column]}
            if column.get("title"):
                heading = self.write(frame.paragraphs[0], str(column["title"])[:70], 18, "accent2" if index else "accent", True)
                heading.space_after = PptxPt(10)
            items = column.get("bullets") or column.get("items") or []
            self.write_list(frame, [], items[:12], 15.5 if len(items) <= 6 else 13.5, started=bool(column.get("title")))

    def table(self, rows, top, width):
        columns = min(len(rows[0]), 8)
        rows = rows[:14]
        table = self.slide.shapes.add_table(len(rows), columns, *self.place(0.75, top, width, min(4.9, 0.48 * len(rows)))).table
        for row_index, row in enumerate(rows):
            for column in range(columns):
                cell = table.cell(row_index, column)
                cell.fill.solid()
                cell.fill.fore_color.rgb = PptxRGB(*self.theme["card" if row_index % 2 == 0 else "bg"] if row_index else self.theme["cover"])
                _add_pptx_lines(cell.text_frame, row[column] if column < len(row) else "", self.theme["font"], 12 if row_index else 13,
                                self.theme["body" if row_index else "cover_text"])
                if not row_index:
                    for paragraph in cell.text_frame.paragraphs:
                        paragraph.font.bold = True

    def content(self, chart, picture, table):
        has_text = bool(self.bullets or self.paragraphs)
        width = 5.7 if chart or picture else 11.8
        if has_text:
            length, count = sum(map(len, self.paragraphs + self.bullets)), len(self.bullets)
            size = 17 if count <= 5 and length < 420 else 15 if count <= 8 and length < 680 else 13.5
            self.write_list(self.frame(0.75, 1.5, width, 2.4 if table else 5.3), self.paragraphs, self.bullets, size, size + 0.5)
        if table:
            self.table(table, 4.15 if has_text else 1.58, width)
        beside = has_text or table
        if chart:
            _add_pptx_native_chart(self.slide, chart, *self.place(*((6.7, 1.55, 5.9, 5.15) if beside else (1.1, 1.55, 11.1, 5.15))), self.theme)
        elif picture:
            _add_picture(self.slide, picture, *self.place(*((6.75, 1.55, 5.85, 5.2) if beside else (1.65, 1.55, 10.0, 5.2))))

    def draw(self, image_resolver):
        spec = self.spec
        table = spec["table"] if isinstance(spec.get("table"), list) and spec["table"] and spec["table"][0] else None
        layout = str(spec.get("layout") or "").strip().lower()
        if not layout:
            layout = ("metrics" if spec.get("metrics") else "two_column" if spec.get("left") or spec.get("right") else "quote" if spec.get("quote")
                      else "title" if self.number == 1 and not any(map(spec.get, ("bullets", "table", "image_id", "chart"))) else "content")
        if layout in {"title", "section"}:
            self.cover(layout)
            return

        self.background("bg")
        self.shape("accent", 0, 0, 13.333, 0.1)
        title = str(spec.get("title") or f"Slide {self.number}")
        self.write(self.frame(0.75, 0.38, 11.8, 0.82).paragraphs[0], title, 26 if len(title) <= 58 else 22, "ink", True)
        self.shape("border", 0.75, 1.24, 11.83, 0.02)
        chart, picture = _slide_visual(spec, image_resolver)
        if layout == "quote":
            self.quote()
        elif layout == "metrics" and isinstance(spec.get("metrics"), list):
            self.metrics([item for item in spec["metrics"] if isinstance(item, dict)][:4],
                         self.bullets or self.paragraphs or chart or picture or table)
        elif layout == "two_column":
            self.two_columns()
        else:
            self.content(chart, picture, table)
        footer = self.write(self.frame(11.6, 7.05, 1.0, 0.32, wrap=False).paragraphs[0], str(self.number), 11, "muted")
        footer.alignment = PP_ALIGN.RIGHT


def audit_pptx(content):
    """Flag dense slides that risk text overflow so the AI can split or tighten them."""
    warnings = []
    for number, slide in enumerate(open_pptx(content).slides, 1):
        lines = [paragraph.text.strip() for shape in slide.shapes if shape.has_text_frame
                 for paragraph in shape.text_frame.paragraphs if paragraph.text.strip()]
        chars = sum(map(len, lines))
        if len(lines) > 11 or chars > 850:
            warnings.append(f"Slide {number} is dense ({len(lines)} lines, {chars} chars) — consider splitting.")
    return warnings


def _add_master_slide(prs, spec, image_resolver):
    """Fill the placeholders of an uploaded deck's own layout, so its branding and fonts stay."""
    is_cover = str(spec.get("layout") or "").strip().lower() == "title"
    slide = prs.slides.add_slide(prs.slide_layouts[0 if is_cover else 1])
    title = slide.shapes.title
    if title is not None:
        title.text = str(spec.get("title") or "")
    body = next((shape for shape in slide.placeholders if shape.has_text_frame and (title is None or shape.element is not title.element)), None)
    texts = _slide_texts(spec, "paragraphs") + _slide_texts(spec, "bullets")
    if body is not None:
        subtitle = str(spec.get("subtitle") or "").strip()
        body.text_frame.text = "\n".join(([subtitle] if is_cover and subtitle else []) + texts)

    def place(left, top, width, height):
        return int(prs.slide_width * left), int(prs.slide_height * top), int(prs.slide_width * width), int(prs.slide_height * height)

    rows = spec.get("table")
    if isinstance(rows, list) and rows and rows[0]:
        rows, columns = rows[:14], min(len(rows[0]), 8)
        left, top, width, height = place(0.06, 0.55 if texts else 0.24, 0.88, 0.38)
        table = slide.shapes.add_table(len(rows), columns, left, top, width, min(height, Inches(0.45 * len(rows)))).table
        for row_index, row in enumerate(rows):
            for column, value in enumerate(row[:columns]):
                table.cell(row_index, column).text = str(value)

    chart, picture = _slide_visual(spec, image_resolver)
    if chart:
        _add_pptx_native_chart(slide, chart, *place(0.52, 0.22, 0.42, 0.65), PPTX_THEMES["navy"])
    elif picture:
        _add_picture(slide, picture, *place(0.52, 0.22, 0.42, 0.65))
    return slide


def _add_slides(prs, specs, first_number, image_resolver, theme_name, use_master=False):
    for number, spec in enumerate(specs, first_number):
        custom = any(map(spec.get, ("theme", "metrics", "left", "right", "quote"))) \
            or str(spec.get("layout") or "").strip().lower() in {"section", "metrics", "two_column", "quote"}
        if use_master and not theme_name and not custom:
            slide = _add_master_slide(prs, spec, image_resolver)
        else:
            styled = StyledSlide(prs, spec, number, theme_name)
            styled.draw(image_resolver)
            slide = styled.slide
        notes = str(spec.get("notes") or "").strip()
        if notes:
            slide.notes_slide.notes_text_frame.text = notes


def create_pptx(text, image_resolver=None):
    slides_spec, theme_name = _parse_pptx_slides(text)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    _add_slides(prs, slides_spec[:60], 1, image_resolver, theme_name)
    return formats.saved_bytes(prs)


def _move_slide(prs, slide_id, position):
    order = prs.slides._sldIdLst
    order.remove(slide_id)
    order.insert(position, slide_id)


def edit_pptx(content, action, location, find, text, image_resolver=None):
    if action == "rewrite":
        return create_pptx(text, image_resolver)
    if action not in PPTX_ACTIONS:
        raise DocumentError(f"PowerPoint actions: {', '.join(PPTX_ACTIONS)}, rewrite.")
    prs = open_pptx(content)
    slides, slide_ids = list(prs.slides), list(prs.slides._sldIdLst)
    if action == "note":
        location = location or 1
    if action not in {"append", "replace", "replace_all"} and not 1 <= location <= len(slides):
        raise DocumentError(f"Choose a slide number from 1 to {len(slides)}.")

    if action in {"append", "insert_after", "replace_slide"}:
        specs, theme_name = _parse_pptx_slides(text)
        specs = specs[:1 if action == "replace_slide" else 30]
        first = len(slides) + 1 if action == "append" else location + 1 if action == "insert_after" else location
        uses_master = len(prs.slide_layouts) > 1 and any(shape.is_placeholder for slide in slides[:10] for shape in slide.shapes)
        _add_slides(prs, specs, first, image_resolver, theme_name, uses_master)
        for position, added in enumerate(list(prs.slides._sldIdLst)[len(slides):], first - 1):
            _move_slide(prs, added, position)
    if action in {"delete", "replace_slide"}:
        if len(prs.slides) <= 1:
            raise DocumentError("Cannot delete the only slide of a presentation.")
        removed = slide_ids[location - 1]
        prs.part.drop_rel(removed.rId)
        prs.slides._sldIdLst.remove(removed)
    elif action == "move":
        target = (text or find).strip()
        if not target.isdigit():
            raise DocumentError("Provide destination slide number in text (e.g. '2').")
        _move_slide(prs, slide_ids[location - 1], max(0, min(len(slides), int(target)) - 1))
    elif action == "note":
        slides[location - 1].notes_slide.notes_text_frame.text = text
    elif action in {"replace", "replace_all"}:
        if not find:
            raise DocumentError("Enter the exact text to replace.")
        target_slides = [slides[location - 1]] if 1 <= location <= len(slides) else slides
        frames = []
        for slide in target_slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    frames.append(shape.text_frame)
                elif shape.has_table:
                    for row in shape.table.rows:
                        for cell in row.cells:
                            frames.append(cell.text_frame)
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                frames.append(slide.notes_slide.notes_text_frame)
        paragraphs = [paragraph for frame in frames for paragraph in frame.paragraphs if find in "".join(run.text for run in paragraph.runs)]
        if not paragraphs:
            raise DocumentError("Text was not found in the presentation.")
        if action == "replace" and sum(paragraph.text.count(find) for paragraph in paragraphs) > 1:
            raise DocumentError("More than one match found. Specify slide location or use replace_all.")
        for paragraph in paragraphs:
            formats.replace_in_runs(paragraph.runs, find, text)

    return formats.saved_bytes(prs)
