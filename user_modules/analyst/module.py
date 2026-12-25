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

RERUN_WAIT_SEC = 40

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


class Analyst(core.module.Module):
    """Run sandboxed Python for math, statistics, data analysis and matplotlib plots without Docker."""

    category = "utilities"
    dependencies = [
        "numpy>=1.26.0", "pandas>=2.2.0", "scipy>=1.13.0", "sympy>=1.13", "matplotlib>=3.9.0", "seaborn>=0.13.2",
        "openpyxl>=3.1.5", "tabulate>=0.9.0",
    ]
    settings = {
        "timeout_seconds": {
            "default": 15,
            "description": "Maximum execution time per Python run in seconds (3–600). Every run has a Stop button.",
        },
        "max_memory_mb": {
            "default": 1024,
            "description": "Maximum heap memory limit in MiB for sandboxed runs (256–4096).",
        },
        "keep_minutes": {
            "default": 10,
            "description": "Minutes a chat's Python stays open after a run, so the next run still has its variables and files (0–120). 0 starts fresh every time.",
        },
        "storage_mb": {
            "default": 2048,
            "description": "Space for charts and files of past runs in MiB (100–20480). The oldest go when it is full.",
        },
        "show_ai_charts": {
            "default": True,
            "description": "Let the AI look at the charts it makes, so it can fix bad ones. Needs a model that can see pictures.",
        },
    }
    limits = {
        "timeout_seconds": ("timeout_sec", 3, 600),
        "max_memory_mb": ("max_mem_mb", 256, 4096),
        "keep_minutes": ("keep_minutes", 0, 120),
        "storage_mb": ("storage_mb", 100, 20480),
    }

    def _sync_settings(self):
        for name, (attribute, lowest, highest) in self.limits.items():
            try:
                value = int(self.config.get(name))
            except (TypeError, ValueError):
                value = self.settings[name]["default"]
            setattr(self.runner, attribute, max(lowest, min(highest, value)))

    async def on_ready(self):
        if getattr(self, "_worker", None):
            return
        # charts and files still open while every chat's Python is busy
        self._reruns = {}
        self._worker = ThreadPoolExecutor(max_workers=runner.MAX_SESSIONS + 1, thread_name_prefix="analyst")
        try:
            self.runner = await self._run(runner.AnalystRunner, core.get_data_path(""))
        except BaseException:
            await self.on_shutdown()
            raise

    async def on_shutdown(self):
        worker = getattr(self, "_worker", None)
        self._worker = None
        if getattr(self, "runner", None):
            await asyncio.to_thread(self.runner.close)
        if worker:
            await asyncio.to_thread(worker.shutdown, cancel_futures=True)

    async def _run(self, operation, *args, **kwargs):
        if not getattr(self, "_worker", None):
            raise runner.AnalystError("The Analyst module is unavailable.")
        return await asyncio.get_running_loop().run_in_executor(
            self._worker, partial(operation, *args, **kwargs)
        )

    async def _result(self, operation, *args, **kwargs):
        try:
            return self.result(await self._run(operation, *args, **kwargs))
        except runner.AnalystError as error:
            return self.result(str(error), success=False)

    async def on_system_prompt(self):
        return (
            "analyst: offline Python sandbox (numpy, pandas, scipy, sympy, matplotlib, seaborn, openpyxl, pymupdf, python-docx, python-pptx; no subprocess/network). "
            "Works like a notebook: variables and files last between runs in a chat until python is \"new\" again. "
            "Pass document_ids to mount Documents in INPUT_DIR. "
            "For large PDF/table/data extraction or bulk spreadsheets, write output files (.xlsx/.csv/.pdf/.docx/.pptx) directly to OUTPUT_DIR (auto-shown in chat and saved to Documents) instead of printing large datasets to stdout."
        )

    @core.module.tool(bypass_timeout=True)
    async def run(self, code: str, title: str = "", document_ids: str = "", chat=None):
        """Execute offline Python (pandas, scipy, sympy, matplotlib, seaborn, openpyxl, pymupdf, docx, pptx; no subprocess/network). Optional comma-separated document_ids mount library files in INPUT_DIR. Save deliverable files to OUTPUT_DIR; matplotlib figures display inline."""
        publish = getattr(getattr(self, "channel", None), "name", None) == "webui"
        chat_id = str(chat.get("id") or "") if chat is not None and not chat.temporary else ""
        self._sync_settings()
        try:
            output = await self._run(self.runner.run, code, title, document_ids, publish, chat_id)
            # the original OpenLumara would send the model their raw data as text
            if output["plots"] and self.config.get("show_ai_charts") and hasattr(core.chat.Chat, "set_ephemeral_tool_images"):
                output["_images"] = await self._run(self.runner.pictures_for_model, output["plots"])
            return self.result(output)
        except runner.AnalystError as error:
            return self.result(str(error), success=False)
        except asyncio.CancelledError:
            self.runner.stop(chat_id)
            raise

    @core.module.tool
    async def history(self, limit: int = 10):
        """List recent Analyst sandbox runs."""
        return await self._result(self.runner.history, limit)

    @core.module.tool
    async def read(self, run_id: str):
        """Read full code, stdout, stderr and plots of a previous Analyst run."""
        return await self._result(self.runner.get, run_id)

    @webui.route("open", admin_only=True)
    async def _route_open(self, body=None, query=None):
        query = query or {}
        return await self._result(self.runner.get, query.get("id"))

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

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 12:35 +08:00 harness:Claude
    @webui.route("marks", admin_only=True)
    async def _route_marks(self, body=None, query=None):
        return await self._result(self.runner.marks, (query or {}).get("id"))

    @webui.route("rerun", method="POST", admin_only=True)
    async def _route_rerun(self, body=None, query=None):
        """Run the user's version of a run. A proxy may cut a long request off, so the page asks again until it is done."""
        body = body if isinstance(body, dict) else {}
        run_id, code = str(body.get("id") or ""), body.get("code")
        job = self._reruns.get(run_id)
        if code is not None:
            if job:  # started before the page was reloaded
                self.runner.stop(f"rerun-{run_id}")
                await asyncio.wait({job})
            self._sync_settings()
            job = self._reruns[run_id] = asyncio.create_task(self._result(self.runner.rerun, run_id, code))
        elif not job:
            return self.result("The server was restarted. Run it again.", success=False)
        done, _pending = await asyncio.wait({job}, timeout=RERUN_WAIT_SEC)
        if not done:
            return self.result({"running": True})
        if self._reruns.get(run_id) is job:
            del self._reruns[run_id]
        return job.result()

    @webui.route("running", admin_only=True)
    async def _route_running(self, body=None, query=None):
        return self.result({"seconds": self.runner.seconds_running(str((query or {}).get("chat_id") or ""))})

    @webui.route("stop", method="POST", admin_only=True)
    async def _route_stop(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        self.runner.stop(f"rerun-{body['run_id']}" if body.get("run_id") else str(body.get("chat_id") or ""))
        return self.result(True)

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
