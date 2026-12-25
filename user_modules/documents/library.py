# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-26 11:32 +08:00 harness:Antigravity
"""Persistent document library shared by the WebUI and AI tools."""

import base64
import hashlib
import io
import re
import sqlite3
import threading
import time
import unicodedata
import zipfile
from collections import Counter, OrderedDict
from contextlib import closing, contextmanager, suppress
from pathlib import Path
from uuid import uuid4

from . import charts, convert, formats, office, scans, search
from .formats import DocumentError

FIELDS = "id, name, extension, revision, modified, length(content) AS size, folder"
NO_FOLDER = "/"  # no folder can have this name
MAX_REVISIONS_PER_DOC = 10
MAX_PASSAGES = 60
MAX_HISTORY_BYTES = 100 * 1024 * 1024
MAX_PREVIEWS = 64
MAX_PREVIEW_BYTES = 256 * 1024 * 1024
SCAN_READING_SECONDS = 25
MAX_TEXT_LINES = 5000
MAX_BATCH_BYTES = 128 * 1024 * 1024
# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:30 +08:00 harness:Claude
KINDS = {
    "pdf": ("pdf",),
    "word": ("docx",),
    "sheet": ("xlsx", "csv", "tsv"),
    "slides": ("pptx",),
    "text": tuple(sorted(formats.TEXT_FORMATS - {"csv", "tsv"})),
    "image": tuple(formats.IMAGE_TYPES),
}
SORTS = {"newest": "modified DESC", "oldest": "modified", "name": "name COLLATE NOCASE", "largest": "length(content) DESC"}


def filename(raw):
    if not isinstance(raw, str):
        raise DocumentError("Enter a filename with an extension.")
    name = raw.replace("\\", "/").rsplit("/", 1)[-1].strip()
    name = "".join(char for char in name if unicodedata.category(char) not in {"Cc", "Cf", "Cs"})
    extension = Path(name).suffix.lower().removeprefix(".")
    if not name or len(name) > 180 or not extension:
        raise DocumentError("Enter a filename with an extension.")
    if extension not in formats.MIME_TYPES:
        raise DocumentError(f"Documents cannot open .{extension[:20]} files.")
    return name, extension


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 13:10 +08:00 harness:Claude
def folder_name(raw):
    text = str(raw or "").replace("/", " ").replace("\\", " ")
    name = " ".join("".join(char for char in text if unicodedata.category(char)[0] != "C" or char.isspace()).split())
    if len(name) > 60:
        raise DocumentError("Use a folder name with up to 60 characters.")
    return name


def integer(value, field, minimum=0):
    if type(value) is int or isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 12:
        number = int(value)
        if minimum <= number <= 999_999_999:
            return number
    raise DocumentError(f"Enter a valid {field}.")


def text_value(value, field, limit):
    if not isinstance(value, str) or len(value) > limit or any(
        (ord(char) < 32 and char not in "\t\r\n") or 0xD800 <= ord(char) <= 0xDFFF
        or char in "\ufffe\uffff"
        for char in value
    ):
        raise DocumentError(f"Enter valid {field} with up to {limit:,} characters.")
    return value


def document_info(row):
    info = {name: row[name] for name in ("id", "name", "extension", "revision", "modified", "size")}
    info["link"] = f"#documents/{info['id']}"
    if row["folder"]:
        info["folder"] = row["folder"]
    return info


