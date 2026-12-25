# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:45 +08:00 harness:Claude
"""One Pi run: what it is doing and what it did, read from the events Pi prints."""

import base64
import json
import os
import re
import time
from dataclasses import dataclass, field

from .projects import IMAGE_TYPES, is_within

_IMAGE_PATH_RE = re.compile(r"""(?:^|[\s"'=:(])([A-Za-z0-9_./~-]+\.(?:png|jpe?g|webp|gif))""", re.IGNORECASE)
_SHELL_TOOLS = ("bash", "powershell")
_MAX_STEPS = 280
_MAX_PREVIEW_CHARS = 2400
_MAX_THINKING_CHARS = 4000
_MAX_TEXT_CHARS = 6000
_MAX_CAPTURES = 8
_MAX_CAPTURE_BYTES = 5 * 1024 * 1024
_SUMMARY_FIELDS = (
    "run_id", "chat_id", "status", "workspace", "workspace_path", "model", "session_id", "continued_session",
    "read_only", "extensions", "started_at", "ended_at", "elapsed_sec", "turns", "current_tool", "tool_count",
    "files_changed", "error",
)
_DETAIL_FIELDS = ("task", "images", "stream_log", "thinking_text", "assistant_text", "usage", "git_diff")


def summary_of(entry: dict) -> dict:
    return {"task": entry["task"][:240], **{name: entry.get(name) for name in _SUMMARY_FIELDS}}


def _text_of(content, separator: str = "") -> str:
    if isinstance(content, str):
        return content
    return separator.join(block["text"] for block in content or [] if block.get("type") == "text" and block.get("text"))


def _patch(tool: str, args: dict) -> dict | None:
    """What an edit or write is about to change, for the live view."""
    if tool == "write" and args.get("content"):
        return {"kind": "write", "content": str(args["content"])[:2200]}
    if tool != "edit":
        return None
    edits = args.get("edits") if isinstance(args.get("edits"), list) else [args]
    old, new = ("\n---\n".join(str(edit[key]) for edit in edits[:6] if isinstance(edit, dict) and edit.get(key))[:1400]
                for key in ("oldText", "newText"))
    return {"kind": "edit", "old": old, "new": new} if old or new else None


