"""The /ws websocket endpoint"""

import json
import time
import base64

import fastapi

import core

import channels.webui.utils as utils
import channels.webui.chat_ops as chat_ops
import channels.webui.routes.uploads as uploads_routes

def register(app, channel):
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: fastapi.WebSocket):
        # check the origin of the request and reject if it's foreign
        ws_origin = websocket.headers.get("origin")
        if ws_origin and channel._origin_allowed(ws_origin, host_header=websocket.headers.get("host") or "") is False:
            channel.log(channel.name, f"websocket handshake rejected! foreign origin '{ws_origin}'. if this webui runs behind a proxy/tunnel, add your origin address to the allowed_domains setting")
            await websocket.close(code=4003, reason="Foreign origin")
            return

        # WebSocket auth check (only when login is enforceable -- see
        # channel.auth_enforced)
        if channel.auth_enforced:
            ws_session = websocket.scope.get("session") or {}
            # -- AI GENERATED CODE (Qwen3-Coder Next) :: (11-06-2026) harness:openlumara
            # credential fingerprint must match too (see server.auth_middleware)
            if (
                not ws_session.get("authenticated", False)
                or ws_session.get("creds_fp") != channel.credentials_fingerprint
            ):
                client_ip = utils.trusted_client_ip(websocket)
                now = time.time()

                if client_ip in channel.login_attempts:
                    channel.login_attempts[client_ip] = [
                        t for t in channel.login_attempts[client_ip] if now - t < 900
                    ]
                    if len(channel.login_attempts[client_ip]) >= 5:
                        channel.log(channel.name, f"websocket handshake rejected: rate limited ({client_ip})")
                        await websocket.close(code=4001, reason="Rate limited")
                        return

                channel.log(channel.name, f"websocket handshake rejected: session not authenticated (cookie_present={channel.session_cookie_name in websocket.cookies}, client={client_ip})")
                await websocket.close(code=4001, reason="Unauthorized")
                return

        ws_mgr = channel.websocket_manager
        await ws_mgr.connect(websocket)

        async def send_error(text):
            await ws_mgr.send_to(websocket, {"type": "error", "error": text})

        async def chat_from_payload(data):
            """every state-changing command must name its chat explicitly"""
            chat_id = data.get("chat_id")
            if not chat_id:
                await send_error("this command needs a chat_id")
                return None

            chat = await channel.chats.get(str(chat_id))
            if chat is None:
                await send_error(f"chat '{chat_id}' no longer exists")
                return None

            return chat

        try:
            while True:
                data_text = await websocket.receive_text()

                try:
                    data = json.loads(data_text)
                    msg_type = data.get("type")

                    match msg_type:
                        case "ping":
                            # keepalive ping
                            await websocket.send_json({"type": "pong"})
                        case "stop":
                            chat = await chat_from_payload(data)
                            if chat is not None:
                                # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 18:59 +08:00 harness:Antigravity
                                await chat.cancel_active_turn()

                        case "reload_messages":
                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue
                            await ws_mgr.broadcast({
                                "type": "sync",
                                "chat_id": chat.get("id"),
                            })

                        case "rename":
                            new_title = data.get("title")
                            if not new_title:
                                continue

                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue
                            await chat_ops.op_chat_rename(channel, new_title, chat_id=chat.get("id"))

                        case "switch_chat":
                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue
                            success = await chat_ops.op_chat_switch(channel, chat.get("id"))
                            if not success:
                                await send_error("Failed to load chat")

                        case "attach_stream":
                            chat_id = data.get("chat_id")
                            await ws_mgr.send_stream_snapshot(websocket, chat_id)
                            await ws_mgr.push_context_update(chat_id, connection=websocket)

                        case "new_chat":
                            await chat_ops.op_chat_new(channel)

                        case "chat_delete":
                            chat_id = data.get("chat_id")
                            if not chat_id:
                                await send_error("chat_delete needs a chat_id")
                                continue

                            await ws_mgr.clear_queued(chat_id=str(chat_id))
                            if not await chat_ops.op_chat_delete(channel, chat_id):
                                await send_error("Chat is missing or still streaming.")

                        case "user_message":
                            text = data.get("content")
                            files_data = data.get("files")
                            upload_ids = data.get("upload_ids")

                            if not text and not files_data and not upload_ids:
                                continue

                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue

                            files_dict = None
                            if upload_ids or files_data:
                                if not channel.config.get("enable_file_upload", True):
                                    await send_error("File uploads are disabled")
                                    continue

                                if upload_ids:
                                    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:14 +08:00 harness:Antigravity
                                    files_dict, upload_error = uploads_routes.consume_uploads(channel, upload_ids)
                                    if upload_error:
                                        await send_error(upload_error)
                                        continue
                                else:
                                    files_dict = {
                                        f["name"]: base64.b64decode(f["data"])
                                        for f in files_data
                                    }

                            await ws_mgr.enqueue_or_start(
                                channel,
                                websocket,
                                chat.get("id"),
                                message=text,
                                files=files_dict,
                                send_now=bool(data.get("send_now")),
                            )

                        case "queue_send_now":
                            await ws_mgr.send_queued_now(channel, websocket, data.get("id"))

                        case "queue_remove":
                            await ws_mgr.remove_queued(data.get("id"))

                        case "queue_clear":
                            await ws_mgr.clear_queued(chat_id=data.get("chat_id"))

                        case "message_edit":
                            index = data.get("index")
                            if not isinstance(index, int) or index < 0:
                                await send_error("invalid message index")
                                continue

                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue

                            message = await chat.messages.get(index)
                            if message is None:
                                await send_error("message not found")
                                continue

                            message["content"] = data.get("content")
                            await chat.messages.edit(index, message)

                            await ws_mgr.broadcast({
                                "type": "sync",
                                "chat_id": chat.get("id"),
                            })

                        case "message_delete":
                            index = data.get("index")
                            if not isinstance(index, int) or index < 0:
                                await send_error("invalid message index")
                                continue

                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue

                            await chat.messages.delete_from(index)
                            await ws_mgr.broadcast({
                                "type": "sync",
                                "chat_id": chat.get("id"),
                            })

                        case "ask_answer":
                            ask = ws_mgr.pending_asks.get(data.get("id"))
                            if ask and ask.get("chat_id") in (None, data.get("chat_id")) and not ask["future"].done():
                                # -- AI GENERATED CODE (GPT-6) :: 2026-11-30 19:01 +08:00 harness:Codex
                                ask["future"].set_result(data.get("answer", ""))
                        case "message_regenerate":
                            index = data.get("index")
                            if not isinstance(index, int) or index < 0:
                                await send_error("invalid message index")
                                continue

                            chat = await chat_from_payload(data)
                            if chat is None:
                                continue

                            chat_id = chat.get("id")
                            last_user_message_index = await chat.messages.get_last_message_with_role("user", cutoff_index=index)

                            if last_user_message_index == -1:
                                await send_error("Could not regenerate message (no preceding user message found)")
                                continue

                            user_message = await chat.messages.get(last_user_message_index)

                            async with ws_mgr._queue_lock:
                                if ws_mgr._is_chat_busy(chat_id, chat) or ws_mgr._active_slot_count() >= ws_mgr.max_concurrent_streams():
                                    await ws_mgr.send_to(websocket, {
                                        "type": "message_blocked",
                                        "streaming_chat_ids": list(ws_mgr.streaming_chat_ids),
                                        "content": None,
                                        "chat_id": chat_id,
                                        "error": "Cannot regenerate while another stream is running."
                                    })
                                    continue
                                ws_mgr._reserved_chat_ids.add(chat_id)

                            await ws_mgr.start_stream(channel, websocket, chat_id, user_message.get("content"),
                                                      regenerate_from=last_user_message_index, reserved=True)

                        case _:
                            channel.log(channel.name, f"Unknown websocket command received: {msg_type}")

                except json.JSONDecodeError:
                    pass
                except Exception as e:
                    channel.log(channel.name, f"WebSocket command error: {core.detail_error(e)}")

        except fastapi.WebSocketDisconnect as e:
            ws_mgr.disconnect(websocket)
        except Exception as e:
            channel.log(channel.name, f"WebSocket error: {core.detail_error(e)}")
            ws_mgr.disconnect(websocket)
