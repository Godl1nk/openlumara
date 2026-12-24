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
from zipfile import BadZipFile, ZipFile

from . import charts, formats
from .formats import DocumentError

try:
    import openpyxl
    from openpyxl.chart import AreaChart, BarChart, LineChart, PieChart, Reference, ScatterChart, Series
    from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import column_index_from_string, get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor as PptxRGB
    from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt as PptxPt
    HAS_PPTX = True
except ImportError:
    HAS_PPTX = False

EXCEL_FORMAT_PRESETS = {
    "currency": "$#,##0.00;($#,##0.00);\"-\"",
    "currency_int": "$#,##0;($#,##0);\"-\"",
    "percent": "0.0%",
    "int": "#,##0",
    "decimal": "#,##0.00",
    "date": "yyyy-mm-dd",
}
EXCEL_ERROR_TOKENS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#ERR"}

PPTX_THEMES = {
    "navy": {"cover": (0x0F, 0x17, 0x2A), "bg": (0xFF, 0xFF, 0xFF), "card": (0xF8, 0xFA, 0xFC), "border": (0xE2, 0xE8, 0xF0), "accent": (0x25, 0x63, 0xEB), "accent2": (0x0E, 0xA5, 0xE9), "ink": (0x0F, 0x17, 0x2A), "body": (0x1E, 0x29, 0x3B), "muted": (0x64, 0x74, 0x8B), "cover_text": (0xFF, 0xFF, 0xFF), "cover_sub": (0xCB, 0xD5, 0xE1), "font": "Calibri"},
    "midnight": {"cover": (0x09, 0x0D, 0x16), "bg": (0x0F, 0x17, 0x2A), "card": (0x1E, 0x29, 0x3B), "border": (0x33, 0x41, 0x55), "accent": (0x38, 0xBD, 0xF8), "accent2": (0x81, 0x8C, 0xF8), "ink": (0xF8, 0xFA, 0xFC), "body": (0xE2, 0xE8, 0xF0), "muted": (0x94, 0xA3, 0xB8), "cover_text": (0xF8, 0xFA, 0xFC), "cover_sub": (0x94, 0xA3, 0xB8), "font": "Calibri"},
    "forest": {"cover": (0x0F, 0x2E, 0x26), "bg": (0xFB, 0xFC, 0xFA), "card": (0xF0, 0xF7, 0xF4), "border": (0xD1, 0xE3, 0xDC), "accent": (0x05, 0x96, 0x69), "accent2": (0x0D, 0x94, 0x88), "ink": (0x0F, 0x2E, 0x26), "body": (0x1F, 0x3A, 0x33), "muted": (0x52, 0x70, 0x66), "cover_text": (0xFF, 0xFF, 0xFF), "cover_sub": (0xA7, 0xF3, 0xD0), "font": "Calibri"},
    "terracotta": {"cover": (0x2B, 0x1B, 0x17), "bg": (0xFF, 0xFB, 0xF7), "card": (0xFA, 0xF1, 0xE8), "border": (0xEC, 0xD9, 0xC8), "accent": (0xC2, 0x41, 0x0C), "accent2": (0xD9, 0x77, 0x06), "ink": (0x2B, 0x1B, 0x17), "body": (0x43, 0x2E, 0x27), "muted": (0x7C, 0x63, 0x58), "cover_text": (0xFF, 0xFB, 0xF7), "cover_sub": (0xFD, 0xBA, 0x74), "font": "Georgia"},
    "editorial": {"cover": (0x1C, 0x19, 0x17), "bg": (0xF9, 0xF7, 0xF2), "card": (0xF1, 0xEC, 0xE3), "border": (0xDF, 0xD7, 0xC8), "accent": (0x99, 0x1B, 0x1B), "accent2": (0xB4, 0x53, 0x09), "ink": (0x1C, 0x19, 0x17), "body": (0x33, 0x2E, 0x2A), "muted": (0x78, 0x71, 0x6C), "cover_text": (0xFA, 0xF8, 0xF5), "cover_sub": (0xD6, 0xD3, 0xD1), "font": "Georgia"},
    "minimal": {"cover": (0x11, 0x11, 0x11), "bg": (0xFF, 0xFF, 0xFF), "card": (0xF5, 0xF5, 0xF5), "border": (0xE5, 0xE5, 0xE5), "accent": (0x18, 0x18, 0x1B), "accent2": (0x52, 0x52, 0x5B), "ink": (0x11, 0x11, 0x11), "body": (0x27, 0x27, 0x2A), "muted": (0x71, 0x71, 0x7A), "cover_text": (0xFF, 0xFF, 0xFF), "cover_sub": (0xA1, 0xA1, 0xAA), "font": "Calibri"},
}

MAX_PREVIEW_ROWS = 400
MAX_PREVIEW_COLS = 40
MAX_READ_ROWS = 120
MAX_READ_COLS = 24
CELL_REF_RE = re.compile(r"\$?([A-Za-z]{1,3})\$?([1-9][0-9]{0,5})")
RANGE_REF_RE = re.compile(r"(?:'[^']+'!|[A-Za-z0-9_]+!)?\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?")
XREF_RE = re.compile(
    r"^(?:'((?:[^']|'')+)'|([A-Za-z_][A-Za-z0-9_ .]*))!\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?$"
)
TOKEN_RE = re.compile(
    r'\s*(?:("(?:[^"]|"")*")|'
    r"((?:'(?:[^']|'')+'|[A-Za-z_][A-Za-z0-9_.]*)!\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?)|"
    r'(\$?[A-Za-z]{1,3}\$?\d+:\$?[A-Za-z]{1,3}\$?\d+)|'
    r'(\$?[A-Za-z_][A-Za-z0-9_.$]*)|(\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|'
    r'(<=|>=|<>|[+\-*/^(),=<>]))'
)


def _check_zip_package(content, label, max_bytes):
    expanded_limit = max(96 * 1024 * 1024, max_bytes * 4)
    try:
        with ZipFile(io.BytesIO(content)) as package:
            entries = package.infolist()
            if len(entries) > 4096 or sum(entry.file_size for entry in entries) > expanded_limit:
                raise DocumentError(f"This {label} file expands beyond the supported size.")
    except DocumentError:
        raise
    except (BadZipFile, KeyError, RuntimeError, ValueError, OSError) as error:
        raise DocumentError(f"This file could not be opened as a {label} document.") from error


# ---------------------------------------------------------------------------
# Safe sandboxed Excel formula evaluator (no eval())
# ---------------------------------------------------------------------------

def _col_letters_to_index(letters):
    result = 0
    for char in letters.upper():
        result = result * 26 + (ord(char) - 64)
    return result