@dataclass
class PiRun:
    run_id: str
    task: str
    workspace: str
    workspace_path: str
    model: str
    captures_dir: str
    chat_id: str = ""
    session_id: str = ""
    continued_session: bool = False
    read_only: bool = False
    extensions: list = field(default_factory=list)
    status: str = "running"
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    turns: int = 0
    tool_count: int = 0
    current_tool: str = ""
    stream_log: list = field(default_factory=list)
    files_changed: list = field(default_factory=list)
    images: list = field(default_factory=list)
    thinking_text: str = ""
    assistant_text: str = ""
    usage: dict = field(default_factory=dict)
    git_diff: str = ""
    error: str = ""

    def __post_init__(self):
        self.process = None
        self._message = ""  # the text of the reply being written
        self._calls: dict[int, dict] = {}  # tool calls being written
        self._running: dict[str, tuple[dict, dict]] = {}  # tool call id -> its step and arguments

    @property
    def elapsed_sec(self) -> float:
        return round((self.ended_at or time.time()) - self.started_at, 1)

    def summary(self) -> dict:
        return summary_of(vars(self) | {"elapsed_sec": self.elapsed_sec})

    def detail(self) -> dict:
        return self.summary() | {name: getattr(self, name) for name in _DETAIL_FIELDS} | {
            "assistant_text": self.assistant_text if len(self.assistant_text) <= 16_000
            else "…[earlier output left out]\n\n" + self.assistant_text[-16_000:]}

    def handle(self, event: dict):
        match event.get("type"):
            case "session":
                self.session_id = event["id"]
            case "turn_start":
                self.turns += 1
            case "message_start":
                self._message = ""
            case "message_update":
                self._writing(event["assistantMessageEvent"])
            case "message_end":
                self._written(event["message"])
            case "tool_execution_start":
                self._tool_started(event)
            case "tool_execution_update":
                if event["toolCallId"] in self._running:
                    output = _text_of((event.get("partialResult") or {}).get("content"), "\n")
                    self._running[event["toolCallId"]][0]["output_preview"] = output[-_MAX_PREVIEW_CHARS:]
            case "tool_execution_end":
                self._tool_ended(event)

    def _log(self, step: dict) -> dict:
        self.stream_log = [*self.stream_log[1 - _MAX_STEPS:], step]
        return step

    def _log_text(self, kind: str, text: str, max_chars: int):
        if not self.stream_log or self.stream_log[-1]["kind"] != kind:
            self._log({"id": f"{kind}-{self.turns}-{time.monotonic_ns()}", "kind": kind, "text": ""})
        self.stream_log[-1]["text"] = (self.stream_log[-1]["text"] + text)[-max_chars:]

    def _log_tool(self, step_id: str, tool: str, summary: str, patch: dict | None = None) -> dict:
        return self._log({"id": step_id, "kind": "tool", "tool": tool, "summary": summary, "status": "running",
                          "duration_ms": None, "output_preview": "", "patch": patch, "images": []})

    def _writing(self, update: dict):
        kind, delta = update["type"], update.get("delta") or ""
        if kind == "thinking_delta":
            self.current_tool = "thinking"
            self.thinking_text = (self.thinking_text + delta)[-_MAX_THINKING_CHARS:]
            self._log_text("thinking", delta, _MAX_THINKING_CHARS)
        elif kind == "text_delta":
            self.current_tool = ""
            self._message += delta
            self.assistant_text = self._message
            self._log_text("text", delta, _MAX_TEXT_CHARS)
        elif kind == "toolcall_start":
            index = update["contentIndex"]
            self.current_tool = update.get("toolName") or "tool"
            self._calls[index] = self._log_tool(f"call-{self.turns}-{index}", self.current_tool, "")
        elif kind == "toolcall_delta":
            call = self._calls[update["contentIndex"]]
            call["size"] = call.get("size", 0) + len(delta)
            call["summary"] = f"({call['size'] / 1024:.1f} KB so far…)"

    def _written(self, message: dict):
        if message["role"] != "assistant":
            return
        self.stream_log = [step for step in self.stream_log if step not in self._calls.values()]
        self._calls = {}
        self.usage = message.get("usage") or self.usage
        self.assistant_text = _text_of(message.get("content")).strip() or self.assistant_text
        # Pi tries again after most errors, so a later good reply clears it
        self.error = (message.get("errorMessage") or "The model stopped with an error.") if message.get("stopReason") == "error" else ""

    def _project_path(self, path: str) -> str:
        """The path as the page shows it: inside the project, if it is."""
        full_path = os.path.realpath(os.path.join(self.workspace_path, path))
        if path and is_within(self.workspace_path, full_path):
            return os.path.relpath(full_path, self.workspace_path).replace(os.sep, "/")
        return path

    def _summary_of_call(self, tool: str, args: dict) -> str:
        path = str(args.get("path") or args.get("file_path") or "")
        if tool in ("read", "write", "edit"):
            return self._project_path(path)
        if tool in _SHELL_TOOLS:
            text = str(args.get("command") or "").strip().replace("\n", " ")
        elif tool in ("grep", "find", "ls"):
            text = f"{args.get('pattern') or ''} {path or '.'}".strip()
        else:
            text = json.dumps(args, ensure_ascii=False)
        return text[:180] + ("..." if len(text) > 180 else "")

    def _tool_started(self, event: dict):
        tool, args = event["toolName"], event.get("args") or {}
        summary = self._summary_of_call(tool, args)
        self.tool_count += 1
        self.current_tool = f"{tool}: {summary}"
        self._running[event["toolCallId"]] = self._log_tool(event["toolCallId"], tool, summary, _patch(tool, args)), args
        if tool in ("write", "edit") and summary and summary not in self.files_changed:
            self.files_changed.append(summary)

    def _tool_ended(self, event: dict):
        self.current_tool = ""
        step, args = self._running.pop(event["toolCallId"], (None, None))
        if step is None:
            return
        result = event.get("result") or {}
        output = _text_of(result.get("content"), "\n")
        step["status"] = "error" if event.get("isError") else "done"
        step["duration_ms"] = round(event["durationMs"]) if event.get("durationMs") is not None else None
        step["output_preview"] = output[:_MAX_PREVIEW_CHARS] or step["output_preview"]
        details = result.get("details")
        if isinstance(details, dict) and isinstance(details.get("diff"), str):
            step["patch"] = {"kind": "diff", "diff": details["diff"][:2800]}
        step["images"] = self._project_images(step["tool"], args, output) or self._captured_images(result)
        # a screenshot taken again under the same name replaces the older one
        self.images = [*{image.get("path") or image["capture"]: image for image in (*self.images, *step["images"])}.values()]

    def _project_images(self, tool: str, args: dict, output: str) -> list[dict]:
        """Pictures in the project that the call names, like "Screenshot saved to shot.png"."""
        mentioned = [str(args.get("path") or args.get("file_path") or ""),
                     *_IMAGE_PATH_RE.findall(str(args.get("command") or "")), *_IMAGE_PATH_RE.findall(output)]
        found = []
        for path in dict.fromkeys(self._project_path(path) for path in mentioned):
            full_path = os.path.join(self.workspace_path, path)
            if os.path.splitext(path.lower())[1] not in IMAGE_TYPES or os.path.isabs(path) \
                    or not is_within(self.workspace_path, os.path.realpath(full_path)) or not os.path.isfile(full_path):
                continue
            found.append({"kind": "workspace", "workspace": self.workspace_path, "path": path, "label": os.path.basename(path),
                          "modified": os.path.getmtime(full_path)})
            if tool in (*_SHELL_TOOLS, "write") and path not in self.files_changed:
                self.files_changed.append(path)
        return found

    def _captured_images(self, result: dict) -> list[dict]:
        """Pictures that only exist in the tool's answer."""
        extensions = {mime_type: extension for extension, mime_type in reversed(IMAGE_TYPES.items())}
        found = []
        for block in result.get("content") or []:
            if block.get("type") != "image" or len(self.images) + len(found) >= _MAX_CAPTURES:
                continue
            content = base64.b64decode(block.get("data") or "")
            if not content or len(content) > _MAX_CAPTURE_BYTES:
                continue
            name = f"{self.run_id}_{len(self.images) + len(found) + 1}{extensions.get(block.get('mimeType'), '.png')}"
            with open(os.path.join(self.captures_dir, name), "wb") as handle:
                handle.write(content)
            found.append({"kind": "capture", "capture": name, "label": name})
        return found
