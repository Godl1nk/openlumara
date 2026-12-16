# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:13 +08:00 harness:Antigravity
"""Staged HTTP file uploads for WebUI chat messages (avoids WebSocket frame limits and enables progress bars)."""

import os
import time
import uuid

import fastapi

import core
import channels.webui.utils as utils

MAX_UPLOAD_BYTES = 50 * 1024 * 1024
UPLOAD_TTL_SECONDS = 1800
MAX_STAGED_FILES = 64
STREAM_CHUNK_BYTES = 262144


def _uploads_dir() -> str:
    directory = core.get_data_path("webui_uploads")
    os.makedirs(directory, exist_ok=True)
    return directory


def _store(channel) -> dict[str, dict]:
    store = getattr(channel, "_staged_uploads", None)
    if store is None:
        store = {}
        channel._staged_uploads = store
    return store


def _remove_file_quiet(path: str):
    if not path:
        return
    try:
        os.remove(path)
    except OSError:
        pass


def prune_uploads(channel):
    store = _store(channel)
    cutoff = time.monotonic() - UPLOAD_TTL_SECONDS
    for upload_id, entry in list(store.items()):
        if entry.get("created_at", 0) < cutoff or not os.path.isfile(entry.get("path", "")):
            _remove_file_quiet(entry.get("path", ""))
            store.pop(upload_id, None)


def cleanup_uploads(channel):
    store = _store(channel)
    for entry in list(store.values()):
        _remove_file_quiet(entry.get("path", ""))
    store.clear()


def _unique_filename(existing: dict[str, bytes], raw_name: str) -> str:
    if raw_name not in existing:
        return raw_name
    stem, ext = os.path.splitext(raw_name)
    counter = 2
    while True:
        candidate = f"{stem} ({counter}){ext}"
        if candidate not in existing:
            return candidate
        counter += 1


def consume_uploads(channel, upload_ids: list) -> tuple[dict[str, bytes] | None, str | None]:
    """Read and delete staged uploads by ID into a {filename: bytes} dict."""
    prune_uploads(channel)
    store = _store(channel)
    if not isinstance(upload_ids, list) or not upload_ids:
        return None, None

    cleaned_ids = [str(uid or "").strip() for uid in upload_ids if str(uid or "").strip()]
    entries = []
    for upload_id in cleaned_ids:
        entry = store.get(upload_id)
        if not entry or not os.path.isfile(entry.get("path", "")):
            return None, "One or more uploaded files expired. Please re-attach and try again."
        entries.append((upload_id, entry))

    files_dict: dict[str, bytes] = {}
    for upload_id, entry in entries:
        path = entry["path"]
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError:
            return None, f"Failed to read uploaded file '{entry.get('name', 'file')}'."
        finally:
            _remove_file_quiet(path)
            store.pop(upload_id, None)

        name = _unique_filename(files_dict, entry.get("name") or "file")
        files_dict[name] = data

    return files_dict, None


def register(app, channel):
    # Clear any orphan staged files left behind by an unclean process exit.
    try:
        upload_dir = _uploads_dir()
        for fname in os.listdir(upload_dir):
            if fname.endswith(".bin"):
                _remove_file_quiet(os.path.join(upload_dir, fname))
    except OSError:
        pass

    @app.post("/api/uploads")
    async def upload_staged_file(file: fastapi.UploadFile = fastapi.File(...)):
        if not channel.config.get("enable_file_upload", True):
            return fastapi.responses.JSONResponse(
                status_code=403,
                content=utils.api_result("File uploads are disabled", False),
            )

        prune_uploads(channel)
        store = _store(channel)
        if len(store) >= MAX_STAGED_FILES:
            return fastapi.responses.JSONResponse(
                status_code=429,
                content=utils.api_result("Too many pending uploaded files. Send or remove some first.", False),
            )

        safe_name = os.path.basename((file.filename or "upload").replace("\\", "/")).strip() or "upload"
        upload_id = uuid.uuid4().hex
        dest_path = os.path.join(_uploads_dir(), f"{upload_id}.bin")
        total_bytes = 0

        try:
            with open(dest_path, "wb") as out_handle:
                while True:
                    chunk = await file.read(STREAM_CHUNK_BYTES)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > MAX_UPLOAD_BYTES:
                        out_handle.close()
                        _remove_file_quiet(dest_path)
                        max_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
                        return fastapi.responses.JSONResponse(
                            status_code=413,
                            content=utils.api_result(f"File '{safe_name}' exceeds the {max_mb} MB upload limit.", False),
                        )
                    out_handle.write(chunk)
        except Exception as error:
            _remove_file_quiet(dest_path)
            channel.log("webui", f"staged upload failed for '{safe_name}': {error}")
            return fastapi.responses.JSONResponse(
                status_code=500,
                content=utils.api_result(f"Failed to store uploaded file '{safe_name}'.", False),
            )
        finally:
            await file.close()

        store[upload_id] = {
            "id": upload_id,
            "name": safe_name,
            "path": dest_path,
            "size": total_bytes,
            "created_at": time.monotonic(),
        }
        return utils.api_result({"id": upload_id, "name": safe_name, "size": total_bytes}, True)

    @app.delete("/api/uploads/{upload_id}")
    async def delete_staged_file(upload_id: str):
        cleaned = (upload_id or "").strip()
        store = _store(channel)
        entry = store.pop(cleaned, None)
        if entry:
            _remove_file_quiet(entry.get("path", ""))
        return utils.api_result({"id": cleaned, "deleted": bool(entry)}, True)