class _ExcelFormulaEvaluator:
    def __init__(self, raw_grid, cached_grid, sheet_name="", workbook_grids=None):
        self.raw_grid = raw_grid
        self.cached_grid = cached_grid
        self.sheet_key = str(sheet_name or "").casefold()
        self.workbook_grids = workbook_grids or {}
        if self.sheet_key and self.sheet_key not in self.workbook_grids:
            self.workbook_grids[self.sheet_key] = (raw_grid, cached_grid)
        self.memo = {}
        self.visiting = set()

    def _sheet_grids(self, sheet=None):
        if sheet is None:
            return self.sheet_key, self.raw_grid, self.cached_grid
        target_key = str(sheet).replace("''", "'").casefold()
        pair = self.workbook_grids.get(target_key)
        if pair is None:
            raise KeyError(f"Unknown sheet: {sheet}")
        return target_key, pair[0], pair[1]

    def cell_value(self, row_idx, col_idx, sheet=None):
        s_key, raw_grid, cached_grid = self._sheet_grids(sheet)
        key = (s_key, row_idx, col_idx)
        if key in self.memo:
            return self.memo[key]
        if row_idx < 1 or col_idx < 1 or row_idx > len(raw_grid):
            return 0.0
        row = raw_grid[row_idx - 1]
        if col_idx > len(row):
            return 0.0
        cached = cached_grid[row_idx - 1][col_idx - 1] if row_idx <= len(cached_grid) and col_idx <= len(cached_grid[row_idx - 1]) else None
        if cached is not None:
            self.memo[key] = cached
            return cached
        raw = row[col_idx - 1]
        if not isinstance(raw, str) or not raw.startswith("="):
            self.memo[key] = raw
            return raw
        if key in self.visiting:
            return "#REF!"
        self.visiting.add(key)
        prev_state = (self.sheet_key, self.raw_grid, self.cached_grid)
        self.sheet_key, self.raw_grid, self.cached_grid = s_key, raw_grid, cached_grid
        try:
            computed = self.evaluate(raw[1:])
        except ZeroDivisionError:
            computed = "#DIV/0!"
        except KeyError:
            computed = "#REF!"
        except Exception:
            computed = "#VALUE!"
        finally:
            self.sheet_key, self.raw_grid, self.cached_grid = prev_state
            self.visiting.discard(key)
        self.memo[key] = computed
        return computed

    def range_values(self, start_ref, end_ref, sheet=None):
        m1 = CELL_REF_RE.fullmatch(start_ref)
        m2 = CELL_REF_RE.fullmatch(end_ref)
        if not m1 or not m2:
            return []
        _, raw_grid, _ = self._sheet_grids(sheet)
        c1, r1 = _col_letters_to_index(m1[1]), int(m1[2])
        c2, r2 = _col_letters_to_index(m2[1]), int(m2[2])
        r_lo, r_hi = min(r1, r2), min(max(r1, r2), len(raw_grid))
        c_lo, c_hi = min(c1, c2), max(c1, c2)
        values = []
        for r_idx in range(r_lo, r_hi + 1):
            for c_idx in range(c_lo, c_hi + 1):
                values.append(self.cell_value(r_idx, c_idx, sheet=sheet))
        return values

    def evaluate(self, expression):
        tokens = []
        pos = 0
        while pos < len(expression):
            match = TOKEN_RE.match(expression, pos)
            if not match:
                return None
            pos = match.end()
            if match.group(1) is not None:
                tokens.append(("STR", match.group(1)[1:-1].replace('""', '"')))
            elif match.group(2) is not None:
                tokens.append(("XREF", match.group(2)))
            elif match.group(3) is not None:
                tokens.append(("RANGE", match.group(3)))
            elif match.group(4) is not None:
                tokens.append(("IDENT", match.group(4)))
            elif match.group(5) is not None:
                tokens.append(("NUM", float(match.group(5))))
            elif match.group(6) is not None:
                tokens.append(("OP", match.group(6)))
        if not tokens:
            return None
        cursor = [0]
        value = self._parse_compare(tokens, cursor)
        return value if cursor[0] == len(tokens) else None

    @staticmethod
    def _num(val):
        if isinstance(val, bool):
            return 1.0 if val else 0.0
        if isinstance(val, (int, float)):
            return float(val)
        if val is None or val == "":
            return 0.0
        return float(val)

    def _parse_compare(self, tokens, cursor):
        left = self._parse_add(tokens, cursor)
        while cursor[0] < len(tokens) and tokens[cursor[0]][0] == "OP" and tokens[cursor[0]][1] in {"=", "<>", "<", "<=", ">", ">="}:
            op = tokens[cursor[0]][1]
            cursor[0] += 1
            right = self._parse_add(tokens, cursor)
            if op == "=":
                left = left == right
            elif op == "<>":
                left = left != right
            elif op == "<":
                left = self._num(left) < self._num(right)
            elif op == "<=":
                left = self._num(left) <= self._num(right)
            elif op == ">":
                left = self._num(left) > self._num(right)
            elif op == ">=":
                left = self._num(left) >= self._num(right)
        return left

    def _parse_add(self, tokens, cursor):
        left = self._parse_mul(tokens, cursor)
        while cursor[0] < len(tokens) and tokens[cursor[0]][0] == "OP" and tokens[cursor[0]][1] in {"+", "-"}:
            op = tokens[cursor[0]][1]
            cursor[0] += 1
            right = self._parse_mul(tokens, cursor)
            left = self._num(left) + self._num(right) if op == "+" else self._num(left) - self._num(right)
        return left

    def _parse_mul(self, tokens, cursor):
        left = self._parse_pow(tokens, cursor)
        while cursor[0] < len(tokens) and tokens[cursor[0]][0] == "OP" and tokens[cursor[0]][1] in {"*", "/"}:
            op = tokens[cursor[0]][1]
            cursor[0] += 1
            right = self._parse_pow(tokens, cursor)
            left = self._num(left) * self._num(right) if op == "*" else self._num(left) / self._num(right)
        return left

    def _parse_pow(self, tokens, cursor):
        left = self._parse_unary(tokens, cursor)
        if cursor[0] < len(tokens) and tokens[cursor[0]] == ("OP", "^"):
            cursor[0] += 1
            right = self._parse_pow(tokens, cursor)
            return self._num(left) ** self._num(right)
        return left

    def _parse_unary(self, tokens, cursor):
        if cursor[0] < len(tokens) and tokens[cursor[0]][0] == "OP" and tokens[cursor[0]][1] in {"+", "-"}:
            op = tokens[cursor[0]][1]
            cursor[0] += 1
            val = self._parse_unary(tokens, cursor)
            return -self._num(val) if op == "-" else self._num(val)
        return self._parse_primary(tokens, cursor)

    def _parse_primary(self, tokens, cursor):
        if cursor[0] >= len(tokens):
            raise ValueError("Unexpected end")
        kind, value = tokens[cursor[0]]
        if kind == "NUM":
            cursor[0] += 1
            return value
        if kind == "STR":
            cursor[0] += 1
            return value
        if kind == "XREF":
            cursor[0] += 1
            xm = XREF_RE.fullmatch(value)
            if not xm:
                raise KeyError(value)
            target_sheet = xm[1] if xm[1] is not None else xm[2]
            if xm[5] and xm[6]:
                return self.range_values(f"{xm[3]}{xm[4]}", f"{xm[5]}{xm[6]}", sheet=target_sheet)
            return self.cell_value(int(xm[4]), _col_letters_to_index(xm[3]), sheet=target_sheet)
        if kind == "RANGE":
            cursor[0] += 1
            start_ref, end_ref = value.split(":", 1)
            return self.range_values(start_ref, end_ref)
        if kind == "OP" and value == "(":
            cursor[0] += 1
            inner = self._parse_compare(tokens, cursor)
            if cursor[0] >= len(tokens) or tokens[cursor[0]] != ("OP", ")"):
                raise ValueError("Missing )")
            cursor[0] += 1
            return inner
        if kind == "IDENT":
            cursor[0] += 1
            upper = value.upper()
            if cursor[0] < len(tokens) and tokens[cursor[0]] == ("OP", "("):
                cursor[0] += 1
                args = []
                if cursor[0] < len(tokens) and tokens[cursor[0]] != ("OP", ")"):
                    while True:
                        args.append(self._parse_compare(tokens, cursor))
                        if cursor[0] < len(tokens) and tokens[cursor[0]] == ("OP", ","):
                            cursor[0] += 1
                        else:
                            break
                if cursor[0] >= len(tokens) or tokens[cursor[0]] != ("OP", ")"):
                    raise ValueError("Missing )")
                cursor[0] += 1
                return self._call_func(upper, args)
            if upper == "TRUE":
                return True
            if upper == "FALSE":
                return False
            cell_match = CELL_REF_RE.fullmatch(value)
            if cell_match:
                return self.cell_value(int(cell_match[2]), _col_letters_to_index(cell_match[1]))
        raise ValueError(f"Unsupported token: {value}")

    def _flatten_nums(self, args):
        nums = []
        for item in args:
            if isinstance(item, list):
                for sub in item:
                    if isinstance(sub, (int, float)) and not isinstance(sub, bool):
                        nums.append(float(sub))
            elif isinstance(item, (int, float)) and not isinstance(item, bool):
                nums.append(float(item))
        return nums

    def _call_func(self, name, args):
        if name == "PI":
            return math.pi
        if name == "SIN":
            return math.sin(self._num(args[0]))
        if name == "COS":
            return math.cos(self._num(args[0]))
        if name == "TAN":
            return math.tan(self._num(args[0]))
        if name == "ASIN":
            return math.asin(self._num(args[0]))
        if name == "ACOS":
            return math.acos(self._num(args[0]))
        if name == "ATAN":
            return math.atan(self._num(args[0]))
        if name == "RADIANS":
            return math.radians(self._num(args[0]))
        if name == "DEGREES":
            return math.degrees(self._num(args[0]))
        if name == "SQRT":
            return math.sqrt(self._num(args[0]))
        if name == "ABS":
            return abs(self._num(args[0]))
        if name == "EXP":
            return math.exp(self._num(args[0]))
        if name == "LN":
            return math.log(self._num(args[0]))
        if name == "LOG10":
            return math.log10(self._num(args[0]))
        if name == "LOG":
            return math.log(self._num(args[0]), self._num(args[1])) if len(args) > 1 else math.log10(self._num(args[0]))
        if name == "POWER":
            return self._num(args[0]) ** self._num(args[1])
        if name == "MOD":
            return self._num(args[0]) % self._num(args[1])
        if name == "ROUND":
            return round(self._num(args[0]), int(self._num(args[1])) if len(args) > 1 else 0)
        if name == "FLOOR":
            return math.floor(self._num(args[0]))
        if name == "CEILING":
            return math.ceil(self._num(args[0]))
        if name == "INT":
            return math.floor(self._num(args[0]))
        if name == "SIGN":
            num = self._num(args[0])
            return 1.0 if num > 0 else (-1.0 if num < 0 else 0.0)
        if name == "SUM":
            return sum(self._flatten_nums(args))
        if name in {"AVERAGE", "AVG"}:
            nums = self._flatten_nums(args)
            return sum(nums) / len(nums) if nums else 0.0
        if name == "MIN":
            nums = self._flatten_nums(args)
            return min(nums) if nums else 0.0
        if name == "MAX":
            nums = self._flatten_nums(args)
            return max(nums) if nums else 0.0
        if name == "COUNT":
            return float(len(self._flatten_nums(args)))
        if name == "COUNTA":
            count = 0
            for item in args:
                items = item if isinstance(item, list) else [item]
                count += sum(1 for sub in items if sub not in (None, ""))
            return float(count)
        if name == "PRODUCT":
            result = 1.0
            for num in self._flatten_nums(args):
                result *= num
            return result
        if name == "IF":
            cond = bool(args[0])
            return args[1] if cond else (args[2] if len(args) > 2 else False)
        if name == "IFERROR":
            return args[1] if args[0] is None and len(args) > 1 else args[0]
        if name == "AND":
            return all(bool(item) for item in args)
        if name == "OR":
            return any(bool(item) for item in args)
        if name == "NOT":
            return not bool(args[0])
        raise ValueError(f"Unsupported Excel function: {name}")


