# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-26 11:30 +08:00 harness:Antigravity
"""Read, render, create and edit PDF, Word and text documents cleanly."""

import base64
import csv
import io
import math
import os
import re
import shutil
import subprocess
import tempfile
from functools import cache
from html import escape
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import pymupdf
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from lxml.etree import XMLSyntaxError

DEFAULT_MAX_MB = 32
MAX_BYTES = DEFAULT_MAX_MB * 1024 * 1024
TEXT_FORMATS = {"txt", "md", "markdown", "csv", "tsv"}
MIME_TYPES = {
    **dict.fromkeys(TEXT_FORMATS, "text/plain; charset=utf-8"),
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "png": "image/png",
}
UPLOAD_FORMATS = set(MIME_TYPES) - {"png"}
OFFICE_PDF_FORMATS = {"docx", "xlsx", "pptx"}
LOCATIONS = {"pdf": "page", "docx": "paragraph", "xlsx": "sheet", "pptx": "slide", "png": "image"}

INLINE_PATTERN = re.compile(r"(`[^`\n]+`|\*\*[^*\n]+?\*\*|~~[^~\n]+?~~|\*[^*\n]+?\*)")
TABLE_SEPARATOR = re.compile(r"^\s*\|?(\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$")
DOC_IMAGE_PATTERN = re.compile(r"^!\[([^\]]*)\]\(doc:([a-f0-9]{32})\)$")

PDF_CSS = """
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1a1f29; }
h1 { font-size: 18pt; margin: 0.9em 0 0.4em; padding-bottom: 4pt; border-bottom: 1pt solid #d0d7de; color: #0f172a; }
h2 { font-size: 14pt; margin: 0.85em 0 0.35em; color: #0f172a; }
h3 { font-size: 12pt; margin: 0.75em 0 0.3em; color: #1e293b; }
h4, h5, h6 { font-size: 10.5pt; margin: 0.65em 0 0.25em; color: #334155; }
p { margin: 0.38em 0; }
ul, ol { margin: 0.4em 0 0.4em 1.3em; padding: 0; }
li { margin: 0.2em 0; }
blockquote { margin: 0.5em 0; padding: 4pt 10pt; border-left: 3pt solid #64748b; color: #475569; background: #f8fafc; }
pre { font-family: monospace; font-size: 9pt; background: #f1f5f9; border: 0.5pt solid #cbd5e1; padding: 7pt 9pt; margin: 0.5em 0; white-space: pre-wrap; }
code { font-family: monospace; font-size: 9.2pt; background: #f1f5f9; padding: 1pt 3pt; }
pre code { background: none; padding: 0; }
table { width: 100%; border-collapse: collapse; margin: 0.6em 0; font-size: 9.5pt; }
th, td { border: 0.5pt solid #cbd5e1; padding: 5pt 7pt; text-align: left; vertical-align: top; }
th { background: #e8eef5; font-weight: bold; color: #0f172a; }
hr { border: 0; border-top: 0.8pt solid #cbd5e1; margin: 0.8em 0; }
"""


class DocumentError(ValueError):
    pass


@cache
def libreoffice_executable():
    return shutil.which("soffice") or shutil.which("libreoffice")