class Library:
    def __init__(self, directory, max_bytes):
        path = Path(directory)
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = path / "library.sqlite3"
        self.max_bytes = max_bytes
        with closing(self.connect()) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    modified REAL NOT NULL,
                    digest TEXT NOT NULL,
                    content BLOB NOT NULL,
                    original BLOB,
                    folder TEXT NOT NULL DEFAULT ''
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS document_revisions (
                    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    revision INTEGER NOT NULL,
                    modified REAL NOT NULL,
                    content BLOB NOT NULL,
                    PRIMARY KEY (document_id, revision)
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS preview_cache (
                    digest TEXT PRIMARY KEY,
                    modified REAL NOT NULL,
                    pdf BLOB NOT NULL
                )
            """)
            connection.executescript(search.SCHEMA)
        self.office_lock = threading.Lock()
        self.preview_texts = OrderedDict()
        self.indexer = search.Indexer(self)

    @contextmanager
    def writing(self):
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
        self.indexer.wake()

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=20)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _filter(kind, folder):
        wanted, values = [], []
        if extensions := KINDS.get(kind):
            wanted.append(f"extension IN ({','.join('?' for _ in extensions)})")
            values += extensions
        if folder:
            wanted.append("folder = ? COLLATE NOCASE")
            values.append("" if folder == NO_FOLDER else folder_name(folder))
        return f"WHERE {' AND '.join(wanted)} " if wanted else "", values

    @staticmethod
    def _folders(connection):
        """Every folder with its number of files. Nothing when no folder is used."""
        folders = [{"name": row["folder"], "count": row["files"]} for row in connection.execute(
            "SELECT folder, count(*) AS files FROM documents GROUP BY folder ORDER BY folder COLLATE NOCASE")]
        return {"folders": folders} if any(folder["name"] for folder in folders) else {}

    @staticmethod
    def _folder_as_written(connection, raw):
        """'taxes' means the folder 'Taxes' when there is one."""
        name = folder_name(raw)
        known = connection.execute("SELECT folder FROM documents WHERE folder = ? COLLATE NOCASE LIMIT 1", (name,)).fetchone()
        return known["folder"] if known else name

    def move(self, document_ids, folder):
        ids, marks = self._batch(document_ids)
        with self.writing() as connection:
            name = self._folder_as_written(connection, folder)
            moved = connection.execute(f"UPDATE documents SET folder = ? WHERE id IN ({marks})", (name, *ids)).rowcount
        if not moved:
            raise DocumentError("Document not found.")
        return {"moved": moved, "folder": name}

    def rename_folder(self, folder, new_name):
        """An empty new name takes the files out of the folder."""
        with self.writing() as connection:
            name = folder_name(new_name)
            if name.casefold() != folder_name(folder).casefold():
                name = self._folder_as_written(connection, name)
            moved = connection.execute("UPDATE documents SET folder = ? WHERE folder = ? AND folder != ''",
                                       (name, str(folder or ""))).rowcount
        if not moved:
            raise DocumentError("Folder not found.")
        return {"moved": moved, "folder": name}

    def list(self, offset=0, kind="", sort="newest", folder=""):
        offset = integer(offset, "offset")
        kind_filter, values = self._filter(kind, folder)
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT {FIELDS} FROM documents {kind_filter}"
                f"ORDER BY {SORTS.get(sort, SORTS['newest'])}, id LIMIT 31 OFFSET ?",
                (*values, offset),
            ).fetchall()
            folders = self._folders(connection)
        return {
            **folders,
            "documents": [document_info(row) for row in rows[:30]],
            "next": offset + 30 if len(rows) > 30 else None,
            "max_bytes": self.max_bytes,
        }

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:45 +08:00 harness:Claude
    def search(self, query, offset=0, kind="", folder="", limit=30):
        query = text_value(query, "search text", 350)
        offset = integer(offset, "offset")
        kind_filter, values = self._filter(kind, folder)
        self.indexer.catch_up()
        with closing(self.connect()) as connection:
            waiting = search.waiting(connection)
            rows = {row["id"]: row for row in connection.execute(
                f"SELECT {FIELDS} FROM documents {kind_filter}", values,
            )}
            folders = self._folders(connection)
            ranked = search.find(connection, query, {document_id: row["name"] for document_id, row in rows.items()})
        return {
            **folders,
            "documents": [
                {**document_info(rows[document_id]), "hits": hits,
                 "location_name": formats.LOCATIONS.get(rows[document_id]["extension"], "line")}
                for document_id, hits in ranked[offset:offset + limit]
            ],
            "next": offset + limit if len(ranked) > offset + limit else None,
            "max_bytes": self.max_bytes,
            **waiting,
        }

    def _check_size(self, content):
        if len(content) > self.max_bytes:
            raise DocumentError(f"Documents can be up to {self.max_bytes >> 20} MiB.")

    def _validate_file(self, extension, content):
        self._check_size(content)
        if extension == "xlsx":
            office.open_xlsx(content, read_only=True).close()
        elif extension == "pptx":
            office.open_pptx(content)
        else:
            formats.validate_content(extension, content)

    def _resolve_document(self, document_id, extensions):
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT extension, content FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
        return (row["extension"], row["content"]) if row and row["extension"] in extensions else (None, None)

    def _resolve_image(self, document_id):
        extension, content = self._resolve_document(document_id, formats.IMAGE_TYPES)
        if not content or extension == "png":
            return content
        return formats.render_image_vision(content, max_side=2000, quality=90)[0]

    def _resolve_pdf(self, document_id):
        return self._resolve_document(document_id, {"pdf"})[1]

    @staticmethod
    def _with_warnings(info, content):
        audit = {"xlsx": office.audit_xlsx, "pptx": office.audit_pptx}.get(info["extension"])
        if audit and (warnings := audit(content)):
            info["warnings"] = warnings
        return info

    def upload(self, raw_name, content, folder=""):
        self._check_size(content)
        name, content = convert.incoming(raw_name, content)
        info = self.add(name, content, folder=folder)
        if name != raw_name:
            info["converted_from"] = str(raw_name).rsplit(".", 1)[-1].lower()
        return info

    def add(self, raw_name, content, publish=False, folder="", document_id=""):
        """Other modules pass an ID of their own, so a file they save again is found."""
        name, extension = filename(raw_name)
        self._validate_file(extension, content)
        digest = hashlib.sha256(content).hexdigest()
        with self.writing() as connection:
            folder = self._folder_as_written(connection, folder)
            duplicate = connection.execute(
                "SELECT id FROM documents WHERE id = ?1 OR (name = ?2 AND digest = ?3) ORDER BY id = ?1 DESC LIMIT 1",
                (document_id, name, digest),
            ).fetchone()
            if duplicate:
                if folder:
                    connection.execute("UPDATE documents SET folder = ? WHERE id = ?", (folder, duplicate["id"]))
                return self.finish_write(connection, duplicate["id"], publish)
            document_id = document_id or uuid4().hex
            connection.execute(
                "INSERT INTO documents (id, name, extension, revision, modified, digest, content, folder) "
                "VALUES (?, ?, ?, 1, ?, ?, ?, ?)", (document_id, name, extension, time.time(), digest, content, folder),
            )
            return self.finish_write(connection, document_id, publish)

    def create(self, name, text, publish=False, folder=""):
        name, extension = filename(name)
        text = text_value(text, "document text", 120000)
        if extension == "xlsx":
            content = office.create_xlsx(text)
        elif extension == "pptx":
            content = office.create_pptx(text, image_resolver=self._resolve_image)
        else:
            content = formats.create_content(extension, text, image_resolver=self._resolve_image)
        return self._with_warnings(self.add(name, content, publish, folder), content)

    def create_chart(self, title, chart_type="bar", data="", x_label="", y_label="", name="", publish=False):
        title = text_value(title, "chart title", 160)
        data = text_value(data, "chart data", 80000) if isinstance(data, str) else data
        x_label = text_value(x_label or "", "x_label", 100)
        y_label = text_value(y_label or "", "y_label", 100)
        png_bytes = charts.render_chart(title, chart_type, data, x_label, y_label)
        raw_name = str(name or "").strip()
        if not raw_name:
            slug = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_")[:60] or "chart"
            raw_name = f"{slug}.png"
        elif not raw_name.lower().endswith(".png"):
            raw_name = f"{raw_name}.png"
        info = self.add(raw_name, png_bytes, publish=publish)
        info["embed_ref"] = f"doc:{info['id']}"
        return info

    def finish_write(self, connection, document_id, publish):
        info = document_info(connection.execute(
            f"SELECT {FIELDS} FROM documents WHERE id = ?", (document_id,),
        ).fetchone())
        if publish:
            info["published_revision"] = info["revision"]
            info["link"] += f"/{info['revision']}"
        return info

    def _snapshot_previous(self, connection, document_id):
        connection.execute(
            "INSERT OR IGNORE INTO document_revisions (document_id, revision, modified, content) "
            "SELECT id, revision, modified, content FROM documents WHERE id = ?", (document_id,),
        )
        connection.execute(
            "DELETE FROM document_revisions WHERE document_id = ? AND revision NOT IN ("
            "SELECT revision FROM (SELECT revision, row_number() OVER newest AS place, "
            "sum(length(content)) OVER newest AS kept FROM document_revisions WHERE document_id = ? "
            "WINDOW newest AS (ORDER BY revision DESC)) WHERE place = 1 OR (place <= ? AND kept <= ?))",
            (document_id, document_id, MAX_REVISIONS_PER_DOC, MAX_HISTORY_BYTES),
        )

    def lookup(self, connection, document_id, original=False, published_revision=0, or_latest=False):
        if not isinstance(document_id, str) or not re.fullmatch(r"[a-f0-9]{32}", document_id):
            raise DocumentError("Use a document ID from the library.")
        if published_revision:
            row = connection.execute(
                "SELECT doc.id, doc.name, doc.extension, doc.folder, saved.revision, saved.modified, "
                "length(saved.content) AS size, saved.content AS payload, doc.revision AS latest_revision "
                "FROM documents AS doc JOIN ("
                "SELECT id AS document_id, revision, modified, content FROM documents "
                "UNION ALL SELECT document_id, revision, modified, content FROM document_revisions"
                ") AS saved ON saved.document_id = doc.id WHERE doc.id = ? AND saved.revision = ? LIMIT 1",
                (document_id, published_revision),
            ).fetchone()
            if row is None and or_latest:
                return self.lookup(connection, document_id)
        else:
            blob = "coalesce(original, content)" if original else "content"
            row = connection.execute(
                f"SELECT {FIELDS}, {blob} AS payload, revision AS latest_revision FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
        if row is None:
            raise DocumentError("This version is no longer kept. Open the file for the latest one."
                                if published_revision else "Document not found.")
        return row

    def _pages_pdf(self, row):
        """The file as PDF pages. None when it has no pages, or LibreOffice is missing."""
        extension, content = row["extension"], row["payload"]
        if extension == "pdf":
            return content
        if extension not in formats.OFFICE_PDF_FORMATS or not formats.libreoffice_executable():
            return None
        digest = hashlib.sha256(content).hexdigest()
        with self.office_lock:
            with closing(self.connect()) as connection:
                cached = connection.execute("SELECT pdf FROM preview_cache WHERE digest = ?", (digest,)).fetchone()
                if cached:
                    return cached["pdf"]
            pdf_bytes = formats.libreoffice_convert(content, f".{extension}")
            if not pdf_bytes or not pdf_bytes.startswith(b"%PDF-"):
                return None
            with closing(self.connect()) as connection, connection:
                connection.execute(
                    "INSERT OR REPLACE INTO preview_cache (digest, modified, pdf) VALUES (?, ?, ?)",
                    (digest, time.time(), pdf_bytes),
                )
                connection.execute(
                    "DELETE FROM preview_cache WHERE digest NOT IN ("
                    "SELECT digest FROM (SELECT digest, row_number() OVER newest AS place, "
                    "sum(length(pdf)) OVER newest AS kept FROM preview_cache "
                    "WINDOW newest AS (ORDER BY modified DESC)) WHERE place = 1 OR (place <= ? AND kept <= ?))",
                    (MAX_PREVIEWS, MAX_PREVIEW_BYTES),
                )
        return pdf_bytes

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:50 +08:00 harness:Claude
    def _page_sections(self, row):
        """The text of each page as (location, text), how many pages there are, and how many scans are unread."""
        if row["extension"] == "pdf" and row["latest_revision"] == row["revision"]:
            with closing(self.connect()) as connection:
                sections, scans_waiting = search.read_pages(connection, row["id"])
            with formats.open_pdf(row["payload"]) as pdf:
                total = len(pdf)
        else:
            pdf_bytes, scans_waiting = self._pages_pdf(row), 0
            if not pdf_bytes:
                raise DocumentError("Page rendering is unavailable for this document.")
            digest = hashlib.sha256(pdf_bytes).digest()
            texts = self.preview_texts.pop(digest, None) or [search.single_line(text) for text in formats.page_texts(pdf_bytes)]
            self.preview_texts[digest] = texts
            if len(self.preview_texts) > 8:
                self.preview_texts.popitem(last=False)
            sections, total = list(enumerate(texts, 1)), len(texts)
        return sections, total, scans_waiting

    def _find_in_pages(self, row, query, start, limit):
        sections, total, scans_waiting = self._page_sections(row)
        found = search.find_in_pages(sections, query, start, limit)
        if scans_waiting:
            found["scans_waiting"] = scans_waiting
        return {**found, "total": total, "location_name": "page"}

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:20 +08:00 harness:Claude
    def passages(self, wanted, in_pages=False):
        """Where quotes stand in the latest files. None for a file that is gone.
        found is None when there is nothing to compare: no quote, or a picture without readable words."""
        if not isinstance(wanted, list) or len(wanted) > MAX_PASSAGES:
            raise DocumentError(f"Check up to {MAX_PASSAGES} passages at once.")
        finders = {}
        read_finders = {}
        page_finders = {}
        results = []
        with closing(self.connect()) as connection:
            for item in wanted:
                item = item if isinstance(item, dict) else {}
                prefix = item.get("id")
                location = integer(item.get("location") or 0, "location")
                quote = text_value(item.get("text") or "", "quote", 2000).strip()
                rows = connection.execute(
                    f"SELECT {FIELDS} FROM documents WHERE id LIKE ? LIMIT 2", (prefix + "%",)
                ).fetchall() if isinstance(prefix, str) and re.fullmatch(r"[a-f0-9]{8,32}", prefix) else []
                if len(rows) != 1:
                    results.append(None)
                    continue
                document_id, extension = rows[0]["id"], rows[0]["extension"]
                if document_id not in finders:
                    sections, _ = search.read_pages(connection, document_id)
                    finders[document_id] = sections, search.passage_finder(sections)
                sections, find_passage = finders[document_id]
                here = " ".join(text for place, text in sections if place == location)
                if extension == "xlsx":
                    quote = re.sub(r"\[=[^\]]*\]", "", quote).strip()
                quoted = bool(search.letters(quote))
                match = find_passage(quote, location) if quoted else None
                # The model reads PDF pages in another word order than the index, and results of formulas it lacks.
                for tables in {"pdf": (False, True), "xlsx": (True,)}.get(extension, ()) if quoted else ():
                    if match:
                        break
                    key = document_id, location if extension == "pdf" else 0, tables
                    if key not in read_finders:
                        content = self.lookup(connection, document_id)["payload"]
                        read_finders[key] = search.passage_finder(
                            formats.page_as_read(content, location, tables) if extension == "pdf"
                            else office.calculated_sheets(content))
                    match = read_finders[key](quote, location)
                unreadable = extension in formats.IMAGE_TYPES or connection.execute(
                    "SELECT 1 FROM scanned_pages WHERE document_id = ? AND location = ?", (document_id, location)
                ).fetchone()
                if match:
                    location, quote = match
                page_match = None
                if extension == "docx" and (in_pages or quoted and not match):
                    if document_id not in page_finders:
                        pages = []
                        with suppress(DocumentError):
                            pages, _, _ = self._page_sections(self.lookup(connection, document_id))
                        page_finders[document_id] = search.passage_finder(pages)
                    # Only the finished page has headers, page numbers and columns side by side.
                    page_match = page_finders[document_id](quote, 1) if quoted else None
                if not quoted and formats.LOCATIONS.get(extension, "line") in {"paragraph", "line"}:
                    quote = here[:200]
                if in_pages and extension == "docx":
                    location, quote = page_match or page_finders[document_id](here[:200], 1) or (1, "")
                results.append({
                    **document_info(rows[0]), "location": location or 1, "text": quote,
                    "location_name": formats.LOCATIONS.get(extension, "line"),
                    "found": True if match or page_match else False if quoted and (here or not unreadable) else None,
                })
        return {"passages": results}

    def _scanned_words(self, row, location, read_now=False):
        with closing(self.connect()) as connection:
            saved = search.saved_scan(connection, row["id"], row["revision"], location)
            if saved is None and read_now and scans.reader_command():
                saved = scans.read_words(formats.scan_picture(row["extension"], row["payload"], location))
                search.save_scan(connection, row["id"], row["revision"], location, saved)
        return saved

    def _add_scanned_text(self, row, preview, read_now):
        deadline = time.monotonic() + SCAN_READING_SECONDS
        scanned = preview.pop("scans", [])
        for index, unit in enumerate(preview["units"]):
            if unit["location"] not in scanned:
                continue
            if index and time.monotonic() > deadline:
                preview["next"] = unit["location"]
                del preview["units"][index:]
                break
            words = self._scanned_words(row, unit["location"], read_now)
            unit["text"] = "[OCR]\n" + scans.words_text(words)[:6000] if words else \
                "[Scanned or image-only: use documents_view to inspect visually]"

    def read(self, document_id, start=1, limit=4, query="", offset=0, rich=False, published_revision=0, tables=False,
             ocr=True, in_pages=False):
        start = integer(start, "page, paragraph or line", minimum=1)
        limit = integer(limit, "result limit", minimum=1)
        offset = integer(offset, "text offset")
        query = text_value(query, "search text", 350).strip()
        saved = integer(published_revision, "saved revision")
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id, published_revision=saved, or_latest=rich)
        extension = row["extension"]
        if query:
            max_limit = 200 if in_pages else 30
        elif rich and extension in formats.TEXT_FORMATS:
            max_limit = MAX_TEXT_LINES
        elif rich or extension in {"docx", "pptx"}:
            max_limit = 24
        else:
            max_limit = 12
        limit = min(limit, max_limit)
        if rich and extension == "pdf":
            limit = limit if query else 1
        if query and (extension == "pdf" or in_pages):
            preview = self._find_in_pages(row, query, start, limit)
        elif extension == "xlsx":
            preview = office.read_xlsx(row["payload"], start, limit, query, offset, rich)
        elif extension == "pptx":
            preview = office.read_pptx(row["payload"], start, limit, query, offset, rich)
        else:
            preview = formats.read_document(extension, row["payload"], start, limit, query, offset, rich,
                                            tables=bool(tables))
            if rich:
                preview.pop("scans", None)
            else:
                self._add_scanned_text(row, preview, read_now=bool(ocr))
        if rich and not query and extension in formats.OFFICE_PDF_FORMATS:
            pdf_bytes = self._pages_pdf(row)
            if pdf_bytes:
                outline_arg = preview.get("outline") if extension == "docx" else None
                pdf_meta = formats.pdf_page_metadata(pdf_bytes, outline_arg)
                preview["pdf_pages"] = pdf_meta["count"]
                preview["pdf_page_ratios"] = pdf_meta["ratios"]
                if extension == "docx" and pdf_meta["outline"] and start == 1:
                    preview["outline"] = pdf_meta["outline"]
        info = document_info(row)
        if saved and row["revision"] == saved:
            info.update(published_revision=saved, latest_revision=row["latest_revision"])
            info["link"] += f"/{saved}"
        elif saved:
            info["dropped_revision"] = saved
        return {**info, **preview}

    def source(self, document_id):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
        if row["extension"] not in formats.TEXT_FORMATS:
            raise DocumentError("Only text files can be edited as text.")
        text = formats.decode_text(row["payload"])
        if len(text) > 120000:
            raise DocumentError("This file exceeds the 120,000-character source editor limit. Use Find & Replace instead.")
        return {**document_info(row), "text": text}

    def revisions(self, document_id):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
            history = connection.execute(
                "SELECT revision, modified, length(content) AS size FROM document_revisions "
                "WHERE document_id = ? ORDER BY revision DESC", (document_id,),
            ).fetchall()
            has_original = connection.execute(
                "SELECT original IS NOT NULL AS has_original FROM documents WHERE id = ?", (document_id,),
            ).fetchone()["has_original"]
        return {
            "id": row["id"],
            "current": row["revision"],
            "has_original": bool(has_original),
            "revisions": [dict(item) for item in history],
        }

    def _open_version(self, document_id, revision, published_revision):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id, published_revision=integer(published_revision, "saved revision"))
        self.check_revision(row, revision)
        return row

    def preview_page(self, document_id, page, revision, published_revision=0, sharp=False):
        pdf_bytes = self._pages_pdf(self._open_version(document_id, revision, published_revision))
        if not pdf_bytes:
            raise DocumentError("Page rendering is unavailable for this document.")
        return formats.render_pdf(pdf_bytes, integer(page, "page", minimum=1), sharp)

    def page_layer(self, document_id, page, revision, published_revision=0):
        """What can be selected, clicked and marked on top of a page picture."""
        row = self._open_version(document_id, revision, published_revision)
        page = integer(page, "page", minimum=1)
        pdf_bytes = self._pages_pdf(row)
        layer = formats.page_layer(pdf_bytes, page) if pdf_bytes else {"words": [], "links": [], "notes": []}
        if not layer["words"]:
            layer["words"] = self._scanned_words(row, page) or []
        return layer

    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:30 +08:00 harness:Antigravity
    def inspect_pdf(self, document_id):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
        return formats.inspect_pdf_pages(row["payload"]) if row["extension"] == "pdf" else ([], [])

    def view_pages(self, document_id, start=1, limit=2, detail="medium"):
        start = integer(start, "page", minimum=1)
        limit = integer(limit, "page limit", minimum=1)
        level = str(detail or "medium").strip().lower()
        presets = {
            "low": (896, 76, 4),
            "medium": (1280, 82, 4),
            "high": (1920, 86, 2),
        }
        if level not in presets:
            level = "medium"
        max_side, quality, max_pages = presets[level]
        limit = min(limit, max_pages)

        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
        info = document_info(row)
        extension = row["extension"]

        if extension in formats.IMAGE_TYPES:
            total, next_page = 1, None
            start, pictures = 1, [formats.render_image_vision(row["payload"], max_side=max_side, quality=quality)]
        else:
            pdf_bytes = self._pages_pdf(row)
            if not pdf_bytes:
                raise DocumentError(f"Visual rendering of .{extension} requires LibreOffice on the host."
                                    if extension in formats.OFFICE_PDF_FORMATS else
                                    "Visual page viewing supports PDF, DOCX, PPTX, XLSX and pictures.")
            total, pictures, next_page = formats.render_pdf_vision_pages(pdf_bytes, start, limit, max_side, quality)
        return {
            **info,
            "total_pages": total,
            "viewed_pages": [{"page": page, "width": width, "height": height} for page, (_, width, height) in enumerate(pictures, start)],
            "next": next_page,
            "_images": ["data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii") for jpeg, _, _ in pictures],
        }

    def download(self, document_id, original=False, published_revision=0, revision=None):
        with closing(self.connect()) as connection:
            saved = integer(published_revision, "saved revision")
            row = self.lookup(connection, document_id, original, saved)
        if revision is not None:
            self.check_revision(row, revision)
        return row["name"], formats.MIME_TYPES[row["extension"]], row["payload"]

    @staticmethod
    def check_revision(row, revision):
        if row["revision"] != integer(revision, "document revision", minimum=1):
            raise DocumentError("The document has changed. Open the latest revision before editing.")

    def edit(self, document_id, revision, action, location=0, find="", text="", publish=False):
        location = integer(location, "page, paragraph or line", minimum=0)
        find = text_value(find, "text to find", 12000)
        text = text_value(text, "edit text", 120000)
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
        self.check_revision(row, revision)
        if row["extension"] == "xlsx":
            content = office.edit_xlsx(row["payload"], action, location, find, text)
        elif row["extension"] == "pptx":
            content = office.edit_pptx(row["payload"], action, location, find, text,
                                       image_resolver=self._resolve_image)
        elif row["extension"] in formats.IMAGE_TYPES:
            raise DocumentError("Pictures cannot be edited. Make a new chart or picture instead.")
        else:
            content = formats.edit_content(row["extension"], row["payload"], action, location, find, text,
                                           image_resolver=self._resolve_image,
                                           pdf_resolver=self._resolve_pdf)
        self._check_size(content)
        with self.writing() as connection:
            self._snapshot_previous(connection, document_id)
            changed = connection.execute(
                "UPDATE documents SET original = coalesce(original, content), content = ?, digest = ?, "
                "revision = revision + 1, modified = ? WHERE id = ? AND revision = ?",
                (content, hashlib.sha256(content).hexdigest(), time.time(), document_id, row["revision"]),
            )
            if changed.rowcount != 1:
                raise DocumentError("The document has changed. Open the latest revision before editing.")
            info = self.finish_write(connection, document_id, publish)
        return self._with_warnings(info, content)

    def rename(self, document_id, revision, raw_name):
        with self.writing() as connection:
            row = self.lookup(connection, document_id)
            self.check_revision(row, revision)
            candidate = str(raw_name or "").strip()
            if candidate and "." not in Path(candidate).name:
                candidate = f"{candidate}.{row['extension']}"
            new_name, new_ext = filename(candidate)
            if new_ext != row["extension"]:
                raise DocumentError(f"Keep the .{row['extension']} file extension when renaming.")
            connection.execute(
                "UPDATE documents SET name = ?, modified = ? WHERE id = ?", (new_name, time.time(), document_id),
            )
            return self.finish_write(connection, document_id, publish=False)

    def restore(self, document_id, revision, target_revision=0):
        target = integer(target_revision, "target revision", minimum=0)
        with self.writing() as connection:
            row = self.lookup(connection, document_id)
            self.check_revision(row, revision)
            if target:
                saved = connection.execute("SELECT content FROM document_revisions WHERE document_id = ? AND revision = ?",
                                           (document_id, target)).fetchone()
            else:
                saved = connection.execute("SELECT original AS content FROM documents WHERE id = ? AND original IS NOT NULL",
                                           (document_id,)).fetchone()
            if saved is None:
                raise DocumentError(f"Revision {target} is no longer stored." if target else
                                    "No original version is available to restore.")
            self._snapshot_previous(connection, document_id)
            connection.execute(
                "UPDATE documents SET content = ?, digest = ?, revision = revision + 1, modified = ? WHERE id = ?",
                (saved["content"], hashlib.sha256(saved["content"]).hexdigest(), time.time(), document_id),
            )
            return self.finish_write(connection, document_id, publish=False)

    def remove(self, document_id, revision):
        with self.writing() as connection:
            self.check_revision(self.lookup(connection, document_id), revision)
            connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        return {"id": document_id}

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:00 +08:00 harness:Claude
    @staticmethod
    def _batch(document_ids):
        """The ids, and the marks that stand for them in SQL."""
        if not isinstance(document_ids, list) or not document_ids:
            raise DocumentError("Select at least one document.")
        return [str(document_id) for document_id in document_ids], ",".join("?" * len(document_ids))

    def remove_batch(self, document_ids):
        ids, marks = self._batch(document_ids)
        with self.writing() as connection:
            count = connection.execute(f"DELETE FROM documents WHERE id IN ({marks})", ids).rowcount
        if not count:
            raise DocumentError("Selected documents were not found.")
        return {"count": count}

    def download_batch(self, document_ids):
        ids, marks = self._batch(document_ids)
        buffer = io.BytesIO()
        used_names = Counter()
        with closing(self.connect()) as connection, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            size = connection.execute(f"SELECT sum(length(content)) FROM documents WHERE id IN ({marks})", ids).fetchone()[0]
            if size is None:
                raise DocumentError("Selected documents were not found.")
            if size > MAX_BATCH_BYTES:
                raise DocumentError(f"Select up to {MAX_BATCH_BYTES >> 20} MiB of documents at once.")
            for row in connection.execute(f"SELECT name, content FROM documents WHERE id IN ({marks}) ORDER BY name", ids):
                name = Path(row["name"])
                used_names[row["name"].lower()] += 1
                copy = used_names[row["name"].lower()]
                archive.writestr(f"{name.stem} ({copy}){name.suffix}" if copy > 1 else row["name"], row["content"])
        return "documents-bundle.zip", "application/zip", buffer.getvalue()