# ---------------------------------------------------------------------------
# Excel (.xlsx)
# ---------------------------------------------------------------------------

def _require_openpyxl():
    if not HAS_OPENPYXL:
        raise DocumentError("openpyxl is not installed. Install openpyxl for Excel (.xlsx) support.")


def open_xlsx(content, max_bytes=formats.MAX_BYTES, *, data_only=False, read_only=False):
    _require_openpyxl()
    _check_zip_package(content, "Excel .xlsx", max_bytes)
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


def _extract_raw_grids(ws_values, ws_formulas, max_rows, max_cols):
    raw_grid = []
    cached_grid = []
    for row_index, (val_row, form_row) in enumerate(
        zip(ws_values.iter_rows(values_only=True), ws_formulas.iter_rows(values_only=True)), 1
    ):
        if row_index > max_rows:
            break
        raw_grid.append(list(form_row[:max_cols]))
        cached_grid.append(list(val_row[:max_cols]))
    return raw_grid, cached_grid


def _build_workbook_grids(wb_values, wb_formulas, max_rows, max_cols):
    grids = {}
    for name in wb_formulas.sheetnames[:24]:
        ws_f = wb_formulas[name]
        ws_v = wb_values[name] if name in wb_values.sheetnames else ws_f
        grids[name.casefold()] = _extract_raw_grids(ws_v, ws_f, max_rows, max_cols)
    return grids


def _sheet_rows_evaluated(ws_values, ws_formulas, max_rows, max_cols, *, sheet_name="", workbook_grids=None):
    key = str(sheet_name or getattr(ws_formulas, "title", "")).casefold()
    if workbook_grids and key in workbook_grids:
        raw_grid, cached_grid = workbook_grids[key]
    else:
        raw_grid, cached_grid = _extract_raw_grids(ws_values, ws_formulas, max_rows, max_cols)
    evaluator = _ExcelFormulaEvaluator(raw_grid, cached_grid, sheet_name=key, workbook_grids=workbook_grids)
    rows = []
    formulas = {}
    max_used_col = 0
    for r_idx in range(1, len(raw_grid) + 1):
        row_cells = []
        row_len = max(len(raw_grid[r_idx - 1]), len(cached_grid[r_idx - 1]))
        for c_idx in range(1, row_len + 1):
            raw = raw_grid[r_idx - 1][c_idx - 1] if c_idx <= len(raw_grid[r_idx - 1]) else None
            val = evaluator.cell_value(r_idx, c_idx)
            if isinstance(raw, str) and raw.startswith("="):
                formulas[f"{r_idx - 1},{c_idx - 1}"] = raw
            row_cells.append(_format_cell_value(val, raw)[:300])
        while row_cells and row_cells[-1] == "":
            row_cells.pop()
        if row_cells:
            max_used_col = max(max_used_col, len(row_cells))
        rows.append(row_cells)
    while rows and not rows[-1]:
        rows.pop()
    for row in rows:
        if len(row) < max_used_col:
            row.extend([""] * (max_used_col - len(row)))
    return rows, formulas, evaluator


def _chart_title_text(chart, fallback):
    title = getattr(chart, "title", None)
    if title is None:
        return fallback
    if isinstance(title, str):
        return title.strip() or fallback
    tx = getattr(title, "tx", None)
    if tx is not None:
        rich = getattr(tx, "rich", None)
        if rich and getattr(rich, "p", None):
            parts = []
            for para in rich.p:
                for run in getattr(para, "r", None) or []:
                    if getattr(run, "t", None):
                        parts.append(run.t)
            joined = "".join(parts).strip()
            if joined:
                return joined
        str_ref = getattr(tx, "strRef", None)
        if str_ref and getattr(str_ref, "strCache", None):
            pts = getattr(str_ref.strCache, "pt", None) or []
            joined = " ".join(pt.v for pt in pts if getattr(pt, "v", None)).strip()
            if joined:
                return joined
    return fallback


def _resolve_formula_ref(ref_string, evaluator):
    if not ref_string:
        return []
    match = RANGE_REF_RE.search(str(ref_string))
    if not match:
        return []
    c1 = _col_letters_to_index(match[1])
    r1 = int(match[2])
    c2 = _col_letters_to_index(match[3]) if match[3] else c1
    r2 = int(match[4]) if match[4] else r1
    values = []
    for r_idx in range(min(r1, r2), max(r1, r2) + 1):
        for c_idx in range(min(c1, c2), max(c1, c2) + 1):
            values.append(evaluator.cell_value(r_idx, c_idx))
    return values


def _render_embedded_xlsx_charts(worksheet, evaluator):
    if not charts.HAS_MATPLOTLIB or not getattr(worksheet, "_charts", None):
        return []
    rendered = []
    for index, chart in enumerate(worksheet._charts[:4], 1):
        try:
            cls_name = type(chart).__name__.lower()
            if "pie" in cls_name:
                chart_type = "pie"
            elif "scatter" in cls_name:
                chart_type = "scatter"
            elif "area" in cls_name:
                chart_type = "area"
            elif "line" in cls_name:
                chart_type = "line"
            elif "bar" in cls_name:
                chart_type = "hbar" if getattr(chart, "type", "col") == "bar" else "bar"
            else:
                chart_type = "line"

            title = _chart_title_text(chart, f"{worksheet.title} Chart {index}")
            x_label = _chart_title_text(getattr(chart, "x_axis", None), "")
            y_label = _chart_title_text(getattr(chart, "y_axis", None), "")
            series_list = []
            labels = None

            for s_idx, ser in enumerate(getattr(chart, "series", None) or [], 1):
                ser_name = f"Series {s_idx}"
                ser_title = getattr(ser, "title", None)
                if ser_title is not None:
                    if getattr(ser_title, "v", None):
                        ser_name = str(ser_title.v)
                    elif getattr(ser_title, "strRef", None) and getattr(ser_title.strRef, "f", None):
                        resolved = _resolve_formula_ref(ser_title.strRef.f, evaluator)
                        if resolved and resolved[0]:
                            ser_name = str(resolved[0])

                val_obj = getattr(ser, "yVal", None) if chart_type == "scatter" else getattr(ser, "val", None)
                val_ref = getattr(getattr(val_obj, "numRef", None), "f", None)
                raw_vals = _resolve_formula_ref(val_ref, evaluator)
                nums = [float(v) for v in raw_vals if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]
                if not nums:
                    continue

                if chart_type == "scatter":
                    x_obj = getattr(ser, "xVal", None)
                    x_ref = getattr(getattr(x_obj, "numRef", None), "f", None)
                    raw_x = _resolve_formula_ref(x_ref, evaluator)
                    x_nums = [float(v) for v in raw_x if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)]
                    if len(x_nums) == len(nums):
                        series_list.append({"name": ser_name, "x": x_nums, "y": nums})
                else:
                    if labels is None:
                        cat_obj = getattr(ser, "cat", None)
                        cat_ref = (
                            getattr(getattr(cat_obj, "numRef", None), "f", None)
                            or getattr(getattr(cat_obj, "strRef", None), "f", None)
                        )
                        if cat_ref:
                            raw_cats = _resolve_formula_ref(cat_ref, evaluator)
                            if len(raw_cats) == len(nums):
                                labels = [_format_cell_value(v) for v in raw_cats]
                    series_list.append({"name": ser_name, "values": nums})

            if not series_list:
                continue
            payload = {"series": series_list}
            if labels is not None:
                payload["labels"] = labels
            png_bytes = charts.render_chart(title, chart_type, payload, x_label=x_label, y_label=y_label)
            encoded = base64.b64encode(png_bytes).decode("ascii")
            rendered.append({"title": title, "data_url": f"data:image/png;base64,{encoded}"})
        except Exception:
            continue
    return rendered


