# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-03 14:17 +08:00 harness:Antigravity
"""Read, render, create and edit PDF, Word and text documents cleanly."""

import base64
import csv
import io
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import cache
from html import escape
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import pymupdf
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from lxml.etree import XMLSyntaxError
from PIL import Image, ImageOps

DEFAULT_MAX_MB = 32
MAX_BYTES = DEFAULT_MAX_MB * 1024 * 1024
TEXT_FORMATS = {
    "txt", "md", "markdown", "csv", "tsv", "html", "htm", "json", "jsonl", "xml", "yaml", "yml", "toml", "ini", "log",
    "srt", "vtt", "tex", "eml", "ics", "sql", "css", "js", "ts", "jsx", "tsx", "py", "java", "kt", "swift", "c", "h",
    "cpp", "hpp", "cs", "go", "rs", "rb", "php", "lua", "r", "sh", "bat", "ps1",
}
IMAGE_TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif",
               "bmp": "image/bmp"}
MIME_TYPES = {
    **dict.fromkeys(TEXT_FORMATS, "text/plain; charset=utf-8"),
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    **IMAGE_TYPES,
}
OFFICE_PDF_FORMATS = {"docx", "xlsx", "pptx"}
LOCATIONS = {"pdf": "page", "docx": "paragraph", "xlsx": "sheet", "pptx": "slide", **dict.fromkeys(IMAGE_TYPES, "image")}
PDF_LOCK = threading.RLock()  # PyMuPDF may only run in one thread at a time
PAGE_UNITS = 10000
MAX_PAGE_WORDS = 6000
OLD_WORD_COPY = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
SCAN_SIDE = 3000

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:10 +08:00 harness:Claude
LINK = r"\[(?:[^\[\]\n]+)\]\((?:https?://|mailto:)[^\s()]*(?:\([^\s()]*\)[^\s()]*)*\)"
BARE_LINK = r"https?://[^\s<>()\[\]\"'`]*[^\s<>()\[\]\"'`.,;:!?*~_，。；：！？、）】》]"
INLINE_PATTERN = re.compile(
    rf"(`[^`\n]+`|{LINK}|\*\*[^*\n]+?\*\*|~~[^~\n]+?~~|\*[^*\n]+?\*|{BARE_LINK})")
INLINE_LINKS = re.compile(rf"\]\(doc:|{LINK}|{BARE_LINK}")
LINK_PATTERN = re.compile(r"\[([^\[\]\n]+)\]\((.+)\)")
TABLE_SEPARATOR = re.compile(r"^\s*\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$")
DOC_IMAGE_PATTERN = re.compile(r"^!\[([^\]]*)\]\(doc:([a-f0-9]{32})\)$")
FRONTMATTER_KEY = re.compile(r"^([a-z_][a-z0-9_]*)\s*:\s*(.*)$", re.IGNORECASE)

PDF_CSS = """
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.52; color: #1a1f29; }
.doc-cover { margin: 0 0 14pt; padding-bottom: 10pt; border-bottom: 2pt solid #1e3a5f; }
.doc-title { font-size: 22pt; font-weight: bold; color: #0f172a; margin: 0 0 4pt; }
.doc-subtitle { font-size: 11.5pt; color: #475569; margin: 0; }
h1 { font-size: 17pt; margin: 1em 0 0.4em; padding-bottom: 4pt; border-bottom: 1pt solid #cbd5e1; color: #0f172a; break-after: avoid; }
h2 { font-size: 13.5pt; margin: 0.9em 0 0.35em; color: #1e3a5f; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 0.75em 0 0.3em; color: #1e293b; break-after: avoid; }
h4, h5, h6 { font-size: 10.5pt; margin: 0.65em 0 0.25em; color: #334155; break-after: avoid; }
p { margin: 0.38em 0; }
ul, ol { margin: 0.4em 0 0.4em 1.3em; padding: 0; }
li { margin: 0.22em 0; }
blockquote { margin: 0.55em 0; padding: 6pt 10pt; border-left: 3pt solid #2563eb; color: #334155; background: #f8fafc; break-inside: avoid; }
pre { font-family: monospace; font-size: 8.8pt; background: #f1f5f9; border: 0.5pt solid #cbd5e1; padding: 7pt 9pt; margin: 0.55em 0; white-space: pre-wrap; break-inside: avoid; }
code { font-family: monospace; font-size: 9pt; background: #f1f5f9; padding: 1pt 3pt; }
a[href] { color: #1d4ed8; }
th a[href] { color: #ffffff; }
table { width: 100%; border-collapse: collapse; margin: 0.65em 0; font-size: 9.2pt; break-inside: avoid; }
th, td { border: 0.5pt solid #cbd5e1; padding: 5pt 7pt; text-align: left; vertical-align: top; }
th { background: #1e3a5f; font-weight: bold; color: #ffffff; }
tbody tr:nth-child(even) td { background: #f8fafc; }
hr { border: 0; border-top: 0.8pt solid #cbd5e1; margin: 0.85em 0; }
"""


def parse_frontmatter(text):
    """Extract optional leading YAML-lite frontmatter (--- key: value ---) without breaking slide dividers."""
    lines = str(text or "").splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}, str(text or "")
    meta = {}
    for index in range(1, min(len(lines), 30)):
        line = lines[index].strip()
        if line == "---":
            if not meta:
                return {}, str(text or "")
            return meta, "\n".join(lines[index + 1:]).lstrip("\n")
        if not line:
            continue
        match = FRONTMATTER_KEY.match(line)
        if not match:
            return {}, str(text or "")
        key = match[1].lower()
        val = match[2].strip().strip("\"'")
        meta[key] = val
    return {}, str(text or "")


class DocumentError(ValueError):
    pass


@cache
def libreoffice_executable():
    return shutil.which("soffice") or shutil.which("libreoffice")


