# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-26 11:32 +08:00 harness:Antigravity
"""Persistent document library shared by the WebUI and AI tools."""

import base64
import hashlib
import io
import re
import sqlite3
import time
import unicodedata
import zipfile
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from . import charts, formats, office, search
from .formats import DocumentError

FIELDS = "id, name, extension, revision, modified, length(content) AS size"
MAX_REVISIONS_PER_DOC = 10
MAX_TEXT_LINES = 5000
# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:30 +08:00 harness:Claude
KINDS = {
    "pdf": ("pdf",),
    "word": ("docx",),
    "sheet": ("xlsx", "csv", "tsv"),
    "slides": ("pptx",),
    "text": ("txt", "md", "markdown"),
    "image": ("png",),
}
SORTS = {"newest": "modified DESC", "oldest": "modified", "name": "name COLLATE NOCASE", "largest": "length(content) DESC"}


def filename(raw):
    if not isinstance(raw, str):
        raise DocumentError("Enter a filename with an extension.")
    name = raw.replace("\\", "/").rsplit("/", 1)[-1].strip()
    name = "".join(char for char in name if unicodedata.category(char) not in {"Cc", "Cf", "Cs"})
    extension = Path(name).suffix.lower().removeprefix(".")
    if not name or len(name) > 180 or extension not in formats.MIME_TYPES:
        raise DocumentError("Use a PDF, DOCX, XLSX, PPTX, TXT, Markdown, CSV, TSV or PNG filename.")
    return name, extension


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
    if row is None:
        raise DocumentError("Document not found.")
    info = {name: row[name] for name in ("id", "name", "extension", "revision", "modified", "size")}
    info["link"] = f"#documents/{info['id']}"
    return info