def _rows_to_text(sheet_name, rows, formulas, total_rows, total_cols, *, include_formulas=True):
    header = f"Sheet: {sheet_name} ({total_rows} rows x {total_cols} cols)"
    if not rows:
        return header + "\n[Empty sheet]"
    lines = [header]
    for row_idx, row in enumerate(rows):
        rendered_cells = []
        for col_idx, cell in enumerate(row):
            formula = formulas.get(f"{row_idx},{col_idx}") if include_formulas else None
            if formula and cell != formula:
                rendered_cells.append(f"{cell} [{formula}]")
            else:
                rendered_cells.append(cell.replace("\n", " "))
        lines.append(f"{row_idx + 1}\t" + "\t".join(rendered_cells))
    return "\n".join(lines)


def read_xlsx(content, start=1, limit=4, query="", offset=0, rich=False, max_bytes=formats.MAX_BYTES):
    load_charts = rich and not query and len(content) <= 8 * 1024 * 1024
    wb_values = open_xlsx(content, max_bytes=max_bytes, data_only=True, read_only=True)
    wb_formulas = open_xlsx(content, max_bytes=max_bytes, data_only=False, read_only=not load_charts)
    try:
        sheet_names = list(wb_values.sheetnames)
        total_sheets = len(sheet_names)
        if not total_sheets:
            raise DocumentError("This Excel workbook contains no sheets.")

        if query:
            pattern = re.compile(re.escape(query), re.IGNORECASE)
            matches = []
            for sheet_index in range(max(1, start), total_sheets + 1):
                name = sheet_names[sheet_index - 1]
                ws_val = wb_values[name]
                ws_form = wb_formulas[name]
                found_in_sheet = []
                for row_index, (val_row, form_row) in enumerate(
                    zip(ws_val.iter_rows(values_only=True), ws_form.iter_rows(values_only=True)), 1
                ):
                    if row_index > 5000:
                        break
                    for col_index, (val, form) in enumerate(zip(val_row, form_row), 1):
                        text = _format_cell_value(val, form)
                        if text and pattern.search(text):
                            coord = f"{get_column_letter(col_index)}{row_index}"
                            found_in_sheet.append(f"{coord}: {text[:120]}")
                            if len(found_in_sheet) >= 5:
                                break
                    if len(found_in_sheet) >= 5:
                        break
                if found_in_sheet:
                    matches.append({"location": sheet_index, "text": f"{name} — " + " | ".join(found_in_sheet)})
                    if len(matches) >= limit:
                        break
            next_loc = (matches[-1]["location"] + 1) if len(matches) == limit and matches[-1]["location"] < total_sheets else None
            return {
                "units": matches,
                "total": total_sheets,
                "next": next_loc,
                "location_name": "sheet",
                "sheets": sheet_names,
            }

        clamped_start = max(1, min(total_sheets, start))
        stop = min(total_sheets + 1, clamped_start + (1 if rich else min(limit, 4)))
        units = []
        active_rows = []
        active_formulas = {}
        active_dims = (0, 0)
        embedded_charts = []

        row_cap = MAX_PREVIEW_ROWS if rich else MAX_READ_ROWS
        col_cap = MAX_PREVIEW_COLS if rich else MAX_READ_COLS
        workbook_grids = _build_workbook_grids(wb_values, wb_formulas, row_cap, col_cap) if total_sheets > 1 else None
        for sheet_index in range(clamped_start, stop):
            name = sheet_names[sheet_index - 1]
            ws_val = wb_values[name]
            ws_form = wb_formulas[name]
            rows, formulas, evaluator = _sheet_rows_evaluated(
                ws_val, ws_form, row_cap, col_cap, sheet_name=name, workbook_grids=workbook_grids
            )
            total_rows = ws_val.max_row or len(rows)
            total_cols = ws_val.max_column or (len(rows[0]) if rows else 0)
            if sheet_index == clamped_start:
                active_rows = rows
                active_formulas = formulas
                active_dims = (total_rows, total_cols)
                if load_charts:
                    embedded_charts = _render_embedded_xlsx_charts(ws_form, evaluator)
            full_text = _rows_to_text(name, rows, formulas, total_rows, total_cols, include_formulas=not rich)
            first = offset if sheet_index == clamped_start else 0
            end = first + (12000 if rich else 5000)
            unit = {"location": sheet_index, "text": full_text[first:end]}
            if end < len(full_text):
                unit["next_offset"] = end
            units.append(unit)

        result = {
            "units": units,
            "total": total_sheets,
            "next": stop if stop <= total_sheets else None,
            "location_name": "sheet",
            "sheets": sheet_names,
            "outline": [{"location": idx, "title": name[:120]} for idx, name in enumerate(sheet_names, 1)],
        }
        if rich:
            result["rows"] = active_rows
            result["formulas"] = active_formulas
            result["active_sheet"] = sheet_names[clamped_start - 1]
            result["sheet_rows_total"] = active_dims[0]
            result["sheet_cols_total"] = active_dims[1]
            result["columns"] = [get_column_letter(idx) for idx in range(1, (len(active_rows[0]) if active_rows else 0) + 1)]
            if embedded_charts:
                result["embedded_charts"] = embedded_charts
        return result
    finally:
        wb_values.close()
        wb_formulas.close()


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:55 +08:00 harness:Claude
def calculated_sheets(content, max_bytes=formats.MAX_BYTES):
    """(sheet number, text) as read_xlsx gives it to the model, with the results of formulas but without the formulas."""
    with closing(open_xlsx(content, max_bytes=max_bytes, data_only=True, read_only=True)) as wb_values, \
            closing(open_xlsx(content, max_bytes=max_bytes, read_only=True)) as wb_formulas:
        grids = _build_workbook_grids(wb_values, wb_formulas, MAX_READ_ROWS, MAX_READ_COLS)
        sheets = []
        for number, name in enumerate(wb_formulas.sheetnames[:len(grids)], 1):
            rows, _, _ = _sheet_rows_evaluated(None, None, MAX_READ_ROWS, MAX_READ_COLS, sheet_name=name, workbook_grids=grids)
            sheet = wb_values[name]
            columns = sheet.max_column or (len(rows[0]) if rows else 0)
            sheets.append((number, _rows_to_text(name, rows, {}, sheet.max_row or len(rows), columns)))
        return sheets


def _coerce_excel_value(raw):
    if isinstance(raw, (int, float, bool)) or raw is None:
        return raw
    text = str(raw).strip()
    if not text:
        return ""
    if text.startswith("="):
        return text
    if re.fullmatch(r"-?\d+", text):
        try:
            return int(text)
        except ValueError:
            return text
    if re.fullmatch(r"-?\d+\.\d+", text):
        try:
            return float(text)
        except ValueError:
            return text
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
            cat_col = max(1, min(col_count, _col_letters_to_index(cat_match[1])))
            min_row = max(1, int(cat_match[2]) - 1)
            max_row = min(row_count, int(cat_match[4] or cat_match[2]))
    if isinstance(spec.get("data"), str):
        data_match = RANGE_REF_RE.search(spec["data"])
        if data_match:
            min_col = max(1, min(col_count, _col_letters_to_index(data_match[1])))
            max_col = max(min_col, min(col_count, _col_letters_to_index(data_match[3] or data_match[1])))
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
    if not isinstance(spec, dict):
        return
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


def _populate_sheet(worksheet, rows, chart_spec=None, sheet_spec=None):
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
        if sheet_spec:
            _apply_sheet_options(worksheet, sheet_spec, row_count, max_cols)
        chart_list = []
        if chart_spec:
            chart_list.append(chart_spec)
        if isinstance(sheet_spec, dict) and isinstance(sheet_spec.get("charts"), list):
            chart_list.extend(sheet_spec["charts"][:6])
        for c_idx, c_spec in enumerate(chart_list):
            if isinstance(c_spec, dict) and "anchor" not in c_spec and c_idx > 0:
                c_spec = {**c_spec, "anchor": f"{get_column_letter(max_cols + 2)}{2 + c_idx * 18}"}
            _add_excel_chart(worksheet, c_spec, row_count, max_cols)


