# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 19:05 +08:00 harness:Claude
"""Work out Excel formulas for workbooks that were saved without results. Formulas are read, never run as code."""

import math
import operator
import re
from itertools import islice

FIRST_ROWS = 400
MAX_ROWS = 20000
MAX_COLUMNS = 100
ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!"}
TOKEN = re.compile(r"""\s*(?:
    (?P<text>"(?:[^"]|"")*") |
    (?P<cells>(?:(?:'(?P<quoted>(?:[^']|'')+)'|(?P<sheet>[^\W\d][\w.]*))!)?
        \$?(?P<column>[A-Za-z]{1,3})\$?(?P<row>[1-9]\d{0,6})
        (?::\$?(?P<last_column>[A-Za-z]{1,3})\$?(?P<last_row>[1-9]\d{0,6}))?(?![\w(])) |
    (?P<number>(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?) |
    (?P<name>[A-Za-z_][\w.]*) |
    (?P<sign><=|>=|<>|[-+*/^&%(),=<>])
)\s*""", re.VERBOSE)
RANKS = {"=": 1, "<>": 1, "<": 1, "<=": 1, ">": 1, ">=": 1, "&": 2, "+": 3, "-": 3, "*": 4, "/": 4, "^": 5}
COMPARISONS = {"=": operator.eq, "<>": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv, "^": math.pow}


class CellError(Exception):
    """An Excel error such as #DIV/0!"""


class Unsupported(Exception):
    """Something only Excel or LibreOffice can work out."""


def column_number(letters):
    number = 0
    for letter in letters.upper():
        number = number * 26 + ord(letter) - 64
    return number


class Parser:
    """Turns a formula into nested tuples: (what, details...)."""

    def __init__(self, formula):
        self.tokens = []
        position = 0
        while position < len(formula):
            match = TOKEN.match(formula, position)
            if not match:
                raise Unsupported
            position = match.end()
            self.tokens.append((match.lastgroup, match))
        self.tokens.reverse()

    def tree(self):
        found = self.expression()
        if self.tokens:
            raise Unsupported
        return found

    def sign(self):
        return self.tokens[-1][1]["sign"] if self.tokens else None

    def take(self, sign):
        if self.sign() != sign:
            raise Unsupported
        self.tokens.pop()

    def expression(self, lowest=1):
        left = self.operand()
        while (rank := RANKS.get(self.sign(), 0)) >= lowest:
            left = self.tokens.pop()[1]["sign"], left, self.expression(rank + 1)
        return left

    def operand(self):
        if not self.tokens:
            raise Unsupported
        kind, match = self.tokens.pop()
        if match["sign"] == "+":
            return self.operand()
        if match["sign"] == "-":
            return "*", ("value", -1), self.operand()
        if match["sign"] == "(":
            found = self.expression()
            self.take(")")
        elif kind == "text":
            found = "value", match["text"][1:-1].replace('""', '"')
        elif kind == "number":
            found = "value", float(match["number"])
        elif kind == "cells":
            sheet = match["quoted"].replace("''", "'") if match["quoted"] else match["sheet"]
            first = int(match["row"]), column_number(match["column"])
            found = "cell", sheet, *first
            if match["last_row"]:
                last = int(match["last_row"]), column_number(match["last_column"])
                found = "range", sheet, *map(min, first, last), *map(max, first, last)
        elif kind == "name" and self.sign() == "(":
            found = "call", match["name"].upper(), self.arguments()
        elif kind == "name" and match["name"].upper() in ("TRUE", "FALSE"):
            found = "value", match["name"].upper() == "TRUE"
        else:
            raise Unsupported
        while self.sign() == "%":
            self.take("%")
            found = "/", found, ("value", 100)
        return found

    def arguments(self):
        self.take("(")
        found = []
        while self.sign() != ")":
            if found:
                self.take(",")
            found.append(self.expression())
        self.take(")")
        return found


def number(value):
    if isinstance(value, (int, float)):
        return value
    if value in (None, ""):
        return 0
    if not isinstance(value, str):
        raise Unsupported  # a date
    try:
        return float(value)
    except ValueError as error:
        raise CellError("#VALUE!") from error


def text(value):
    if isinstance(value, bool):
        return str(value).upper()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return "" if value is None else str(value)


def compared(sign, left, right):
    if left is None or right is None:  # an empty cell equals both 0 and ""
        empty = "" if isinstance(left, str) or isinstance(right, str) else 0
        left, right = (empty if side is None else side for side in (left, right))
    if isinstance(left, str) and isinstance(right, str):
        left, right = left.casefold(), right.casefold()
    elif isinstance(left, str) or isinstance(right, str):  # text comes after every number
        left, right = isinstance(left, str), isinstance(right, str)
    return COMPARISONS[sign](left, right)


def rounded(value, digits=0):
    size = 10 ** int(digits)
    return math.copysign(math.floor(abs(value) * size + 0.5) / size, value)


