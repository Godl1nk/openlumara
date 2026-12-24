# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 10:57 +08:00 harness:Antigravity
"""Create, preview, iterate and version live HTML, SVG, Mermaid, Markdown and Code artifacts."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from importlib import reload
from urllib.parse import quote

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import store

store = reload(store)

DEFAULT_MAX_KB = getattr(store, "DEFAULT_MAX_KB", 512)

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


class Artifacts(core.module.Module):
    """Render live interactive HTML, SVG, Mermaid diagrams, Markdown and Code artifacts."""

    category = "utilities"
    dependencies = []
    settings = {
        "max_size_kb": {
            "default": 512,
            "description": "Maximum artifact source size in KiB (64–4096).",
        },
    }

    def _max_bytes(self):
        try:
            configured = int(self.config.get("max_size_kb") or DEFAULT_MAX_KB)
        except (TypeError, ValueError):
            configured = DEFAULT_MAX_KB
        return max(64, min(4096, configured)) * 1024

    async def on_ready(self):
        max_bytes = self._max_bytes()
        if getattr(self, "_worker", None):
            if getattr(self, "store", None):
                self.store.max_bytes = max_bytes
            return
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="artifacts")
        try:
            self.store = await self._run(store.ArtifactStore, core.get_data_path("artifacts"), max_bytes)
        except BaseException:
            await self.on_shutdown()
            raise

    async def on_shutdown(self):
        worker = getattr(self, "_worker", None)
        self._worker = None
        if worker:
            await asyncio.to_thread(worker.shutdown, cancel_futures=True)

    async def _run(self, operation, *args, **kwargs):
        if not getattr(self, "_worker", None):
            raise store.ArtifactError("The Artifacts module is unavailable.")
        return await asyncio.get_running_loop().run_in_executor(
            self._worker, partial(operation, *args, **kwargs)
        )

    async def _result(self, operation, *args, **kwargs):
        try:
            return self.result(await self._run(operation, *args, **kwargs))
        except store.ArtifactError as error:
            return self.result(str(error), success=False)

    async def _save_tool_output(self, operation, *args, **kwargs):
        channel = getattr(self, "channel", None)
        kwargs["publish"] = getattr(channel, "name", None) == "webui"
        return await self._result(operation, *args, **kwargs)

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
        self.store.max_bytes = self._max_bytes()
        return await self._save_tool_output(self.store.create, title, kind, content, language=language)

    @core.module.tool
    async def update(self, artifact_id: str, revision: int, content: str = "",
                     find: str = "", replace: str = "", title: str = ""):
        """Update artifact at current revision (full content or surgical find+replace) and post updated chat card."""
        self.store.max_bytes = self._max_bytes()
        return await self._save_tool_output(
            self.store.update, artifact_id, revision, content=content, find=find, replace=replace, title=title
        )

    @webui.route("list", admin_only=True)
    async def _route_list(self, body=None, query=None):
        query = query or {}
        return await self._result(self.store.list, query.get("query", ""), query.get("kind", ""), query.get("offset", 0))

    @webui.route("open", admin_only=True)
    async def _route_open(self, body=None, query=None):
        query = query or {}
        return await self._result(self.store.get, query.get("id"), query.get("published_revision", 0))

    @webui.route("revisions", admin_only=True)
    async def _route_revisions(self, body=None, query=None):
        query = query or {}
        return await self._result(self.store.revisions, query.get("id"))

    @webui.route("create", method="POST", admin_only=True)
    async def _route_create(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        self.store.max_bytes = self._max_bytes()
        return await self._result(
            self.store.create, body.get("title"), body.get("kind"), body.get("content", ""),
            language=body.get("language", ""),
        )

    @webui.route("update", method="POST", admin_only=True)
    async def _route_update(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        self.store.max_bytes = self._max_bytes()
        return await self._result(
            self.store.update, body.get("id"), body.get("revision"),
            content=body.get("content", ""), find=body.get("find", ""),
            replace=body.get("replace", ""), title=body.get("title", ""),
        )

    @webui.route("rename", method="POST", admin_only=True)
    async def _route_rename(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.store.rename, body.get("id"), body.get("revision"), body.get("title"))

    @webui.route("restore", method="POST", admin_only=True)
    async def _route_restore(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(
            self.store.restore, body.get("id"), body.get("revision"), body.get("target_revision")
        )

    @webui.route("remove", method="POST", admin_only=True)
    async def _route_remove(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.store.remove, body.get("id"), body.get("revision"))

    @webui.route("download", admin_only=True)
    async def _route_download(self, body=None, query=None):
        query = query or {}
        try:
            name, media_type, content = await self._run(
                self.store.download, query.get("id"), query.get("published_revision", 0)
            )
        except store.ArtifactError as error:
            return self.result(str(error), success=False)
        return Response(content, media_type=media_type, headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=utf-8''" + quote(name, safe=""),
        })
