# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 14:40 +08:00 harness:Claude
"""Installs and lists Pi extensions, and keeps each one's own settings file between runs."""

import asyncio
import json
import os
import re
import shutil
from collections import Counter
from typing import NamedTuple
from urllib.parse import quote, unquote

import aiohttp


class PiCoderError(Exception):
    """Raised on validation, sandbox, configuration, or Pi execution failure."""


_GIT_RE = re.compile(
    r"^(?:git:(?:https://)?|https://)([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)/([\w./-]+?)(?:\.git)?(@[\w./-]+)?$", re.ASCII
)
_NPM_RE = re.compile(r"^npm:((?:@[a-z0-9][\w.-]*/)?[a-z0-9][\w.-]*)(@[\w.^~-]+)?$", re.ASCII)
_NPM_PAGE_RE = re.compile(r"^https?://(?:www\.)?(?:npmjs\.com/package|pi\.dev/packages)/((?:(?:@|%40)[^/?#]+(?:/|%2F))?[^/?#]+)", re.I)
_GITHUB_PAGE_RE = re.compile(r"^(?:https?://)?(?:www\.)?github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:[/?#].*)?$", re.I)
_SETTINGS_FILE_RE = re.compile(r"\.pi/agent/([\w.-]+\.json)\b")
_SETTING_NAME_RE = re.compile(r'"([A-Za-z]\w*(?:ApiKey|_api_key|Token|BaseUrl))"\s*:')
# Pi's own files, written for every run
_PI_FILES = {"settings.json", "models.json", "auth.json", "keybindings.json", "trust.json"}
_COMMAND_TIMEOUT = 180
_MAX_SETTINGS_CHARS = 100_000
_SEARCH_URL = "https://registry.npmjs.org/-/v1/search"


class Entry(NamedTuple):
    folder: str
    enabled: bool
    pinned: bool


def normalize_source(text: str) -> str:
    """Turn a pasted link, package name or `pi install ...` line into a source Pi understands."""
    source = re.sub(r"^(?:pi|npm)\s+(?:install|i)\s+", "", (text or "").strip())
    npm_page = _NPM_PAGE_RE.match(source)
    github_page = _GITHUB_PAGE_RE.match(source)
    if npm_page:
        return "npm:" + unquote(npm_page.group(1))
    if github_page:
        return "git:github.com/" + "/".join(github_page.groups())
    if re.match(r"^[A-Za-z0-9][\w.-]*/[\w.-]+$", source):
        return "git:github.com/" + source
    return source if not source or ":" in source else "npm:" + source


def _parse_source(source: str) -> tuple[str, bool]:
    """A source's folder inside the store ("" when invalid) and whether it names a fixed version."""
    if ".." in source:
        return "", False
    git_match = _GIT_RE.match(source)
    if git_match:
        host, repo, version = git_match.groups()
        return os.path.join("git", host, repo), bool(version)
    npm_match = _NPM_RE.match(source)
    if npm_match:
        return os.path.join("npm", "node_modules", npm_match.group(1)), bool(npm_match.group(2))
    return "", False


def _lines(raw: str) -> list[str]:
    return [line.strip() for line in re.split(r"[\n,]", raw or "") if line.strip()]


def read_entries(raw: str) -> dict[str, Entry]:
    """Every extension in the setting; a line starting with # is installed but switched off."""
    entries = {}
    for line in _lines(raw):
        source = line.lstrip("# ")
        folder, pinned = _parse_source(source)
        enabled = not line.startswith("#")
        if folder or enabled:
            entries[source] = Entry(folder, enabled, pinned)
    return entries


def active_folders(raw: str) -> dict[str, str]:
    folders = {source: entry.folder for source, entry in read_entries(raw).items() if entry.enabled}
    for source, folder in folders.items():
        if not folder:
            raise PiCoderError(f"Extension '{source}' is not valid. Use git:github.com/owner/repo or npm:package.")
    return folders


def write_entry(raw: str, source: str, enabled: bool | None) -> str:
    """The setting with this source switched on or off, or taken out when enabled is None."""
    new_line = None if enabled is None else source if enabled else f"# {source}"
    lines = [new_line if line.lstrip("# ") == source else line for line in _lines(raw)]
    if new_line and new_line not in lines:
        lines.append(new_line)
    return "\n".join(line for line in lines if line)


