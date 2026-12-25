# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:45 +08:00 harness:Claude
"""The folders Pi may work in, and the file actions of the page's explorer."""

import base64
import os
import re
import shutil
import tempfile
import zipfile

from .extensions import PiCoderError

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_UNLISTED_DIRS = {"node_modules", "__pycache__", "venv", "dist", "build"}
_MAX_LISTED_FILES = 2000
_MAX_ZIP_FILES = 20_000
_MAX_ZIP_BYTES = 500 * 1024 * 1024
_MAX_UPLOAD_BYTES = 25 * 1024 * 1024


def is_within(folder: str, path: str) -> bool:
    try:
        return os.path.commonpath([folder, path]) == folder
    except ValueError:  # another drive
        return False


class Projects:
    def __init__(self, default_root: str, setting):
        self.default_root = default_root
        self._setting = setting

    def root(self) -> str:
        root = os.path.expanduser((self._setting("workspace_root") or "").strip()) or self.default_root
        os.makedirs(root, exist_ok=True)
        return os.path.realpath(root)

    def _allowed_folders(self) -> list[str]:
        """The folders outside the root that the user opened up for Pi in the settings."""
        paths = [os.path.expanduser(path.strip()) for path in re.split(r"[\n,;]+", self._setting("allowed_paths") or "")]
        return [os.path.realpath(path) for path in paths if path and os.path.isdir(path)]

    def resolve(self, project: str, create: bool = False) -> tuple[str, str]:
        """The name and folder of a project, given its name or a full path inside an allowed folder."""
        root = self.root()
        project = project.strip() or "default"
        if os.path.isabs(project) or project.startswith("~"):
            path = os.path.realpath(os.path.expanduser(project))
        elif _NAME_RE.match(project):
            path = os.path.realpath(os.path.join(root, project))
        else:
            raise PiCoderError("Project names have 1-64 letters, digits, '.', '_' or '-'. A full path must be inside allowed_paths.")
        if not any(is_within(folder, path) for folder in (root, *self._allowed_folders())):
            raise PiCoderError(f"'{project}' is outside the Pi workspace root and allowed_paths.")
        if create and is_within(root, path):
            os.makedirs(path, exist_ok=True)
        if not os.path.isdir(path):
            raise PiCoderError(f"Project '{project}' does not exist.")
        return os.path.basename(path) or path, path

    def list(self) -> list[dict]:
        root = self.root()
        own = [(name, os.path.realpath(os.path.join(root, name)), "sandbox") for name in sorted(os.listdir(root))
               if not name.startswith(".") and os.path.isdir(os.path.join(root, name))]
        allowed = [(os.path.basename(path) or path, path, "allowed") for path in self._allowed_folders()]
        return [{"name": name, "path": path, "scope": scope} for name, path, scope in (*own, *allowed)]

    def create(self, name: str) -> dict:
        if not _NAME_RE.match(name):
            raise PiCoderError("Project names have 1-64 letters, digits, '.', '_' or '-'.")
        existed = os.path.isdir(os.path.join(self.root(), name))
        return {"name": name, "path": self.resolve(name, create=True)[1], "existed": existed}

    def file(self, project: str, path: str) -> str:
        """The full path of an existing file in the project."""
        folder = self.resolve(project)[1]
        full_path = os.path.realpath(os.path.join(folder, path.strip()))
        if not is_within(folder, full_path):
            raise PiCoderError("That file is outside the project.")
        if not os.path.isfile(full_path):
            raise PiCoderError(f"File not found: {path}")
        return full_path

    def files(self, project: str, max_files: int = _MAX_LISTED_FILES) -> dict:
        name, folder = self.resolve(project)
        listing = {"workspace": name, "workspace_path": folder, "files": [], "dirs": [], "skipped_dirs": [], "truncated": False}
        for current, folder_names, file_names in os.walk(folder):
            relative = os.path.relpath(current, folder).replace(os.sep, "/")
            prefix = "" if relative == "." else relative + "/"
            shown = sorted(name for name in folder_names if not name.startswith("."))
            folder_names[:] = [name for name in shown if name not in _UNLISTED_DIRS]
            listing["dirs"] += [prefix + name for name in folder_names]
            listing["skipped_dirs"] += [prefix + name for name in shown if name in _UNLISTED_DIRS]
            for file_name in sorted(file_names):
                full_path = os.path.join(current, file_name)
                if file_name.startswith(".") or not os.path.isfile(full_path) or not is_within(folder, os.path.realpath(full_path)):
                    continue
                if len(listing["files"]) >= max_files:
                    listing["truncated"] = True
                    return listing
                listing["files"].append({"path": prefix + file_name, "size": os.path.getsize(full_path)})
        return listing

    def zip(self, project: str) -> tuple[str, str]:
        """The project's name and a temporary ZIP file of it, for the caller to delete."""
        listing = self.files(project, _MAX_ZIP_FILES)
        if listing["truncated"] or sum(file["size"] for file in listing["files"]) > _MAX_ZIP_BYTES:
            raise PiCoderError("This project is too big to download as one ZIP.")
        with tempfile.NamedTemporaryFile(prefix="pi_", suffix=".zip", delete=False) as target:
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
                for file in listing["files"]:
                    archive.write(os.path.join(listing["workspace_path"], file["path"]), file["path"])
        return listing["workspace"], target.name

    def _entry(self, project: str, path) -> tuple[str, str]:
        """The project's folder and the full path of a file or folder in it. A link stays the link itself:
        only the folder around it is resolved, and has to be inside the project."""
        folder = self.resolve(project)[1]
        cleaned = str(path or "").replace("\\", "/").strip().strip("/")
        entry = os.path.normpath(os.path.join(folder, cleaned))
        if entry == folder or not is_within(folder, entry) or not is_within(folder, os.path.realpath(os.path.dirname(entry))):
            raise PiCoderError(f"'{path}' is not a path inside the project.")
        return folder, entry

    def delete_entries(self, project: str, paths: list) -> dict:
        entries = {path: self._entry(project, path)[1] for path in paths}
        for entry in entries.values():
            if os.path.isdir(entry) and not os.path.islink(entry):
                shutil.rmtree(entry)
            elif os.path.lexists(entry):  # else gone with a folder deleted before it
                os.remove(entry)
        return {"deleted": list(entries)}

    def move_entry(self, project: str, old_path: str, new_path: str) -> dict:
        folder, source = self._entry(project, old_path)
        target = self._entry(project, new_path)[1]
        if not os.path.lexists(source):
            raise PiCoderError(f"'{old_path}' no longer exists.")
        if os.path.lexists(target):
            raise PiCoderError(f"'{new_path}' already exists.")
        if is_within(source, target):
            raise PiCoderError("A folder cannot be moved into itself.")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.move(source, target)
        return {"path": os.path.relpath(target, folder).replace(os.sep, "/")}

    def create_entry(self, project: str, path: str, is_folder: bool) -> dict:
        folder, entry = self._entry(project, path)
        if os.path.lexists(entry):
            raise PiCoderError(f"'{path}' already exists.")
        os.makedirs(entry if is_folder else os.path.dirname(entry), exist_ok=True)
        if not is_folder:
            open(entry, "x").close()
        return {"path": os.path.relpath(entry, folder).replace(os.sep, "/")}

    def upload(self, project: str, path: str, content_base64: str, overwrite: bool) -> dict:
        entry = self._entry(project, path)[1]
        try:
            content = base64.b64decode(content_base64, validate=True)
        except ValueError as error:
            raise PiCoderError("The upload could not be decoded.") from error
        if len(content) > _MAX_UPLOAD_BYTES:
            raise PiCoderError(f"Uploads are limited to {_MAX_UPLOAD_BYTES // (1024 * 1024)} MiB per file.")
        if os.path.isdir(entry) or os.path.islink(entry) or (os.path.exists(entry) and not overwrite):
            raise PiCoderError(f"'{path}' already exists.")
        os.makedirs(os.path.dirname(entry), exist_ok=True)
        with open(entry, "wb") as handle:
            handle.write(content)
        return {"size": len(content)}
