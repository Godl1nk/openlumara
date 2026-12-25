# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:10 +08:00 harness:Claude
"""Copies of a project's files from before each Pi run, so a run can be undone and redone."""

import hashlib
import json
import os
import shutil
import stat
import threading
import zlib

from .extensions import PiCoderError

CACHE_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache"}
SKIPPED_DIRS = CACHE_DIRS | {".git", "node_modules", ".venv", "venv"}
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_FILES = 20_000
MAX_STORE_BYTES = 300 * 1024 * 1024


class UndoStore:
    """One JSON list of files per copy, named after its run; equal file contents are stored once."""

    def __init__(self, folder: str):
        self.folder = folder
        self.contents_dir = os.path.join(folder, "contents")
        os.makedirs(self.contents_dir, exist_ok=True)
        os.chmod(folder, 0o700)
        self._lock = threading.Lock()
        self.saved: dict[str, str] = {}  # copy name -> project path
        for filename in os.listdir(folder):
            name, extension = os.path.splitext(filename)
            copy = self._load(name) if extension == ".json" else None
            if copy:
                self.saved[name] = copy["workspace"]

    def before_run(self, run_id: str, workspace: str):
        """A project that can't be copied only loses its undo: the run goes on."""
        with self._lock:
            for name, project in list(self.saved.items()):
                if project == workspace and name.endswith(".redo"):
                    self._drop(name)
            try:
                self._save(run_id, self._scan(workspace, store=True))
                self._prune()
            except (OSError, PiCoderError):
                self._drop(run_id)

    def after_run(self, run_id: str):
        with self._lock:
            before = self._load(run_id)
            try:
                if before and not any(self._changes(before, self._scan(before["workspace"]))):
                    self._drop(run_id)
            except (OSError, PiCoderError):
                pass

    def preview(self, run_id: str, redo: bool = False) -> dict:
        with self._lock:
            target = self._target(run_id, redo)
            restored, removed = self._changes(target, self._scan(target["workspace"]))
            return {"restored": sorted(restored), "removed": sorted(removed)}

    def go_back(self, run_id: str, redo: bool = False):
        with self._lock:
            target = self._target(run_id, redo)
            now = self._scan(target["workspace"], store=True)
            if redo:
                if any(self._changes(self._target(run_id), now)):
                    raise PiCoderError("This project has changed since the undo, so it can't be redone.")
            else:
                self._save(f"{run_id}.redo", now)
            try:
                self._apply(target, now)
            except (OSError, zlib.error) as error:
                self._apply(now, self._scan(target["workspace"]))
                raise PiCoderError(f"Could not change every file, so the project was left as it was: {error}") from error
            if redo:
                self._drop(f"{run_id}.redo")
            self._prune()

    def keep_only(self, run_ids: set, except_workspace: str = ""):
        gone = [name for name, workspace in list(self.saved.items())
                if name.split(".")[0] not in run_ids or workspace == except_workspace]
        for name in gone:
            self._drop(name)
        if gone:
            threading.Thread(target=self._prune_later, daemon=True).start()

    def _prune_later(self):
        with self._lock:
            self._prune()

    def _path(self, name: str) -> str:
        return os.path.join(self.folder, f"{name}.json")

    def _load(self, name: str) -> dict | None:
        try:
            with open(self._path(name), encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return None

    def _target(self, run_id: str, redo: bool = False) -> dict:
        copy = self._load(f"{run_id}.redo" if redo else run_id)
        if copy is None or not os.path.isdir(copy["workspace"]):
            raise PiCoderError("The copy of this project's files is gone.")
        return copy

    def _save(self, name: str, copy: dict):
        with open(self._path(name), "w", encoding="utf-8") as handle:
            json.dump(copy, handle)
        self.saved[name] = copy["workspace"]

    def _drop(self, name: str):
        self.saved.pop(name, None)
        if os.path.exists(self._path(name)):
            os.remove(self._path(name))

    def _newest_first(self) -> list[str]:
        return sorted((name for name in list(self.saved) if os.path.exists(self._path(name))),
                      key=lambda name: os.path.getmtime(self._path(name)), reverse=True)

    def _scan(self, workspace: str, store: bool = False) -> dict:
        """store also keeps the contents, for a copy that will be saved"""
        known = {}
        for name in self._newest_first():
            if self.saved.get(name) == workspace:
                known = (self._load(name) or {}).get("files", {})
                break
        # skipped: too big or unreadable, so an undo leaves them alone
        copy = {"workspace": workspace, "files": {}, "links": {}, "folders": [], "skipped": []}
        waiting, sizes = [""], {}
        while waiting:
            folder = waiting.pop()
            for entry in os.scandir(os.path.join(workspace, folder)):
                path = f"{folder}/{entry.name}" if folder else entry.name
                if entry.is_symlink():
                    copy["links"][path] = os.readlink(entry.path)
                elif entry.is_dir():
                    if entry.name in SKIPPED_DIRS:
                        continue
                    if not os.access(entry.path, os.R_OK | os.X_OK):
                        copy["skipped"].append(path)
                        continue
                    copy["folders"].append(path)
                    waiting.append(path)
                elif entry.is_file():
                    sizes[path] = entry.stat(follow_symlinks=False).st_size
                    if sizes[path] > MAX_FILE_BYTES:
                        copy["skipped"].append(path)
                        del sizes[path]
        if len(sizes) > MAX_FILES or sum(sizes.values()) > MAX_STORE_BYTES:
            raise PiCoderError("This project is too big for undo.")
        for path in sizes:
            full_path = os.path.join(workspace, path)
            try:
                info = os.stat(full_path)
                size_and_time = [info.st_size, info.st_mtime_ns]
                seen = known.get(path)
                digest = seen[0] if seen and seen[2:] == size_and_time else self._read(full_path, store)
            except FileNotFoundError:
                continue
            except PermissionError:
                copy["skipped"].append(path)
                continue
            copy["files"][path] = [digest, stat.S_IMODE(info.st_mode), *size_and_time]
        return copy

    def _read(self, path: str, store: bool) -> str:
        with open(path, "rb") as handle:
            content = handle.read()
        digest = hashlib.sha256(content).hexdigest()
        stored = os.path.join(self.contents_dir, digest)
        if store and not os.path.exists(stored):
            with open(stored + ".tmp", "wb") as handle:
                handle.write(zlib.compress(content, 1))
            os.replace(stored + ".tmp", stored)
        return digest

    @staticmethod
    def _changes(target: dict, now: dict) -> tuple[list, list]:
        """paths to restore and paths to remove, to get from now to the target"""
        skipped = {*target["skipped"], *now["skipped"]}
        restored = [path for path, entry in target["files"].items() if now["files"].get(path, [])[:2] != entry[:2]]
        restored += [path for path, link in target["links"].items() if now["links"].get(path) != link]
        removed = [path for path in (*now["files"], *now["links"])
                   if path not in target["files"] and path not in target["links"]]
        return [path for path in restored if path not in skipped], [path for path in removed if path not in skipped]

    def _apply(self, target: dict, now: dict):
        workspace = target["workspace"]
        restored, removed = self._changes(target, now)
        for path in removed:
            os.remove(os.path.join(workspace, path))
        for folder in sorted(set(now["folders"]) - set(target["folders"]), reverse=True):
            full_path = os.path.join(workspace, folder)
            leftovers = set(os.listdir(full_path))
            if leftovers <= CACHE_DIRS:
                for name in leftovers:
                    shutil.rmtree(os.path.join(full_path, name))
                os.rmdir(full_path)
        for folder in sorted(target["folders"]):
            os.makedirs(os.path.join(workspace, folder), exist_ok=True)
        for path in restored:
            full_path = os.path.join(workspace, path)
            temporary = full_path + ".pi-undo"
            # a folder may have been swapped for a link to somewhere else
            parent = os.path.realpath(os.path.dirname(full_path))
            if os.path.commonpath([parent, workspace]) != workspace:
                raise PermissionError(f"{path} is outside the project")
            if path in target["links"]:
                os.symlink(target["links"][path], temporary)
            else:
                digest, mode = target["files"][path][:2]
                with open(os.path.join(self.contents_dir, digest), "rb") as handle:
                    content = zlib.decompress(handle.read())
                with open(temporary, "wb") as handle:
                    handle.write(content)
                os.chmod(temporary, mode)
            os.replace(temporary, full_path)

    def _prune(self):
        """the newest copies stay, as many as fit"""
        kept, total = set(), 0
        for position, name in enumerate(self._newest_first()):
            needed = {entry[0] for entry in (self._load(name) or {}).get("files", {}).values()} - kept
            size = sum(os.path.getsize(path) for digest in needed
                       if os.path.exists(path := os.path.join(self.contents_dir, digest)))
            if position and total + size > MAX_STORE_BYTES:
                self._drop(name)
                continue
            kept |= needed
            total += size
        for filename in os.listdir(self.contents_dir):
            if filename not in kept:
                os.remove(os.path.join(self.contents_dir, filename))
