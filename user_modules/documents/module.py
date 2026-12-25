# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-26 11:34 +08:00 harness:Antigravity
"""Open, search, create and edit PDF, Word and text files from a private document library."""

import asyncio
import base64
from binascii import Error as Base64Error
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from importlib import reload
from pathlib import PurePosixPath
from urllib.parse import quote

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import charts, convert, formats, library, office, scans, search

formats = reload(formats)
charts = reload(charts)
convert = reload(convert)
office = reload(office)
scans = reload(scans)
search = reload(search)
library = reload(library)

DEFAULT_MAX_MB = getattr(formats, "DEFAULT_MAX_MB", 32)
DEFAULT_MAX_BYTES = DEFAULT_MAX_MB * 1024 * 1024
WORKERS = 4
# pictures and code attached to a chat go straight to the model instead
CHAT_FORMATS = {"pdf", "docx", "xlsx", "pptx", "txt", "md", "markdown", "csv", "tsv", "epub", "mobi", "fb2", "xps"}

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


def decode_upload(value, max_bytes=DEFAULT_MAX_BYTES):
    limit_mb = max(1, round(max_bytes / (1024 * 1024)))
    if not isinstance(value, str) or len(value) > 4 * ((max_bytes + 2) // 3):
        raise formats.DocumentError(f"Upload a document up to {limit_mb} MiB.")
    try:
        return base64.b64decode(value, validate=True)
    except (Base64Error, ValueError) as error:
        raise formats.DocumentError("The upload could not be decoded.") from error


class Documents(core.module.Module):
    """Read, render, edit and generate documents from a library or chat."""

    category = "utilities"
    dependencies = [
        "python-docx==1.2.0",
        "PyMuPDF==1.28.2",
        "openpyxl>=3.1.5",
        "python-pptx>=1.0.2",
        "matplotlib>=3.9.0",
    ]
    settings = {
        "max_file_size_mb": {
            "default": 32,
            "description": "Maximum document upload and save size in MiB (1–256).",
        },
        "read_scanned_pages": {
            "default": True,
            "description": "Read the words in scanned pages and pictures in the background, so search finds them. Needs Tesseract on the server.",
        },
    }

    def _max_bytes(self):
        try:
            configured = int(self.config.get("max_file_size_mb") or DEFAULT_MAX_MB)
        except (TypeError, ValueError):
            configured = DEFAULT_MAX_MB
        return max(1, min(256, configured)) * 1024 * 1024

    async def on_ready(self):
        # the original OpenLumara cannot hand the model pictures from a tool
        if not hasattr(core.chat.Chat, "set_ephemeral_tool_images") and "view" not in self.disabled_tools:
            self.disabled_tools.append("view")
        max_bytes = self._max_bytes()
        if getattr(self, "_worker", None):
            if getattr(self, "library", None):
                self.library.max_bytes = max_bytes
                self._start_reader()
            return
        self._worker = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="documents")
        try:
            self.library = await self._run(library.Library, core.get_data_path("documents"), max_bytes)
        except BaseException:
            await self.on_shutdown()
            raise
        self._start_reader()

    def _start_reader(self):
        reader = self.library.indexer
        reader.read_scans = bool(self.config.get("read_scanned_pages", True))
        if not reader.is_alive():
            reader.start()
        reader.wake()

    async def on_shutdown(self):
        worker = getattr(self, "_worker", None)
        self._worker = None
        if getattr(self, "library", None):
            self.library.indexer.stop()
        if worker:
            await asyncio.to_thread(worker.shutdown, cancel_futures=True)

    async def _run(self, operation, *args, **kwargs):
        if not getattr(self, "_worker", None):
            raise formats.DocumentError("The Documents module is unavailable.")
        return await asyncio.get_running_loop().run_in_executor(
            self._worker, partial(operation, *args, **kwargs)
        )

    async def _result(self, operation, *args, **kwargs):
        try:
            return self.result(await self._run(operation, *args, **kwargs))
        except formats.DocumentError as error:
            return self.result(str(error), success=False)

    @property
    def _in_webui(self):
        return getattr(getattr(self, "channel", None), "name", None) == "webui"

    async def _save_tool_output(self, operation, *args):
        return await self._result(operation, *args, publish=self._in_webui)

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:30 +08:00 harness:Claude
    def _cite(self, link, place="page"):
        return f"cite each point: [{place} N]({link}/pN '4-8 exact words from there'), N = location"

    async def _with_cite(self, operation, *args, **kwargs):
        """Tell the model how to link its answer to the passage. Only the WebUI can open these links."""
        answer = await self._result(operation, *args, **kwargs)
        found = answer.get("content") if isinstance(answer, dict) and self._in_webui else None
        if isinstance(found, dict) and found.get("documents"):
            found["cite"] = self._cite("link")
        elif isinstance(found, dict) and "id" in found:
            found["cite"] = self._cite(f"#documents/{found['id'][:8]}", found.get("location_name", "page"))
        return answer

    async def on_system_prompt(self):
        view_hint = "" if "view" in self.disabled_tools else \
            "Visual/scanned pages, charts, diagrams or slide/layout QA: documents_view. "
        return (
            "documents: create/read/view/edit PDF, DOCX, XLSX, PPTX, TXT/MD/CSV, PNG charts. "
            "Use for office docs, slide decks, spreadsheets. "
            f"{view_hint}"
            "PDF/DOCX: Markdown+frontmatter. "
            "PPTX: Markdown(---) or JSON{theme:navy|midnight|forest|terracotta|editorial|minimal,slides:[{layout:title|section|content|two_column|metrics|quote,title,bullets,left,right,metrics,table,chart,image_id,notes}]}. "
            "XLSX: Markdown or JSON{sheets:[{name,rows,formats,merges,total_row,auto_filter,conditional_formats,chart,charts}]}. "
            "Inline PNG chart: documents_chart (![cap](doc:<id>))."
        )

    @core.module.tool
    async def list(self, query: str = "", offset: int = 0, folder: str = ""):
        """List saved documents. query searches names and contents, best first; hits give location for documents_read. Use next as next offset."""
        if query.strip():
            return await self._with_cite(self.library.search, query, offset, folder=folder, limit=8)
        return await self._result(self.library.list, offset, folder=folder)

    @core.module.tool
    async def read(self, document_id: str, start: int = 1, limit: int = 12, query: str = "", offset: int = 0,
                   published_revision: int = 0, tables: bool = False):
        """Read or search document by ID (pages/paragraphs/sheets/slides/lines). Set tables=true on PDFs for structured table extraction. Returns outline, PDF form_fields, DOCX tables on start=1."""
        return await self._with_cite(self.library.read, document_id, start, limit, query, offset,
                                     published_revision=published_revision, tables=tables)

    @core.module.tool
    async def view(self, document_id: str, start: int = 1, limit: int = 2, detail: str = "medium"):
        """Visually inspect rendered pages of PDF/DOCX/PPTX/XLSX or pictures with vision. Use for photos, scanned PDFs, diagrams, charts, P&IDs, or QAing created slides/docs. detail: low(896px), medium(1280px), high(1920px, max 2 pages)."""
        return await self._with_cite(self.library.view_pages, document_id, start, limit, detail)

    @core.module.tool
    async def create(self, name: str, text: str):
        """Create .pdf/.docx/.xlsx/.pptx/.txt/.md/.csv/.tsv and post chat card. Returns warnings on formula errors or dense slides."""
        return await self._save_tool_output(self.library.create, name, text)

    @core.module.tool
    async def edit(self, document_id: str, revision: int, action: str, location: int = 0,
                   find: str = "", text: str = ""):
        """Edit document at current revision. Any: move (text=folder name). Common: replace, replace_all, append, insert_after, delete, rewrite. PDF: note, rotate, redact, fill_form, reorder, merge. DOCX: track_replace, comment, set_cell. XLSX: set_cells, format_cells, add_chart, insert_rows, add_sheet, delete_sheet. PPTX: note, replace_slide, move."""
        if action == "move":
            return await self._result(self.library.move, [document_id], text)
        return await self._save_tool_output(self.library.edit, document_id, revision, action, location, find, text)

    @core.module.tool
    async def chart(self, title: str, chart_type: str = "bar", data: str = "",
                    x_label: str = "", y_label: str = "", name: str = ""):
        """Generate PNG graph displayed inline in chat and saved for embedding (embed_ref). chart_type: bar, hbar, stacked_bar, line, area, scatter, pie, donut, hist. data: JSON labels+values, labels+series, or x+y."""
        return await self._save_tool_output(self.library.create_chart, title, chart_type, data, x_label, y_label, name)

    async def on_upload(self, filename, file_data):
        extension = PurePosixPath(str(filename or "").replace("\\", "/")).suffix.lower().removeprefix(".")
        convertible = extension in convert.OFFICE and formats.libreoffice_executable()
        if extension not in CHAT_FORMATS and not convertible:
            return None
        self.library.max_bytes = self._max_bytes()
        try:
            saved = await self._run(self.library.upload, filename, file_data)
            preview = await self._run(self.library.read, saved["id"], limit=4, ocr=False)
            pdf_visuals = await self._run(self.library.inspect_pdf, saved["id"]) if saved["extension"] == "pdf" else None
        except formats.DocumentError as error:
            return {"type": "text", "text": f"Document upload failed: {error}"}
        excerpt = "\n".join(unit["text"] for unit in preview["units"]).strip()[:2400]
        outline_items = preview.get("outline") or []
        outline_line = (
            "Outline: " + " | ".join(f"{item['location']}:{item['title']}" for item in outline_items[:12]) + "\n"
            if outline_items else ""
        )
        visual_hints = []
        if pdf_visuals:
            scanned = pdf_visuals.get("scanned_pages") or []
            figures = pdf_visuals.get("figure_pages") or []
            if scanned:
                visual_hints.append(
                    "Visual/scanned pages (no selectable text): "
                    + ", ".join(str(p) for p in scanned[:15])
                    + ("..." if len(scanned) > 15 else "")
                    + " — documents_read reads their words, documents_view shows them."
                )
            if figures:
                visual_hints.append(
                    "Pages with images/figures: "
                    + ", ".join(str(p) for p in figures[:15])
                    + ("..." if len(figures) > 15 else "")
                )
        visual_line = ("\n".join(visual_hints) + "\n") if visual_hints else ""
        return {"type": "text", "text": (
            f"OpenLumara document {saved['id']} | {saved['name']}\n"
            f"Rev: {saved['revision']} | {preview['total']} {preview['location_name']}(s) | Link: {saved['link']}\n"
            f"{outline_line}"
            f"{visual_line}"
            "Use documents_read (tables=true for PDF tables), documents_view (vision for scans/diagrams/charts), or analyst_run(document_ids=...) for bulk extraction/export. Load tools via tools_load if needed.\n"
            f"{self._cite('#documents/' + saved['id'][:8], preview['location_name'])}\n"
            f"Document excerpt:\n{excerpt or '[No selectable text in this excerpt.]'}"
        )}

    @webui.route("list", admin_only=True)
    async def _route_list(self, body=None, query=None):
        query = query or {}
        self.library.max_bytes = self._max_bytes()
        term, offset, kind = query.get("query", ""), query.get("offset", 0), query.get("kind", "")
        folder = query.get("folder", "")
        if term.strip():
            return await self._result(self.library.search, term, offset, kind, folder)
        return await self._result(self.library.list, offset, kind, query.get("sort", "newest"), folder)

    @webui.route("move", method="POST", admin_only=True)
    async def _route_move(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.move, body.get("ids"), body.get("folder"))

    @webui.route("rename_folder", method="POST", admin_only=True)
    async def _route_rename_folder(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.rename_folder, body.get("folder"), body.get("name"))

    @webui.route("open", admin_only=True)
    async def _route_open(self, body=None, query=None):
        query = query or {}
        return await self._result(self.library.read, query.get("id"), query.get("start", 1),
                                  query.get("limit", 120), query.get("query", ""), query.get("offset", 0),
                                  rich=True, published_revision=query.get("published_revision", 0),
                                  in_pages=query.get("in_pages") == "1")

    @webui.route("layer", admin_only=True)
    async def _route_layer(self, body=None, query=None):
        query = query or {}
        return await self._result(self.library.page_layer, query.get("id"), query.get("page"),
                                  query.get("revision"), query.get("published_revision", 0))

    @webui.route("passages", method="POST", admin_only=True)
    async def _route_passages(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.passages, body.get("passages"), body.get("in_pages") is True)

    @webui.route("source", admin_only=True)
    async def _route_source(self, body=None, query=None):
        query = query or {}
        return await self._result(self.library.source, query.get("id"))

    @webui.route("revisions", admin_only=True)
    async def _route_revisions(self, body=None, query=None):
        query = query or {}
        return await self._result(self.library.revisions, query.get("id"))

    @webui.route("upload", method="POST", admin_only=True)
    async def _route_upload(self, body=None, query=None):
        if not isinstance(body, dict):
            return self.result("Choose a document to upload.", success=False)
        max_bytes = self._max_bytes()
        self.library.max_bytes = max_bytes
        try:
            content = await self._run(decode_upload, body.get("content"), max_bytes)
        except formats.DocumentError as error:
            return self.result(str(error), success=False)
        return await self._result(self.library.upload, body.get("name"), content, body.get("folder", ""))

    @webui.route("create", method="POST", admin_only=True)
    async def _route_create(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.create, body.get("name"), body.get("text", ""), folder=body.get("folder", ""))

    @webui.route("edit", method="POST", admin_only=True)
    async def _route_edit(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.edit, body.get("id"), body.get("revision"), body.get("action"),
                                  body.get("location", 0), body.get("find", ""), body.get("text", ""))

    @webui.route("rename", method="POST", admin_only=True)
    async def _route_rename(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.rename, body.get("id"), body.get("revision"), body.get("name"))

    @webui.route("restore", method="POST", admin_only=True)
    async def _route_restore(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.restore, body.get("id"), body.get("revision"),
                                  body.get("target_revision", 0))

    @webui.route("remove", method="POST", admin_only=True)
    async def _route_remove(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.remove, body.get("id"), body.get("revision"))

    @webui.route("remove_batch", method="POST", admin_only=True)
    async def _route_remove_batch(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.library.remove_batch, body.get("ids"))

    @webui.route("download_batch", method="POST", admin_only=True)
    async def _route_download_batch(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        try:
            name, media_type, content = await self._run(self.library.download_batch, body.get("ids"))
        except formats.DocumentError as error:
            return self.result(str(error), success=False)
        return Response(content, media_type=media_type, headers={
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=utf-8''" + quote(name, safe=""),
        })

    @webui.route("preview", admin_only=True)
    async def _route_preview(self, body=None, query=None):
        query = query or {}
        try:
            image = await self._run(self.library.preview_page, query.get("id"), query.get("page"),
                                    query.get("revision"), query.get("published_revision", 0),
                                    sharp=query.get("sharp") == "1")
        except formats.DocumentError as error:
            return self.result(str(error), success=False)
        return Response(image, media_type="image/png", headers={
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
        })

    @webui.route("download", admin_only=True)
    async def _route_download(self, body=None, query=None):
        query = query or {}
        try:
            name, media_type, content = await self._run(
                self.library.download, query.get("id"), query.get("original") == "1",
                query.get("published_revision", 0), revision=query.get("revision"),
            )
        except formats.DocumentError as error:
            return self.result(str(error), success=False)
        disposition = "inline" if query.get("inline") == "1" and media_type.startswith("image/") else "attachment"
        return Response(content, media_type=media_type, headers={
            "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f"{disposition}; filename*=utf-8''" + quote(name, safe=""),
        })
