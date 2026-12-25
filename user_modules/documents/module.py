# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-26 11:34 +08:00 harness:Antigravity
"""Open, search, create and edit PDF, Word and text files from a private document library."""

import asyncio
import base64
import inspect
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from importlib import reload
from pathlib import PurePosixPath
from urllib.parse import quote

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import charts, convert, formats, formulas, library, office, scans, search

# parts that take code from others go after them
for part in (formats, formulas, charts, convert, office, scans, search, library):
    reload(part)

DocumentError = formats.DocumentError
WORKERS = 4
# pictures and code attached to a chat go straight to the model instead
CHAT_FORMATS = {"pdf", "docx", "xlsx", "pptx", "txt", "md", "markdown", "csv", "tsv", "epub", "mobi", "fb2", "xps"}

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:05 +08:00 harness:Claude
def page_route(name, method="GET"):
    """An admin-only address for the page. The handler gets what was sent as one dict; a DocumentError becomes the answer."""
    def register(handler):
        @webui.route(name, method=method, admin_only=True)
        async def answer(self, body=None, query=None):
            try:
                result = handler(self, {**(query or {}), **(body or {})})
                if inspect.isawaitable(result):
                    result = await result
                return result if isinstance(result, Response) else self.result(result)
            except DocumentError as error:
                return self.result(str(error), success=False)
        return answer
    return register


def file_response(content, media_type, name=""):
    headers = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
    if name:
        headers["Content-Disposition"] = "attachment; filename*=utf-8''" + quote(name, safe="")
    return Response(content, media_type=media_type, headers=headers)