# These take numbers.
MATHS = {
    "PI": lambda: math.pi, "SIN": math.sin, "COS": math.cos, "TAN": math.tan, "ASIN": math.asin, "ACOS": math.acos,
    "ATAN": math.atan, "RADIANS": math.radians, "DEGREES": math.degrees, "SQRT": math.sqrt, "ABS": abs, "EXP": math.exp,
    "LN": math.log, "LOG10": math.log10, "LOG": lambda value, base=10: math.log(value, base), "POWER": math.pow,
    "MOD": operator.mod, "ROUND": rounded, "INT": math.floor, "SIGN": lambda value: (value > 0) - (value < 0),
    "FLOOR": lambda value, step=1: math.floor(value / step) * step,
    "CEILING": lambda value, step=1: math.ceil(value / step) * step,
}
# These take every number in the cells they are given.
TOTALS = {
    "SUM": sum, "AVERAGE": lambda numbers: sum(numbers) / len(numbers), "MIN": lambda numbers: min(numbers, default=0),
    "MAX": lambda numbers: max(numbers, default=0), "COUNT": len, "PRODUCT": math.prod,
}


class Workbook:
    """The cells of a workbook. Formulas without a saved result are worked out."""

    def __init__(self, saved, formulas):
        self.saved, self.formulas = saved, formulas
        self.names = {name.casefold(): name for name in formulas.sheetnames}
        self.loaded = {}
        self.known = {}

    def rows(self, sheet, until=1):
        """(rows as written, rows with saved results), loaded at least up to a row."""
        name = self.names.get(sheet.casefold())
        if name is None:
            raise CellError("#REF!")
        until = min(until, self.formulas[name].max_row or until)
        if until > MAX_ROWS:
            raise Unsupported
        limit, rows = self.loaded.get(name, (0, None))
        if limit < until:
            limit = FIRST_ROWS if until <= FIRST_ROWS else MAX_ROWS
            rows = [[row[:MAX_COLUMNS] for row in islice(book[name].iter_rows(values_only=True), limit)]
                    for book in (self.formulas, self.saved)]
            self.loaded[name] = limit, rows
        return rows

    def cell(self, sheet, row, column):
        key = sheet.casefold(), row, column
        if key not in self.known:
            written, saved = (cells[row - 1][column - 1] if row <= len(cells) and column <= len(cells[row - 1]) else None
                              for cells in self.rows(sheet, row))
            if saved is None and isinstance(written, str) and written.startswith("="):
                self.known[key] = "#REF!"  # what a formula finds when it leads back to itself
                saved = self.result(sheet, written[1:])
            self.known[key] = written if saved is None else saved
        return self.known[key]

    def result(self, sheet, formula):
        """None when only Excel or LibreOffice can work it out."""
        try:
            answer = self.value(sheet, Parser(formula).tree())
            return 0 if answer is None else answer
        except CellError as error:
            return str(error)
        except ZeroDivisionError:
            return "#DIV/0!"
        except (ValueError, OverflowError):
            return "#NUM!"
        except (Unsupported, TypeError, IndexError, RecursionError):
            return None

    def value(self, sheet, tree):
        what, *details = tree
        if what == "value":
            return details[0]
        if what == "cell":
            found = self.cell(details[0] or sheet, *details[1:])
            if isinstance(found, str) and found in ERRORS:
                raise CellError(found)
            if isinstance(found, str) and found.startswith("="):
                raise Unsupported
            return found
        if what == "range":
            other, first_row, first_column, last_row, last_column = details
            last_row = min(last_row, len(self.rows(other or sheet, last_row)[0]))
            return [self.value(sheet, ("cell", other, row, column))
                    for row in range(first_row, last_row + 1) for column in range(first_column, last_column + 1)]
        if what == "call":
            return self.call(sheet, *details)
        left, right = (self.value(sheet, side) for side in details)
        if isinstance(left, list) or isinstance(right, list):
            raise Unsupported
        if what == "&":
            return text(left) + text(right)
        return ARITHMETIC[what](number(left), number(right)) if what in ARITHMETIC else compared(what, left, right)

    def call(self, sheet, name, arguments):
        def value(index):
            return self.value(sheet, arguments[index])

        if name == "IF":
            return value(1) if number(value(0)) else value(2) if len(arguments) > 2 else False
        if name == "IFERROR":
            try:
                return value(0)
            except (CellError, ValueError, ArithmeticError):
                return value(1)
        values = [value(index) for index in range(len(arguments))]
        if name in MATHS:
            return MATHS[name](*map(number, values))
        if name == "NOT":
            return not number(*values)
        items = [item for found in values for item in (found if isinstance(found, list) else [found])]
        if name == "COUNTA":
            return sum(item not in (None, "") for item in items)
        numbers = [item for item in items if isinstance(item, (int, float))]
        if name in ("AND", "OR"):
            return (all if name == "AND" else any)(numbers)
        if name in TOTALS:
            return TOTALS[name]([item for item in numbers if not isinstance(item, bool)])
        raise Unsupported
