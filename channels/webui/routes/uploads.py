# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:13 +08:00 harness:Antigravity
"""Staged HTTP file uploads for WebUI chat messages (avoids WebSocket frame limits and enables progress bars)."""

import asyncio
import os
import pathlib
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


def _remove_file(path: str):
    try:
        os.remove(path)
    except OSError:
        pass


def _discard(channel, upload_id: str):
    entry = channel.staged_uploads.pop(upload_id, None)
    if entry:
        _remove_file(entry["path"])


def prune_uploads(channel):
    cutoff = time.monotonic() - UPLOAD_TTL_SECONDS
    for upload_id, entry in list(channel.staged_uploads.items()):
        if entry["created_at"] < cutoff:
            _discard(channel, upload_id)


def cleanup_uploads(channel):
    for upload_id in list(channel.staged_uploads):
        _discard(channel, upload_id)


def _unique_filename(existing: dict[str, bytes], raw_name: str) -> str:
    stem, ext = os.path.splitext(raw_name)
    name, counter = raw_name, 2
    while name in existing:
        name = f"{stem} ({counter}){ext}"
        counter += 1
    return name


async def consume_uploads(channel, upload_ids: list) -> tuple[dict[str, bytes] | None, str | None]:
    """Read and delete staged uploads by ID into a {filename: bytes} dict."""
    prune_uploads(channel)
    if any(upload_id not in channel.staged_uploads for upload_id in upload_ids):
        return None, "One or more uploaded files expired. Please re-attach and try again."

    files_dict: dict[str, bytes] = {}
    for upload_id in upload_ids:
        entry = channel.staged_uploads[upload_id]
        try:
            data = await asyncio.to_thread(pathlib.Path(entry["path"]).read_bytes)
        except OSError:
            return None, f"Failed to read uploaded file '{entry['name']}'."
        finally:
            _discard(channel, upload_id)
        files_dict[_unique_filename(files_dict, entry["name"])] = data

    return files_dict, None


def register(app, channel):
    channel.staged_uploads = {}
    # Clear any orphan staged files left behind by an unclean process exit.
    for leftover in pathlib.Path(_uploads_dir()).glob("*.bin"):
        _remove_file(leftover)

    @app.post("/api/uploads")
    async def upload_staged_file(file: fastapi.UploadFile = fastapi.File(...)):
        if not channel.config.get("enable_file_upload", True):
            return fastapi.responses.JSONResponse(
                status_code=403,
                content=utils.api_result("File uploads are disabled", False),
            )

        prune_uploads(channel)
        if len(channel.staged_uploads) >= MAX_STAGED_FILES:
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
                while total_bytes <= MAX_UPLOAD_BYTES and (chunk := await file.read(STREAM_CHUNK_BYTES)):
                    total_bytes += len(chunk)
                    out_handle.write(chunk)
        except Exception as error:
            _remove_file(dest_path)
            channel.log("webui", f"staged upload failed for '{safe_name}': {error}")
            return fastapi.responses.JSONResponse(
                status_code=500,
                content=utils.api_result(f"Failed to store uploaded file '{safe_name}'.", False),
            )
        finally:
            await file.close()

        if total_bytes > MAX_UPLOAD_BYTES:
            _remove_file(dest_path)
            max_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
            return fastapi.responses.JSONResponse(
                status_code=413,
                content=utils.api_result(f"File '{safe_name}' exceeds the {max_mb} MB upload limit.", False),
            )

        channel.staged_uploads[upload_id] = {"name": safe_name, "path": dest_path, "created_at": time.monotonic()}
        return utils.api_result({"id": upload_id, "name": safe_name, "size": total_bytes}, True)

    @app.delete("/api/uploads/{upload_id}")
    async def delete_staged_file(upload_id: str):
        _discard(channel, upload_id)
        return utils.api_result({"id": upload_id})