def page_numbers(pages):
    return ", ".join(map(str, pages[:15])) + ("..." if len(pages) > 15 else "")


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

    async def on_ready(self):
        # the original OpenLumara cannot hand the model pictures from a tool
        if not hasattr(core.chat.Chat, "set_ephemeral_tool_images") and "view" not in self.disabled_tools:
            self.disabled_tools.append("view")
        megabytes = max(1, min(256, int(self.config.get("max_file_size_mb") or 32)))
        self.library = await asyncio.to_thread(library.Library, core.get_data_path("documents"), megabytes << 20)
        self.library.indexer.read_scans = bool(self.config.get("read_scanned_pages"))
        self.library.indexer.start()
        self.library.indexer.wake()
        self._worker = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="documents")

    async def on_shutdown(self):
        self.library.indexer.stop()
        await asyncio.to_thread(self._worker.shutdown, cancel_futures=True)

    async def _run(self, operation, *args, **kwargs):
        return await asyncio.get_running_loop().run_in_executor(self._worker, partial(operation, *args, **kwargs))

    async def _result(self, operation, *args, **kwargs):
        try:
            return self.result(await self._run(operation, *args, **kwargs))
        except DocumentError as error:
            return self.result(str(error), success=False)

    @property
    def _in_webui(self):
        return bool(self.channel) and self.channel.name == "webui"

    async def _save_tool_output(self, operation, *args):
        return await self._result(operation, *args, publish=self._in_webui)

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:30 +08:00 harness:Claude
    def _cite(self, link, place="page"):
        return f"cite each point: [{place} N]({link}/pN '4-8 exact words from there'), N = location"

    async def _with_cite(self, operation, *args, **kwargs):
        """Tell the model how to link its answer to the passage. Only the WebUI can open these links."""
        answer = await self._result(operation, *args, **kwargs)
        found = answer["content"]
        if not self._in_webui or not isinstance(found, dict):
            return answer
        if found.get("documents"):
            found["cite"] = self._cite("link")
        elif "id" in found:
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
        """Edit document at current revision. Any: set_folder (text=folder name). Common: replace, replace_all, append, insert_after, delete, rewrite. PDF: note, rotate, redact, fill_form, reorder, merge. DOCX: track_replace, comment, set_cell. XLSX: set_cells, format_cells, add_chart, insert_rows, add_sheet, delete_sheet. PPTX: note, replace_slide, move."""
        if action == "set_folder":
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
        try:
            saved = await self._run(self.library.upload, filename, file_data)
            preview = await self._run(self.library.read, saved["id"], limit=4, ocr=False)
            scanned, illustrated = await self._run(self.library.inspect_pdf, saved["id"])
        except DocumentError as error:
            return {"type": "text", "text": f"Document upload failed: {error}"}
        lines = [
            f"OpenLumara document {saved['id']} | {saved['name']}",
            f"Rev: {saved['revision']} | {preview['total']} {preview['location_name']}(s) | Link: {saved['link']}",
        ]
        if preview.get("outline"):
            lines.append("Outline: " + " | ".join(f"{item['location']}:{item['title']}" for item in preview["outline"][:12]))
        if scanned:
            lines.append(f"Visual/scanned pages (no selectable text): {page_numbers(scanned)}"
                         " — documents_read reads their words, documents_view shows them.")
        if illustrated:
            lines.append(f"Pages with images/figures: {page_numbers(illustrated)}")
        excerpt = "\n".join(unit["text"] for unit in preview["units"]).strip()[:2400]
        lines += [
            "Use documents_read (tables=true for PDF tables), documents_view (vision for scans/diagrams/charts), or analyst_run(document_ids=...) for bulk extraction/export. Load tools via tools_load if needed.",
            self._cite("#documents/" + saved["id"][:8], preview["location_name"]),
            "Document excerpt:",
            excerpt or "[No selectable text in this excerpt.]",
        ]
        return {"type": "text", "text": "\n".join(lines)}

    @page_route("list")
    def _route_list(self, sent):
        term, offset, kind, folder = sent.get("query", ""), sent.get("offset", 0), sent.get("kind", ""), sent.get("folder", "")
        if term.strip():
            return self._run(self.library.search, term, offset, kind, folder)
        return self._run(self.library.list, offset, kind, sent.get("sort", "newest"), folder)

    @page_route("move", "POST")
    def _route_move(self, sent):
        return self._run(self.library.move, sent.get("ids"), sent.get("folder"))

    @page_route("rename_folder", "POST")
    def _route_rename_folder(self, sent):
        return self._run(self.library.rename_folder, sent.get("folder"), sent.get("name"))

    @page_route("open")
    def _route_open(self, sent):
        return self._run(self.library.read, sent.get("id"), sent.get("start", 1), sent.get("limit", 120), sent.get("query", ""),
                         rich=True, published_revision=sent.get("published_revision", 0), in_pages=sent.get("in_pages") == "1")

    @page_route("layer")
    def _route_layer(self, sent):
        return self._run(self.library.page_layer, sent.get("id"), sent.get("page"), sent.get("revision"),
                         sent.get("published_revision", 0))

    @page_route("passages", "POST")
    def _route_passages(self, sent):
        return self._run(self.library.passages, sent.get("passages"), sent.get("in_pages") is True)

    @page_route("source")
    def _route_source(self, sent):
        return self._run(self.library.source, sent.get("id"))

    @page_route("revisions")
    def _route_revisions(self, sent):
        return self._run(self.library.revisions, sent.get("id"))

    def _save_upload(self, name, encoded, folder):
        try:
            content = base64.b64decode(encoded, validate=True)
        except (TypeError, ValueError) as error:
            raise DocumentError("The upload could not be decoded.") from error
        return self.library.upload(name, content, folder)

    @page_route("upload", "POST")
    def _route_upload(self, sent):
        return self._run(self._save_upload, sent.get("name"), sent.get("content"), sent.get("folder", ""))

    @page_route("create", "POST")
    def _route_create(self, sent):
        return self._run(self.library.create, sent.get("name"), sent.get("text", ""), folder=sent.get("folder", ""))

    @page_route("edit", "POST")
    def _route_edit(self, sent):
        return self._run(self.library.edit, sent.get("id"), sent.get("revision"), sent.get("action"),
                         sent.get("location", 0), sent.get("find", ""), sent.get("text", ""))

    @page_route("rename", "POST")
    def _route_rename(self, sent):
        return self._run(self.library.rename, sent.get("id"), sent.get("revision"), sent.get("name"))

    @page_route("restore", "POST")
    def _route_restore(self, sent):
        return self._run(self.library.restore, sent.get("id"), sent.get("revision"), sent.get("target_revision", 0))

    @page_route("remove", "POST")
    def _route_remove(self, sent):
        return self._run(self.library.remove, sent.get("id"), sent.get("revision"))

    @page_route("remove_batch", "POST")
    def _route_remove_batch(self, sent):
        return self._run(self.library.remove_batch, sent.get("ids"))

    @page_route("download_batch", "POST")
    async def _route_download_batch(self, sent):
        name, media_type, content = await self._run(self.library.download_batch, sent.get("ids"))
        return file_response(content, media_type, name)

    @page_route("preview")
    async def _route_preview(self, sent):
        image = await self._run(self.library.preview_page, sent.get("id"), sent.get("page"), sent.get("revision"),
                                sent.get("published_revision", 0), sharp=sent.get("sharp") == "1")
        return file_response(image, "image/png")

    @page_route("download")
    async def _route_download(self, sent):
        name, media_type, content = await self._run(self.library.download, sent.get("id"), sent.get("original") == "1",
                                                    sent.get("published_revision", 0), revision=sent.get("revision"))
        return file_response(content, media_type, name)
