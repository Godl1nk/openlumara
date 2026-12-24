# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 15:51 +08:00 harness:Antigravity
"""Standalone theme pack that syncs bundled themes into user_webui_themes/."""

import asyncio
import json
import shutil
from pathlib import Path

import core

LEGACY_MANIFEST_NAME = ".extra_themes_manifest.json"
THEME_SUFFIXES = {".json", ".css"}


def _read_manifest_list(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return {str(name) for name in data if isinstance(name, str)}
    except (OSError, ValueError):
        pass
    return set()


def sync_themes(source_dir: Path, target_dir: Path, manifest_path: Path) -> dict:
    """Copy bundled .json/.css themes into user_webui_themes and prune removed ones."""
    target_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    # Read current manifest and migrate/remove legacy manifest placed inside user_webui_themes/
    legacy_manifest = target_dir / LEGACY_MANIFEST_NAME
    previous = _read_manifest_list(manifest_path) | _read_manifest_list(legacy_manifest)
    if legacy_manifest.is_file():
        try:
            legacy_manifest.unlink()
        except OSError:
            pass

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
    """Extra WebUI themes, including Aegis and Claude Desktop with their own fonts and thinking animations."""

    category = "utilities"
    dependencies = []

    async def on_ready(self):
        source_dir = Path(__file__).resolve().parent / "themes"
        target_dir = Path(core.get_path("user_webui_themes", sandbox=False))
        manifest_path = Path(core.get_data_path("extra_themes")) / "manifest.json"
        await asyncio.to_thread(sync_themes, source_dir, target_dir, manifest_path)