def libreoffice_convert(content, suffix, target="pdf"):
    executable = libreoffice_executable()
    if not executable:
        return None
    with tempfile.TemporaryDirectory(prefix="openlumara-doc-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        input_path = tmp_path / f"input{suffix}"
        input_path.write_bytes(content)
        try:
            subprocess.run(
                [
                    executable,
                    "--headless",
                    "--norestore",
                    "--nolockcheck",
                    "--nofirststartwizard",
                    f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
                    "--convert-to",
                    target,
                    "--outdir",
                    str(tmp_path / "converted"),
                    str(input_path),
                ],
                capture_output=True,
                timeout=60,
                check=True,
                env={**os.environ, "HOME": str(tmp_path)},
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return (tmp_path / "converted" / f"input.{target}").read_bytes()
        except (OSError, subprocess.SubprocessError):
            return None


def _normalize_heading(text):
    return " ".join(str(text or "").casefold().split())


def pdf_page_ratios(pdf):
    return [
        round(page.rect.height / page.rect.width, 4) if page.rect.width > 0 else 1.4142
        for page in pdf
    ]


def pdf_page_metadata(content, outline=None):
    with open_pdf(content) as pdf:
        ratios = pdf_page_ratios(pdf)
        toc = pdf.get_toc(simple=True)
        toc_pages = {}
        for _, title, page_num in toc:
            key = _normalize_heading(title)
            if key and key not in toc_pages:
                toc_pages[key] = max(1, min(len(pdf), int(page_num)))

        mapped_outline = None
        if outline:
            page_texts = [None] * len(pdf)

            def find_in_pages(needle, start_index):
                for page_index in (*range(start_index, len(pdf)), *range(0, start_index)):
                    if page_texts[page_index] is None:
                        page_texts[page_index] = _normalize_heading(page_text(pdf[page_index]))
                    if needle in page_texts[page_index]:
                        return page_index + 1
                return None

            mapped_outline = []
            cursor = 0
            for item in outline:
                entry = dict(item)
                key = _normalize_heading(entry.get("title"))
                pdf_page = toc_pages.get(key)
                if pdf_page is None and key:
                    pdf_page = find_in_pages(key, cursor)
                if pdf_page is not None:
                    entry["pdf_page"] = pdf_page
                    cursor = pdf_page - 1
                mapped_outline.append(entry)
        elif toc:
            mapped_outline = [
                {
                    "location": 1,
                    "pdf_page": max(1, min(len(pdf), int(page_num))),
                    "title": str(title).strip()[:120],
                }
                for _, title, page_num in toc[:25]
                if str(title).strip()
            ]
        return {"count": len(pdf), "ratios": ratios, "outline": mapped_outline}


@contextmanager
def open_pdf(content):
    with PDF_LOCK:
        try:
            pdf = pymupdf.open(stream=content, filetype="pdf")
        except (pymupdf.FileDataError, RuntimeError, ValueError) as error:
            raise DocumentError("This PDF could not be opened.") from error
        with pdf:
            if pdf.needs_pass or not pdf.page_count:
                raise DocumentError("Provide an unlocked PDF with at least one page.")
            yield pdf


def pause_between_pages():
    """Long jobs call this inside open_pdf, so other requests get their turn."""
    PDF_LOCK.release()
    time.sleep(0.001)
    PDF_LOCK.acquire()


def open_word(content, max_bytes=MAX_BYTES):
    try:
        expanded_limit = max(96 * 1024 * 1024, max_bytes * 4)
        with ZipFile(io.BytesIO(content)) as package:
            entries = package.infolist()
            if len(entries) > 4096 or sum(entry.file_size for entry in entries) > expanded_limit:
                raise DocumentError("This Word document expands beyond the supported size.")
        return Document(io.BytesIO(content))
    except DocumentError:
        raise
    except (BadZipFile, KeyError, RuntimeError, ValueError, OSError, XMLSyntaxError) as error:
        raise DocumentError("This file could not be opened as a Word .docx document.") from error


def decode_text(content):
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise DocumentError("Text documents must use UTF-8.") from error
    if "\0" in text:
        raise DocumentError("This file contains binary data.")
    return text


def validate_content(extension, content, max_bytes=MAX_BYTES):
    if len(content) > max_bytes:
        limit_mb = max(1, round(max_bytes / (1024 * 1024)))
        raise DocumentError(f"Documents can be up to {limit_mb} MiB.")
    if extension == "pdf":
        with open_pdf(content):
            pass
    elif extension == "docx":
        open_word(content, max_bytes=max_bytes)
    elif extension in IMAGE_TYPES:
        open_image(content)
    else:
        decode_text(content)


def paragraph_tree(container, paragraphs):
    tree = []
    for block in container.iter_inner_content():
        if isinstance(block, Paragraph):
            paragraphs.append(block)
            tree.append(len(paragraphs))
            continue
        rows = []
        for row in block.rows:
            cells = []
            seen = set()
            for cell in row.cells:
                if cell._tc in seen:
                    continue
                seen.add(cell._tc)
                cells.append((cell.grid_span, paragraph_tree(cell, paragraphs)))
            rows.append(cells)
        tree.append(rows)
    return tree


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 17:40 +08:00 harness:Claude
def word_boxes(word, paragraphs):
    """Text boxes and content blocks, which paragraph_tree skips, as (number of the paragraph they follow, paragraph)."""
    numbers = {paragraph._p: number for number, paragraph in enumerate(paragraphs, 1)}
    boxes = []
    number = 1
    for element in word.element.body.iter(qn("w:p")) if paragraphs else ():
        if element in numbers:
            number = numbers[element]
        elif next(element.iterancestors(OLD_WORD_COPY), None) is None:
            paragraph = Paragraph(element, word)
            if paragraph.text.strip():
                boxes.append((number, paragraph))
    return boxes


def word_texts(word, paragraphs):
    """The text of each paragraph, together with the boxes that follow it."""
    texts = [paragraph.text for paragraph in paragraphs]
    for number, paragraph in word_boxes(word, paragraphs):
        texts[number - 1] = f"{texts[number - 1]}\n{paragraph.text}".strip()
    return texts


def word_header_footer_paragraphs(word):
    extra = []
    seen_elements = set()
    for section in word.sections:
        for container in (section.header, section.footer, section.first_page_header, section.first_page_footer):
            if container is None or container.is_linked_to_previous:
                continue
            for paragraph in container.paragraphs:
                if paragraph._p not in seen_elements and paragraph.text.strip():
                    seen_elements.add(paragraph._p)
                    extra.append(paragraph)
    return extra


def word_runs(paragraph):
    for item in paragraph.iter_inner_content():
        if isinstance(item, Run):
            yield item
        else:
            yield from item.runs


def paragraph_has_content(paragraph):
    return bool(paragraph.text.strip()) or bool(paragraph._p.xpath(".//a:blip"))


def paragraph_html(paragraph, location, image_budget):
    segments = []
    available = 6000
    for run in word_runs(paragraph):
        raw = run.text[:available]
        available -= len(raw)
        text = escape(raw)
        for tag, active in (("strong", run.bold), ("em", run.italic), ("u", run.underline)):
            if active and text:
                text = f"<{tag}>{text}</{tag}>"
        segments.append(text)
        for image in run._r.xpath(".//a:blip"):
            part = paragraph.part.related_parts.get(image.get(qn("r:embed")))
            if part is None or part.content_type not in {"image/png", "image/jpeg", "image/gif", "image/webp"}:
                continue
            if len(part.blob) <= image_budget[0]:
                image_budget[0] -= len(part.blob)
                data = base64.b64encode(part.blob).decode("ascii")
                segments.append(f'<img src="data:{part.content_type};base64,{data}" alt="Embedded image">')

    style = paragraph.style.name if paragraph.style else ""
    heading = re.fullmatch(r"Heading ([1-6])", style)
    tag = "h1" if style == "Title" else f"h{heading[1]}" if heading else "p"
    content = "".join(segments)
    if not paragraph.text.strip() and "<img " not in content:
        return ""
    if style.startswith("List Bullet"):
        content = "• " + content
    return f'<{tag} data-doc-unit="{location}">{content}</{tag}>'


def word_html(tree, paragraphs, locations, image_budget):
    blocks = []
    for part in tree:
        if isinstance(part, int):
            if part in locations:
                blocks.append(paragraph_html(paragraphs[part - 1], part, image_budget))
            continue
        rows = []
        for row in part:
            cells = [(span, word_html(cell, paragraphs, locations, image_budget)) for span, cell in row]
            if any(content for _, content in cells):
                rows.append("<tr>" + "".join(f'<td colspan="{span}">{content}</td>' for span, content in cells) + "</tr>")
        if rows:
            blocks.append("<table><tbody>" + "".join(rows) + "</tbody></table>")
    return "".join(blocks)


def read_units(total, text_at, start, limit, query, offset, rich, *, whole_document_search=False, skip_blank=False,
               has_content_at=None, max_unit_chars=None, total_budget=18000):
    matches = []
    pattern = re.compile(re.escape(query), re.IGNORECASE) if query else None
    scan_all = whole_document_search if pattern else skip_blank
    stop = total + 1 if scan_all else min(total + 1, start + (200 if pattern else limit))
    remaining = total_budget
    total_hits = 0
    next_location = start
    per_unit_cap = max_unit_chars or (6000 if rich else 3500)
    for location in range(start, stop):
        next_location = location + 1
        text = text_at(location - 1)
        if pattern:
            first_match = pattern.search(text)
            if not first_match:
                continue
            hit_count = sum(1 for _ in pattern.finditer(text))
            total_hits += hit_count
            first = max(first_match.start() - 60, 0)
            matches.append({
                "location": location,
                "hits": hit_count,
                "text": text[first:first_match.end() + 140],
            })
        else:
            if skip_blank:
                non_empty = has_content_at(location - 1) if has_content_at else bool(text.strip())
                if not non_empty:
                    continue
            first = offset if location == start else 0
            end = first + per_unit_cap
            excerpt = text[first:end]
            if not rich and matches and len(excerpt) > remaining:
                next_location = location
                break
            remaining -= len(excerpt)
            unit = {"location": location, "text": excerpt}
            if end < len(text):
                unit["next_offset"] = end
            matches.append(unit)
        if len(matches) == limit:
            break
    payload = {"units": matches, "total": total, "next": next_location if next_location <= total else None}
    if pattern:
        payload["total_hits"] = total_hits
    return payload


def parse_delimited_rows(text, extension):
    delimiter = "\t" if extension == "tsv" else ","
    rows = []
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    for row in reader:
        if len(rows) >= 250:
            break
        rows.append([cell[:300] for cell in row[:40]])
    return rows


def word_outline(paragraphs):
    headings = []
    for index, paragraph in enumerate(paragraphs, 1):
        style = paragraph.style.name if paragraph.style else ""
        if style == "Title" or re.fullmatch(r"Heading [1-6]", style):
            title = paragraph.text.strip()
            if title:
                headings.append({"location": index, "title": title[:120]})
                if len(headings) >= 25:
                    break
    return headings


def page_text(page, kind="text", sort=False):
    """What a page says, with joined letters like ﬁ written out so they can be found."""
    return page.get_text(kind, sort=sort, flags=pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_PRESERVE_LIGATURES)


def is_scan(page):
    return not page.get_text().strip() and bool(page.get_images())


def inspect_pdf_pages(content):
    """Fast metadata scan to detect scanned/visual-only pages and pages with figures/charts."""
    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:30 +08:00 harness:Antigravity
    with open_pdf(content) as pdf:
        scanned_pages = []
        figure_pages = []
        for page_index, page in enumerate(pdf, 1):
            text_len = len((page.get_text() or "").strip())
            has_images = bool(page.get_images())
            has_drawings = (not has_images and text_len < 120 and len(page.get_drawings()) >= 20)
            if text_len < 100 and (has_images or has_drawings):
                scanned_pages.append(page_index)
            elif has_images:
                figure_pages.append(page_index)
            pause_between_pages()
        return {
            "total": len(pdf),
            "scanned_pages": scanned_pages[:30],
            "figure_pages": figure_pages[:30],
        }


# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:17 +08:00 harness:Antigravity
def _pdf_page_tables(page):
    """Extract structured tables from a PDF page via PyMuPDF, falling back to page text."""
    try:
        found = page.find_tables()
        extracted_tables = getattr(found, "tables", None) or []
    except Exception:
        extracted_tables = []
    if not extracted_tables:
        return page_text(page, sort=True)
    sections = []
    for table_index, table in enumerate(extracted_tables, 1):
        rows = table.extract() or []
        cleaned_rows = [
            [" ".join(str(cell or "").split()) for cell in row]
            for row in rows
        ]
        cleaned_rows = [row for row in cleaned_rows if any(row)]
        if not cleaned_rows:
            continue
        col_count = max(len(row) for row in cleaned_rows)
        non_empty_cols = [
            col_idx for col_idx in range(col_count)
            if any(col_idx < len(row) and row[col_idx] for row in cleaned_rows)
        ]
        formatted_rows = [
            " | ".join(row[col_idx] if col_idx < len(row) else "" for col_idx in non_empty_cols)
            for row in cleaned_rows
        ]
        sections.append(f"[Table {table_index} · {len(formatted_rows)} rows]\n" + "\n".join(formatted_rows))
    return "\n\n".join(sections) if sections else page_text(page, sort=True)


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 17:10 +08:00 harness:Claude
def page_as_read(content, location, tables=False):
    """(page number, text) as read_pdf gives it to the model: as tables, or sorted by position with the next page."""
    with open_pdf(content) as pdf:
        if not 1 <= location <= len(pdf):
            return []
        if tables:
            return [(location, _pdf_page_tables(pdf[location - 1]))]
        return [(number, page_text(pdf[number - 1], sort=True)) for number in range(location, min(len(pdf), location + 1) + 1)]


def _pdf_form_fields(pdf):
    fields = []
    for page_index, page in enumerate(pdf, 1):
        for widget in (page.widgets() or []):
            name = str(widget.field_name or "").strip()
            if not name:
                continue
            fields.append({
                "name": name,
                "value": "" if widget.field_value is None else str(widget.field_value),
                "type": str(widget.field_type_string or "Text"),
                "page": page_index,
            })
            if len(fields) >= 80:
                return fields
    return fields


def read_document(extension, content, start=1, limit=4, query="", offset=0, rich=False, max_bytes=MAX_BYTES,
                  tables=False):
    if extension == "pdf":
        with open_pdf(content) as pdf:
            def unit_text(index):
                pause_between_pages()
                return _pdf_page_tables(pdf[index]) if tables and not rich else page_text(pdf[index], sort=True)

            result = read_units(
                len(pdf), unit_text, start, limit, "", offset, rich,
                max_unit_chars=6000 if (rich or tables) else 3500,
            )
            result["scans"] = [unit["location"] for unit in result["units"] if is_scan(pdf[unit["location"] - 1])]
            if start == 1:
                toc = pdf.get_toc(simple=True)
                if toc:
                    result["outline"] = [
                        {"location": max(1, page_num), "title": str(title).strip()[:120]}
                        for _, title, page_num in toc[:25] if str(title).strip()
                    ]
                form_fields = _pdf_form_fields(pdf)
                if form_fields:
                    result["form_fields"] = form_fields
            if rich:
                result["pdf_page_ratios"] = pdf_page_ratios(pdf)
    elif extension == "docx":
        word = open_word(content, max_bytes=max_bytes)
        paragraphs = []
        tree = paragraph_tree(word, paragraphs)
        result = read_units(
            len(paragraphs), word_texts(word, paragraphs).__getitem__, start, limit, query, offset, rich,
            whole_document_search=True, skip_blank=True,
            has_content_at=(lambda index: paragraph_has_content(paragraphs[index])) if rich else None,
        )
        if not query and start == 1:
            outline = word_outline(paragraphs)
            if outline:
                result["outline"] = outline
            hf_texts = [p.text.strip()[:200] for p in word_header_footer_paragraphs(word)][:8]
            if hf_texts:
                result["headers_footers"] = hf_texts
            if word.tables:
                result["tables"] = [
                    {"table": idx, "rows": len(tbl.rows), "cols": len(tbl.columns)}
                    for idx, tbl in enumerate(word.tables[:20], 1)
                ]
        if rich and not query:
            locations = {unit["location"] for unit in result["units"]}
            result["html"] = word_html(tree, paragraphs, locations, [1024 * 1024])
    elif extension in IMAGE_TYPES:
        result = {"units": [{"location": 1, "text": ""}], "total": 1, "next": None, "scans": [1]}
    else:
        raw_text = decode_text(content)
        lines = raw_text.splitlines()
        result = read_units(len(lines), lines.__getitem__, start, limit, query, offset, rich,
                            max_unit_chars=100_000 if rich else None)
        if not query and start == 1 and extension in {"md", "markdown"}:
            outline = []
            for index, line in enumerate(lines, 1):
                match = re.fullmatch(r"#{1,6}\s+(.+)", line.strip())
                if match:
                    outline.append({"location": index, "title": match[1].strip()[:120]})
                    if len(outline) >= 25:
                        break
            if outline:
                result["outline"] = outline
        if rich and not query and extension in {"csv", "tsv"}:
            result["rows"] = parse_delimited_rows(raw_text, extension)
    result["location_name"] = LOCATIONS.get(extension, "line")
    return result


def get_pdf_page(pdf, location):
    if not 1 <= location <= len(pdf):
        raise DocumentError("Choose a PDF page within the document.")
    return pdf[location - 1]


def render_page(page, longest_side, max_scale, **options):
    longest = max(page.rect.width, page.rect.height)
    if not math.isfinite(longest) or longest <= 0:
        raise DocumentError("This PDF page has invalid dimensions.")
    scale = min(max_scale, longest_side / longest)
    return page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False, **options)


def render_pdf(content, location, sharp=False):
    with open_pdf(content) as pdf:
        longest_side, max_scale = (3400, 4) if sharp else (1900, 2.25)
        return render_page(get_pdf_page(pdf, location), longest_side, max_scale).tobytes("png")


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:20 +08:00 harness:Claude
def scan_picture(extension, content, location):
    """A grey picture of a page or photo, large enough to read its words."""
    if extension in IMAGE_TYPES:
        output = io.BytesIO()
        open_image(content, SCAN_SIDE).convert("L").save(output, format="PNG", compress_level=1)
        return output.getvalue()
    with open_pdf(content) as pdf:
        return render_page(get_pdf_page(pdf, location), SCAN_SIDE, 4, colorspace=pymupdf.csGRAY).tobytes("png")


def page_layer(content, location):
    """The words, links and notes of a PDF page, placed in 1/10000 of its width and height."""
    with open_pdf(content) as pdf:
        page = get_pdf_page(pdf, location)
        size = page.rect

        def place(box):
            box = pymupdf.Rect(box) & size
            return [round((box.x0 - size.x0) / size.width * PAGE_UNITS), round((box.y0 - size.y0) / size.height * PAGE_UNITS),
                    round((box.x1 - size.x0) / size.width * PAGE_UNITS), round((box.y1 - size.y0) / size.height * PAGE_UNITS)]

        lines = {}
        words = []
        for x0, y0, x1, y1, word, block, line, _ in page_text(page, "words")[:MAX_PAGE_WORDS]:
            box = pymupdf.Rect(x0, y0, x1, y1) * page.rotation_matrix
            words.append([lines.setdefault((block, line), len(lines)), *place(box), word])
        links = []
        for link in page.get_links():
            address = link.get("uri") or ""
            if link["kind"] == pymupdf.LINK_URI and re.match(r"(?:https?://|mailto:)", address, re.IGNORECASE):
                links.append([*place(link["from"]), address])
            elif link["kind"] == pymupdf.LINK_GOTO and 0 <= link["page"] < len(pdf):
                links.append([*place(link["from"]), link["page"] + 1])
        notes = [
            [*place(note.rect), (note.info.get("content") or "")[:2000]]
            for note in page.annots(types=(pymupdf.PDF_ANNOT_TEXT,)) or []
        ][:30]
        return {"words": words, "links": links, "notes": notes}


def page_texts(content):
    """The text of every page. Sorting it by position would take 25 times longer."""
    texts = []
    with open_pdf(content) as pdf:
        for page in pdf:
            texts.append(page_text(page))
            pause_between_pages()
    return texts


# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:30 +08:00 harness:Antigravity
def render_pdf_vision_pages(content, start=1, limit=2, max_side=1280, quality=82):
    """Render a slice of PDF pages to compact JPEG bytes sized for vision models."""
    with open_pdf(content) as pdf:
        total = len(pdf)
        if not 1 <= start <= total:
            raise DocumentError(f"Choose a page between 1 and {total}.")
        end = min(total, start + max(1, limit) - 1)
        rendered = []
        for page_num in range(start, end + 1):
            pixmap = render_page(pdf[page_num - 1], max_side, 2.5)
            jpeg_bytes = pixmap.tobytes("jpeg", jpg_quality=quality)
            rendered.append({
                "page": page_num,
                "width": pixmap.width,
                "height": pixmap.height,
                "bytes": jpeg_bytes,
            })
        next_page = end + 1 if end < total else None
        return total, rendered, next_page


def open_image(content, max_side=0):
    """Open a picture upright and, when max_side is set, shrunk onto a white page."""
    try:
        picture = Image.open(io.BytesIO(content))
        if max_side:
            picture.draft("RGB", (max_side, max_side))
        picture = ImageOps.exif_transpose(picture)
        picture.load()
    except Exception as error:  # Pillow raises many kinds for broken or oversized pictures
        raise DocumentError("This picture could not be opened.") from error
    if not max_side:
        return picture
    picture = picture.convert("RGBA")
    picture.thumbnail((max_side, max_side))
    page = Image.new("RGB", picture.size, "white")
    page.paste(picture, mask=picture)
    return page


def render_image_vision(content, max_side=1280, quality=82):
    picture = open_image(content, max_side)
    output = io.BytesIO()
    picture.save(output, format="JPEG", quality=quality)
    return output.getvalue(), *picture.size


def unique_position(text, find):
    start = text.find(find)
    if start < 0:
        raise DocumentError("Text was not found. Copy the exact text from the document.")
    if text.find(find, start + 1) >= 0:
        raise DocumentError("More than one match. Include surrounding text to identify one match.")
    return start


def replace_word_span(paragraph, start, end, replacement):
    original = paragraph.text
    characters = 0
    inserted = False
    for run in word_runs(paragraph):
        for node in run._r.xpath("w:br | w:cr | w:noBreakHyphen | w:ptab | w:t | w:tab"):
            value = str(node)
            lower, upper = max(start - characters, 0), min(end - characters, len(value))
            characters += len(value)
            if lower >= upper:
                continue
            if node.tag != qn("w:t"):
                raise DocumentError("The match includes a Word formatting character. Select a shorter phrase.")
            node.text = value[:lower] + (replacement if not inserted else "") + value[upper:]
            node.set(qn("xml:space"), "preserve")
            inserted = True
    if paragraph.text != original[:start] + replacement + original[end:]:
        raise DocumentError("This paragraph could not be edited without changing its layout.")


def replace_word(paragraph, find, replacement):
    start = unique_position(paragraph.text, find)
    replace_word_span(paragraph, start, start + len(find), replacement)


def replace_word_all(paragraph, find, replacement):
    count = 0
    cursor = 0
    while True:
        pos = paragraph.text.find(find, cursor)
        if pos < 0:
            break
        replace_word_span(paragraph, pos, pos + len(find), replacement)
        cursor = pos + len(replacement)
        count += 1
    return count


def track_replace_word(paragraph, find, replacement, author="OpenLumara"):
    """Apply an OOXML tracked change (<w:del>/<w:ins>) for an exact phrase in a paragraph."""
    full_text = paragraph.text
    start = unique_position(full_text, find)
    end = start + len(find)
    prefix, suffix = full_text[:start], full_text[end:]
    sample_rpr = None
    for run in word_runs(paragraph):
        rpr = run._r.find(qn("w:rPr"))
        if rpr is not None:
            sample_rpr = rpr
            break

    def _copy_rpr(target_run):
        if sample_rpr is not None:
            from copy import deepcopy
            target_run.append(deepcopy(sample_rpr))

    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rev_id = str(abs(hash((find, replacement, stamp))) % 900000 + 100)

    def _make_run(text_value, tag="w:t"):
        run_el = OxmlElement("w:r")
        _copy_rpr(run_el)
        text_el = OxmlElement(tag)
        text_el.set(qn("xml:space"), "preserve")
        text_el.text = text_value
        run_el.append(text_el)
        return run_el

    if prefix:
        paragraph._p.append(_make_run(prefix))
    if find:
        del_el = OxmlElement("w:del")
        del_el.set(qn("w:id"), rev_id)
        del_el.set(qn("w:author"), author)
        del_el.set(qn("w:date"), stamp)
        del_el.append(_make_run(find, "w:delText"))
        paragraph._p.append(del_el)
    if replacement:
        ins_el = OxmlElement("w:ins")
        ins_el.set(qn("w:id"), str(int(rev_id) + 1))
        ins_el.set(qn("w:author"), author)
        ins_el.set(qn("w:date"), stamp)
        ins_el.append(_make_run(replacement, "w:t"))
        paragraph._p.append(ins_el)
    if suffix:
        paragraph._p.append(_make_run(suffix))


def replace_pdf_on_page(page, find, replacement, *, allow_multiple=False):
    if any(page.annots(types=(pymupdf.PDF_ANNOT_REDACT,))):
        raise DocumentError("This page has pending redactions. Resolve those in the original PDF first.")
    if page.rotation:
        raise DocumentError("Rotate the page upright before replacing PDF text.")
    matches = []
    flags = pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES & ~pymupdf.TEXT_PRESERVE_LIGATURES
    for block in page.get_text("rawdict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            chars = [(char, span) for span in line["spans"] for char in span["chars"]]
            text = "".join(char["c"] for char, _ in chars)
            offset = 0
            while True:
                pos = text.find(find, offset)
                if pos < 0:
                    break
                matches.append((line["dir"], chars[pos:pos + len(find)]))
                offset = pos + len(find)
    if not matches:
        return 0
    if not allow_multiple and len(matches) != 1:
        raise DocumentError("Select a page with one exact match on a single line.")
    inserts = []
    for direction, chars in matches:
        if direction != (1.0, 0.0):
            raise DocumentError("PDF replacement supports horizontal text.")
        first, span = chars[0]
        area = pymupdf.Rect(first["bbox"])
        for char, _ in chars[1:]:
            area.include_rect(char["bbox"])
        font_name = pymupdf.Base14_fontdict.get(span["font"].casefold(), "helv")
        font = pymupdf.Font(font_name)
        color = pymupdf.sRGB_to_pdf(span["color"])
        use_htmlbox = any(not font.has_glyph(ord(char)) for char in replacement)
        size = span["size"]
        if not use_htmlbox:
            width = font.text_length(replacement, fontsize=span["size"])
            size = span["size"] * min(1, area.width / width) if width else span["size"]
            if replacement and size < 5:
                use_htmlbox = True
        area.x0 += 0.05
        area.x1 -= 0.05
        page.add_redact_annot(area, fill=False, cross_out=False)
        inserts.append((pymupdf.Rect(area), first["origin"], font_name, size, color, use_htmlbox))
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    if replacement:
        for rect, origin, font_name, size, color, use_htmlbox in inserts:
            if use_htmlbox:
                hex_color = "#{:02x}{:02x}{:02x}".format(*(int(max(0, min(1, channel)) * 255) for channel in color))
                box = pymupdf.Rect(rect.x0, rect.y0 - 1, max(rect.x1 + 2, rect.x0 + 24), rect.y1 + 2)
                css = f"* {{ font-family: sans-serif; font-size: {size:.2f}pt; color: {hex_color}; margin: 0; line-height: 1.1; }}"
                page.insert_htmlbox(box, escape(replacement), css=css)
            else:
                page.insert_text(origin, replacement, fontname=font_name, fontsize=size, color=color)
    return len(matches)


def redact_pdf(pdf, find, location=0):
    if not find:
        raise DocumentError("Provide exact text in find to redact from the PDF.")
    target_pages = [get_pdf_page(pdf, location)] if 1 <= location <= len(pdf) else list(pdf)
    total_hits = 0
    for page in target_pages:
        rects = page.search_for(find)
        for rect in rects:
            page.add_redact_annot(rect, fill=(0, 0, 0))
            total_hits += 1
        if rects:
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS)
    if not total_hits:
        raise DocumentError("Redaction target text was not found in the PDF.")
    return total_hits


def fill_pdf_form(pdf, payload_text):
    try:
        values = json.loads(payload_text)
    except json.JSONDecodeError as error:
        raise DocumentError("fill_form requires a JSON object mapping field names to values.") from error
    if not isinstance(values, dict) or not values:
        raise DocumentError("Provide a non-empty JSON object of PDF form field values.")
    filled = 0
    for page in pdf:
        for widget in (page.widgets() or []):
            name = widget.field_name
            if name not in values:
                continue
            val = values[name]
            if widget.field_type in {pymupdf.PDF_WIDGET_TYPE_CHECKBOX, pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON}:
                widget.field_value = bool(val) if isinstance(val, bool) else str(val).strip().lower() in {"1", "true", "yes", "on", "checked"}
            else:
                widget.field_value = "" if val is None else str(val)
            widget.update()
            filled += 1
    if not filled:
        raise DocumentError("No matching AcroForm fields were found in this PDF.")
    return filled


def parse_page_selection(spec, total_pages):
    indices = []
    for token in str(spec or "").split(","):
        part = token.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            if not (bounds[0].strip().isdigit() and bounds[1].strip().isdigit()):
                raise DocumentError(f"Invalid page range: {part!r}.")
            low, high = int(bounds[0].strip()), int(bounds[1].strip())
            if not (1 <= low <= total_pages and 1 <= high <= total_pages):
                raise DocumentError(f"Page range out of bounds (1..{total_pages}): {part!r}.")
            step = 1 if low <= high else -1
            indices.extend(page_num - 1 for page_num in range(low, high + step, step))
        elif part.isdigit():
            page_num = int(part)
            if not 1 <= page_num <= total_pages:
                raise DocumentError(f"Page number out of bounds (1..{total_pages}): {page_num}.")
            indices.append(page_num - 1)
        else:
            raise DocumentError(f"Invalid page selection token: {part!r}.")
    if not indices:
        raise DocumentError("Provide page numbers or ranges, e.g. '3,1,2' or '1-3,5'.")
    return indices


def write_word(word, original=None, force_full_save=False):
    output = io.BytesIO()
    if original is None or force_full_save:
        word.save(output)
    else:
        changed_parts = {word.part.partname.membername: word.part.blob}
        for section in word.sections:
            for container in (section.header, section.footer, section.first_page_header, section.first_page_footer):
                if container is not None and not container.is_linked_to_previous:
                    changed_parts[container.part.partname.membername] = container.part.blob
        with ZipFile(io.BytesIO(original)) as source, ZipFile(output, "w") as target:
            target.comment = source.comment
            for member in source.infolist():
                data = changed_parts.get(member.filename)
                if data is None:
                    data = source.read(member)
                target.writestr(member, data)
    return output.getvalue()


def split_table_row(line):
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def parse_markdown_blocks(text):
    lines = text.splitlines()
    blocks = []
    index = 0
    total = len(lines)
    while index < total:
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue
        if stripped.startswith("```"):
            code_lines = []
            index += 1
            while index < total and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            if index < total:
                index += 1
            blocks.append(("code", "\n".join(code_lines)))
            continue
        if re.fullmatch(r"[-*_]{3,}", stripped.replace(" ", "")):
            blocks.append(("rule", ""))
            index += 1
            continue
        heading = re.fullmatch(r"(#{1,6})\s+(.+)", stripped)
        if heading:
            blocks.append(("heading", (len(heading[1]), heading[2].strip())))
            index += 1
            continue
        doc_image = DOC_IMAGE_PATTERN.fullmatch(stripped)
        if doc_image:
            blocks.append(("image", (doc_image[1].strip(), doc_image[2])))
            index += 1
            continue
        if "|" in line and index + 1 < total and TABLE_SEPARATOR.match(lines[index + 1]):
            header = split_table_row(line)
            rows = [header]
            index += 2
            while index < total and "|" in lines[index] and lines[index].strip():
                row = split_table_row(lines[index])
                while len(row) < len(header):
                    row.append("")
                rows.append(row[:len(header)])
                index += 1
            blocks.append(("table", rows))
            continue
        if stripped.startswith("> "):
            quote_lines = []
            while index < total and lines[index].strip().startswith(">"):
                quote_lines.append(lines[index].strip().lstrip(">").strip())
                index += 1
            blocks.append(("quote", " ".join(quote_lines)))
            continue
        bullet = re.match(r"^\s*[-*+]\s+(.+)", line)
        if bullet:
            items = []
            while index < total and (match := re.match(r"^\s*[-*+]\s+(.+)", lines[index])):
                items.append(match[1].strip())
                index += 1
            blocks.append(("bullets", items))
            continue
        numbered = re.match(r"^\s*\d+[.)]\s+(.+)", line)
        if numbered:
            items = []
            while index < total and (match := re.match(r"^\s*\d+[.)]\s+(.+)", lines[index])):
                items.append(match[1].strip())
                index += 1
            blocks.append(("numbered", items))
            continue
        blocks.append(("paragraph", line))
        index += 1
    return blocks


def parse_inline_runs(text):
    """Split a line of Markdown into (kind, text, link) pieces."""
    spans = []
    last = 0
    for match in INLINE_PATTERN.finditer(text):
        if match.start() > last:
            spans.append(("plain", text[last:match.start()], ""))
        token = match.group(0)
        link = LINK_PATTERN.fullmatch(token.strip("*"))
        if token.startswith("`"):
            spans.append(("code", token[1:-1], ""))
        elif link:
            spans.append(("link", link[1].strip("*_`"), link[2]))
        elif token.startswith("http"):
            spans.append(("link", token, token))
        elif token.startswith("**"):
            spans.append(("bold", token[2:-2], ""))
        elif token.startswith("~~"):
            spans.append(("strike", token[2:-2], ""))
        else:
            spans.append(("italic", token[1:-1], ""))
        last = match.end()
    if last < len(text):
        spans.append(("plain", text[last:], ""))
    return spans or [("plain", text, "")]


INLINE_TAGS = {"bold": "strong", "italic": "em", "code": "code", "strike": "del"}


def inline_to_html(text):
    parts = []
    for kind, value, link in parse_inline_runs(text):
        safe = escape(value)
        if kind == "link":
            parts.append(f'<a href="{escape(link)}">{safe}</a>')
        elif kind in INLINE_TAGS:
            parts.append(f"<{INLINE_TAGS[kind]}>{safe}</{INLINE_TAGS[kind]}>")
        else:
            parts.append(safe)
    return "".join(parts)


def add_inline_runs_word(paragraph, text, bold=False, italic=False, color=None):
    for kind, value, link in parse_inline_runs(text):
        run = paragraph.add_run(value)
        run.bold = bold or kind == "bold" or None
        run.italic = italic or kind == "italic" or None
        if color:
            run.font.color.rgb = color
        if kind == "strike":
            run.font.strike = True
        elif kind == "code":
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
        elif kind == "link":
            run.font.underline = True
            run.font.color.rgb = color or RGBColor(0x1D, 0x4E, 0xD8)
            holder = OxmlElement("w:hyperlink")
            holder.set(qn("r:id"), paragraph.part.relate_to(link, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
            run._r.addprevious(holder)
            holder.append(run._r)


def set_xml_shading(element, fill_hex):
    props = element.get_or_add_tcPr() if element.tag == qn("w:tc") else element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    props.append(shd)


def style_word_table(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:val"), "single")
        edge.set(qn("w:sz"), "4")
        edge.set(qn("w:space"), "0")
        edge.set(qn("w:color"), "CBD5E1")
        borders.append(edge)
    tbl_pr.append(borders)


def append_word(word, text, insert_before_element=None, image_resolver=None):
    available_styles = {style.name for style in word.styles}
    created_elements = []

    def add_para(style_name=None):
        paragraph = word.add_paragraph(style=style_name)
        created_elements.append(paragraph._p)
        return paragraph

    for kind, payload in parse_markdown_blocks(text):
        if kind == "image":
            caption, doc_id = payload
            image_bytes = image_resolver(doc_id) if image_resolver else None
            if image_bytes:
                paragraph = add_para()
                paragraph.add_run().add_picture(io.BytesIO(image_bytes), width=Inches(6.0))
                if caption:
                    cap_para = add_para()
                    cap_run = cap_para.add_run(caption)
                    cap_run.italic = True
                    cap_run.font.size = Pt(9.5)
                    cap_run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
        elif kind == "heading":
            level, title = payload
            style_name = f"Heading {level}"
            if style_name in available_styles:
                paragraph = add_para(style_name)
                add_inline_runs_word(paragraph, title)
            else:
                paragraph = add_para()
                run = paragraph.add_run(title)
                run.bold = True
                run.font.size = Pt(max(11, 18 - level * 2))
            paragraph.paragraph_format.keep_with_next = True
        elif kind == "bullets":
            has_bullet_style = "List Bullet" in available_styles
            for item in payload:
                paragraph = add_para("List Bullet" if has_bullet_style else None)
                if not has_bullet_style:
                    paragraph.add_run("• ")
                add_inline_runs_word(paragraph, item)
        elif kind == "numbered":
            has_num_style = "List Number" in available_styles
            for number_index, item in enumerate(payload, 1):
                paragraph = add_para("List Number" if has_num_style else None)
                if not has_num_style:
                    paragraph.add_run(f"{number_index}. ")
                add_inline_runs_word(paragraph, item)
        elif kind == "table":
            table = word.add_table(rows=len(payload), cols=len(payload[0]))
            style_word_table(table)
            for row_index, row_cells in enumerate(payload):
                row_pr = table.rows[row_index]._tr.get_or_add_trPr()
                row_pr.append(OxmlElement("w:cantSplit"))
                if row_index == 0:
                    row_pr.append(OxmlElement("w:tblHeader"))
                for col_index, cell_text in enumerate(row_cells):
                    cell = table.cell(row_index, col_index)
                    cell_para = cell.paragraphs[0]
                    if row_index == 0:
                        set_xml_shading(cell._tc, "1E3A5F")
                        add_inline_runs_word(cell_para, cell_text, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
                    else:
                        if row_index % 2 == 0:
                            set_xml_shading(cell._tc, "F8FAFC")
                        add_inline_runs_word(cell_para, cell_text)
            created_elements.append(table._tbl)
        elif kind == "code":
            paragraph = add_para()
            set_xml_shading(paragraph._p, "F1F5F9")
            run = paragraph.add_run(payload)
            run.font.name = "Consolas"
            run.font.size = Pt(9)
        elif kind == "quote":
            paragraph = add_para()
            paragraph.paragraph_format.left_indent = Pt(14)
            set_xml_shading(paragraph._p, "F8FAFC")
            p_pr = paragraph._p.get_or_add_pPr()
            p_bdr = OxmlElement("w:pBdr")
            left_edge = OxmlElement("w:left")
            left_edge.set(qn("w:val"), "single")
            left_edge.set(qn("w:sz"), "18")
            left_edge.set(qn("w:space"), "8")
            left_edge.set(qn("w:color"), "2563EB")
            p_bdr.append(left_edge)
            p_pr.append(p_bdr)
            add_inline_runs_word(paragraph, payload, italic=True, color=RGBColor(0x33, 0x41, 0x55))
        elif kind == "rule":
            paragraph = add_para()
            p_pr = paragraph._p.get_or_add_pPr()
            p_bdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:space"), "1")
            bottom.set(qn("w:color"), "CBD5E1")
            p_bdr.append(bottom)
            p_pr.append(p_bdr)
        else:
            paragraph = add_para()
            add_inline_runs_word(paragraph, payload)

    if insert_before_element is not None:
        for element in created_elements:
            insert_before_element.addprevious(element)


def _add_word_field(paragraph, field_name):
    run = paragraph.add_run()
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    for kind in ("begin", "instr", "separate", "end"):
        if kind == "instr":
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = f" {field_name} "
            run._r.append(instr)
        else:
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), kind)
            run._r.append(fld)


def create_word(text, image_resolver=None):
    meta, body = parse_frontmatter(text)
    word = Document()
    normal = word.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x1A, 0x1F, 0x29)

    margin_in = {"narrow": 0.6, "wide": 1.25}.get(meta.get("margins", "").lower(), 0.9)
    section = word.sections[0]
    section.top_margin = Inches(margin_in)
    section.bottom_margin = Inches(margin_in)
    section.left_margin = Inches(margin_in)
    section.right_margin = Inches(margin_in)

    if meta.get("author"):
        word.core_properties.author = meta["author"][:100]
    if meta.get("title"):
        word.core_properties.title = meta["title"][:160]
        title_p = word.add_paragraph()
        title_p.paragraph_format.space_after = Pt(4)
        title_run = title_p.add_run(meta["title"])
        title_run.bold = True
        title_run.font.size = Pt(22)
        title_run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
        if meta.get("subtitle"):
            sub_p = word.add_paragraph()
            sub_p.paragraph_format.space_after = Pt(14)
            sub_run = sub_p.add_run(meta["subtitle"])
            sub_run.font.size = Pt(11.5)
            sub_run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    header_text = meta.get("header") or meta.get("title") or ""
    if header_text:
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run(header_text[:100])
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    show_pages = meta.get("page_numbers", "true").lower() not in {"false", "0", "no"}
    footer_text = meta.get("footer") or ""
    if footer_text or show_pages:
        fp = section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if footer_text:
            frun = fp.add_run(footer_text[:100] + ("   ·   " if show_pages else ""))
            frun.font.size = Pt(8.5)
            frun.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        if show_pages:
            lbl = fp.add_run("Page ")
            lbl.font.size = Pt(8.5)
            lbl.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
            _add_word_field(fp, "PAGE")
            sep = fp.add_run(" / ")
            sep.font.size = Pt(8.5)
            sep.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
            _add_word_field(fp, "NUMPAGES")

    append_word(word, body or text, image_resolver=image_resolver)
    return write_word(word)


def _stamp(page, position, text, color):
    left, baseline = position
    for piece in re.findall(r"[ -\xff]+|[^ -\xff]+", text):
        font = "helv" if piece[0] <= "\xff" else "china-s"
        page.insert_text((left, baseline), piece, fontname=font, fontsize=8.5, color=color)
        left += pymupdf.get_text_length(piece, font, 8.5)


def create_pdf(text, image_resolver=None):
    with PDF_LOCK:
        return _create_pdf(text, image_resolver)


def _create_pdf(text, image_resolver):
    meta, body = parse_frontmatter(text)
    if not body.strip() and not meta.get("title"):
        raise DocumentError("Enter some text for the PDF.")
    html_parts = []
    if meta.get("title"):
        sub = f'<p class="doc-subtitle">{escape(meta["subtitle"])}</p>' if meta.get("subtitle") else ""
        html_parts.append(f'<div class="doc-cover"><p class="doc-title">{escape(meta["title"])}</p>{sub}</div>')
    for kind, payload in parse_markdown_blocks(body):
        if kind == "image":
            caption, doc_id = payload
            image_bytes = image_resolver(doc_id) if image_resolver else None
            if image_bytes:
                encoded = base64.b64encode(image_bytes).decode("ascii")
                cap_html = f'<p style="font-size:9pt;color:#475569;font-style:italic;margin-top:2pt">{escape(caption)}</p>' if caption else ""
                html_parts.append(f'<p><img src="data:image/png;base64,{encoded}" style="width:100%"></p>{cap_html}')
        elif kind == "heading":
            level, title = payload
            html_parts.append(f"<h{level}>{inline_to_html(title)}</h{level}>")
        elif kind == "bullets":
            html_parts.append("<ul>" + "".join(f"<li>{inline_to_html(item)}</li>" for item in payload) + "</ul>")
        elif kind == "numbered":
            html_parts.append("<ol>" + "".join(f"<li>{inline_to_html(item)}</li>" for item in payload) + "</ol>")
        elif kind == "table":
            head = "<thead><tr>" + "".join(f"<th>{inline_to_html(cell)}</th>" for cell in payload[0]) + "</tr></thead>"
            body_html = "<tbody>" + "".join(
                "<tr>" + "".join(f"<td>{inline_to_html(cell)}</td>" for cell in row) + "</tr>"
                for row in payload[1:]
            ) + "</tbody>"
            html_parts.append(f"<table>{head}{body_html}</table>")
        elif kind == "code":
            html_parts.append(f"<pre>{escape(payload)}</pre>")
        elif kind == "quote":
            html_parts.append(f"<blockquote>{inline_to_html(payload)}</blockquote>")
        elif kind == "rule":
            html_parts.append("<hr>")
        else:
            html_parts.append(f"<p>{inline_to_html(payload)}</p>")

    story = pymupdf.Story(html="".join(html_parts), user_css=PDF_CSS)
    output = io.BytesIO()
    paper_name = "letter" if meta.get("page_size", "").lower() == "letter" else "a4"
    if meta.get("orientation", "").lower() == "landscape":
        paper_name += "-l"
    page_rect = pymupdf.paper_rect(paper_name)
    links = []

    def note_link(position):
        if not (position.open_close & 1 and position.href):
            return
        box = pymupdf.Rect(position.rect)
        if links and links[-1][0] == position.page and links[-1][2] == position.href and abs(links[-1][1].y0 - box.y0) < 2:
            links[-1][1].include_rect(box)  # the next word of the same link
        else:
            links.append((position.page, box, position.href))

    with pymupdf.DocumentWriter(output, options="compress") as writer:
        for page_index in range(160):
            device = writer.begin_page(page_rect)
            more, _ = story.place(page_rect + (48, 52, -48, -52))
            story.element_positions(note_link, {"page": page_index})
            story.draw(device)
            writer.end_page()
            if not more:
                break
        else:
            raise DocumentError("Split this draft into shorter PDFs.")

    raw_bytes = output.getvalue()
    show_pages = meta.get("page_numbers", "true").lower() not in {"false", "0", "no"}
    header_text = meta.get("header") or meta.get("title") or ""
    footer_text = meta.get("footer") or ""
    if not (show_pages or header_text or footer_text or links):
        return raw_bytes

    with open_pdf(raw_bytes) as pdf:
        total = len(pdf)
        muted = (0.42, 0.48, 0.56)
        for page_index, box, address in links:
            pdf[page_index].insert_link({"kind": pymupdf.LINK_URI, "from": box, "uri": address})
        for index, page in enumerate(pdf, 1):
            rect = page.rect
            if header_text and (index > 1 or not meta.get("title")):
                _stamp(page, (48, 30), header_text[:90], muted)
            if footer_text:
                _stamp(page, (48, rect.height - 26), footer_text[:90], muted)
            if show_pages:
                label = f"Page {index} / {total}"
                _stamp(page, (rect.width - 48 - len(label) * 4.6, rect.height - 26), label, muted)
        pdf.subset_fonts()
        return pdf.tobytes(garbage=3, deflate=True)


def create_content(extension, text, image_resolver=None):
    if extension == "pdf":
        return create_pdf(text, image_resolver=image_resolver)
    if extension == "docx":
        return create_word(text, image_resolver=image_resolver)
    if extension in TEXT_FORMATS:
        return text.encode("utf-8")
    raise DocumentError("Create a PDF, Word, Excel, PowerPoint, or UTF-8 text document.")


def edit_content(extension, content, action, location, find, text, max_bytes=MAX_BYTES,
                 image_resolver=None, pdf_resolver=None):
    if action in {"replace", "replace_all", "track_replace"} and not find:
        raise DocumentError("Enter the exact text to replace.")
    if action == "rewrite":
        return create_content(extension, text, image_resolver=image_resolver)

    if extension == "pdf":
        with open_pdf(content) as pdf:
            if action == "append" and text.strip():
                extra_bytes = create_pdf(text, image_resolver=image_resolver)
                with open_pdf(extra_bytes) as extra_pdf:
                    pdf.insert_pdf(extra_pdf)
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "insert_after" and text.strip():
                insert_pos = max(1, min(len(pdf), location or len(pdf)))
                extra_bytes = create_pdf(text, image_resolver=image_resolver)
                with open_pdf(extra_bytes) as extra_pdf:
                    pdf.insert_pdf(extra_pdf, start_at=insert_pos)
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "merge":
                other_id = (text or find).strip().removeprefix("doc:")
                other_bytes = pdf_resolver(other_id) if pdf_resolver else None
                if not other_bytes:
                    raise DocumentError("Provide a valid PDF document_id in text to merge.")
                with open_pdf(other_bytes) as other_pdf:
                    pdf.insert_pdf(other_pdf)
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "redact":
                redact_pdf(pdf, find or text, location)
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "fill_form":
                fill_pdf_form(pdf, text)
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "reorder":
                pdf.select(parse_page_selection(text or find, len(pdf)))
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "replace_all" and not any(char in find + text for char in "\r\n\t"):
                replaced = 0
                for page in pdf:
                    replaced += replace_pdf_on_page(page, find, text, allow_multiple=True)
                if not replaced:
                    raise DocumentError("Text was not found on any upright PDF page.")
                return pdf.tobytes(garbage=3, deflate=True)
            if action == "replace" and not any(char in find + text for char in "\r\n\t"):
                if location and 1 <= location <= len(pdf):
                    page = get_pdf_page(pdf, location)
                    if replace_pdf_on_page(page, find, text) == 1:
                        return pdf.tobytes(garbage=3, deflate=True)
                matching_pages = [page for page in pdf if find in page_text(page, sort=True)]
                if len(matching_pages) != 1:
                    raise DocumentError("Select a page with one exact match on a single line.")
                if replace_pdf_on_page(matching_pages[0], find, text) != 1:
                    raise DocumentError("Select a page with one exact match on a single line.")
                return pdf.tobytes(garbage=3, deflate=True)

            page = get_pdf_page(pdf, location or 1)
            if action == "note" and text.strip():
                page.add_text_annot((page.cropbox.width * 0.04, page.cropbox.height * 0.04), text)
            elif action == "rotate":
                page.set_rotation(page.rotation + 90)
            elif action == "delete":
                if len(pdf) <= 1:
                    raise DocumentError("Cannot delete the only page of a PDF.")
                pdf.delete_page((location or 1) - 1)
            else:
                raise DocumentError("PDF actions: replace, replace_all, redact, fill_form, reorder, merge, append, insert_after, note, rotate, delete, rewrite.")
            return pdf.tobytes(garbage=3, deflate=True)

    if extension == "docx":
        word = open_word(content, max_bytes=max_bytes)
        paragraphs = []
        paragraph_tree(word, paragraphs)
        boxes = [paragraph for _, paragraph in word_boxes(word, paragraphs)]
        all_paragraphs = paragraphs + boxes + word_header_footer_paragraphs(word)
        force_full_save = False

        if action == "append" and text.strip():
            append_word(word, text, image_resolver=image_resolver)
            force_full_save = bool(INLINE_LINKS.search(text))
        elif action == "insert_after" and text.strip():
            if not 1 <= location <= len(paragraphs):
                raise DocumentError("Choose a Word paragraph to insert after.")
            target = paragraphs[location - 1]
            next_sibling = target._p.getnext()
            append_word(word, text, insert_before_element=next_sibling, image_resolver=image_resolver)
            force_full_save = bool(INLINE_LINKS.search(text))
        elif action == "delete":
            if not 1 <= location <= len(paragraphs):
                raise DocumentError("Choose a Word paragraph to delete.")
            target = paragraphs[location - 1]
            parent = target._p.getparent()
            if parent is None:
                raise DocumentError("This paragraph cannot be removed.")
            parent.remove(target._p)
        elif action == "comment" and text.strip():
            if not 1 <= (location or 1) <= len(paragraphs):
                raise DocumentError("Choose a Word paragraph location to comment on.")
            target = paragraphs[(location or 1) - 1]
            runs = list(target.runs) or [target.add_run("")]
            word.add_comment(runs=runs, text=text.strip(), author="OpenLumara", initials="OL")
            force_full_save = True
        elif action == "set_cell":
            try:
                spec = json.loads(text)
            except json.JSONDecodeError as error:
                raise DocumentError('set_cell requires JSON like {"table":1,"row":2,"col":3,"text":"value"}.') from error
            if not isinstance(spec, dict):
                raise DocumentError("set_cell requires a JSON object.")
            t_idx = int(spec.get("table", location or 1))
            r_idx = int(spec.get("row", 0))
            c_idx = int(spec.get("col", 0))
            if not 1 <= t_idx <= len(word.tables):
                raise DocumentError(f"Word table index out of range (1..{len(word.tables)}).")
            tbl = word.tables[t_idx - 1]
            if not (1 <= r_idx <= len(tbl.rows) and 1 <= c_idx <= len(tbl.columns)):
                raise DocumentError(f"Cell out of range ({len(tbl.rows)}x{len(tbl.columns)}).")
            cell = tbl.cell(r_idx - 1, c_idx - 1)
            cell.text = ""
            add_inline_runs_word(cell.paragraphs[0], str(spec.get("text", "")))
            force_full_save = bool(INLINE_LINKS.search(text))
        elif action == "track_replace" and not any(char in find + text for char in "\r\n\t"):
            target = None
            if 1 <= location <= len(paragraphs) and find in paragraphs[location - 1].text:
                target = paragraphs[location - 1]
            else:
                candidates = [paragraph for paragraph in paragraphs if find in paragraph.text]
                if len(candidates) == 1:
                    target = candidates[0]
                elif len(candidates) > 1:
                    raise DocumentError("More than one paragraph matches. Specify paragraph location.")
                else:
                    raise DocumentError("Text was not found. Copy the exact text from the document.")
            track_replace_word(target, find, text)
        elif action == "replace_all" and not any(char in find + text for char in "\r\n\t"):
            replaced = sum(replace_word_all(paragraph, find, text) for paragraph in all_paragraphs if find in paragraph.text)
            if not replaced:
                raise DocumentError("Text was not found in the Word document.")
        elif action == "replace" and not any(char in find + text for char in "\r\n\t"):
            target = None
            if 1 <= location <= len(paragraphs) and find in paragraphs[location - 1].text:
                target = paragraphs[location - 1]
            else:
                candidates = [paragraph for paragraph in all_paragraphs if find in paragraph.text]
                if len(candidates) == 1:
                    target = candidates[0]
                elif len(candidates) > 1:
                    raise DocumentError("More than one paragraph matches. Specify paragraph location or use replace_all.")
                else:
                    raise DocumentError("Text was not found. Copy the exact text from the document.")
            replace_word(target, find, text)
        else:
            raise DocumentError("Word actions: replace, replace_all, track_replace, comment, set_cell, append, insert_after, delete, rewrite.")
        return write_word(word, original=content, force_full_save=force_full_save)

    original = decode_text(content)
    lines = original.splitlines()
    if action == "append" and text:
        edited = original + ("\n" if original and not original.endswith(("\n", "\r")) else "") + text
    elif action == "replace_all":
        if find not in original:
            raise DocumentError("Text was not found in the document.")
        edited = original.replace(find, text)
    elif action == "replace":
        if 1 <= location <= len(lines) and find in lines[location - 1] and original.count(find) > 1:
            start = unique_position(lines[location - 1], find)
            lines[location - 1] = lines[location - 1][:start] + text + lines[location - 1][start + len(find):]
            edited = "\n".join(lines)
        else:
            start = unique_position(original, find)
            edited = original[:start] + text + original[start + len(find):]
    elif action == "insert_after" and text:
        if not 1 <= location <= max(1, len(lines)):
            raise DocumentError("Choose a line number to insert after.")
        insert_lines = text.splitlines()
        edited = "\n".join(lines[:location] + insert_lines + lines[location:])
    elif action == "delete":
        if not 1 <= location <= len(lines):
            raise DocumentError("Choose a line number to delete.")
        edited = "\n".join(lines[:location - 1] + lines[location:])
    else:
        raise DocumentError("Choose replace, replace_all, append, insert_after, delete, or rewrite.")
    return edited.encode("utf-8-sig" if content.startswith(b"\xef\xbb\xbf") else "utf-8")
