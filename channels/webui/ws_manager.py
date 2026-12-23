"""Websocket Manager"""

import asyncio
import time
import uuid

import fastapi
import starlette.websockets

import core

import channels.webui.utils as utils

class WebSocketManager:
    # prevent the stream from stalling forever
    SEND_TIMEOUT = 10

    def __init__(self, channel):
        self.channel = channel
        self.active_connections = []
        self.stream_tasks = {}
        self.stream_indexes = {}
        self.streaming_chat_ids = []
        self.webui_ready = False
        self.stream_states = {}
        self.streams = {}
        self.stream_order = []
        self._next_stream_id = 0
        self.stacks = {}
        self.pending_asks = {}
        self.message_queue = []
        self._queue_lock = asyncio.Lock()
        self._send_now_lock = asyncio.Lock()
        self._reserved_chat_ids = set()
        self._priority_interrupts = 0
        self._drain_task = None
        self._drain_pending = False

    def _active_slot_count(self) -> int:
        return len(set(self.streaming_chat_ids) | self._reserved_chat_ids)

    def is_chat_reserved(self, chat_id) -> bool:
        return chat_id is not None and chat_id in self._reserved_chat_ids

    def _is_chat_busy(self, chat_id, chat=None) -> bool:
        if chat_id is not None and (self.is_streaming_chat(chat_id) or chat_id in self._reserved_chat_ids):
            return True
        return chat is not None and bool(getattr(chat, "sending_message", False))

    def max_concurrent_streams(self) -> int:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:35 +08:00 harness:Antigravity
        if not core.config.get("core", "enable_concurrency", default=False):
            return 1
        try:
            return max(1, int(core.config.get("core", "concurrent_streams", default=2)))
        except (TypeError, ValueError, OverflowError):
            return 2

    def queue_snapshot(self) -> list[dict]:
        return [
            {
                "id": item["id"],
                "chat_id": item["chat_id"],
                "chat_title": item.get("chat_title") or "New chat",
                "content": item.get("content") or "",
                "file_names": list(item.get("file_names") or []),
                "created_at": item.get("created_at", 0),
            }
            for item in self.message_queue
        ]

    async def broadcast_queue_status(self):
        await self.broadcast({
            "type": "queue_status",
            "items": self.queue_snapshot(),
            "max_concurrency": self.max_concurrent_streams(),
        })

    def is_streaming_chat(self, chat_id):
        return chat_id is not None and chat_id in self.streaming_chat_ids

    def get_stream_state(self, chat_id):
        if chat_id is None:
            return "idle"
        return self.stream_states.get(chat_id, "idle")

    async def resolve_chat_titles(self):
        titles = {}
        for chat_id in list(self.streaming_chat_ids):
            chat = await self.channel.chats.get(chat_id)
            if chat is not None:
                titles[chat_id] = chat.get("title")
        return titles

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 17:30 +08:00 harness:Claude
    def selected_model(self):
        """What every open page should show as the model, whoever switched it"""
        api = self.channel.manager.API
        name = api.get_model()
        _, options = api.find_provider_for_model(name)
        return {
            "name": name,
            "provider_id": api.selected_provider_id(),
            "thinking_effort": (options or {}).get("thinking_effort"),
            "max_context": api.get_max_context(name),
        }

    async def broadcast_stream_status(self):
        await self.broadcast({
            "type": "stream_status",
            "streaming_chat_ids": list(self.streaming_chat_ids),
            "chat_titles": await self.resolve_chat_titles(),
            "chat_states": dict(self.stream_states),
            "model": self.selected_model(),
        })

    async def register_stream(self, chat_id):
        if chat_id is None:
            return False
        if chat_id in self.streaming_chat_ids:
            return False

        self.streaming_chat_ids.append(chat_id)
        await self.broadcast_stream_status()
        return True

    async def unregister_stream(self, chat_id):
        if chat_id in self.streaming_chat_ids:
            self.streaming_chat_ids.remove(chat_id)
            self.channel.chat_namer.start(chat_id)
            await self.broadcast_stream_status()
            self._schedule_drain()

    def _schedule_drain(self):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-17 17:06 +08:00 harness:Antigravity
        # Ensures background streams (scheduler, subagents, direct push_stream) always drain queued user messages.
        if self._priority_interrupts > 0 or not self.message_queue:
            return
        self._drain_pending = True
        if self._drain_task is not None and not self._drain_task.done():
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        self._drain_task = loop.create_task(self._run_scheduled_drain())

    async def _run_scheduled_drain(self):
        try:
            while self._drain_pending:
                self._drain_pending = False
                # Yield one tick so push_stream callers (e.g. scheduler) finish appending their final message first.
                await asyncio.sleep(0)
                await self._drain_queue()
        except asyncio.CancelledError:
            raise
        except Exception as error:
            self.channel.log(self.channel.name, f"Queue drain error: {core.detail_error(error)}")
        finally:
            if self._drain_task is asyncio.current_task():
                self._drain_task = None

    def begin_stream(self, chat_id=None):
        self._next_stream_id += 1
        stream_id = self._next_stream_id
        stack = self.stacks.setdefault(chat_id, [])
        parent = stack[-1] if stack else None

        attach_step = 0
        if parent is not None:
            parent_steps = self.streams.get(parent, {}).get("steps", {})
            if parent_steps:
                attach_step = max(parent_steps.keys())

        self.streams[stream_id] = {
            "steps": {},
            "final": [],
            "parent": parent,
            "attach_step": attach_step,
            "chat_id": chat_id,
        }
        self.stream_order.append(stream_id)
        stack.append(stream_id)
        return stream_id, parent, attach_step

    def end_stream(self, stream_id):
        chat_id = self.streams.get(stream_id, {}).get("chat_id")
        stack = self.stacks.get(chat_id)
        if stack and stream_id in stack:
            stack.remove(stream_id)

    def reset_streams(self, chat_id):
        for stream_id in list(self.stream_order):
            if self.streams.get(stream_id, {}).get("chat_id") != chat_id:
                continue
            self.streams.pop(stream_id, None)
            self.stream_order.remove(stream_id)

        self.stacks.pop(chat_id, None)

    def _buffer(self, stream_id):
        return self.streams[stream_id]

    def record_step_snapshot(self, stream_id, step: dict):
        """track the newest snapshot of one streaming step (upsert by number)"""
        self._buffer(stream_id)["steps"][step.get("step")] = step

    def record_final_snapshot(self, stream_id, messages: list):
        """track the newest final-bubble snapshot"""
        self._buffer(stream_id)["final"] = messages

    def apply_step_delta(self, stream_id, delta: dict):
        """fold a streaming append into the stored step snapshot, so a
        mid-stream reconnect replay stays current between checkpoints"""
        step = self._buffer(stream_id)["steps"].get(delta.get("step"))
        if step is None:
            return

        for append in delta.get("append", []):
            if append.get("field") == "reasoning_content":
                step["reasoning_content"] = (step.get("reasoning_content") or "") + append["text"]
            elif append.get("field") == "tool_response":
                for tool in step.get("tool_calls", []):
                    if tool.get("id") == append.get("id"):
                        meta = tool.setdefault("_metadata", {})
                        meta["response"] = (meta.get("response") or "") + append["text"]
                        break

    def apply_final_delta(self, stream_id, delta: dict):
        final = self._buffer(stream_id)["final"]
        if not final:
            return
        last = final[-1]
        last["content"] = (last.get("content") or "") + delta["text"]

    async def push_context_update(self, chat_id, connection=None):
        if chat_id is None:
            return

        try:
            chat = await self.channel.chats.get(chat_id)
            if chat is None:
                return

            size = utils.serialize_for_json(await chat.context.get_size())
            messages = [
                {"type": "token_usage", "content": size["total_tokens"], "source": "estimation", "chat_id": chat_id},
                {"type": "context_size", "content": size, "chat_id": chat_id},
            ]

            for message in messages:
                if connection is not None:
                    await connection.send_json(message)
                else:
                    await self.broadcast(message)
        except Exception as e:
            self.channel.log(self.channel.name, f"error pushing context update: {core.detail_error(e)}")

    async def set_stream_state(self, state: str, chat_id):
        if chat_id is None:
            return

        previous = self.stream_states.get(chat_id)

        if previous == state:
            return

        self.stream_states[chat_id] = state

        if state == "idle":
            self.stream_states.pop(chat_id, None)

        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-04 07:55 +08:00 harness:Antigravity
        # Guard against wiping an active root buffer opened by push_stream before user_message
        if state == "idle" or (state == "message_sending" and not self.stacks.get(chat_id)):
            self.reset_streams(chat_id)

        await self.broadcast({
            "type": "stream_state",
            "state": state,
            "chat_id": chat_id,
        })

    def _lane_for_buffer(self, stream_id, buf):
        lane = {"stream_id": stream_id}
        if buf.get("chat_id") is not None:
            lane["chat_id"] = buf.get("chat_id")
        if buf.get("parent") is not None:
            lane["parent_id"] = buf["parent"]
            lane["attach_step"] = buf.get("attach_step", 0)
        return lane

    async def send_chat_snapshot(self, websocket, chat_id):
        if chat_id is None:
            return

        state = self.get_stream_state(chat_id) if self.is_streaming_chat(chat_id) else "idle"
        await websocket.send_json({
            "type": "stream_state",
            "state": state,
            "chat_id": chat_id,
        })

        for ask in list(self.pending_asks.values()):
            if ask.get("chat_id") in (None, chat_id) and not ask["future"].done():
                await websocket.send_json(ask["event"])

        if not self.is_streaming_chat(chat_id):
            return

        active_stack = self.stacks.get(chat_id) or []
        for stream_id in sorted(self.stream_order):
            buf = self.streams.get(stream_id)
            if not buf or buf.get("chat_id") != chat_id:
                continue

            lane = self._lane_for_buffer(stream_id, buf)
            for step_num in sorted(buf["steps"]):
                await websocket.send_json({
                    "type": "turn_step",
                    "step": buf["steps"][step_num],
                    **lane,
                })
            await websocket.send_json({
                "type": "turn_final",
                "messages": buf["final"],
                **lane,
            })
            if "parent_id" in lane and stream_id not in active_stack:
                await websocket.send_json({
                    "type": "turn_lane_end",
                    "stream_id": stream_id,
                    "chat_id": chat_id,
                })

    async def send_stream_snapshot(self, websocket, chat_id=None):
        await websocket.send_json({
            "type": "stream_status",
            "streaming_chat_ids": list(self.streaming_chat_ids),
            "chat_titles": await self.resolve_chat_titles(),
            "chat_states": dict(self.stream_states),
            "model": self.selected_model(),
        })
        await websocket.send_json({
            "type": "queue_status",
            "items": self.queue_snapshot(),
            "max_concurrency": self.max_concurrent_streams(),
        })
        await self.send_chat_snapshot(websocket, chat_id)

    async def connect(self, websocket: fastapi.WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

        await websocket.send_json({"type": "ready"})
        await self.send_stream_snapshot(websocket)

    def disconnect(self, websocket: fastapi.WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def queue_ready_signal(self):
        while not self.webui_ready:
            await asyncio.sleep(0.1)
        await self.broadcast({"type": "ready"})

    def send_ready_signal(self):
        self.webui_ready = True

    async def send_to(self, websocket, message: dict):
        try:
            if websocket.client_state == starlette.websockets.WebSocketState.CONNECTED:
                await websocket.send_json(message)
        except Exception:
            pass

    async def broadcast(self, message: dict):
        """broadcast a websocket event to all connected clients.

        -- AI GENERATED CODE (Qwen3.8-Flash-Next-Gufo) :: (2026-11-24) harness:openlumara
        sends run concurrently: one stalled client (backgrounded tab, full
        socket buffer) used to hold up delivery to every other client for up
        to SEND_TIMEOUT seconds per broadcast event."""
        async def _send(connection):
            try:
                if connection.client_state == starlette.websockets.WebSocketState.CONNECTED:
                    await asyncio.wait_for(
                        connection.send_json(message), timeout=self.SEND_TIMEOUT
                    )
            except Exception:
                return connection
            return None

        results = await asyncio.gather(
            *(_send(connection) for connection in list(self.active_connections))
        )

        for conn in results:
            if conn is None:
                continue
            self.disconnect(conn)
            try:
                await asyncio.wait_for(conn.close(), timeout=2)
            except Exception:
                pass

    async def _stream_task(self, chat, message: str, index, files: list = None, interrupt: bool = False):
        chat_id = chat.get("id")
        me = asyncio.current_task()

        try:
            await chat.push_stream(
                chat.send_stream(
                    message=message,
                    files=files,
                    commands_authorized=self.channel.config.get("enable_admin_settings", False),
                    interrupt=interrupt
                )
            )
        finally:
            if self.stream_tasks.get(chat_id) is not me:
                return

            self.stream_tasks.pop(chat_id, None)
            self.stream_indexes.pop(chat_id, None)

            await self.broadcast({
                "type": "stream_complete",
                "chat_id": chat_id,
                "revision": getattr(chat.messages, "revision", None),
            })
            await self.set_stream_state("idle", chat_id)
            await self.unregister_stream(chat_id)
            await self._drain_queue()

    def _is_command_message(self, message) -> bool:
        if not isinstance(message, str):
            return False
        cmd_prefix = (core.config.get("core", "cmd_prefix") or "/").strip().lower()
        return bool(cmd_prefix) and message.strip().lower().startswith(cmd_prefix)

    async def _abort_chat_stream(self, channel, target_chat_id: str) -> bool:
        target_chat = await channel.chats.get(target_chat_id) if target_chat_id else None
        old_task = self.stream_tasks.get(target_chat_id)
        drained = True
        if target_chat is not None:
            drained = await target_chat.abort()
        if not drained and old_task is not None and not old_task.done():
            old_task.cancel()
        if old_task is not None and not old_task.done():
            await asyncio.gather(old_task, return_exceptions=True)
        if target_chat is not None and getattr(target_chat, "sending_message", False):
            try:
                await asyncio.wait_for(target_chat._chain_idle.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                pass
        if self.stream_tasks.get(target_chat_id) is old_task:
            self.stream_tasks.pop(target_chat_id, None)
            self.stream_indexes.pop(target_chat_id, None)
        self._reserved_chat_ids.discard(target_chat_id)
        if self.is_streaming_chat(target_chat_id):
            await self.set_stream_state("idle", target_chat_id)
            await self.unregister_stream(target_chat_id)
        return target_chat is None or not getattr(target_chat, "sending_message", False)

    async def enqueue_or_start(self, channel, websocket, chat_id: str, message: str, files: dict = None, send_now: bool = False) -> bool:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:52 +08:00 harness:Antigravity
        chat = await channel.chats.get(chat_id) if chat_id else None
        if chat is None:
            await self.send_to(websocket, {
                "type": "error",
                "error": "the send targeted no valid chat - nothing was sent"
            })
            return False

        # Clearing a chat also clears any pending queued follow-ups for that chat.
        if isinstance(message, str) and message.strip().lower() == "/clear":
            await self.clear_queued(chat_id=chat_id)

        # Slash commands do not consume LLM inference slots when this chat is idle.
        if self._is_command_message(message):
            run_command_now = False
            async with self._queue_lock:
                if not self._is_chat_busy(chat_id, chat):
                    self._reserved_chat_ids.add(chat_id)
                    run_command_now = True
            if run_command_now:
                return await self.start_stream(channel, websocket, chat_id, message=message, files=files, interrupt=False, reserved=True)

        if send_now:
            async with self._send_now_lock:
                self._priority_interrupts += 1
                reserved_slot = False
                try:
                    if self._is_chat_busy(chat_id, chat):
                        drained = await self._abort_chat_stream(channel, chat_id)
                        if not drained:
                            await self.send_to(websocket, {
                                "type": "error",
                                "error": "Previous response is still stopping. Please try again in a moment."
                            })
                            return False
                    else:
                        while self._active_slot_count() >= self.max_concurrent_streams():
                            blocking_id = self.streaming_chat_ids[0] if self.streaming_chat_ids else None
                            if not blocking_id:
                                break
                            drained = await self._abort_chat_stream(channel, blocking_id)
                            if not drained:
                                await self.send_to(websocket, {
                                    "type": "error",
                                    "error": "Active response is still stopping. Please try again in a moment."
                                })
                                return False

                    async with self._queue_lock:
                        if self._is_chat_busy(chat_id, chat):
                            await self.send_to(websocket, {
                                "type": "error",
                                "error": "This chat is still busy. Please try again."
                            })
                            return False
                        self._reserved_chat_ids.add(chat_id)
                        reserved_slot = True

                    started = await self.start_stream(channel, websocket, chat_id, message=message, files=files, interrupt=True, reserved=True)
                    reserved_slot = False
                    return started
                finally:
                    if reserved_slot:
                        self._reserved_chat_ids.discard(chat_id)
                    self._priority_interrupts -= 1
                    if self._priority_interrupts == 0:
                        self._schedule_drain()

        async with self._queue_lock:
            chat_busy = self._is_chat_busy(chat_id, chat)
            slots_full = self._active_slot_count() >= self.max_concurrent_streams()
            if chat_busy or slots_full:
                self.message_queue.append({
                    "id": uuid.uuid4().hex[:10],
                    "chat_id": chat_id,
                    "chat_title": chat.get("title") or "New chat",
                    "content": message or "",
                    "files": files,
                    "file_names": list(files.keys()) if isinstance(files, dict) else [],
                    "created_at": time.time(),
                    "websocket": websocket,
                })
                await self.broadcast_queue_status()
                return True
            self._reserved_chat_ids.add(chat_id)

        return await self.start_stream(channel, websocket, chat_id, message=message, files=files, interrupt=False, reserved=True)

    async def send_queued_now(self, channel, websocket, item_id: str):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-18 18:32 +08:00 harness:Antigravity
        target_id = str(item_id or "").strip()
        if not target_id:
            return
        popped = None
        async with self._queue_lock:
            for idx, entry in enumerate(self.message_queue):
                if entry["id"] == target_id:
                    popped = self.message_queue.pop(idx)
                    break
            if popped is not None:
                await self.broadcast_queue_status()
        if popped is None:
            return
        started = await self.enqueue_or_start(
            channel,
            websocket or popped.get("websocket"),
            popped["chat_id"],
            message=popped.get("content") or "",
            files=popped.get("files"),
            send_now=True,
        )
        if not started and await channel.chats.get(popped["chat_id"]) is not None:
            async with self._queue_lock:
                self.message_queue.insert(0, popped)
                await self.broadcast_queue_status()
            self._schedule_drain()

    async def remove_queued(self, item_id: str) -> bool:
        target_id = str(item_id or "").strip()
        if not target_id:
            return False
        removed = False
        async with self._queue_lock:
            before = len(self.message_queue)
            self.message_queue = [entry for entry in self.message_queue if entry["id"] != target_id]
            removed = len(self.message_queue) != before
            if removed:
                await self.broadcast_queue_status()
        return removed

    async def clear_queued(self, chat_id: str = None) -> int:
        async with self._queue_lock:
            before = len(self.message_queue)
            if chat_id:
                self.message_queue = [entry for entry in self.message_queue if entry["chat_id"] != chat_id]
            else:
                self.message_queue = []
            removed = before - len(self.message_queue)
            if removed:
                await self.broadcast_queue_status()
        return removed

    async def _drain_queue(self):
        if self._priority_interrupts > 0:
            return
        while True:
            next_item = None
            async with self._queue_lock:
                if self._priority_interrupts > 0:
                    return
                if self._active_slot_count() >= self.max_concurrent_streams():
                    return
                for idx, entry in enumerate(self.message_queue):
                    cid = entry["chat_id"]
                    if self.is_streaming_chat(cid) or cid in self._reserved_chat_ids:
                        continue
                    chat = await self.channel.chats.get(cid)
                    if chat is None:
                        self.message_queue.pop(idx)
                        await self.broadcast_queue_status()
                        next_item = "retry"
                        break
                    if chat.sending_message:
                        continue
                    next_item = self.message_queue.pop(idx)
                    self._reserved_chat_ids.add(cid)
                    await self.broadcast_queue_status()
                    break
            if next_item == "retry":
                continue
            if next_item is None:
                return
            await self.start_stream(
                self.channel,
                next_item.get("websocket"),
                next_item["chat_id"],
                message=next_item.get("content") or "",
                files=next_item.get("files"),
                interrupt=False,
                from_queue=True,
                reserved=True,
            )

    async def _notify_client_or_broadcast(self, websocket, payload: dict):
        if websocket is not None and getattr(websocket, "client_state", None) == starlette.websockets.WebSocketState.CONNECTED:
            await self.send_to(websocket, payload)
        else:
            await self.broadcast(payload)

    async def start_stream(self, channel, websocket, chat_id: str, message: str, files: list = None, regenerate_from=None, interrupt: bool = False, from_queue: bool = False, reserved: bool = False) -> bool:
        try:
            chat = await channel.chats.get(chat_id) if chat_id else None
            if chat is None:
                await self._notify_client_or_broadcast(websocket, {
                    "type": "error",
                    "error": "the send targeted no valid chat - nothing was sent"
                })
                return False

            # -- AI GENERATED CODE (GPT-6) :: 2026-12-06 10:10 +08:00 harness:Codex
            if interrupt and (chat.sending_message or self.is_streaming_chat(chat_id)):
                old = self.stream_tasks.get(chat_id)
                if await chat.abort() and old is not None:
                    await asyncio.gather(old, return_exceptions=True)

            if chat.sending_message or not await self.register_stream(chat_id):
                await self._notify_client_or_broadcast(websocket, {
                    "type": "message_blocked",
                    "streaming_chat_ids": list(self.streaming_chat_ids),
                    "content": message if regenerate_from is None else None,
                    "chat_id": chat_id,
                    "error": "This chat is still busy. Please try again."
                })
                return False
        finally:
            if reserved:
                self._reserved_chat_ids.discard(chat_id)

        try:
            if not from_queue:
                await channel.chats.set_focus(chat_id)
            if regenerate_from is not None:
                await chat.messages.delete_from(regenerate_from)
                await self.broadcast({"type": "sync", "chat_id": chat_id})
            await self.set_stream_state("message_sending", chat_id)
            next_index = len(await chat.messages.get())
            self.stream_indexes[chat_id] = next_index
            self.stream_tasks[chat_id] = asyncio.create_task(self._stream_task(chat, message, next_index, files=files, interrupt=interrupt))
            return True
        except asyncio.CancelledError:
            self.stream_tasks.pop(chat_id, None)
            self.stream_indexes.pop(chat_id, None)
            await self.set_stream_state("idle", chat_id)
            await self.unregister_stream(chat_id)
            raise
        except Exception as e:
            self.stream_tasks.pop(chat_id, None)
            self.stream_indexes.pop(chat_id, None)
            await self.set_stream_state("idle", chat_id)
            await self.unregister_stream(chat_id)
            channel.log(channel.name, f"Background stream error: {core.detail_error(e)}")
            await self._notify_client_or_broadcast(websocket, {"type": "error", "error": "Could not start the chat response."})
            return False
