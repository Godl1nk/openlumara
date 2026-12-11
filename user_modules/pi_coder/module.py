# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:05 +08:00 harness:Antigravity
"""External OpenLumara module adapting the Pi Coding Agent CLI without modifying core."""

import os
from importlib import reload

import channels.webui.api as webui
import core

from . import runner

runner = reload(runner)


class PiCoder(core.module.Module):
    """Delegate coding, debugging, refactoring, and project builds to the Pi coding agent."""

    category = "development"
    settings = {
        "workspace_root": {
            "default": "",
            "description": "Base sandbox folder for Pi workspaces (blank = data/pi_workspaces).",
        },
        "allowed_paths": {
            "default": "",
            "description": "Optional comma or newline separated host directories Pi is additionally permitted to access.",
        },
        "allow_bash": {
            "default": True,
            "description": "Allow Pi to run shell commands inside workspaces (disable for file-edit-only mode).",
        },
        "pi_binary": {
            "default": "",
            "description": "Optional path to the 'pi' executable (blank = auto-discover in PATH and ~/.nvm).",
        },
        "provider_override": {
            "default": "",
            "description": "Optional native Pi provider (e.g. anthropic, openai). Blank inherits OpenLumara's active endpoint.",
        },
        "model_override": {
            "default": "",
            "description": "Optional model ID override for Pi. Blank inherits OpenLumara's active model.",
        },
        "thinking_level": {
            "default": "off",
            "description": "Pi thinking level: off, minimal, low, medium, high, xhigh.",
        },
        "timeout_seconds": {
            "default": 300,
            "description": "Maximum seconds per Pi Coder run (30–1800).",
        },
        "max_concurrent_runs": {
            "default": 2,
            "description": "Maximum simultaneous Pi Coder runs (1–6).",
        },
        "enable_webui_extension": {
            "default": True,
            "description": "Show the live Pi Coder drawer and run cards in the WebUI.",
        },
    }

    async def on_ready(self):
        if getattr(self, "runner", None) is None:
            self.runner = runner.PiCoderRunner(core.get_data_path(""))

    async def on_shutdown(self):
        active_runner = getattr(self, "runner", None)
        if active_runner is not None:
            await active_runner.shutdown_all()

    async def on_system_prompt(self):
        return (
            "Pi Coder delegates coding, multi-file edits, debugging, and project builds to the Pi coding agent via pi_coder_run. "
            "Pass a workspace name (or allowed path) and reuse session_id for follow-up turns on the same project. "
            "Use pi_coder_run for non-trivial coding tasks."
        )

    def _resolve_llm_target(self) -> dict:
        api = getattr(self.manager, "API", None)
        target_model = core.config.get("model", "name") or ""
        api_url = core.config.get("api", "url") or ""
        api_key = core.config.get("api", "key") or ""
        context_window = 131072
        use_developer_role = bool(core.config.get("api", "use_developer_role", False))

        if api and target_model:
            provider, model_entry = api.find_provider_for_model(target_model)
            if provider:
                api_url = provider.get("url") or api_url
                api_key = provider.get("key") or ""
            if isinstance(model_entry, dict):
                raw_ctx = model_entry.get("context_length")
                if raw_ctx and str(raw_ctx).isdigit():
                    context_window = int(raw_ctx)

        if context_window == 131072:
            cfg_ctx = core.config.get("model", "context_length")
            if cfg_ctx and str(cfg_ctx).isdigit():
                context_window = int(cfg_ctx)

        return {
            "api_url": api_url.rstrip("/"),
            "api_key": api_key,
            "model": target_model,
            "context_window": context_window,
            "use_developer_role": use_developer_role,
        }

    def _runner_options(self) -> dict:
        return {
            "configured_pi": self.config.get("pi_binary") or "",
            "configured_root": self.config.get("workspace_root") or "",
            "allowed_paths_raw": self.config.get("allowed_paths") or "",
            "allow_bash": bool(self.config.get("allow_bash", True)),
            "provider_override": self.config.get("provider_override") or "",
            "model_override": self.config.get("model_override") or "",
            "thinking_level": self.config.get("thinking_level") or "off",
            "timeout_seconds": int(self.config.get("timeout_seconds") or 300),
            "max_concurrent": max(1, min(6, int(self.config.get("max_concurrent_runs") or 2))),
        }

    @core.module.tool(bypass_timeout=True)
    async def run(self, task: str, workspace: str = "", session_id: str = "", read_only: bool = False):
        """Delegate coding, editing, debugging, or repo inspection to Pi agent. Returns summary, changed files, and session_id."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        try:
            opts = self._runner_options()
            output = await self.runner.run_task(
                task=task,
                workspace=workspace,
                session_id=session_id,
                read_only=bool(read_only),
                llm_target=self._resolve_llm_target(),
                **opts,
            )
            return self.result(output)
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

    @core.module.tool
    async def workspaces(self):
        """List allowed Pi workspaces, active runs, and recent resumable sessions."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        opts = self._runner_options()
        return self.result(
            self.runner.status_snapshot(
                configured_pi=opts["configured_pi"],
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
        )

    @core.module.tool
    async def read_file(self, workspace: str, path: str, max_chars: int = 12000):
        """Read text file inside allowed Pi workspace."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        opts = self._runner_options()
        try:
            resolved = self.runner.resolve_workspace_file(
                workspace,
                path,
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
            limit = max(500, min(50000, int(max_chars or 12000)))
            with open(resolved, "r", encoding="utf-8", errors="replace") as handle:
                content = handle.read(limit + 1)
            truncated = len(content) > limit
            return self.result({
                "workspace": workspace,
                "path": path,
                "content": content[:limit],
                "truncated": truncated,
            })
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @core.module.tool
    async def cancel(self, run_id: str):
        """Cancel active Pi Coder run by run_id."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        cancelled = await self.runner.cancel_run((run_id or "").strip())
        if not cancelled:
            return self.result("No active Pi Coder run matched that run_id.", success=False)
        return self.result({"run_id": run_id, "status": "cancelled"})

    @core.module.command("pi", help="Show Pi Coder status, workspaces, and recent runs", send_to_ai=False)
    async def _cmd_pi(self, args: str = ""):
        if getattr(self, "runner", None) is None:
            return "Pi Coder is not initialized."
        opts = self._runner_options()
        snap = self.runner.status_snapshot(
            configured_pi=opts["configured_pi"],
            configured_root=opts["configured_root"],
            allowed_paths_raw=opts["allowed_paths_raw"],
        )
        lines = [
            f"Pi binary: {snap['pi_binary'] if snap['pi_available'] else 'NOT FOUND (' + snap['pi_error'] + ')'}",
            f"Active runs: {len(snap['active'])} | Workspaces: {len(snap['workspaces'])}",
        ]
        for ws in snap["workspaces"][:10]:
            lines.append(f"  - {ws['name']} ({ws['scope']}): {ws['path']}")
        return "\n".join(lines)

    @webui.route("status", admin_only=True)
    async def _route_status(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        opts = self._runner_options()
        return self.result(
            self.runner.status_snapshot(
                configured_pi=opts["configured_pi"],
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
        )

    @webui.route("run", admin_only=True)
    async def _route_run(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        query = query or {}
        run_id = str(query.get("id") or "").strip()
        detail = self.runner.get_run(run_id)
        if detail is None:
            return self.result("Pi Coder run not found.", success=False)
        return self.result(detail)

    @webui.route("cancel", method="POST", admin_only=True)
    async def _route_cancel(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        run_id = str(body.get("id") or "").strip()
        cancelled = await self.runner.cancel_run(run_id)
        if not cancelled:
            return self.result("Run is no longer active.", success=False)
        return self.result({"run_id": run_id, "status": "cancelled"})

    @webui.route("file", admin_only=True)
    async def _route_file(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        query = query or {}
        workspace = str(query.get("workspace") or "").strip()
        rel_path = str(query.get("path") or "").strip()
        opts = self._runner_options()
        try:
            resolved = self.runner.resolve_workspace_file(
                workspace,
                rel_path,
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
            size = os.path.getsize(resolved)
            with open(resolved, "r", encoding="utf-8", errors="replace") as handle:
                content = handle.read(65536)
            return self.result({
                "workspace": workspace,
                "path": rel_path,
                "size": size,
                "content": content,
                "truncated": size > len(content.encode("utf-8", errors="replace")),
            })
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)