def office_to_pdf(content, suffix=".docx"):
    executable = libreoffice_executable()
    if not executable:
        return None
    with tempfile.TemporaryDirectory(prefix="openlumara-doc-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        profile_dir = tmp_path / "profile"
        input_path = tmp_path / f"input{suffix}"
        input_path.write_bytes(content)
        try:
            env = {**os.environ, "HOME": str(tmp_path)}
            subprocess.run(
                [
                    executable,
                    "--headless",
                    "--norestore",
                    "--nolockcheck",
                    "--nofirststartwizard",
                    f"-env:UserInstallation={profile_dir.as_uri()}",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(tmp_path),
                    str(input_path),
                ],
                capture_output=True,
                timeout=60,
                check=True,
                env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            pdf_path = tmp_path / "input.pdf"
            if pdf_path.is_file():
                pdf_bytes = pdf_path.read_bytes()
                if pdf_bytes.startswith(b"%PDF-"):
                    return pdf_bytes
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def word_to_pdf(content):
    return office_to_pdf(content, ".docx")


def pdf_page_count(content):
    with open_pdf(content) as pdf:
        return len(pdf)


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
                        page_texts[page_index] = _normalize_heading(pdf[page_index].get_text())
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


def open_pdf(content):
    try:
        pdf = pymupdf.open(stream=content, filetype="pdf")
    except (pymupdf.FileDataError, RuntimeError, ValueError) as error:
        raise DocumentError("This PDF could not be opened.") from error
    if pdf.needs_pass or not pdf.page_count:
        pdf.close()
        raise DocumentError("Provide an unlocked PDF with at least one page.")
    return pdf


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
    elif extension == "png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise DocumentError("This file is not a valid PNG image.")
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
               has_content_at=None):
    matches = []
    pattern = re.compile(re.escape(query), re.IGNORECASE) if query else None
    scan_all = whole_document_search if pattern else skip_blank
    stop = total + 1 if scan_all else min(total + 1, start + (160 if pattern else limit))
    remaining = 8000
    next_location = start
    for location in range(start, stop):
        next_location = location + 1
        text = text_at(location - 1)
        if pattern:
            result = pattern.search(text)
            if not result:
                continue
            first = max(result.start() - 60, 0)
            matches.append({"location": location, "text": text[first:result.end() + 140]})
        else:
            if skip_blank:
                non_empty = has_content_at(location - 1) if has_content_at else bool(text.strip())
                if not non_empty:
                    continue
            first = offset if location == start else 0
            end = first + (6000 if rich else 3000)
            excerpt = text[first:end]
            if skip_blank and not rich and len(excerpt) > remaining:
                next_location = location
                break
            remaining -= len(excerpt)
            unit = {"location": location, "text": excerpt}
            if end < len(text):
                unit["next_offset"] = end
            matches.append(unit)
        if len(matches) == limit:
            break
    return {"units": matches, "total": total, "next": next_location if next_location <= total else None}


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


def read_document(extension, content, start=1, limit=4, query="", offset=0, rich=False, max_bytes=MAX_BYTES):
    if extension == "pdf":
        with open_pdf(content) as pdf:
            result = read_units(
                len(pdf), lambda index: pdf[index].get_text(sort=True), start, limit, query, offset, rich
            )
            if not query and start == 1:
                toc = pdf.get_toc(simple=True)
                if toc:
                    result["outline"] = [
                        {"location": max(1, page_num), "title": str(title).strip()[:120]}
                        for _, title, page_num in toc[:25] if str(title).strip()
                    ]
            if rich and not query:
                result["pdf_page_ratios"] = pdf_page_ratios(pdf)
                if 1 <= start <= len(pdf):
                    page = pdf[start - 1]
                    result["notes"] = [
                        (annot.info.get("content") or "")[:2000]
                        for annot in page.annots(types=(pymupdf.PDF_ANNOT_TEXT,))
                    ][:30]
    elif extension == "docx":
        word = open_word(content, max_bytes=max_bytes)
        paragraphs = []
        tree = paragraph_tree(word, paragraphs)
        result = read_units(
            len(paragraphs), lambda index: paragraphs[index].text, start, limit, query, offset, rich,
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
        if rich and not query:
            locations = {unit["location"] for unit in result["units"]}
            result["html"] = word_html(tree, paragraphs, locations, [1024 * 1024])
    elif extension == "png":
        result = {"units": [{"location": 1, "text": "[PNG chart / image]"}], "total": 1, "next": None}
    else:
        raw_text = decode_text(content)
        lines = raw_text.splitlines()
        result = read_units(len(lines), lines.__getitem__, start, limit, query, offset, rich)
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


def render_pdf(content, location):
    with open_pdf(content) as pdf:
        page = get_pdf_page(pdf, location)
        longest_side = max(page.rect.width, page.rect.height)
        if not math.isfinite(longest_side) or longest_side <= 0:
            raise DocumentError("This PDF page has invalid dimensions.")
        scale = min(2.25, 1900 / longest_side)
        return page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False).tobytes("png")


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


def replace_pdf_on_page(page, find, replacement, *, allow_multiple=False):
    if any(page.annots(types=(pymupdf.PDF_ANNOT_REDACT,))):
        raise DocumentError("This page has pending redactions. Resolve those in the original PDF first.")
    if page.rotation:
        raise DocumentError("Rotate the page upright before replacing PDF text.")
    matches = []
    flags = pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES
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
        if any(not font.has_glyph(ord(char)) for char in replacement):
            raise DocumentError("The replacement contains characters unsupported by the PDF edit font.")
        width = font.text_length(replacement, fontsize=span["size"])
        size = span["size"] * min(1, area.width / width) if width else span["size"]
        if replacement and size < 5:
            raise DocumentError("The replacement is too long for the available space.")
        area.x0 += 0.05
        area.x1 -= 0.05
        page.add_redact_annot(area, fill=False, cross_out=False)
        inserts.append((first["origin"], font_name, size, pymupdf.sRGB_to_pdf(span["color"])))
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    if replacement:
        for origin, font_name, size, color in inserts:
            page.insert_text(origin, replacement, fontname=font_name, fontsize=size, color=color)
    return len(matches)


def write_word(word, original=None):
    output = io.BytesIO()
    if original is None:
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
    spans = []
    last = 0
    for match in INLINE_PATTERN.finditer(text):
        if match.start() > last:
            spans.append(("plain", text[last:match.start()]))
        token = match.group(0)
        if token.startswith("`"):
            spans.append(("code", token[1:-1]))
        elif token.startswith("**"):
            spans.append(("bold", token[2:-2]))
        elif token.startswith("~~"):
            spans.append(("strike", token[2:-2]))
        elif token.startswith("*"):
            spans.append(("italic", token[1:-1]))
        last = match.end()
    if last < len(text):
        spans.append(("plain", text[last:]))
    return spans or [("plain", text)]


def inline_to_html(text):
    parts = []
    for kind, value in parse_inline_runs(text):
        safe = escape(value)
        if kind == "bold":
            parts.append(f"<strong>{safe}</strong>")
        elif kind == "italic":
            parts.append(f"<em>{safe}</em>")
        elif kind == "code":
            parts.append(f"<code>{safe}</code>")
        elif kind == "strike":
            parts.append(f"<del>{safe}</del>")
        else:
            parts.append(safe)
    return "".join(parts)


def add_inline_runs_word(paragraph, text):
    for kind, value in parse_inline_runs(text):
        run = paragraph.add_run(value)
        if kind == "bold":
            run.bold = True
        elif kind == "italic":
            run.italic = True
        elif kind == "strike":
            run.font.strike = True
        elif kind == "code":
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)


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
                for col_index, cell_text in enumerate(row_cells):
                    cell = table.cell(row_index, col_index)
                    cell_para = cell.paragraphs[0]
                    if row_index == 0:
                        set_xml_shading(cell._tc, "E8EEF5")
                        run = cell_para.add_run(cell_text)
                        run.bold = True
                    else:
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
            paragraph.paragraph_format.left_indent = Pt(18)
            run = paragraph.add_run(payload)
            run.italic = True
            run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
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


