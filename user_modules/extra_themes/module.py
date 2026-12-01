# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 15:12 +08:00 harness:Antigravity
"""Standalone theme pack that syncs bundled themes into user_webui_themes/."""

import asyncio
import json
import shutil
from pathlib import Path

import core

MANIFEST_NAME = ".extra_themes_manifest.json"
THEME_SUFFIXES = {".json", ".css"}


def sync_themes(source_dir: Path, target_dir: Path) -> dict:
    """Copy bundled .json/.css themes into user_webui_themes and prune removed ones."""
    target_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = target_dir / MANIFEST_NAME

    previous = set()
    if manifest_path.is_file():
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                previous = {str(name) for name in data if isinstance(name, str)}
        except (OSError, ValueError):
            previous = set()

    managed = []
    if source_dir.is_dir():
        for item in sorted(source_dir.iterdir()):
            if not item.is_file() or item.suffix.lower() not in THEME_SUFFIXES:
                continue
            dest = target_dir / item.name
            if not dest.is_file() or dest.read_bytes() != item.read_bytes():
                shutil.copy2(item, dest)
            managed.append(item.name)

    managed_set = set(managed)
    removed = []
    for stale_name in sorted(previous - managed_set):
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


class ExtraThemes(core.module.Module):
    """Installs extra WebUI themes into user_webui_themes without modifying core files."""

    category = "utilities"
    dependencies = []

    async def on_ready(self):
        source_dir = Path(__file__).resolve().parent / "themes"
        target_dir = Path(core.get_path("user_webui_themes", sandbox=False))
        await asyncio.to_thread(sync_themes, source_dir, target_dir)