class Library:
    def __init__(self, directory, max_bytes=formats.MAX_BYTES):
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
                    original BLOB
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS published_documents (
                    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                    revision INTEGER NOT NULL,
                    modified REAL NOT NULL,
                    content BLOB NOT NULL,
                    PRIMARY KEY (document_id, revision)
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

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _kind_filter(kind):
        extensions = KINDS.get(kind, ())
        return f"WHERE extension IN ({','.join('?' for _ in extensions)}) " if extensions else "", extensions

    def list(self, offset=0, kind="", sort="newest"):
        offset = integer(offset, "offset")
        kind_filter, extensions = self._kind_filter(kind)
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT {FIELDS} FROM documents {kind_filter}"
                f"ORDER BY {SORTS.get(sort, SORTS['newest'])}, id LIMIT 31 OFFSET ?",
                (*extensions, offset),
            ).fetchall()
        return {
            "documents": [document_info(row) for row in rows[:30]],
            "next": offset + 30 if len(rows) > 30 else None,
            "max_bytes": self.max_bytes,
        }

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:45 +08:00 harness:Claude
    def search(self, query, offset=0, kind="", limit=30):
        query = text_value(query, "search text", 350)
        offset = integer(offset, "offset")
        kind_filter, extensions = self._kind_filter(kind)
        with closing(self.connect()) as connection:
            unindexed = search.update_index(connection, self.max_bytes)
            rows = {row["id"]: row for row in connection.execute(
                f"SELECT {FIELDS} FROM documents {kind_filter}", extensions,
            )}
            ranked = search.find(connection, query, {document_id: row["name"] for document_id, row in rows.items()})
        result = {
            "documents": [
                {**document_info(rows[document_id]), "hits": hits,
                 "location_name": formats.LOCATIONS.get(rows[document_id]["extension"], "line")}
                for document_id, hits in ranked[offset:offset + limit]
            ],
            "next": offset + limit if len(ranked) > offset + limit else None,
            "max_bytes": self.max_bytes,
        }
        if unindexed:
            result["unindexed"] = unindexed
        return result

    def _validate_file(self, extension, content):
        if len(content) > self.max_bytes:
            limit_mb = max(1, round(self.max_bytes / (1024 * 1024)))
            raise DocumentError(f"Documents can be up to {limit_mb} MiB.")
        if extension == "xlsx":
            office.open_xlsx(content, max_bytes=self.max_bytes, read_only=True).close()
        elif extension == "pptx":
            office.open_pptx(content, max_bytes=self.max_bytes)
        else:
            formats.validate_content(extension, content, max_bytes=self.max_bytes)

    def _resolve_image(self, document_id):
        return self._resolve_document(document_id, expected_extension="png", limit_bytes=16 * 1024 * 1024)

    def _resolve_document(self, document_id, expected_extension=None, limit_bytes=None):
        if not isinstance(document_id, str) or not re.fullmatch(r"[a-f0-9]{32}", document_id):
            return None
        cap = limit_bytes or self.max_bytes
        with closing(self.connect()) as connection:
            if expected_extension:
                row = connection.execute(
                    "SELECT content FROM documents WHERE id = ? AND extension = ? LIMIT 1",
                    (document_id, expected_extension),
                ).fetchone()
            else:
                row = connection.execute(
                    "SELECT content FROM documents WHERE id = ? LIMIT 1", (document_id,)
                ).fetchone()
        if row is None or len(row["content"]) > cap:
            return None
        return bytes(row["content"])

    def _audit_output(self, extension, content):
        try:
            if extension == "xlsx":
                return office.audit_xlsx(content, max_bytes=self.max_bytes)
            if extension == "pptx":
                return office.audit_pptx(content, max_bytes=self.max_bytes)
        except DocumentError:
            return []
        return []

    def add(self, raw_name, content, publish=False):
        name, extension = filename(raw_name)
        self._validate_file(extension, content)
        digest = hashlib.sha256(content).hexdigest()
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            duplicate = connection.execute(
                "SELECT id FROM documents WHERE name = ? AND digest = ? LIMIT 1", (name, digest)
            ).fetchone()
            if duplicate:
                return self.finish_write(connection, duplicate["id"], publish)
            document_id = uuid4().hex
            connection.execute(
                "INSERT INTO documents (id, name, extension, revision, modified, digest, content) "
                "VALUES (?, ?, ?, 1, ?, ?, ?)", (document_id, name, extension, time.time(), digest, content),
            )
            return self.finish_write(connection, document_id, publish)

    def create(self, name, text, publish=False):
        name, extension = filename(name)
        text = text_value(text, "document text", 120000)
        if extension == "xlsx":
            content = office.create_xlsx(text)
        elif extension == "pptx":
            content = office.create_pptx(text, image_resolver=self._resolve_image)
        else:
            content = formats.create_content(extension, text, image_resolver=self._resolve_image)
        info = self.add(name, content, publish)
        warnings = self._audit_output(extension, content)
        if warnings:
            info["warnings"] = warnings
        return info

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
            connection.execute(
                "INSERT OR IGNORE INTO published_documents (document_id, revision, modified, content) "
                "SELECT id, revision, modified, content FROM documents WHERE id = ?", (document_id,),
            )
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
            "SELECT revision FROM document_revisions WHERE document_id = ? ORDER BY revision DESC LIMIT ?)",
            (document_id, document_id, MAX_REVISIONS_PER_DOC),
        )

    def lookup(self, connection, document_id, original=False, published_revision=0):
        if not isinstance(document_id, str) or not re.fullmatch(r"[a-f0-9]{32}", document_id):
            raise DocumentError("Use a document ID from the library.")
        if published_revision:
            row = connection.execute(
                "SELECT doc.id, doc.name, doc.extension, saved.revision, saved.modified, "
                "length(saved.content) AS size, saved.content AS payload, doc.revision AS latest_revision "
                "FROM published_documents AS saved JOIN documents AS doc ON doc.id = saved.document_id "
                "WHERE doc.id = ? AND saved.revision = ?", (document_id, published_revision),
            ).fetchone()
        else:
            blob = "coalesce(original, content)" if original else "content"
            row = connection.execute(
                f"SELECT {FIELDS}, {blob} AS payload FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
        if row is None:
            raise DocumentError("This saved revision is unavailable." if published_revision else "Document not found.")
        return row

    def _office_pdf_preview(self, extension, content):
        if extension not in formats.OFFICE_PDF_FORMATS or not formats.libreoffice_executable():
            return None
        digest = hashlib.sha256(content).hexdigest()
        with closing(self.connect()) as connection:
            cached = connection.execute("SELECT pdf FROM preview_cache WHERE digest = ?", (digest,)).fetchone()
            if cached:
                return cached["pdf"]
        pdf_bytes = formats.office_to_pdf(content, f".{extension}")
        if not pdf_bytes:
            return None
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT OR REPLACE INTO preview_cache (digest, modified, pdf) VALUES (?, ?, ?)",
                (digest, time.time(), pdf_bytes),
            )
            connection.execute(
                "DELETE FROM preview_cache WHERE digest NOT IN ("
                "SELECT digest FROM preview_cache ORDER BY modified DESC LIMIT 64)"
            )
        return pdf_bytes

    def read(self, document_id, start=1, limit=4, query="", offset=0, rich=False, published_revision=0, tables=False,
             ocr=True):
        start = integer(start, "page, paragraph or line", minimum=1)
        limit = integer(limit, "result limit", minimum=1)
        offset = integer(offset, "text offset")
        query = text_value(query, "search text", 350)
        saved = integer(published_revision, "saved revision")
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id, published_revision=saved)
        extension = row["extension"]
        if query:
            max_limit = 30
        elif rich and extension in formats.TEXT_FORMATS:
            max_limit = MAX_TEXT_LINES
        elif rich or extension in {"docx", "pptx"}:
            max_limit = 24
        else:
            max_limit = 12
        limit = min(limit, max_limit)
        if rich and extension == "pdf" and not query:
            limit = 1
        if extension == "xlsx":
            preview = office.read_xlsx(row["payload"], start, limit, query, offset, rich, max_bytes=self.max_bytes)
        elif extension == "pptx":
            preview = office.read_pptx(row["payload"], start, limit, query, offset, rich, max_bytes=self.max_bytes)
        else:
            preview = formats.read_document(extension, row["payload"], start, limit, query, offset, rich,
                                            max_bytes=self.max_bytes, tables=bool(tables), ocr=bool(ocr))
        if rich and not query and extension in formats.OFFICE_PDF_FORMATS:
            pdf_bytes = self._office_pdf_preview(extension, row["payload"])
            if pdf_bytes:
                outline_arg = preview.get("outline") if extension == "docx" else None
                pdf_meta = formats.pdf_page_metadata(pdf_bytes, outline_arg)
                preview["pdf_pages"] = pdf_meta["count"]
                preview["pdf_page_ratios"] = pdf_meta["ratios"]
                if extension == "docx" and pdf_meta["outline"] and start == 1:
                    preview["outline"] = pdf_meta["outline"]
        info = document_info(row)
        if saved:
            info.update(published_revision=saved, latest_revision=row["latest_revision"])
            info["link"] += f"/{saved}"
        return {**info, **preview}

    def source(self, document_id):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
        if row["extension"] not in formats.TEXT_FORMATS:
            raise DocumentError("Direct source editing is only available for text, Markdown, CSV and TSV files.")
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

    def preview_page(self, document_id, page, revision, published_revision=0):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id, published_revision=integer(published_revision, "saved revision"))
        self.check_revision(row, revision)
        if row["extension"] == "pdf":
            return formats.render_pdf(row["payload"], integer(page, "page", minimum=1))
        if row["extension"] in formats.OFFICE_PDF_FORMATS:
            pdf_bytes = self._office_pdf_preview(row["extension"], row["payload"])
            if pdf_bytes:
                return formats.render_pdf(pdf_bytes, integer(page, "page", minimum=1))
        raise DocumentError("Page rendering is unavailable for this document.")

    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:30 +08:00 harness:Antigravity
    def inspect_pdf(self, document_id):
        with closing(self.connect()) as connection:
            row = self.lookup(connection, document_id)
        if row["extension"] != "pdf":
            return None
        return formats.inspect_pdf_pages(row["payload"])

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

        if extension == "png":
            jpeg_bytes, width, height = formats.render_image_vision(row["payload"], max_side=max_side, quality=quality)
            data_url = "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes).decode("ascii")
            return {
                **info,
                "total_pages": 1,
                "viewed_pages": [{"page": 1, "width": width, "height": height, "kb": round(len(jpeg_bytes) / 1024, 1)}],
                "detail": level,
                "next": None,
                "_images": [data_url],
            }

        if extension == "pdf":
            pdf_bytes = row["payload"]
        elif extension in formats.OFFICE_PDF_FORMATS:
            pdf_bytes = self._office_pdf_preview(extension, row["payload"])
            if not pdf_bytes:
                raise DocumentError(f"Visual rendering of .{extension} requires LibreOffice on the host.")
        else:
            raise DocumentError("Visual page viewing supports PDF, DOCX, PPTX, XLSX and PNG documents.")

        total, rendered, next_page = formats.render_pdf_vision_pages(
            pdf_bytes, start=start, limit=limit, max_side=max_side, quality=quality
        )
        return {
            **info,
            "total_pages": total,
            "viewed_pages": [
                {"page": item["page"], "width": item["width"], "height": item["height"], "kb": round(len(item["bytes"]) / 1024, 1)}
                for item in rendered
            ],
            "detail": level,
            "next": next_page,
            "_images": [
                "data:image/jpeg;base64," + base64.b64encode(item["bytes"]).decode("ascii")
                for item in rendered
            ],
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
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self.lookup(connection, document_id)
            self.check_revision(row, revision)
            if row["extension"] == "xlsx":
                content = office.edit_xlsx(row["payload"], action, location, find, text, max_bytes=self.max_bytes)
            elif row["extension"] == "pptx":
                content = office.edit_pptx(row["payload"], action, location, find, text,
                                           max_bytes=self.max_bytes, image_resolver=self._resolve_image)
            elif row["extension"] == "png":
                raise DocumentError("Generate a new chart instead of editing a PNG image directly.")
            else:
                content = formats.edit_content(row["extension"], row["payload"], action, location, find, text,
                                               max_bytes=self.max_bytes, image_resolver=self._resolve_image,
                                               doc_resolver=self._resolve_document)
            if len(content) > self.max_bytes:
                limit_mb = max(1, round(self.max_bytes / (1024 * 1024)))
                raise DocumentError(f"The edited file exceeds the {limit_mb} MiB limit.")
            self._snapshot_previous(connection, document_id)
            changed = connection.execute(
                "UPDATE documents SET original = coalesce(original, content), content = ?, digest = ?, "
                "revision = revision + 1, modified = ? WHERE id = ? AND revision = ?",
                (content, hashlib.sha256(content).hexdigest(), time.time(), document_id, row["revision"]),
            )
            if changed.rowcount != 1:
                raise DocumentError("The document has changed. Open the latest revision before editing.")
            info = self.finish_write(connection, document_id, publish)
            warnings = self._audit_output(row["extension"], content)
            if warnings:
                info["warnings"] = warnings
            return info

    def rename(self, document_id, revision, raw_name):
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self.lookup(connection, document_id)
            self.check_revision(row, revision)
            candidate = str(raw_name or "").strip()
            if candidate and "." not in Path(candidate).name:
                candidate = f"{candidate}.{row['extension']}"
            new_name, new_ext = filename(candidate)
            if new_ext != row["extension"]:
                raise DocumentError(f"Keep the .{row['extension']} file extension when renaming.")
            connection.execute(
                "UPDATE documents SET name = ?, modified = ? WHERE id = ? AND revision = ?",
                (new_name, time.time(), document_id, row["revision"]),
            )
            return self.finish_write(connection, document_id, publish=False)

    def restore(self, document_id, revision, target_revision=0):
        target = integer(target_revision, "target revision", minimum=0)
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self.lookup(connection, document_id)
            self.check_revision(row, revision)
            if target == 0:
                source_row = connection.execute(
                    "SELECT original AS payload FROM documents WHERE id = ? AND original IS NOT NULL", (document_id,)
                ).fetchone()
                if source_row is None:
                    raise DocumentError("No original version is available to restore.")
                restored_blob = source_row["payload"]
            else:
                source_row = connection.execute(
                    "SELECT content AS payload FROM document_revisions WHERE document_id = ? AND revision = ?",
                    (document_id, target),
                ).fetchone()
                if source_row is None:
                    raise DocumentError(f"Revision {target} is no longer stored.")
                restored_blob = source_row["payload"]
            self._snapshot_previous(connection, document_id)
            connection.execute(
                "UPDATE documents SET content = ?, digest = ?, revision = revision + 1, modified = ? "
                "WHERE id = ? AND revision = ?",
                (restored_blob, hashlib.sha256(restored_blob).hexdigest(), time.time(), document_id, row["revision"]),
            )
            return self.finish_write(connection, document_id, publish=False)

    def remove(self, document_id, revision):
        with closing(self.connect()) as connection, connection:
            row = self.lookup(connection, document_id)
            self.check_revision(row, revision)
            if connection.execute("DELETE FROM documents WHERE id = ? AND revision = ?",
                                  (document_id, row["revision"])).rowcount != 1:
                raise DocumentError("The document has changed. Reload before removing it.")
        return {"id": document_id}

    @staticmethod
    def _clean_batch_ids(raw_ids):
        if not isinstance(raw_ids, list) or not raw_ids:
            raise DocumentError("Select at least one document.")
        cleaned = []
        seen = set()
        for item in raw_ids[:100]:
            doc_id = str(item or "").strip()
            if re.fullmatch(r"[a-f0-9]{32}", doc_id) and doc_id not in seen:
                seen.add(doc_id)
                cleaned.append(doc_id)
        if not cleaned:
            raise DocumentError("Select valid documents from the library.")
        return cleaned

    def remove_batch(self, document_ids):
        ids = self._clean_batch_ids(document_ids)
        placeholders = ",".join("?" for _ in ids)
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            rows = connection.execute(f"SELECT id FROM documents WHERE id IN ({placeholders})", ids).fetchall()
            existing = [row["id"] for row in rows]
            if not existing:
                raise DocumentError("Selected documents were not found.")
            del_placeholders = ",".join("?" for _ in existing)
            connection.execute(f"DELETE FROM documents WHERE id IN ({del_placeholders})", existing)
        return {"removed": existing, "count": len(existing)}

    def download_batch(self, document_ids):
        ids = self._clean_batch_ids(document_ids)
        placeholders = ",".join("?" for _ in ids)
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT id, name, extension, content FROM documents WHERE id IN ({placeholders}) ORDER BY name ASC",
                ids,
            ).fetchall()
        if not rows:
            raise DocumentError("Selected documents were not found.")
        if len(rows) == 1:
            row = rows[0]
            return row["name"], formats.MIME_TYPES[row["extension"]], bytes(row["content"])
        total_bytes = sum(len(row["content"]) for row in rows)
        if total_bytes > 128 * 1024 * 1024:
            raise DocumentError("Selected documents exceed the 128 MiB batch download limit.")
        buffer = io.BytesIO()
        used_names = {}
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for row in rows:
                safe_name = Path(row["name"]).name
                key = safe_name.lower()
                if key in used_names:
                    used_names[key] += 1
                    stem = Path(safe_name).stem
                    suffix = Path(safe_name).suffix
                    arc_name = f"{stem} ({used_names[key]}){suffix}"
                else:
                    used_names[key] = 1
                    arc_name = safe_name
                archive.writestr(arc_name, bytes(row["content"]))
        return "documents-bundle.zip", "application/zip", buffer.getvalue()