def create_word(text, image_resolver=None):
    word = Document()
    normal = word.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    append_word(word, text, image_resolver=image_resolver)
    return write_word(word)


def create_pdf(text, image_resolver=None):
    if not text.strip():
        raise DocumentError("Enter some text for the PDF.")
    html_parts = []
    for kind, payload in parse_markdown_blocks(text):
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
            body = "<tbody>" + "".join(
                "<tr>" + "".join(f"<td>{inline_to_html(cell)}</td>" for cell in row) + "</tr>"
                for row in payload[1:]
            ) + "</tbody>"
            html_parts.append(f"<table>{head}{body}</table>")
        elif kind == "code":
            html_parts.append(f"<pre><code>{escape(payload)}</code></pre>")
        elif kind == "quote":
            html_parts.append(f"<blockquote>{inline_to_html(payload)}</blockquote>")
        elif kind == "rule":
            html_parts.append("<hr>")
        else:
            html_parts.append(f"<p>{inline_to_html(payload)}</p>")

    story = pymupdf.Story(html="".join(html_parts), user_css=PDF_CSS)
    output = io.BytesIO()
    page = pymupdf.paper_rect("a4")
    with pymupdf.DocumentWriter(output, options="compress") as writer:
        for _ in range(160):
            device = writer.begin_page(page)
            more, _ = story.place(page + (48, 48, -48, -48))
            story.draw(device)
            writer.end_page()
            if not more:
                break
        else:
            raise DocumentError("Split this draft into shorter PDFs.")
    return output.getvalue()


def create_content(extension, text, image_resolver=None):
    if extension == "pdf":
        return create_pdf(text, image_resolver=image_resolver)
    if extension == "docx":
        return create_word(text, image_resolver=image_resolver)
    if extension in TEXT_FORMATS:
        return text.encode("utf-8")
    raise DocumentError("Create a PDF, Word, Excel, PowerPoint, or UTF-8 text document.")


def edit_content(extension, content, action, location, find, text, max_bytes=MAX_BYTES, image_resolver=None):
    if action in {"replace", "replace_all"} and not find:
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
                matching_pages = [page for page in pdf if find in page.get_text(sort=True)]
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
                raise DocumentError("Choose a PDF note, rotation, delete, append, rewrite, or single-line replacement.")
            return pdf.tobytes(garbage=3, deflate=True)

    if extension == "docx":
        word = open_word(content, max_bytes=max_bytes)
        paragraphs = []
        paragraph_tree(word, paragraphs)
        all_paragraphs = paragraphs + word_header_footer_paragraphs(word)

        if action == "append" and text.strip():
            append_word(word, text, image_resolver=image_resolver)
        elif action == "insert_after" and text.strip():
            if not 1 <= location <= len(paragraphs):
                raise DocumentError("Choose a Word paragraph to insert after.")
            target = paragraphs[location - 1]
            next_sibling = target._p.getnext()
            append_word(word, text, insert_before_element=next_sibling, image_resolver=image_resolver)
        elif action == "delete":
            if not 1 <= location <= len(paragraphs):
                raise DocumentError("Choose a Word paragraph to delete.")
            target = paragraphs[location - 1]
            parent = target._p.getparent()
            if parent is None:
                raise DocumentError("This paragraph cannot be removed.")
            parent.remove(target._p)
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
            raise DocumentError("Choose replace, replace_all, append, insert_after, delete, or rewrite.")
        return write_word(word, original=content)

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
