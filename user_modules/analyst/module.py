# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 11:30 +08:00 harness:Antigravity
"""Sandboxed Python data analysis, math, engineering and plotting runner."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from importlib import reload
from urllib.parse import quote

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import runner

runner = reload(runner)

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


class Analyst(core.module.Module):
    """Run sandboxed Python for math, statistics, data analysis and matplotlib plots without Docker."""

    category = "utilities"
    dependencies = ["numpy>=1.26.0"]
    settings = {
        "timeout_seconds": {
            "default": 15,
            "description": "Maximum execution time per Python run in seconds (3–60).",
        },
        "max_memory_mb": {
            "default": 1024,
            "description": "Maximum heap memory limit in MiB for sandboxed runs (256–4096).",
        },
    }

    def _sync_settings(self):
        if getattr(self, "runner", None):
            try:
                self.runner.timeout_sec = max(3, min(60, int(self.config.get("timeout_seconds") or 15)))
            except (TypeError, ValueError):
                self.runner.timeout_sec = 15
            try:
                self.runner.max_mem_mb = max(256, min(4096, int(self.config.get("max_memory_mb") or 1024)))
            except (TypeError, ValueError):
                self.runner.max_mem_mb = 1024

    async def on_ready(self):
        if getattr(self, "_worker", None):
            self._sync_settings()
            return
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="analyst")
        try:
            self.runner = await self._run(
                runner.AnalystRunner,
                core.get_data_path(""),
                timeout_sec=int(self.config.get("timeout_seconds") or 15),
                max_mem_mb=int(self.config.get("max_memory_mb") or 1024),
            )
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
            raise runner.AnalystError("The Analyst module is unavailable.")
        return await asyncio.get_running_loop().run_in_executor(
            self._worker, partial(operation, *args, **kwargs)
        )

    async def _result(self, operation, *args, **kwargs):
        self._sync_settings()
        try:
            return self.result(await self._run(operation, *args, **kwargs))
        except runner.AnalystError as error:
            return self.result(str(error), success=False)

    async def on_system_prompt(self):
        return (
            "analyst: offline Python sandbox (pymupdf, openpyxl, python-docx, python-pptx, numpy, matplotlib, csv; no subprocess/network). "
            "Pass document_ids to mount Documents in INPUT_DIR. "
            "For large PDF/table/data extraction or bulk spreadsheets, write output files (.xlsx/.csv/.pdf/.docx/.pptx) directly to OUTPUT_DIR (auto-shown in chat and saved to Documents) instead of printing large datasets to stdout."
        )

    @core.module.tool
    async def run(self, code: str, title: str = "", document_ids: str = ""):
        """Execute offline Python (pymupdf, openpyxl, docx, pptx, numpy, matplotlib; no subprocess/network). Optional comma-separated document_ids mount library files in INPUT_DIR. Save deliverable files to OUTPUT_DIR; matplotlib figures display inline."""
        channel = getattr(self, "channel", None)
        publish = getattr(channel, "name", None) == "webui"
        return await self._result(self.runner.run, code, title=title, document_ids=document_ids, publish=publish)

    @core.module.tool
    async def history(self, limit: int = 10):
        """List recent Analyst sandbox runs."""
        return await self._result(self.runner.history, limit)

    @core.module.tool
    async def read(self, run_id: str):
        """Read full code, stdout, stderr and plots of a previous Analyst run."""
        return await self._result(self.runner.get, run_id)

    @webui.route("history", admin_only=True)
    async def _route_history(self, body=None, query=None):
        query = query or {}
        return await self._result(self.runner.history, query.get("limit", 30))

    @webui.route("docs", admin_only=True)
    async def _route_docs(self, body=None, query=None):
        return await self._result(self.runner.list_available_documents)

    @webui.route("open", admin_only=True)
    async def _route_open(self, body=None, query=None):
        query = query or {}
        return await self._result(self.runner.get, query.get("id"))

    @webui.route("run", method="POST", admin_only=True)
    async def _route_run(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(
            self.runner.run,
            body.get("code", ""),
            title=body.get("title", ""),
            document_ids=body.get("document_ids", ""),
            publish=False,
        )

    @webui.route("remove", method="POST", admin_only=True)
    async def _route_remove(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.runner.remove, body.get("id"))

    @webui.route("plot", admin_only=True)
    async def _route_plot(self, body=None, query=None):
        query = query or {}
        try:
            name, content = await self._run(self.runner.plot, query.get("id"))
        except runner.AnalystError as error:
            return self.result(str(error), success=False)
        disposition = "attachment" if query.get("download") == "1" else "inline"
        return Response(content, media_type="image/png", headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f"{disposition}; filename*=utf-8''" + quote(name, safe=""),
        })

    @webui.route("file", admin_only=True)
    async def _route_file(self, body=None, query=None):
        query = query or {}
        try:
            name, media_type, content = await self._run(self.runner.output_file, query.get("id"))
        except runner.AnalystError as error:
            return self.result(str(error), success=False)
        return Response(content, media_type=media_type, headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=utf-8''" + quote(name, safe=""),
        })

    @webui.route("save_doc", method="POST", admin_only=True)
    async def _route_save_doc(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.runner.save_to_documents, body.get("id"))
