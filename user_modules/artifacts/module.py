# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 10:57 +08:00 harness:Antigravity
"""Create, preview, iterate and version live HTML, SVG, Mermaid, Markdown and Code artifacts."""

import asyncio
from importlib import reload
from urllib.parse import quote

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import store

reload(store)
ArtifactError = store.ArtifactError

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:05 +08:00 harness:Claude
def page_route(name, method="GET"):
    """An admin-only address for the page. The handler gets what was sent as one dict; an ArtifactError becomes the answer."""
    def register(handler):
        @webui.route(name, method=method, admin_only=True)
        async def answer(self, body=None, query=None):
            try:
                result = await handler(self, {**(query or {}), **(body or {})})
                return result if isinstance(result, Response) else self.result(result)
            except ArtifactError as error:
                return self.result(str(error), success=False)
        return answer
    return register


class Artifacts(core.module.Module):
    """Render live interactive HTML, SVG, Mermaid diagrams, Markdown and Code artifacts."""

    category = "utilities"
    settings = {
        "max_size_kb": {
            "default": 512,
            "description": "Maximum artifact source size in KiB (64–4096).",
        },
    }

    async def on_ready(self):
        kilobytes = max(64, min(4096, int(self.config.get("max_size_kb") or 512)))
        self.store = await asyncio.to_thread(store.ArtifactStore, core.get_data_path("artifacts"), kilobytes * 1024)

    async def _result(self, operation, *args, **kwargs):
        try:
            return self.result(await asyncio.to_thread(operation, *args, **kwargs))
        except ArtifactError as error:
            return self.result(str(error), success=False)

    @property
    def _in_webui(self):
        return bool(self.channel) and self.channel.name == "webui"

    async def on_system_prompt(self):
        return (
            "```mermaid fences draw inline in chat. "
            "artifacts: lightweight preview cards ONLY for diagrams to keep or revise (svg, mermaid), markdown docs, or tiny (<60 lines) static sketches. "
            "HTML previews have no internet. Only these load, via usual CDN tag or import: Chart.js, Three.js (+OrbitControls, bloom), D3, Tailwind, Mermaid. "
            "Do NOT write apps, games, Three.js/WebGL/Canvas scenes, or non-trivial HTML/code directly in artifacts_create — build & verify them with pi_coder_run first."
        )

    @core.module.tool
    async def list(self, query: str = "", kind: str = "", offset: int = 0):
        """List saved artifacts by title or kind (html, svg, mermaid, markdown, code)."""
        return await self._result(self.store.list, query, kind, offset)

    @core.module.tool
    async def read(self, artifact_id: str, published_revision: int = 0):
        """Read full source and metadata of artifact by ID."""
        return await self._result(self.store.get, artifact_id, published_revision)

    @core.module.tool
    async def create(self, title: str, kind: str, content: str, language: str = ""):
        """Create live artifact and post interactive chat card. kind: html, svg, mermaid, markdown, code."""
        return await self._result(self.store.create, title, kind, content, language, publish=self._in_webui)

    @core.module.tool
    async def update(self, artifact_id: str, revision: int, content: str = "",
                     find: str = "", replace: str = "", title: str = ""):
        """Update artifact at current revision (full content or surgical find+replace) and post updated chat card."""
        return await self._result(
            self.store.update, artifact_id, revision, content, find, replace, title, publish=self._in_webui)

    @page_route("list")
    def _list(self, sent):
        return asyncio.to_thread(self.store.list, sent.get("query"), offset=sent.get("offset", 0))

    @page_route("open")
    def _open(self, sent):
        return asyncio.to_thread(self.store.get, sent.get("id"), sent.get("published_revision", 0))

    @page_route("revisions")
    def _revisions(self, sent):
        return asyncio.to_thread(self.store.revisions, sent.get("id"))

    @page_route("update", method="POST")
    def _update(self, sent):
        return asyncio.to_thread(self.store.update, sent.get("id"), sent.get("revision"), sent.get("content"))

    @page_route("rename", method="POST")
    def _rename(self, sent):
        return asyncio.to_thread(self.store.rename, sent.get("id"), sent.get("revision"), sent.get("title"))

    @page_route("restore", method="POST")
    def _restore(self, sent):
        return asyncio.to_thread(self.store.restore, sent.get("id"), sent.get("revision"), sent.get("target_revision"))

    @page_route("remove", method="POST")
    def _remove(self, sent):
        return asyncio.to_thread(self.store.remove, sent.get("id"), sent.get("revision"))

    @page_route("download")
    async def _download(self, sent):
        name, media_type, content = await asyncio.to_thread(
            self.store.download, sent.get("id"), sent.get("published_revision", 0))
        return Response(content, media_type=media_type, headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=utf-8''" + quote(name, safe=""),
        })
