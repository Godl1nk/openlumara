# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:18 +08:00 harness:Claude
"""Standalone theme pack: copies its themes into user_webui_themes/, where the WebUI looks for them."""

import asyncio
import json
import shutil
from pathlib import Path

import core


def sync_themes(source_dir, target_dir, manifest_path):
    """Copy new and changed themes, and remove those that an older version of the pack brought along."""
    themes = sorted(item for item in source_dir.iterdir() if item.suffix in {".json", ".css"})
    names = [theme.name for theme in themes]
    target_dir.mkdir(parents=True, exist_ok=True)
    for theme in themes:
        copy = target_dir / theme.name
        if not copy.is_file() or copy.read_bytes() != theme.read_bytes():
            shutil.copy2(theme, copy)
    if manifest_path.is_file():
        for name in set(json.loads(manifest_path.read_text(encoding="utf-8"))) - set(names):
            (target_dir / name).unlink(missing_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(names, indent=2) + "\n", encoding="utf-8")


class ExtraThemes(core.module.Module):
    """Extra WebUI themes, including Aegis and Claude Desktop with their own fonts and thinking animations."""

    category = "utilities"

    async def on_ready(self):
        await asyncio.to_thread(
            sync_themes, Path(__file__).with_name("themes"), Path(core.get_path("user_webui_themes", sandbox=False)),
            Path(core.get_data_path("extra_themes")) / "manifest.json",
        )
