# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-22 21:02 +08:00 harness:Antigravity
"""Standalone Claude Desktop theme module syncing bundled theme files into user_webui_themes/."""

import asyncio
import json
import shutil
from pathlib import Path

import core

THEME_SUFFIXES = {".json", ".css"}


def _read_manifest(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return {str(name) for name in data if isinstance(name, str)}
    except (OSError, ValueError):
        pass
    return set()


def sync_claude_theme(source_dir: Path, target_dir: Path, manifest_path: Path) -> dict:
    """Copy bundled Claude theme JSON/CSS into user_webui_themes and prune stale entries."""
    target_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    previous = _read_manifest(manifest_path)
    managed = []

    if source_dir.is_dir():
        for item in sorted(source_dir.iterdir()):
            if not item.is_file() or item.suffix.lower() not in THEME_SUFFIXES:
                continue
            dest = target_dir / item.name
            if not dest.is_file() or dest.read_bytes() != item.read_bytes():
                shutil.copy2(item, dest)
            managed.append(item.name)

    removed = []
    for stale_name in sorted(previous - set(managed)):
        if Path(stale_name).name != stale_name:
            continue
        stale_path = target_dir / stale_name
        if stale_path.is_file():
            try:
                stale_path.unlink()
                removed.append(stale_name)
            except OSError:
                pass

    manifest_path.write_text(json.dumps(managed, indent=2) + "\n", encoding="utf-8")
    return {"synced": len(managed), "removed": len(removed)}


class ClaudeTheme(core.module.Module):
    """Installs the Claude Desktop theme (palette, typography, animations, artifacts) into WebUI."""

    category = "utilities"
    settings = {
        "mascot": {
            "default": True,
            "description": "Show Clawd, the little mascot on the message box. Refresh the page after changing this.",
        },
    }

    async def on_ready(self):
        source_dir = Path(__file__).resolve().parent / "themes"
        target_dir = Path(core.get_path("user_webui_themes", sandbox=False))
        manifest_path = Path(core.get_data_path("claude_theme")) / "manifest.json"
        await asyncio.to_thread(sync_claude_theme, source_dir, target_dir, manifest_path)
