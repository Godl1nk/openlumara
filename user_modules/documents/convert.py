# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:35 +08:00 harness:Claude
"""Turn uploads of older or rarer kinds into files that Documents can show and edit."""

import re
from pathlib import PurePath

import pymupdf

from . import formats
from .formats import DocumentError

OFFICE = {
    **dict.fromkeys(("doc", "docm", "dot", "rtf", "odt", "wps"), "docx"),
    **dict.fromkeys(("xls", "xlsm", "xlsb", "ods", "et"), "xlsx"),
    **dict.fromkeys(("ppt", "pptm", "pps", "ppsx", "odp", "dps"), "pptx"),
}
PAGED = {"epub", "mobi", "fb2", "xps", "tif", "tiff"}
BOOK_PAGE = pymupdf.Rect(0, 0, 440, 640)


def to_utf8(content):
    """Text saved by older programs: UTF-16, Chinese GBK or Western European."""
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16", "replace").encode()
    try:
        content.decode("utf-8")
        return content
    except UnicodeDecodeError:
        if b"\0" in content:
            return content
    alone = len(re.findall(rb"(?<![\x80-\xff])[\x80-\xff](?![\x80-\xff])", content))
    in_pairs = len(re.findall(rb"[\x80-\xff]{2}", content))
    try:
        return content.decode("gb18030" if in_pairs > alone else "cp1252").encode()
    except UnicodeDecodeError:
        return content.decode("latin-1").encode()


def to_pdf(extension, content):
    with formats.PDF_LOCK:
        try:
            with pymupdf.open(stream=content, filetype=extension) as book:
                if book.is_reflowable:
                    book.layout(rect=BOOK_PAGE, fontsize=11)
                contents = book.get_toc(simple=True)
                with pymupdf.open(stream=book.convert_to_pdf(), filetype="pdf") as pdf:
                    pdf.set_toc([entry for entry in contents if 1 <= entry[2] <= len(pdf)])
                    return pdf.tobytes(garbage=3, deflate=True)
        except (RuntimeError, ValueError, pymupdf.FileDataError) as error:
            raise DocumentError(f"This .{extension} file could not be opened.") from error


def incoming(name, content):
    """Returns the name and content to save."""
    extension = PurePath(str(name)).suffix.lower().removeprefix(".")
    if extension in formats.TEXT_FORMATS:
        return name, to_utf8(content)
    if extension in PAGED:
        return str(PurePath(name).with_suffix(".pdf")), to_pdf(extension, content)
    if extension in OFFICE:
        target = OFFICE[extension]
        if not formats.libreoffice_executable():
            raise DocumentError(f"Opening .{extension} files needs LibreOffice on the server.")
        converted = formats.libreoffice_convert(content, f".{extension}", target)
        if not converted:
            raise DocumentError(f"This .{extension} file could not be opened.")
        return str(PurePath(name).with_suffix(f".{target}")), converted
    return name, content