def audit_xlsx(content, max_bytes=formats.MAX_BYTES):
    """Evaluate workbook formulas and return concise error warnings if any formula fails."""
    warnings = []
    workbook = open_xlsx(content, max_bytes=max_bytes, data_only=False, read_only=True)
    values_wb = open_xlsx(content, max_bytes=max_bytes, data_only=True, read_only=True)
    try:
        workbook_grids = _build_workbook_grids(values_wb, workbook, MAX_PREVIEW_ROWS, MAX_PREVIEW_COLS)
        for name in workbook.sheetnames[:24]:
            ws_f = workbook[name]
            ws_v = values_wb[name] if name in values_wb.sheetnames else ws_f
            rows, formulas, _ = _sheet_rows_evaluated(
                ws_v, ws_f, MAX_PREVIEW_ROWS, MAX_PREVIEW_COLS, sheet_name=name, workbook_grids=workbook_grids
            )
            for r_idx, row_vals in enumerate(rows, 1):
                for c_idx, val in enumerate(row_vals, 1):
                    if isinstance(val, str) and val.strip() in EXCEL_ERROR_TOKENS:
                        coord = f"{get_column_letter(c_idx)}{r_idx}"
                        f_str = formulas.get(f"{r_idx - 1},{c_idx - 1}", "")
                        warnings.append(f"{name}!{coord} evaluated to {val}" + (f" ({f_str})" if f_str else ""))
                        if len(warnings) >= 12:
                            return warnings
    finally:
        workbook.close()
        values_wb.close()
    return warnings


def create_xlsx(text):
    _require_openpyxl()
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
        _populate_sheet(worksheet, sheet_spec.get("rows") or [], sheet_spec.get("chart"), sheet_spec=sheet_spec)
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def edit_xlsx(content, action, location, find, text, max_bytes=formats.MAX_BYTES):
    if action == "rewrite":
        return create_xlsx(text)
    workbook = open_xlsx(content, max_bytes=max_bytes, data_only=False, read_only=False)
    try:
        workbook.calculation.fullCalcOnLoad = True
        sheet_names = list(workbook.sheetnames)
        if not sheet_names:
            raise DocumentError("This Excel workbook has no sheets.")
        target_index = max(1, min(len(sheet_names), location or 1)) - 1
        worksheet = workbook[sheet_names[target_index]]

        if action == "set_cells":
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as error:
                raise DocumentError("set_cells requires JSON mapping cell coordinates to values.") from error
            if isinstance(payload, dict) and "cells" in payload and isinstance(payload["cells"], dict):
                if payload.get("sheet") in workbook.sheetnames:
                    worksheet = workbook[payload["sheet"]]
                cells_map = payload["cells"]
            elif isinstance(payload, dict):
                cells_map = payload
            else:
                raise DocumentError('set_cells requires a JSON object like {"B2": 150, "C2": "=B2*1.1"}.')
            if not cells_map:
                raise DocumentError("Provide at least one cell coordinate to update.")
            for coord, value in cells_map.items():
                if not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]{0,5}", str(coord)):
                    raise DocumentError(f"Invalid Excel cell coordinate: {coord!r}.")
                cell = worksheet[str(coord).upper()]
                if isinstance(value, dict):
                    if "value" in value:
                        cell.value = _coerce_excel_value(value["value"])
                    _apply_cell_style(cell, value)
                else:
                    cell.value = _coerce_excel_value(value)
        elif action == "format_cells":
            try:
                spec = json.loads(text)
            except json.JSONDecodeError as error:
                raise DocumentError('format_cells requires JSON, e.g. {"formats":{"B":"currency"},"total_row":true}.') from error
            if not isinstance(spec, dict):
                raise DocumentError("format_cells requires a JSON object.")
            if spec.get("sheet") in workbook.sheetnames:
                worksheet = workbook[spec["sheet"]]
            _apply_sheet_options(worksheet, spec, max(1, worksheet.max_row), max(1, worksheet.max_column))
        elif action == "add_chart":
            try:
                spec = json.loads(text)
            except json.JSONDecodeError as error:
                raise DocumentError('add_chart requires JSON, e.g. {"type":"line","title":"Trend"}.') from error
            if not isinstance(spec, dict):
                raise DocumentError("add_chart requires a JSON object.")
            if spec.get("sheet") in workbook.sheetnames:
                worksheet = workbook[spec["sheet"]]
            _add_excel_chart(worksheet, spec, max(1, worksheet.max_row), max(1, worksheet.max_column))
        elif action == "insert_rows":
            try:
                spec = json.loads(text)
            except json.JSONDecodeError as error:
                raise DocumentError('insert_rows requires JSON, e.g. {"row":3,"rows":[["Item",100]]}.') from error
            if not isinstance(spec, dict) or not isinstance(spec.get("rows"), list) or not spec["rows"]:
                raise DocumentError('insert_rows requires {"row": N, "rows": [[...]]}.')
            if spec.get("sheet") in workbook.sheetnames:
                worksheet = workbook[spec["sheet"]]
            row_at = max(1, int(spec.get("row", 2)))
            new_rows = spec["rows"][:500]
            worksheet.insert_rows(row_at, amount=len(new_rows))
            for r_offset, row_vals in enumerate(new_rows):
                vals = row_vals if isinstance(row_vals, list) else [row_vals]
                for c_idx, cell_val in enumerate(vals[:60], 1):
                    cell = worksheet.cell(row=row_at + r_offset, column=c_idx)
                    if isinstance(cell_val, dict):
                        cell.value = _coerce_excel_value(cell_val.get("value", ""))
                        _apply_cell_style(cell, cell_val)
                    else:
                        cell.value = _coerce_excel_value(cell_val)
        elif action == "add_sheet":
            specs = _parse_excel_spec(text)
            used_names = set(workbook.sheetnames)
            for spec in specs[:10]:
                title = _safe_sheet_name(spec.get("name") or f"Sheet{len(workbook.sheetnames) + 1}", used_names)
                new_sheet = workbook.create_sheet(title=title)
                _populate_sheet(new_sheet, spec.get("rows") or [], spec.get("chart"), sheet_spec=spec)
        elif action in {"append", "append_rows"}:
            specs = _parse_excel_spec(text)
            rows = specs[0].get("rows") or []
            for row in rows[:2000]:
                worksheet.append([_coerce_excel_value(cell) for cell in (row if isinstance(row, list) else [row])[:60]])
        elif action == "delete_sheet":
            if len(workbook.sheetnames) <= 1:
                raise DocumentError("Cannot delete the only sheet in a workbook.")
            del workbook[worksheet.title]
        elif action == "delete":
            spec = find.strip() or text.strip()
            if re.fullmatch(r"\d+", spec):
                row_num = int(spec)
                if not 1 <= row_num <= max(1, worksheet.max_row):
                    raise DocumentError("Choose a row number within the sheet.")
                worksheet.delete_rows(row_num, 1)
            elif re.fullmatch(r"\d+:\d+", spec):
                start_row, end_row = (int(part) for part in spec.split(":", 1))
                if start_row < 1 or end_row < start_row or end_row > max(1, worksheet.max_row):
                    raise DocumentError("Choose a valid start:end row range.")
                worksheet.delete_rows(start_row, end_row - start_row + 1)
            else:
                raise DocumentError("For Excel delete, pass row number (e.g. find='5') or range (e.g. find='5:8'), or use delete_sheet.")
        elif action in {"replace", "replace_all"}:
            if not find:
                raise DocumentError("Enter the exact text to replace.")
            target_sheets = [workbook[sheet_names[target_index]]] if location else [workbook[n] for n in sheet_names]
            matches = []
            for sheet in target_sheets:
                for row in sheet.iter_rows():
                    for cell in row:
                        if isinstance(cell.value, str) and find in cell.value:
                            matches.append(cell)
            if not matches:
                raise DocumentError("Text was not found in the Excel workbook.")
            if action == "replace" and len(matches) > 1:
                raise DocumentError("More than one cell matches. Specify sheet location or use replace_all.")
            for cell in matches:
                cell.value = _coerce_excel_value(cell.value.replace(find, text))
        else:
            raise DocumentError("Excel actions: set_cells, format_cells, add_chart, insert_rows, append, add_sheet, delete, delete_sheet, replace, replace_all, rewrite.")

        output = io.BytesIO()
        workbook.save(output)
        return output.getvalue()
    finally:
        workbook.close()


# ---------------------------------------------------------------------------
# PowerPoint (.pptx)
# ---------------------------------------------------------------------------

def _require_pptx():
    if not HAS_PPTX:
        raise DocumentError("python-pptx is not installed. Install python-pptx for PowerPoint (.pptx) support.")


def open_pptx(content, max_bytes=formats.MAX_BYTES):
    _require_pptx()
    _check_zip_package(content, "PowerPoint .pptx", max_bytes)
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
    if lines:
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


