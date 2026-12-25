# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:18 +08:00 harness:Antigravity
"""External OpenLumara module adapting the Pi Coding Agent CLI without modifying core."""

import asyncio
import base64
import mimetypes
import os
import uuid
from importlib import reload
from urllib.parse import quote

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import extensions, runner, task_queue, undo

# runner takes code from the others, so it goes last
for part in (extensions, task_queue, undo, runner):
    reload(part)

# the original OpenLumara has no such list
THINKING_PRESETS = getattr(core.api, "MODEL_OPTION_DEFAULTS", {}).get(
    "thinking_effort", ("low", "medium", "high", "xhigh", "max"))

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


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
        "enable_vision": {
            "default": True,
            "description": "Advertise image input support in Pi models.json so Pi can inspect screenshots via vision models.",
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
            "default": "auto",
            "description": "Pi thinking level: auto (follow OpenLumara active model effort/thinking), off, minimal, low, medium, high, xhigh, max.",
        },
        "timeout_seconds": {
            "default": 1800,
            "description": "Maximum seconds per Pi Coder run (0 = no limit, or 60–7200).",
        },
        "max_concurrent_runs": {
            "default": 2,
            "description": "Maximum simultaneous Pi Coder runs (1–6).",
        },
        "extensions": {
            "default": "",
            "type": "long_text",
            "description": "Easier to manage on the Pi page, under Extensions. One per line: git:github.com/owner/repo or npm:package, with # in front to switch one off. Their code runs on this server with Pi's full access. Skipped in read-only and no-shell runs.",
        },
        "enable_webui_extension": {
            "default": True,
            "description": "Show the live Pi Coder drawer, live bar, and run cards in the WebUI.",
        },
    }

    async def on_ready(self):
        if getattr(self, "runner", None) is None:
            self.runner = runner.PiCoderRunner(core.get_data_path(""))
            self.queue = task_queue.TaskQueue(os.path.join(self.runner.state_dir, "queue.json"))
            self.runner.on_finished = self._run_finished
            self._start_lock = asyncio.Lock()
        # strong refs: the event loop only keeps weak ones to tasks; kept across re-readies
        if getattr(self, "_direct_runs", None) is None:
            self._direct_runs = set()

    async def on_shutdown(self):
        active_runner = getattr(self, "runner", None)
        if active_runner is not None:
            self.queue.hold_all("The server was restarted.")
            await active_runner.shutdown_all()

    async def on_chat_clear(self, chat):
        active_runner = getattr(self, "runner", None)
        chat_id = self._chat_id(chat)
        if active_runner is not None and chat_id:
            active_runner.unbind_chat(chat_id)

    def _chat_id(self, chat) -> str:
        return str(chat.get("id") or "") if chat is not None and not chat.temporary else ""

    async def _latest_user_prompt(self, chat) -> str:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:34 +08:00 harness:Antigravity
        messages = getattr(chat, "messages", None)
        if messages is None or not hasattr(messages, "get_last_message_with_role"):
            return ""
        idx = await messages.get_last_message_with_role("user")
        if idx is None or idx < 0:
            return ""
        msg = await messages.get(idx)
        if not isinstance(msg, dict):
            return ""
        content = msg.get("content")
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(str(block.get("text") or ""))
            return "\n".join(part for part in parts if part).strip()
        return ""

    async def on_system_prompt(self, chat=None):
        base = (
            "pi_coder: autonomous coding agent/IDE (plans, edits, git, bash, tests, agent-browser visual verify). "
            "For ANY coding/app/website/game/SVG/Three.js/Canvas/HTML/script/debug/refactor request, call pi_coder_run in ONE call—do NOT plan, split into stages, or touch workspace via shell/read_file/analyst/documents. "
            "ALWAYS omit task (default forwards user's raw prompt verbatim to Pi; NEVER reword or append notes/commentary). Only set task if user explicitly asked you to plan or latest message lacks prior-turn context. "
            "Pi Coder's chat card (Inspect/Files) already exposes workspace files for download; reply directly with Pi's result without re-reading or repackaging files. Same-chat calls auto-continue; pick a fresh short workspace for new projects. "
            f"Pi extensions active: {self._extension_names()} (loaded in every run except read-only/no-shell; `pi list` never shows them). "
            "Only user can add them: Pi page > Extensions (link: #pi/~extensions); `pi install` inside a run is deleted when run ends."
        )
        active_runner = getattr(self, "runner", None)
        chat_id = self._chat_id(chat)
        binding = active_runner.get_chat_binding(chat_id) if (active_runner and chat_id) else None
        if binding:
            sid = binding.get("session_id") or "new"
            base += f"\nBound pi_coder: workspace={binding.get('workspace')}, session_id={sid}."
        return base

    # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:40 +08:00 harness:Claude
    @staticmethod
    def _thinking_options(model_entry) -> list[str]:
        """A model's thinking choices as the chat's thinking menu lists them: default, none, then its presets."""
        entry = model_entry if isinstance(model_entry, dict) else {}
        standard = THINKING_PRESETS
        stored = entry.get("thinking_effort_options")
        presets = stored if isinstance(stored, list) else [*standard, entry.get("previous_thinking_effort")]
        options = ["default", "none"]
        for value in [*presets, entry.get("thinking_effort")]:
            text = str(value if value is not None else "").strip()
            options.append(text.lower() if text.lower() in ("default", "none", *standard) else text)
        return list(dict.fromkeys(option for option in options if option))

    def _provider_and_model(self, model_name: str):
        """A model's provider and saved options. The original OpenLumara has neither."""
        find = getattr(self.manager.API, "find_provider_for_model", None)
        return find(model_name) if find else (None, None)

    def _default_model(self) -> str:
        api = getattr(self.manager, "API", None)
        return (api.get_model() if api and hasattr(api, "get_model") else core.config.get("model", "name")) or ""

    def _resolve_llm_target(self, model_override: str = "", effort_override: str = "") -> dict:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-17 18:55 +08:00 harness:Antigravity
        api = getattr(self.manager, "API", None)
        override_name = (model_override or "").strip()
        active_model = (api.get_model() if api and hasattr(api, "get_model") else core.config.get("model", "name")) or ""
        target_model = override_name or active_model
        api_url = core.config.get("api", "url") or ""
        api_key = core.config.get("api", "key") or ""
        context_window = 131072
        use_developer_role = bool(core.config.get("api", "use_developer_role", False))
        max_output_tokens = None
        temperature = None
        custom_fields = {}
        omit_chat_template_kwargs = False

        provider = None
        model_entry = None
        if api and target_model:
            provider, model_entry = self._provider_and_model(target_model)
            if provider:
                api_url = provider.get("url") or api_url
                api_key = provider.get("key") or ""
            if hasattr(api, "get_max_context"):
                try:
                    resolved_ctx = int(api.get_max_context(target_model) or 0)
                    if resolved_ctx > 0:
                        context_window = resolved_ctx
                except (ValueError, TypeError):
                    pass
            # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:10 +08:00 harness:Claude
            # supports_developer_role reads the chat's active model; Pi may run a different one
            if hasattr(api, "get_model_option"):
                developer_role = api.get_model_option("use_developer_role", default=False, model_name=target_model)
                use_developer_role = developer_role.strip().lower() in ("1", "true", "yes", "on") \
                    if isinstance(developer_role, str) else bool(developer_role)
            rejected = getattr(api, "_extras_rejected", None)
            if isinstance(rejected, set) and ((api_url or "").rstrip("/"), target_model) in rejected:
                omit_chat_template_kwargs = True

        global_enable_thinking = bool(core.config.get("model", "enable_thinking", default=True))
        standard_efforts = {"minimal", "low", "medium", "high", "xhigh", "max"}
        thinking_level = "medium" if global_enable_thinking else "off"
        enable_thinking = global_enable_thinking
        reasoning_effort = None

        if isinstance(model_entry, dict):
            raw_effort = str(effort_override or model_entry.get("thinking_effort") or "default").strip()
            effort_lower = raw_effort.lower()
            if effort_lower == "none":
                enable_thinking = False
                thinking_level = "off"
                reasoning_effort = None
            elif effort_lower == "default":
                enable_thinking = global_enable_thinking
                thinking_level = "medium" if global_enable_thinking else "off"
                reasoning_effort = None
            elif effort_lower in standard_efforts:
                enable_thinking = True
                thinking_level = effort_lower
                reasoning_effort = effort_lower
            else:
                enable_thinking = True
                thinking_level = "high"
                reasoning_effort = int(raw_effort) if (raw_effort.isascii() and raw_effort.isdecimal()) else raw_effort

            raw_temp = model_entry.get("temperature")
            if raw_temp not in (None, "", "default"):
                try:
                    parsed_temp = float(raw_temp)
                    if 0.0 <= parsed_temp <= 2.0:
                        temperature = parsed_temp
                except (ValueError, TypeError):
                    pass

            raw_out = model_entry.get("max_output_tokens")
            if raw_out not in (None, "", "default"):
                try:
                    parsed_out = int(raw_out)
                    if parsed_out > 0:
                        max_output_tokens = parsed_out
                except (ValueError, TypeError):
                    pass

            raw_custom = model_entry.get("custom_fields")
            if isinstance(raw_custom, dict):
                custom_fields = dict(raw_custom)
        else:
            model_cfg = core.config.get("model", {}) or {}
            custom_effort = str(model_cfg.get("custom_reasoning_effort") or "").strip()
            preset_effort = str(model_cfg.get("reasoning_effort") or "").strip()
            effective_effort = str(effort_override or custom_effort or preset_effort).strip()
            effort_lower = effective_effort.lower()
            if effort_lower == "none" or (not global_enable_thinking and not effort_override):
                enable_thinking = False
                thinking_level = "off"
                reasoning_effort = None
            elif effort_lower in ("", "default"):
                enable_thinking = global_enable_thinking
                thinking_level = "medium" if global_enable_thinking else "off"
                reasoning_effort = None
            elif effort_lower in standard_efforts:
                enable_thinking = True
                thinking_level = effort_lower
                reasoning_effort = effort_lower
            else:
                enable_thinking = True
                thinking_level = "high"
                reasoning_effort = int(effective_effort) if effective_effort.isdigit() else effective_effort

            raw_temp = model_cfg.get("temperature")
            if raw_temp not in (None, "", "default"):
                try:
                    parsed_temp = float(raw_temp)
                    if 0.0 <= parsed_temp <= 2.0:
                        temperature = parsed_temp
                except (ValueError, TypeError):
                    pass

            raw_out = core.config.get("api", "max_output_tokens")
            if raw_out not in (None, "", "default"):
                try:
                    parsed_out = int(raw_out)
                    if parsed_out > 0:
                        max_output_tokens = parsed_out
                except (ValueError, TypeError):
                    pass

            raw_custom = core.config.get("api", "custom_fields", default={})
            if isinstance(raw_custom, dict):
                custom_fields = dict(raw_custom)

        return {
            "api_url": api_url.rstrip("/"),
            "api_key": api_key,
            "model": target_model,
            "context_window": context_window,
            "use_developer_role": use_developer_role,
            "enable_thinking": enable_thinking,
            "thinking_level": thinking_level,
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
            "custom_fields": custom_fields,
            "omit_chat_template_kwargs": omit_chat_template_kwargs,
        }

    def _encode_ephemeral_screenshots(self, output: dict, opts: dict, max_images: int = 2) -> list[str]:
        """Encode up to 2 workspace screenshots as compact ephemeral JPEGs for the chat model's vision QA."""
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-17 18:55 +08:00 harness:Antigravity
        if not opts.get("enable_vision", True) or not isinstance(output, dict):
            return []
        # the original OpenLumara would send the model their raw data as text
        if not hasattr(core.chat.Chat, "set_ephemeral_tool_images"):
            return []
        images = output.get("images") or []
        if not images:
            return []
        encoded = []
        for entry in images[-max_images:]:
            if not isinstance(entry, dict) or entry.get("kind") != "workspace":
                continue
            ws_ref = entry.get("workspace") or output.get("workspace_path") or output.get("workspace")
            rel_path = entry.get("path") or ""
            if not ws_ref or not rel_path:
                continue
            try:
                resolved = self.runner.resolve_workspace_file(
                    ws_ref,
                    rel_path,
                    configured_root=opts["configured_root"],
                    allowed_paths_raw=opts["allowed_paths_raw"],
                )
                with open(resolved, "rb") as handle:
                    raw_bytes = handle.read(8 * 1024 * 1024)
                if not raw_bytes:
                    continue
                mime = "image/jpeg"
                payload = None
                try:
                    import pymupdf
                    pixmap = pymupdf.Pixmap(raw_bytes)
                    if pixmap.n - pixmap.alpha > 3:
                        pixmap = pymupdf.Pixmap(pymupdf.csRGB, pixmap)
                    if pixmap.alpha:
                        bg = pymupdf.Pixmap(pymupdf.csRGB, pixmap.irect, False)
                        bg.clear_with(255)
                        bg.copy(pixmap, pixmap.irect)
                        pixmap = bg
                    longest = max(pixmap.width, pixmap.height)
                    if longest > 1280 and longest > 0:
                        scale = 1280 / longest
                        doc = pymupdf.open()
                        try:
                            page = doc.new_page(width=pixmap.width * scale, height=pixmap.height * scale)
                            page.insert_image(page.rect, pixmap=pixmap)
                            pixmap = page.get_pixmap(alpha=False)
                        finally:
                            doc.close()
                    payload = pixmap.tobytes("jpeg", jpg_quality=80)
                except Exception:
                    if len(raw_bytes) <= 1024 * 1024:
                        guessed, _ = mimetypes.guess_type(resolved)
                        if guessed and guessed.startswith("image/"):
                            mime = guessed
                            payload = raw_bytes
                if payload:
                    encoded.append(f"data:{mime};base64," + base64.b64encode(payload).decode("ascii"))
            except Exception:
                continue
        return encoded

    def _runner_options(self) -> dict:
        return {
            "configured_pi": self.config.get("pi_binary") or "",
            "configured_root": self.config.get("workspace_root") or "",
            "allowed_paths_raw": self.config.get("allowed_paths") or "",
            "allow_bash": bool(self.config.get("allow_bash", True)),
            "enable_vision": bool(self.config.get("enable_vision", True)),
            "provider_override": self.config.get("provider_override") or "",
            "model_override": self.config.get("model_override") or "",
            "thinking_level": self.config.get("thinking_level") or "auto",
            "timeout_seconds": int(
                self.config.get("timeout_seconds")
                if self.config.get("timeout_seconds") is not None
                else 1800
            ),
            "max_concurrent": max(1, min(6, int(self.config.get("max_concurrent_runs") or 2))),
            "extensions_raw": self.config.get("extensions") or "",
        }

    @core.module.tool(bypass_timeout=True)
    async def run(
        self,
        workspace: str = "",
        task: str = "",
        session_id: str = "",
        new_session: bool = False,
        read_only: bool = False,
        chat=None,
    ):
        """Autonomous coding agent/IDE. Omit task (default forwards user's raw prompt verbatim to Pi; never reword or append notes/commentary). Only set task if user explicitly asked you to plan or prior-turn context is needed. Auto-continues chat session unless new_session=true."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        try:
            resolved_task = (task or "").strip()
            if not resolved_task:
                resolved_task = await self._latest_user_prompt(chat)
            opts = self._runner_options()
            output = await self.runner.run_task(
                task=resolved_task,
                workspace=workspace,
                session_id=session_id,
                new_session=bool(new_session),
                chat_id=self._chat_id(chat),
                read_only=bool(read_only),
                llm_target=self._resolve_llm_target(model_override=opts.get("model_override") or ""),
                **opts,
            )
            ephemeral_shots = self._encode_ephemeral_screenshots(output, opts)
            if ephemeral_shots:
                output = {**output, "_images": ephemeral_shots}
            return self.result(output)
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

    @core.module.tool
    async def sessions(self, chat=None):
        """List current chat's bound Pi session, resumable Pi sessions, active runs, and workspaces."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        opts = self._runner_options()
        return self.result(
            self.runner.status_snapshot(
                configured_pi=opts["configured_pi"],
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
                chat_id=self._chat_id(chat),
            )
        )

    @core.module.tool
    async def attach(self, session_id: str = "", workspace: str = "", detach: bool = False, chat=None):
        """Bind existing Pi session or workspace to current chat (so follow-ups continue it), or detach=true for fresh session."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        chat_id = self._chat_id(chat)
        if not chat_id:
            return self.result("No active chat context available.", success=False)
        if detach:
            self.runner.unbind_chat(chat_id)
            return self.result({"chat_id": chat_id, "binding": None})
        opts = self._runner_options()
        try:
            binding = self.runner.bind_chat(
                chat_id,
                session_id=session_id,
                workspace=workspace,
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
            return self.result({"chat_id": chat_id, "binding": binding})
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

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

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 18:40 +08:00 harness:Claude
    def _extension_names(self) -> str:
        try:
            folders = extensions.active_folders(self.config.get("extensions") or "")
        except runner.PiCoderError:
            return "none (invalid entry in settings)"
        return ", ".join(os.path.basename(folder) for folder in folders.values()) or "none"

    def _extension_status(self, raw: str) -> str:
        return ", ".join(
            f"{row['source']} ({'invalid' if not row['valid'] else 'off' if not row['enabled'] else 'on'})"
            for row in self.runner.extensions.describe(raw)
        ) or "none"

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 14:40 +08:00 harness:Claude
    def _extensions_state(self) -> dict:
        raw = self.config.get("extensions") or ""
        store = self.runner.extensions
        return {
            "items": store.describe(raw), "raw": raw, "job": store.job, "error": store.job_error,
            "shell_allowed": bool(self.config.get("allow_bash", True)),
        }

    @webui.route("extensions", admin_only=True)
    async def _route_extensions(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        return self.result(self._extensions_state())

    @webui.route("extension_search", admin_only=True)
    async def _route_extension_search(self, body=None, query=None):
        try:
            return self.result(await extensions.search_packages(str((query or {}).get("q") or "").strip()[:100]))
        except extensions.PiCoderError as error:
            return self.result(str(error), success=False)

    @webui.route("extension_settings", admin_only=True)
    async def _route_extension_settings(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        try:
            return self.result(self.runner.extensions.read_settings(
                self.config.get("extensions") or "", str((query or {}).get("source") or ""),
            ))
        except extensions.PiCoderError as error:
            return self.result(str(error), success=False)

    @webui.route("extension_change", method="POST", admin_only=True)
    async def _route_extension_change(self, body=None, query=None):
        """Installs, updates and removals go on in the background; the screen polls `extensions` for the outcome."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        action = str(body.get("action") or "")
        source = str(body.get("source") or "")
        raw = self.config.get("extensions") or ""
        store = self.runner.extensions
        try:
            if action == "install":
                source = extensions.normalize_source(source)
            elif source not in extensions.read_entries(raw):
                raise extensions.PiCoderError("That extension is no longer in the list.")
            if store.job:
                raise extensions.PiCoderError("Another extension change is still running. Wait for it to finish.")
            if action in ("on", "off"):
                self.config.set("extensions", extensions.write_entry(raw, source, action == "on"))
            elif action == "settings":
                store.write_settings(raw, source, str(body.get("content") or ""))
            elif action in ("install", "update", "remove"):
                if self.runner.active_count():
                    raise extensions.PiCoderError("Pi is working right now. Try again when it has finished.")
                pi = runner.find_pi_binary(self.config.get("pi_binary") or "")
                store.job = {"action": action, "source": source}
                store.job_error = ""
                job = asyncio.create_task(self._change_extension(action, source, pi))
                self._direct_runs.add(job)
                job.add_done_callback(self._direct_runs.discard)
            else:
                raise extensions.PiCoderError("Unknown extension action.")
            return self.result(self._extensions_state())
        except (extensions.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    async def _change_extension(self, action: str, source: str, pi: tuple):
        store = self.runner.extensions
        try:
            if action == "install":
                await store.install(self.config.get("extensions") or "", source, pi)
            elif action == "update":
                await store.update(source, pi)
            else:
                await store.remove(source, pi)
            if action != "update":
                keep = True if action == "install" else None
                self.config.set("extensions", extensions.write_entry(self.config.get("extensions") or "", source, keep))
        except extensions.PiCoderError as error:
            store.job_error = str(error)
        except Exception as error:
            store.job_error = f"Could not {action} the extension: {core.detail_error(error)}"
        finally:
            store.job = None

    @core.module.command("pi", help="Show Pi Coder status, bound session, and workspaces", send_to_ai=False)
    async def _cmd_pi(self, args: str = "", chat=None):
        if getattr(self, "runner", None) is None:
            return "Pi Coder is not initialized."
        opts = self._runner_options()
        chat_id = self._chat_id(chat)
        snap = self.runner.status_snapshot(
            configured_pi=opts["configured_pi"],
            configured_root=opts["configured_root"],
            allowed_paths_raw=opts["allowed_paths_raw"],
            chat_id=chat_id,
        )
        binding = snap.get("binding")
        bound_str = (
            f"{binding['workspace']} ({binding['session_id'][:12]})"
            if binding and binding.get("session_id")
            else (binding["workspace"] if binding else "none (fresh)")
        )
        lines = [
            f"Pi binary: {snap['pi_binary'] if snap['pi_available'] else 'NOT FOUND (' + snap['pi_error'] + ')'}",
            f"agent-browser: {snap['agent_browser_binary'] if snap.get('agent_browser_available') else 'not installed'}",
            f"Extensions: {self._extension_status(opts['extensions_raw'])}",
            f"Chat Pi session: {bound_str} | Active runs: {len(snap['active'])} | Sessions: {len(snap['sessions'])}",
        ]
        for ws in snap["workspaces"][:10]:
            lines.append(f"  - {ws['name']} ({ws['scope']}): {ws['path']}")
        return "\n".join(lines)

    @webui.route("status", admin_only=True)
    async def _route_status(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        query = query or {}
        opts = self._runner_options()
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 11:02 +08:00 harness:Antigravity
        detail_flag = str(query.get("detail", "1")).strip().lower()
        include_detail = detail_flag not in ("0", "false", "no")
        snapshot = self.runner.status_snapshot(
            configured_pi=opts["configured_pi"],
            configured_root=opts["configured_root"],
            allowed_paths_raw=opts["allowed_paths_raw"],
            chat_id=str(query.get("chat_id") or ""),
            include_detail=include_detail,
        )
        return self.result({**snapshot, "queue": self.queue.projects})

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:25 +08:00 harness:Claude
    @webui.route("start", method="POST", admin_only=True)
    async def _route_start(self, body=None, query=None):
        """Start Pi directly from the Pi page, without a chat. While Pi is busy, the task waits in line."""
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        if not str(body.get("task") or "").strip():
            return self.result("Tell Pi what to do first.", success=False)
        opts = self._runner_options()
        try:
            project = self.runner.resolve_workspace(
                str(body.get("workspace") or ""), configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"])[1]
            async with self._start_lock:
                busy = self.runner.is_working_in(project) or self.runner.active_count() >= opts["max_concurrent"]
                if busy or project in self.queue.ready():
                    self.queue.add(project, {key: body.get(key) for key in (
                        "workspace", "task", "session_id", "read_only", "thinking", "model", "allow_bash")})
                    return self.result({"queued": True})
                return self.result({"run_id": await self._start_direct(project, body)})
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @webui.route("queue", method="POST", admin_only=True)
    async def _route_queue(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        project = str(body.get("project") or "")
        if body.get("remove"):
            if not self.queue.remove(project, str(body["remove"])):
                return self.result("That task has already started.", success=False)
        else:
            self.queue.hold(project, "")
            await self._start_waiting()
        return self.result(self.queue.projects)

    def _run_finished(self, state):
        if state.status != "done":
            self.queue.hold(state.workspace_path, "You stopped Pi." if state.status == "cancelled" else "The last task failed.")
        job = asyncio.create_task(self._start_waiting())
        self._direct_runs.add(job)
        job.add_done_callback(self._direct_runs.discard)

    async def _start_waiting(self):
        """The next task of every project Pi isn't working in, as far as the limit of runs at once allows."""
        async with self._start_lock:
            for project in self.queue.ready():
                if self.runner.is_working_in(project):
                    continue
                if self.runner.active_count() >= self._runner_options()["max_concurrent"]:
                    return
                task = self.queue.projects[project]["tasks"][0]
                try:
                    await self._start_direct(project, task)
                    self.queue.remove(project, task["id"])
                except (runner.PiCoderError, OSError) as error:
                    self.queue.hold(project, str(error))

    async def _start_direct(self, project: str, body: dict) -> str:
        """Returns the run's id once it is live."""
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
        opts = self._runner_options()
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 09:10 +08:00 harness:Claude
        model = str(body.get("model") or "").strip()
        if model and not opts["provider_override"]:
            if model not in await self._chat_model_ids():
                raise runner.PiCoderError(f"Model '{model}' is not an enabled OpenLumara model.")
            opts["model_override"] = model
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:40 +08:00 harness:Claude
        # a composer pick is one of the model's thinking options from the API settings, applied as its effort
        effort = str(body.get("thinking") or "").strip()
        effort = "" if effort.lower() == "auto" else effort
        if effort and not opts["provider_override"]:
            target_model = opts["model_override"] or self._default_model()
            if effort not in self._thinking_options(self._provider_and_model(target_model)[1]):
                raise runner.PiCoderError(f"'{effort}' is not one of {target_model}'s thinking options.")
        opts["thinking_level"] = "auto"
        if body.get("allow_bash") is False:
            opts["allow_bash"] = False
        session_id = str(body.get("session_id") or "").strip()
        if session_id == "latest":
            session_id = next((item["session_id"] for item in self.runner.list_sessions()
                               if item.get("workspace_path") == project), "")
        run_id = uuid.uuid4().hex[:10]
        job = asyncio.create_task(self._run_direct(
            run_id=run_id,
            task=str(body["task"]).strip(),
            workspace=str(body.get("workspace") or "").strip(),
            session_id=session_id,
            new_session=not session_id,
            read_only=bool(body.get("read_only")),
            opts=opts,
            effort=effort,
        ))
        self._direct_runs.add(job)
        job.add_done_callback(self._direct_runs.discard)

        # setup errors (bad workspace, no pi binary, too many runs) surface before the run registers
        for _ in range(200):
            if self.runner.get_run(run_id) is not None:
                return run_id
            if job.done():
                break
            await asyncio.sleep(0.05)
        if job.done() and not job.cancelled() and job.result():
            raise runner.PiCoderError(job.result())
        return run_id

    async def _chat_model_ids(self) -> list[str]:
        """Enabled, non-image model ids, as the chat model switcher offers them."""
        api = self.manager.API
        if not hasattr(api, "model_choices"):  # the original OpenLumara
            return await api.list_models()
        try:
            choices = await api.model_choices()
        except Exception:
            return []
        return list(dict.fromkeys(
            choice["id"] for choice in choices if choice.get("enabled") and not choice.get("is_image")
        ))

    @webui.route("models", admin_only=True)
    async def _route_models(self, body=None, query=None):
        """Models a direct Pi run can use, plus the defaults it falls back to."""
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 09:10 +08:00 harness:Claude
        api = getattr(self.manager, "API", None)
        opts = self._runner_options()
        models = await self._chat_model_ids()
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:40 +08:00 harness:Claude
        # each model's thinking menu from the API settings; "current" is what auto follows
        thinking = {}
        for model_id in models:
            _, model_entry = self._provider_and_model(model_id)
            thinking[model_id] = {
                "current": str((model_entry or {}).get("thinking_effort") or "default"),
                "options": self._thinking_options(model_entry),
            }
        return self.result({
            "models": models,
            "thinking": thinking,
            "active": (api.get_model() if api and hasattr(api, "get_model") else "") or "",
            "model_override": opts["model_override"],
            "provider_override": opts["provider_override"],
            "thinking_level": opts["thinking_level"],
            "allow_bash": opts["allow_bash"],
            "max_concurrent": opts["max_concurrent"],
        })

    async def _run_direct(self, *, run_id, task, workspace, session_id, new_session, read_only, opts, effort="") -> str:
        """Runs one direct Pi task to completion; returns an error message, or "" on success."""
        try:
            await self.runner.run_task(
                task=task,
                workspace=workspace,
                session_id=session_id,
                new_session=new_session,
                read_only=read_only,
                llm_target=self._resolve_llm_target(model_override=opts.get("model_override") or "", effort_override=effort),
                run_id=run_id,
                **opts,
            )
            return ""
        except runner.PiCoderError as error:
            return str(error)
        except Exception as error:
            return f"Pi Coder failed: {core.detail_error(error)}"
        finally:
            self._alert_phone(run_id)

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:20 +08:00 harness:Claude
    def _alert_phone(self, run_id):
        phone_alerts, run = self.manager.modules.get("phone_alerts"), self.runner.get_run(run_id)
        if phone_alerts is None or run is None or run["status"] not in ("done", "error"):
            return
        if run["status"] == "done" and run["workspace_path"] in self.queue.ready():
            return  # the next task starts now: one alert, when all are done
        phone_alerts.send_alert(
            "jobs",
            f"Pi finished: {run['workspace']}" if run["status"] == "done" else f"Pi stopped with an error: {run['workspace']}",
            run["error"] or run.get("assistant_text") or run["task"],
            f"/#pi/{quote(run['workspace'], safe='')}",
            run_id,
        )

    @webui.route("create_workspace", method="POST", admin_only=True)
    async def _route_create_workspace(self, body=None, query=None):
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        try:
            return self.result(self.runner.create_workspace(
                str(body.get("name") or ""),
                configured_root=self._runner_options()["configured_root"],
            ))
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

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

    async def _cancel_chat_turn_if_active(self, chat_id: str):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:26 +08:00 harness:Antigravity
        if not chat_id or not getattr(self, "manager", None):
            return
        channels = getattr(self.manager, "channels", None) or {}
        webui_channel = channels.get("webui") if isinstance(channels, dict) else None
        chats = getattr(webui_channel, "chats", None)
        if chats is None:
            return
        try:
            chat = await chats.get(chat_id)
            if chat is not None and hasattr(chat, "cancel_active_turn"):
                await chat.cancel_active_turn()
        except Exception:
            pass

    @webui.route("cancel", method="POST", admin_only=True)
    async def _route_cancel(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        query = query or {}
        run_id = str(body.get("id") or "").strip()
        chat_id = str(body.get("chat_id") or query.get("chat_id") or "").strip()
        if run_id:
            detail = self.runner.get_run(run_id) or {}
            run_chat_id = str(detail.get("chat_id") or chat_id).strip()
            cancelled = await self.runner.cancel_run(run_id)
            if run_chat_id:
                await self._cancel_chat_turn_if_active(run_chat_id)
            if not cancelled:
                return self.result("Run is no longer active.", success=False)
            return self.result({"run_id": run_id, "status": "cancelled"})
        if chat_id:
            cancelled_ids = await self.runner.cancel_runs_for_chat(chat_id)
            return self.result({"cancelled_ids": cancelled_ids, "status": "cancelled"})
        return self.result("Run id or chat_id is required.", success=False)

    @webui.route("bind", method="POST", admin_only=True)
    async def _route_bind(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        query = query or {}
        chat_id = str(body.get("chat_id") or query.get("chat_id") or "").strip()
        if not chat_id:
            return self.result("Open or select a chat first to bind a Pi session.", success=False)
        if body.get("detach"):
            self.runner.unbind_chat(chat_id)
            return self.result({"chat_id": chat_id, "binding": None})
        opts = self._runner_options()
        try:
            binding = self.runner.bind_chat(
                chat_id,
                session_id=str(body.get("session_id") or ""),
                workspace=str(body.get("workspace") or ""),
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
            return self.result({"chat_id": chat_id, "binding": binding})
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

    @webui.route("files", admin_only=True)
    async def _route_files(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        query = query or {}
        workspace = str(query.get("workspace") or "").strip()
        opts = self._runner_options()
        try:
            listing = self.runner.list_workspace_files(
                workspace,
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
            return self.result(listing)
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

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
            if runner.is_raster_image_path(resolved):
                mime_type = mimetypes.guess_type(resolved)[0] or "image/png"
                return self.result({
                    "workspace": workspace,
                    "path": rel_path,
                    "size": size,
                    "is_image": True,
                    "mime_type": mime_type,
                    "content": "",
                    "truncated": False,
                })
            with open(resolved, "r", encoding="utf-8", errors="replace") as handle:
                content = handle.read(65536)
            return self.result({
                "workspace": workspace,
                "path": rel_path,
                "size": size,
                "is_image": False,
                "content": content,
                "truncated": size > len(content.encode("utf-8", errors="replace")),
            })
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @webui.route("image", admin_only=True)
    async def _route_image(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        query = query or {}
        capture = str(query.get("capture") or "").strip()
        workspace = str(query.get("workspace") or "").strip()
        rel_path = str(query.get("path") or "").strip()
        opts = self._runner_options()
        try:
            if capture:
                resolved = self.runner.resolve_capture_file(capture)
            else:
                resolved = self.runner.resolve_workspace_file(
                    workspace,
                    rel_path,
                    configured_root=opts["configured_root"],
                    allowed_paths_raw=opts["allowed_paths_raw"],
                )
            if not runner.is_raster_image_path(resolved):
                return self.result("Requested file is not a supported raster image.", success=False)
            with open(resolved, "rb") as handle:
                content = handle.read(15 * 1024 * 1024)
            filename = os.path.basename(resolved) or "image.png"
            media_type = mimetypes.guess_type(filename)[0] or "image/png"
            return Response(content, media_type=media_type, headers={
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": "inline; filename*=utf-8''" + quote(filename, safe=""),
            })
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @webui.route("download", admin_only=True)
    async def _route_download(self, body=None, query=None):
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
            with open(resolved, "rb") as handle:
                content = handle.read(25 * 1024 * 1024)
            filename = os.path.basename(resolved) or "file"
            media_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            return Response(content, media_type=media_type, headers={
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": "attachment; filename*=utf-8''" + quote(filename, safe=""),
            })
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @webui.route("download_zip", admin_only=True)
    async def _route_download_zip(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        query = query or {}
        workspace = str(query.get("workspace") or "").strip()
        opts = self._runner_options()
        try:
            zip_name, zip_bytes = self.runner.build_workspace_zip(
                workspace,
                configured_root=opts["configured_root"],
                allowed_paths_raw=opts["allowed_paths_raw"],
            )
            return Response(zip_bytes, media_type="application/zip", headers={
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Disposition": "attachment; filename*=utf-8''" + quote(zip_name, safe=""),
            })
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 21:40 +08:00 harness:Claude
    def _project_file_op(self, operation: str, body, *args):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        opts = self._runner_options()
        try:
            return self.result(getattr(self.runner, operation)(
                str(body.get("workspace") or "").strip(), *args,
                configured_root=opts["configured_root"], allowed_paths_raw=opts["allowed_paths_raw"],
            ))
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @webui.route("delete_files", method="POST", admin_only=True)
    async def _route_delete_files(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return self._project_file_op("delete_project_paths", body, body.get("paths"))

    @webui.route("move_file", method="POST", admin_only=True)
    async def _route_move_file(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return self._project_file_op("move_project_path", body, body.get("path"), body.get("new_path"))

    @webui.route("create_file", method="POST", admin_only=True)
    async def _route_create_file(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return self._project_file_op("create_project_entry", body, body.get("path"), bool(body.get("folder")))

    @webui.route("upload_file", method="POST", admin_only=True)
    async def _route_upload_file(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return self._project_file_op("upload_project_file", body, body.get("path"), body.get("content"),
                                     bool(body.get("overwrite")))

    @webui.route("delete_session", method="POST", admin_only=True)
    async def _route_delete_session(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        try:
            if body.get("clear_all"):
                deleted = self.runner.clear_sessions()
                return self.result({"deleted_count": deleted})
            session_id = str(body.get("session_id") or "").strip()
            removed = self.runner.delete_session(session_id)
            if not removed:
                return self.result("Session not found.", success=False)
            return self.result({"session_id": session_id, "deleted": True})
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

    @webui.route("delete_run", method="POST", admin_only=True)
    async def _route_delete_run(self, body=None, query=None):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:34 +08:00 harness:Antigravity
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        try:
            if body.get("clear_all"):
                deleted = self.runner.clear_runs()
                return self.result({"deleted_count": deleted})
            run_id = str(body.get("id") or body.get("run_id") or "").strip()
            removed = self.runner.delete_run(run_id)
            if not removed:
                return self.result("Run not found.", success=False)
            return self.result({"run_id": run_id, "deleted": True})
        except runner.PiCoderError as error:
            return self.result(str(error), success=False)

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:25 +08:00 harness:Claude
    @webui.route("undo", method="POST", admin_only=True)
    async def _route_undo(self, body=None, query=None):
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        try:
            return self.result(await self.runner.undo_run(
                str(body.get("id") or ""), redo=bool(body.get("redo")), preview=bool(body.get("preview"))))
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @webui.route("delete_workspace", method="POST", admin_only=True)
    async def _route_delete_workspace(self, body=None, query=None):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:34 +08:00 harness:Antigravity
        if getattr(self, "runner", None) is None:
            return self.result("Pi Coder module is not initialized.", success=False)
        body = body if isinstance(body, dict) else {}
        workspace = str(body.get("workspace") or "").strip()
        opts = self._runner_options()
        try:
            result = self.runner.delete_workspace(
                workspace,
                configured_root=opts["configured_root"],
            )
            self.queue.forget(result["path"])
            return self.result(result)
        except (runner.PiCoderError, OSError) as error:
            return self.result(str(error), success=False)