async def search_packages(query: str) -> list[dict]:
    """Pi packages on npm that match, or the most downloaded ones for an empty query."""
    params = {"text": f"keywords:pi-package {query}".strip(), "size": "20"}
    if not query:
        params.update(popularity="1.0", quality="0", maintenance="0")
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as session:
            async with session.get(_SEARCH_URL, params=params) as response:
                response.raise_for_status()
                found = (await response.json())["objects"]
    except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, ValueError) as error:
        raise PiCoderError("Could not reach npm to search. Try again, or paste a link instead.") from error
    return [{
        "source": "npm:" + item["package"]["name"],
        "name": item["package"]["name"],
        "version": item["package"].get("version") or "",
        "description": item["package"].get("description") or "",
        "publisher": (item["package"].get("publisher") or {}).get("username") or "",
        "downloads": (item.get("downloads") or {}).get("weekly") or 0,
        "url": "https://www.npmjs.com/package/" + quote(item["package"]["name"], safe="@/"),
    } for item in found]


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def _read_json(path: str) -> dict:
    try:
        data = json.loads(_read_text(path))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


class ExtensionStore:
    def __init__(self, store_dir: str, settings_dir: str, terminate):
        self.store_dir = store_dir
        self.settings_dir = settings_dir
        self._terminate = terminate
        self._lock = asyncio.Lock()
        # shown on the Extensions screen while an install, update or removal runs in the background
        self.job: dict | None = None
        self.job_error = ""

    def _path(self, folder: str) -> str:
        return os.path.join(self.store_dir, folder)

    def _manifest(self, folder: str) -> dict:
        return _read_json(os.path.join(self._path(folder), "package.json"))

    def installed(self, source: str, folder: str) -> bool:
        packages = _read_json(os.path.join(self.store_dir, "settings.json")).get("packages", [])
        return bool(folder) and source in packages and os.path.isdir(self._path(folder))

    async def ensure(self, raw: str, pi: tuple[str, list[str]]) -> list[str]:
        """Install switched-on extensions that are missing; returns every switched-on extension's folder."""
        folders = active_folders(raw)
        async with self._lock:
            for source, folder in folders.items():
                if not self.installed(source, folder):
                    await self._pi(pi, "install", source)
        return [self._path(folder) for folder in folders.values()]

    async def install(self, raw: str, source: str, pi: tuple[str, list[str]]):
        folder, _ = _parse_source(source)
        if not folder:
            raise PiCoderError("That is not a GitHub or npm link. Example: https://github.com/owner/repo")
        others = {entry.folder for other, entry in read_entries(raw).items() if other != source and entry.folder}
        if folder in others:
            raise PiCoderError("This extension is already installed. Remove it first to switch its version.")
        async with self._lock:
            await self._pi(pi, "install", source)
            manifest = self._manifest(folder)
            problem = ""
            if manifest.get("name") and manifest["name"] in {self._manifest(other).get("name") for other in others}:
                problem = f"{manifest['name']} is already installed from another place. Remove that one first."
            elif not ((manifest.get("pi") or {}).get("extensions") or os.path.isdir(os.path.join(self._path(folder), "extensions"))):
                problem = "This package has no Pi extension in it (only skills, prompts or themes), so it would do nothing here."
            if problem:
                await self._pi(pi, "remove", source)
                raise PiCoderError(problem)

    async def update(self, source: str, pi: tuple[str, list[str]]):
        async with self._lock:
            await self._pi(pi, "update", source)

    async def remove(self, source: str, pi: tuple[str, list[str]]):
        async with self._lock:
            if self.installed(source, _parse_source(source)[0]):
                await self._pi(pi, "remove", source)

    async def _pi(self, pi: tuple[str, list[str]], command: str, source: str):
        pi_bin, pi_bin_dirs = pi
        os.makedirs(self.store_dir, exist_ok=True)
        env = {
            **os.environ,
            "PATH": os.pathsep.join([*pi_bin_dirs, os.environ.get("PATH", "")]),
            "PI_CODING_AGENT_DIR": self.store_dir,
            "PI_TELEMETRY": "0",
            "GIT_TERMINAL_PROMPT": "0",
            # npm packages may otherwise run their own scripts while installing
            "npm_config_ignore_scripts": "true",
        }
        env.pop("PI_OFFLINE", None)
        spawn_kwargs = {"start_new_session": True} if os.name == "posix" else {}
        proc = await asyncio.create_subprocess_exec(
            pi_bin, command, source, cwd=self.store_dir, env=env, stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **spawn_kwargs,
        )
        try:
            output, _ = await asyncio.wait_for(proc.communicate(), timeout=_COMMAND_TIMEOUT)
        except asyncio.TimeoutError:
            raise PiCoderError(f"Pi took too long to {command} extension {source}.") from None
        finally:
            await self._terminate(proc)
        if proc.returncode != 0:
            reason = output.decode("utf-8", errors="replace").strip()[-400:]
            raise PiCoderError(f"Could not {command} extension {source}: {reason}")

    def describe(self, raw: str) -> list[dict]:
        rows = []
        for source, entry in read_entries(raw).items():
            manifest = self._manifest(entry.folder) if entry.folder else {}
            settings_file = self._settings_file(entry.folder)
            is_npm = source.startswith("npm:")
            address = entry.folder.replace(os.sep, "/").removeprefix("npm/node_modules/" if is_npm else "git/")
            rows.append({
                "source": source,
                "name": manifest.get("name") or os.path.basename(entry.folder) or source,
                "version": manifest.get("version") or "",
                "description": manifest.get("description") or "",
                "enabled": entry.enabled,
                "pinned": entry.pinned,
                "valid": bool(entry.folder),
                "installed": self.installed(source, entry.folder),
                "url": ("https://www.npmjs.com/package/" if is_npm else "https://") + address if entry.folder else "",
                "settings_file": settings_file,
                "has_settings": bool(settings_file) and os.path.isfile(os.path.join(self.settings_dir, settings_file)),
            })
        return rows

    def _readme(self, folder: str) -> str:
        return _read_text(os.path.join(self._path(folder), "README.md")) if folder else ""

    def _settings_file(self, folder: str) -> str:
        """The settings file an extension keeps in Pi's agent folder, going by its README."""
        mentioned = Counter(name for name in _SETTINGS_FILE_RE.findall(self._readme(folder)) if name not in _PI_FILES)
        return mentioned.most_common(1)[0][0] if mentioned else ""

    def _known_settings_file(self, raw: str, source: str) -> tuple[str, str]:
        entry = read_entries(raw).get(source)
        settings_file = self._settings_file(entry.folder) if entry else ""
        if not settings_file:
            raise PiCoderError("This extension has no settings file.")
        return entry.folder, settings_file

    def read_settings(self, raw: str, source: str) -> dict:
        folder, settings_file = self._known_settings_file(raw, source)
        return {
            "source": source,
            "file": settings_file,
            "content": _read_text(os.path.join(self.settings_dir, settings_file)),
            "names": sorted(set(_SETTING_NAME_RE.findall(self._readme(folder)))),
        }

    def write_settings(self, raw: str, source: str, content: str):
        _, settings_file = self._known_settings_file(raw, source)
        path = os.path.join(self.settings_dir, settings_file)
        if not content.strip():
            if os.path.isfile(path):
                os.remove(path)
            return
        try:
            valid = len(content) <= _MAX_SETTINGS_CHARS and isinstance(json.loads(content), dict)
        except ValueError as error:
            raise PiCoderError(f"These settings are not valid JSON: {error}") from error
        if not valid:
            raise PiCoderError("Settings must be a JSON object, like {\"braveApiKey\": \"...\"}.")
        os.makedirs(self.settings_dir, exist_ok=True)
        # may hold API keys, so only this user can read it
        with open(os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(path + ".tmp", path)

    def copy_settings(self, raw: str, agent_dir: str):
        """Each run gets a fresh Pi folder, so put the extensions' settings files into it."""
        for row in self.describe(raw):
            if row["enabled"] and row["has_settings"]:
                shutil.copy2(os.path.join(self.settings_dir, row["settings_file"]), agent_dir)