def read_pptx(content, start=1, limit=6, query="", offset=0, rich=False, max_bytes=formats.MAX_BYTES):
    prs = open_pptx(content, max_bytes=max_bytes)
    slides = list(prs.slides)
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


def _pptx_rgb(tuple_rgb):
    return PptxRGB(*tuple_rgb)


def _add_pptx_runs(paragraph, text, font_name, font_size, color_rgb, accent_rgb=None, bullet=False):
    paragraph.font.name = font_name
    paragraph.font.size = PptxPt(font_size)
    paragraph.font.color.rgb = color_rgb
    if bullet:
        lead = paragraph.add_run()
        lead.text = "•  "
        lead.font.bold = True
        lead.font.color.rgb = accent_rgb or color_rgb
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
    if not isinstance(spec, dict):
        return False
    categories = spec.get("categories") or spec.get("labels") or []
    raw_series = spec.get("series") or []
    if not raw_series and isinstance(spec.get("values"), list):
        raw_series = [{"name": str(spec.get("title") or "Series 1"), "values": spec["values"]}]
    if not categories or not raw_series:
        return False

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
        return False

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
        chart.chart_title.text_frame.paragraphs[0].font.color.rgb = _pptx_rgb(theme["ink"])
    return True


def _add_styled_slide(prs, slide_spec, slide_number, image_resolver=None, theme_name="navy"):
    theme = PPTX_THEMES.get(str(slide_spec.get("theme") or theme_name or "navy").lower(), PPTX_THEMES["navy"])
    font_name = theme["font"]
    blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[-1]
    slide = prs.slides.add_slide(blank_layout)

    # Scale cleanly to the deck's actual dimensions (16:9 default or uploaded 4:3 decks)
    slide_w = prs.slide_width.inches if prs.slide_width else 13.333
    slide_h = prs.slide_height.inches if prs.slide_height else 7.5
    sx = slide_w / 13.333
    sy = slide_h / 7.5
    x = lambda val: Inches(val * sx)
    y = lambda val: Inches(val * sy)

    explicit_layout = str(slide_spec.get("layout") or "").strip().lower()
    if not explicit_layout:
        if slide_spec.get("metrics"):
            explicit_layout = "metrics"
        elif slide_spec.get("left") or slide_spec.get("right"):
            explicit_layout = "two_column"
        elif slide_spec.get("quote"):
            explicit_layout = "quote"
        elif slide_number == 1 and not slide_spec.get("bullets") and not slide_spec.get("table") and not slide_spec.get("image_id") and not slide_spec.get("chart"):
            explicit_layout = "title"
        else:
            explicit_layout = "content"

    bg_fill = slide.background.fill
    bg_fill.solid()

    if explicit_layout in {"title", "section"}:
        bg_fill.fore_color.rgb = _pptx_rgb(theme["cover"])
        accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x(0.85), y(2.15), x(1.2), y(0.08))
        accent.fill.solid()
        accent.fill.fore_color.rgb = _pptx_rgb(theme["accent"])
        accent.line.fill.background()

        if explicit_layout == "section" and slide_spec.get("kicker"):
            kbox = slide.shapes.add_textbox(x(0.85), y(1.65), x(11.6), y(0.45))
            kp = kbox.text_frame.paragraphs[0]
            kp.text = str(slide_spec["kicker"]).upper()[:60]
            kp.font.name = font_name
            kp.font.size = PptxPt(13)
            kp.font.bold = True
            kp.font.color.rgb = _pptx_rgb(theme["accent2"])

        title_box = slide.shapes.add_textbox(x(0.85), y(2.4), x(11.6), y(2.0))
        title_frame = title_box.text_frame
        title_frame.word_wrap = True
        title_para = title_frame.paragraphs[0]
        title_para.text = str(slide_spec.get("title") or "Presentation")
        title_para.font.name = font_name
        title_para.font.size = PptxPt(40 if explicit_layout == "title" else 36)
        title_para.font.bold = True
        title_para.font.color.rgb = _pptx_rgb(theme["cover_text"])

        subtitle = str(slide_spec.get("subtitle") or "\n".join(slide_spec.get("paragraphs") or [])).strip()
        if subtitle:
            sub_box = slide.shapes.add_textbox(x(0.85), y(4.45), x(11.2), y(1.4))
            sub_frame = sub_box.text_frame
            sub_frame.word_wrap = True
            _add_pptx_lines(sub_frame, subtitle, font_name, 19, _pptx_rgb(theme["cover_sub"]))

        if slide_spec.get("footer"):
            fbox = slide.shapes.add_textbox(x(0.85), y(6.75), x(11.2), y(0.4))
            fp = fbox.text_frame.paragraphs[0]
            fp.text = str(slide_spec["footer"])[:100]
            fp.font.name = font_name
            fp.font.size = PptxPt(12)
            fp.font.color.rgb = _pptx_rgb(theme["muted"])
    else:
        bg_fill.fore_color.rgb = _pptx_rgb(theme["bg"])
        top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(slide_w), y(0.1))
        top_bar.fill.solid()
        top_bar.fill.fore_color.rgb = _pptx_rgb(theme["accent"])
        top_bar.line.fill.background()

        title_box = slide.shapes.add_textbox(x(0.75), y(0.38), x(11.8), y(0.82))
        title_frame = title_box.text_frame
        title_frame.word_wrap = True
        title_para = title_frame.paragraphs[0]
        title_para.text = str(slide_spec.get("title") or f"Slide {slide_number}")
        title_para.font.name = font_name
        title_para.font.size = PptxPt(26 if len(title_para.text) <= 58 else 22)
        title_para.font.bold = True
        title_para.font.color.rgb = _pptx_rgb(theme["ink"])

        divider = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x(0.75), y(1.24), x(11.83), y(0.02))
        divider.fill.solid()
        divider.fill.fore_color.rgb = _pptx_rgb(theme["border"])
        divider.line.fill.background()

        image_bytes = None
        image_id = str(slide_spec.get("image_id") or "").strip()
        if image_id and image_resolver:
            image_bytes = image_resolver(image_id)
        chart_spec = slide_spec.get("chart") if isinstance(slide_spec.get("chart"), dict) else None
        has_visual = bool(image_bytes or chart_spec)
        bullets = [str(item) for item in (slide_spec.get("bullets") or []) if str(item).strip()]
        paragraphs = [str(item) for item in (slide_spec.get("paragraphs") or []) if str(item).strip()]
        table_rows = slide_spec.get("table")
        has_text = bool(bullets or paragraphs)

        if explicit_layout == "quote":
            q_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x(1.1), y(2.15), x(0.12), y(3.0))
            q_bar.fill.solid()
            q_bar.fill.fore_color.rgb = _pptx_rgb(theme["accent"])
            q_bar.line.fill.background()
            q_box = slide.shapes.add_textbox(x(1.55), y(2.15), x(10.4), y(2.7))
            q_frame = q_box.text_frame
            q_frame.word_wrap = True
            q_para = q_frame.paragraphs[0]
            q_text = str(slide_spec.get("quote") or "\n".join(paragraphs or bullets)).strip()
            q_para.text = f'“{q_text}”'
            q_para.font.name = font_name
            q_para.font.size = PptxPt(25 if len(q_text) < 160 else 20)
            q_para.font.italic = True
            q_para.font.color.rgb = _pptx_rgb(theme["ink"])
            if slide_spec.get("attribution"):
                a_box = slide.shapes.add_textbox(x(1.55), y(4.95), x(10.0), y(0.5))
                a_para = a_box.text_frame.paragraphs[0]
                a_para.text = f"— {slide_spec['attribution']}"
                a_para.font.name = font_name
                a_para.font.size = PptxPt(15)
                a_para.font.bold = True
                a_para.font.color.rgb = _pptx_rgb(theme["muted"])
        elif explicit_layout == "metrics" and isinstance(slide_spec.get("metrics"), list):
            items = [m for m in slide_spec["metrics"] if isinstance(m, dict)][:4]
            count = max(1, len(items))
            gap = 0.28
            card_w = (11.83 - gap * (count - 1)) / count
            card_h = 2.25 if (has_text or has_visual or table_rows) else 3.4
            for idx, metric in enumerate(items):
                cx = 0.75 + idx * (card_w + gap)
                card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x(cx), y(1.55), x(card_w), y(card_h))
                card.fill.solid()
                card.fill.fore_color.rgb = _pptx_rgb(theme["card"])
                card.line.color.rgb = _pptx_rgb(theme["border"])
                stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x(cx), y(1.55), x(card_w), y(0.07))
                stripe.fill.solid()
                stripe.fill.fore_color.rgb = _pptx_rgb(theme["accent"] if idx % 2 == 0 else theme["accent2"])
                stripe.line.fill.background()

                vbox = slide.shapes.add_textbox(x(cx + 0.2), y(1.8), x(card_w - 0.4), y(card_h - 0.35))
                vf = vbox.text_frame
                vf.word_wrap = True
                vp = vf.paragraphs[0]
                vp.text = str(metric.get("value") or "")[:24]
                vp.font.name = font_name
                vp.font.size = PptxPt(32 if count <= 3 else 26)
                vp.font.bold = True
                vp.font.color.rgb = _pptx_rgb(theme["ink"])
                lp = vf.add_paragraph()
                lp.space_before = PptxPt(6)
                lp.text = str(metric.get("label") or "")[:60]
                lp.font.name = font_name
                lp.font.size = PptxPt(13)
                lp.font.color.rgb = _pptx_rgb(theme["muted"])
                if metric.get("delta"):
                    dp = vf.add_paragraph()
                    dp.space_before = PptxPt(6)
                    dp.text = str(metric["delta"])[:36]
                    dp.font.name = font_name
                    dp.font.size = PptxPt(12.5)
                    dp.font.bold = True
                    dp.font.color.rgb = _pptx_rgb(theme["accent"])
            if has_text:
                bbox = slide.shapes.add_textbox(x(0.75), y(4.1), x(11.8), y(2.7))
                bf = bbox.text_frame
                bf.word_wrap = True
                for b_idx, text_item in enumerate(paragraphs + bullets):
                    p = bf.paragraphs[0] if b_idx == 0 else bf.add_paragraph()
                    p.space_after = PptxPt(8)
                    _add_pptx_runs(p, text_item, font_name, 16, _pptx_rgb(theme["body"]), _pptx_rgb(theme["accent"]), bullet=b_idx >= len(paragraphs))
        elif explicit_layout == "two_column":
            cols = [slide_spec.get("left") or {}, slide_spec.get("right") or {}]
            for c_idx, col_spec in enumerate(cols):
                cx = 0.75 + c_idx * 6.08
                card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x(cx), y(1.55), x(5.75), y(5.25))
                card.fill.solid()
                card.fill.fore_color.rgb = _pptx_rgb(theme["card"])
                card.line.color.rgb = _pptx_rgb(theme["border"])
                cbox = slide.shapes.add_textbox(x(cx + 0.28), y(1.78), x(5.2), y(4.8))
                cf = cbox.text_frame
                cf.word_wrap = True
                first = True
                if isinstance(col_spec, dict) and col_spec.get("title"):
                    hp = cf.paragraphs[0]
                    first = False
                    hp.text = str(col_spec["title"])[:70]
                    hp.space_after = PptxPt(10)
                    hp.font.name = font_name
                    hp.font.size = PptxPt(18)
                    hp.font.bold = True
                    hp.font.color.rgb = _pptx_rgb(theme["accent"] if c_idx == 0 else theme["accent2"])
                col_items = col_spec.get("bullets") or col_spec.get("items") or ([col_spec] if isinstance(col_spec, str) else [])
                col_size = 15.5 if len(col_items) <= 6 else 13.5
                for item in col_items[:12]:
                    p = cf.paragraphs[0] if first else cf.add_paragraph()
                    first = False
                    p.space_after = PptxPt(8)
                    _add_pptx_runs(p, item, font_name, col_size, _pptx_rgb(theme["body"]), _pptx_rgb(theme["accent"]), bullet=True)
        else:
            if has_text:
                text_w = x(5.7) if has_visual else x(11.8)
                text_h = y(2.4) if table_rows else y(5.3)
                body_box = slide.shapes.add_textbox(x(0.75), y(1.5), text_w, text_h)
                body_frame = body_box.text_frame
                body_frame.word_wrap = True
                total_chars = sum(len(t) for t in paragraphs + bullets)
                body_size = 17 if (len(bullets) <= 5 and total_chars < 420) else (15 if len(bullets) <= 8 and total_chars < 680 else 13.5)
                first_para = True
                for para_text in paragraphs:
                    para = body_frame.paragraphs[0] if first_para else body_frame.add_paragraph()
                    first_para = False
                    para.space_after = PptxPt(9)
                    _add_pptx_runs(para, para_text, font_name, body_size + 0.5, _pptx_rgb(theme["body"]))
                for bullet_text in bullets:
                    para = body_frame.paragraphs[0] if first_para else body_frame.add_paragraph()
                    first_para = False
                    para.space_after = PptxPt(8)
                    _add_pptx_runs(para, bullet_text, font_name, body_size, _pptx_rgb(theme["body"]), _pptx_rgb(theme["accent"]), bullet=True)

            if table_rows and isinstance(table_rows, list) and table_rows[0]:
                row_count = min(len(table_rows), 14)
                col_count = min(len(table_rows[0]), 8)
                top = y(4.15) if has_text else y(1.58)
                tbl_width = x(5.7) if has_visual else x(11.8)
                tbl_height = y(min(4.9, 0.48 * row_count))
                table = slide.shapes.add_table(row_count, col_count, x(0.75), top, tbl_width, tbl_height).table
                for r_idx in range(row_count):
                    row_data = table_rows[r_idx]
                    for c_idx in range(col_count):
                        cell = table.cell(r_idx, c_idx)
                        cell_text = row_data[c_idx] if c_idx < len(row_data) else ""
                        cell.fill.solid()
                        if r_idx == 0:
                            cell.fill.fore_color.rgb = _pptx_rgb(theme["cover"])
                            _add_pptx_lines(cell.text_frame, cell_text, font_name, 13, _pptx_rgb(theme["cover_text"]))
                            for p in cell.text_frame.paragraphs:
                                p.font.bold = True
                        else:
                            cell.fill.fore_color.rgb = _pptx_rgb(theme["card"] if r_idx % 2 == 0 else theme["bg"])
                            _add_pptx_lines(cell.text_frame, cell_text, font_name, 12, _pptx_rgb(theme["body"]))

            if chart_spec:
                left = x(6.7) if (has_text or table_rows) else x(1.1)
                cw = x(5.9) if (has_text or table_rows) else x(11.1)
                _add_pptx_native_chart(slide, chart_spec, left, y(1.55), cw, y(5.15), theme)
            elif image_bytes:
                left = x(6.75) if (has_text or table_rows) else x(1.65)
                max_w = x(5.85) if (has_text or table_rows) else x(10.0)
                max_h = y(5.2)
                picture = slide.shapes.add_picture(io.BytesIO(image_bytes), left, y(1.55), width=max_w)
                if picture.height > max_h:
                    scale = max_h / picture.height
                    picture.height = int(picture.height * scale)
                    picture.width = int(picture.width * scale)

        footer = slide.shapes.add_textbox(x(11.6), y(7.05), x(1.0), y(0.32))
        footer_para = footer.text_frame.paragraphs[0]
        footer_para.alignment = PP_ALIGN.RIGHT
        footer_para.text = str(slide_number)
        footer_para.font.name = font_name
        footer_para.font.size = PptxPt(11)
        footer_para.font.color.rgb = _pptx_rgb(theme["muted"])

    notes_text = str(slide_spec.get("notes") or "").strip()
    if notes_text:
        slide.notes_slide.notes_text_frame.text = notes_text
    return slide


def audit_pptx(content, max_bytes=formats.MAX_BYTES):
    """Flag dense slides that risk text overflow so the AI can split or tighten them."""
    warnings = []
    prs = open_pptx(content, max_bytes=max_bytes)
    for idx, slide in enumerate(prs.slides, 1):
        lines = 0
        chars = 0
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    txt = para.text.strip()
                    if txt:
                        lines += 1
                        chars += len(txt)
        if lines > 11 or chars > 850:
            warnings.append(f"Slide {idx} is dense ({lines} lines, {chars} chars) — consider splitting.")
    return warnings


def _deck_uses_master_placeholders(prs):
    for slide in list(prs.slides)[:10]:
        if any(shape.is_placeholder for shape in slide.shapes):
            return True
    return False


def _add_master_slide(prs, slide_spec, image_resolver=None):
    """Populate the uploaded deck's native slide-master placeholders so branding/fonts stay intact."""
    explicit_layout = str(slide_spec.get("layout") or "").strip().lower()
    is_cover = explicit_layout == "title"
    layouts = list(prs.slide_layouts)
    chosen = None
    if is_cover and layouts:
        chosen = layouts[0]
    elif len(layouts) > 1:
        chosen = layouts[1]
    if chosen is None:
        return None

    slide = prs.slides.add_slide(chosen)
    title_shape = slide.shapes.title
    if title_shape and title_shape.has_text_frame:
        title_shape.text = str(slide_spec.get("title") or "")

    body_ph = None
    for ph in slide.placeholders:
        if title_shape is not None and ph.element is title_shape.element:
            continue
        if ph.has_text_frame:
            body_ph = ph
            break

    bullets = [str(item) for item in (slide_spec.get("bullets") or []) if str(item).strip()]
    paragraphs = [str(item) for item in (slide_spec.get("paragraphs") or []) if str(item).strip()]
    subtitle = str(slide_spec.get("subtitle") or "").strip()

    if body_ph is not None:
        tf = body_ph.text_frame
        tf.clear()
        lines = ([subtitle] if is_cover and subtitle else []) + paragraphs + bullets
        for idx, line in enumerate(lines):
            para = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            para.text = line

    slide_w = prs.slide_width.inches if prs.slide_width else 13.333
    slide_h = prs.slide_height.inches if prs.slide_height else 7.5
    table_rows = slide_spec.get("table")
    if table_rows and isinstance(table_rows, list) and table_rows[0]:
        r_cnt = min(len(table_rows), 14)
        c_cnt = min(len(table_rows[0]), 8)
        top_in = slide_h * (0.55 if (bullets or paragraphs) else 0.24)
        tbl = slide.shapes.add_table(r_cnt, c_cnt, Inches(slide_w * 0.06), Inches(top_in),
                                     Inches(slide_w * 0.88), Inches(min(slide_h * 0.38, 0.45 * r_cnt))).table
        for r_i in range(r_cnt):
            for c_i in range(c_cnt):
                tbl.cell(r_i, c_i).text = str(table_rows[r_i][c_i]) if c_i < len(table_rows[r_i]) else ""

    chart_spec = slide_spec.get("chart") if isinstance(slide_spec.get("chart"), dict) else None
    image_id = str(slide_spec.get("image_id") or "").strip()
    image_bytes = image_resolver(image_id) if (image_id and image_resolver) else None
    if chart_spec:
        _add_pptx_native_chart(slide, chart_spec, Inches(slide_w * 0.52), Inches(slide_h * 0.22),
                               Inches(slide_w * 0.42), Inches(slide_h * 0.65), PPTX_THEMES["navy"])
    elif image_bytes:
        pic = slide.shapes.add_picture(io.BytesIO(image_bytes), Inches(slide_w * 0.52), Inches(slide_h * 0.22),
                                       width=Inches(slide_w * 0.42))
        max_h = Inches(slide_h * 0.65)
        if pic.height > max_h:
            scale = max_h / pic.height
            pic.height = int(pic.height * scale)
            pic.width = int(pic.width * scale)

    notes_text = str(slide_spec.get("notes") or "").strip()
    if notes_text:
        slide.notes_slide.notes_text_frame.text = notes_text
    return slide


def _add_slide_for_edit(prs, slide_spec, slide_number, image_resolver=None, theme_name="", prefer_master=False):
    explicit_layout = str(slide_spec.get("layout") or "").strip().lower()
    has_custom_layout = bool(
        slide_spec.get("metrics") or slide_spec.get("left") or slide_spec.get("right")
        or slide_spec.get("quote") or explicit_layout in {"section", "metrics", "two_column", "quote"}
    )
    if prefer_master and not theme_name and not slide_spec.get("theme") and not has_custom_layout:
        added = _add_master_slide(prs, slide_spec, image_resolver=image_resolver)
        if added is not None:
            return added
    return _add_styled_slide(prs, slide_spec, slide_number, image_resolver=image_resolver, theme_name=theme_name or "navy")


def create_pptx(text, image_resolver=None):
    _require_pptx()
    slides_spec, theme_name = _parse_pptx_slides(text)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    for idx, spec in enumerate(slides_spec[:60], 1):
        _add_styled_slide(prs, spec, idx, image_resolver=image_resolver, theme_name=theme_name or "navy")
    output = io.BytesIO()
    prs.save(output)
    return output.getvalue()


def _replace_in_pptx_frame(text_frame, find, replacement, allow_multiple):
    replaced = 0
    for paragraph in text_frame.paragraphs:
        if find not in paragraph.text:
            continue
        if not allow_multiple and (replaced > 0 or paragraph.text.count(find) > 1):
            raise DocumentError("More than one match found. Specify slide location or use replace_all.")
        for run in paragraph.runs:
            if find in run.text:
                run.text = run.text.replace(find, replacement)
                replaced += 1
        if find in paragraph.text:
            new_text = paragraph.text.replace(find, replacement)
            if paragraph.runs:
                paragraph.runs[0].text = new_text
                for extra in paragraph.runs[1:]:
                    extra.text = ""
            else:
                paragraph.text = new_text
            replaced += 1
    return replaced


def _delete_pptx_slide(prs, zero_index):
    slide_id_list = prs.slides._sldIdLst
    slide_entry = slide_id_list[zero_index]
    rel_id = slide_entry.rId
    prs.part.drop_rel(rel_id)
    slide_id_list.remove(slide_entry)


def edit_pptx(content, action, location, find, text, max_bytes=formats.MAX_BYTES, image_resolver=None):
    if action == "rewrite":
        return create_pptx(text, image_resolver=image_resolver)
    prs = open_pptx(content, max_bytes=max_bytes)
    slides = list(prs.slides)
    if not slides:
        raise DocumentError("This PowerPoint presentation has no slides.")

    prefer_master = _deck_uses_master_placeholders(prs)

    if action == "append":
        new_specs, theme_name = _parse_pptx_slides(text)
        start_num = len(slides) + 1
        for offset_idx, spec in enumerate(new_specs[:30]):
            _add_slide_for_edit(prs, spec, start_num + offset_idx, image_resolver=image_resolver,
                                theme_name=theme_name, prefer_master=prefer_master)
    elif action == "insert_after":
        if not 1 <= location <= len(slides):
            raise DocumentError("Choose a slide number to insert after.")
        new_specs, theme_name = _parse_pptx_slides(text)
        before_count = len(prs.slides)
        for offset_idx, spec in enumerate(new_specs[:30]):
            _add_slide_for_edit(prs, spec, location + 1 + offset_idx, image_resolver=image_resolver,
                                theme_name=theme_name, prefer_master=prefer_master)
        sld_list = prs.slides._sldIdLst
        inserted_nodes = list(sld_list)[before_count:]
        for node in inserted_nodes:
            sld_list.remove(node)
        insert_pos = location
        for node in inserted_nodes:
            sld_list.insert(insert_pos, node)
            insert_pos += 1
    elif action == "replace_slide":
        if not 1 <= location <= len(slides):
            raise DocumentError("Choose a slide number to replace.")
        new_specs, theme_name = _parse_pptx_slides(text)
        before_count = len(prs.slides)
        _add_slide_for_edit(prs, new_specs[0], location, image_resolver=image_resolver,
                            theme_name=theme_name, prefer_master=prefer_master)
        sld_list = prs.slides._sldIdLst
        new_node = list(sld_list)[before_count]
        sld_list.remove(new_node)
        sld_list.insert(location - 1, new_node)
        _delete_pptx_slide(prs, location)
    elif action == "move":
        if not 1 <= location <= len(slides):
            raise DocumentError("Choose a slide number to move.")
        target_str = (text or find).strip()
        if not target_str.isdigit():
            raise DocumentError("Provide destination slide number in text (e.g. '2').")
        target_pos = max(1, min(len(slides), int(target_str)))
        sld_list = prs.slides._sldIdLst
        node = list(sld_list)[location - 1]
        sld_list.remove(node)
        sld_list.insert(target_pos - 1, node)
    elif action == "delete":
        if len(slides) <= 1:
            raise DocumentError("Cannot delete the only slide of a presentation.")
        if not 1 <= location <= len(slides):
            raise DocumentError("Choose a slide number to delete.")
        _delete_pptx_slide(prs, location - 1)
    elif action == "note":
        if not 1 <= (location or 1) <= len(slides):
            raise DocumentError("Choose a slide number for speaker notes.")
        slides[(location or 1) - 1].notes_slide.notes_text_frame.text = text
    elif action in {"replace", "replace_all"}:
        if not find:
            raise DocumentError("Enter the exact text to replace.")
        target_slides = [slides[location - 1]] if 1 <= location <= len(slides) else slides
        allow_multiple = action == "replace_all"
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
        match_count = sum(paragraph.text.count(find) for frame in frames for paragraph in frame.paragraphs)
        if not match_count:
            raise DocumentError("Text was not found in the presentation.")
        if not allow_multiple and match_count > 1:
            raise DocumentError("More than one match found. Specify slide location or use replace_all.")
        for frame in frames:
            _replace_in_pptx_frame(frame, find, text, allow_multiple=True)
    else:
        raise DocumentError("PowerPoint actions: replace, replace_all, append, insert_after, replace_slide, move, delete, note, rewrite.")

    output = io.BytesIO()
    prs.save(output)
    return output.getvalue()
