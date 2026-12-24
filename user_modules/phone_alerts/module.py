# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:00 +08:00 harness:Claude
"""Web Push alerts. The page that turns them on and the browser side live in webui/."""

import asyncio
import base64
import hashlib
import json
import re
import textwrap
import time
import uuid
from urllib.parse import urlsplit

import pywebpush
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

import core
import channels.webui.api as webui

# the only servers a browser can hand out as its push address
PUSH_HOSTS = (".googleapis.com", ".google.com", ".push.apple.com", ".push.services.mozilla.com", ".notify.windows.com")
MAX_DEVICES = 20
KEEP_UNDELIVERED_SECONDS = 24 * 3600
ANSWER_SECONDS = 4
DEFAULT_OPTIONS = {"replies": True, "reminders": True, "jobs": True, "heat": True, "show_text": True}


def _encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _plain(text):
    """First lines of a Markdown message as plain text."""
    text = re.sub(r"(?s)<think>.*?</think>|```.*?(?:```|$)", " ", text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(?m)^\s*(?:#+|>|[-*+])\s+|[*`]+", "", text).replace("|", " ")
    return textwrap.shorten(text, 180, placeholder="…")


class PhoneAlerts(core.module.Module):
    """Sends alerts to your phone when a reply, reminder, Pi run or research report is ready. Turn it on per device in Settings, Phone Alerts."""

    category = "utilities"
    dependencies = ["pywebpush==2.5.0"]

    async def on_ready(self):
        self.disabled_tools = ["wants", "send_alert"]  # for other modules, not for the AI
        self.saved = core.storage.StorageDict("phone_alerts", "json", file_mode=0o600)
        if not self.saved.get("private_key"):
            number = ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value
            self.saved.update(private_key=_encode(number.to_bytes(32, "big")), devices={}, options={})
            self.saved.save()

        self._tasks = set()
        self._checks = {}
        self._running = {}
        self._sockets = None

        if "webui" in self.manager.channels:
            self._spawn(self._listen(self.manager.channels["webui"]))

    async def _listen(self, channel):
        """Everything the page shows passes through broadcast(), so listening there needs no edit in the WebUI."""
        while not hasattr(channel, "websocket_manager"):
            await asyncio.sleep(.5)  # channels start after the modules
        self._sockets = channel.websocket_manager
        self._broadcast = self._sockets.broadcast

        async def watched_broadcast(message):
            try:
                self._notice(message)
            except Exception as error:
                self.log("phone_alerts", f"could not read an event: {core.detail_error(error)}")
            await self._broadcast(message)

        self._watched_broadcast = self._sockets.broadcast = watched_broadcast

    async def on_shutdown(self):
        if self._sockets is not None and self._sockets.broadcast is self._watched_broadcast:
            self._sockets.broadcast = self._broadcast
        for task in self._tasks:
            task.cancel()

    # ---- what happened

    def _notice(self, message):
        kind, chat_id = message.get("type"), message.get("chat_id")
        if chat_id in self._running and chat_id in self._sockets.stream_tasks:
            # only messages the user sent have a task; scheduled jobs stream without one
            self._running[chat_id]["by_user"] = True
        if kind == "stream_status":
            streaming = message["streaming_chat_ids"]
            for started in set(streaming) - set(self._running):
                self._running[started] = {"since": int(time.time()), "by_user": False}
            for finished in set(self._running) - set(streaming):
                self._spawn(self._reply_finished(finished, **self._running.pop(finished)))
        elif kind == "push" and chat_id not in self._running:
            self._spawn(self._pushed(chat_id, message["content"]))
        elif kind in ("ask", "confirm", "wizard"):
            question = message.get("question") or message.get("prompt") or message.get("title")
            self.send_alert("replies", "The AI needs an answer", question, self._chat_path(chat_id), chat_id)

    def _spawn(self, work):
        task = asyncio.create_task(work)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    @staticmethod
    def _chat_path(chat_id):
        return f"/#chat/{chat_id}" if chat_id else "/"

    async def _reply_finished(self, chat_id, since, by_user):
        await asyncio.sleep(1)  # the reply is saved right after its stream ends
        chat = await self._sockets.channel.chats.get(chat_id)
        if chat is None or not chat.messages.data:
            return
        last = chat.messages.data[-1]
        answered = last.get("role") == "assistant" and (last.get("_metadata") or {}).get("timestamp", 0) >= since
        if not answered and not by_user:
            return  # a scheduled job got an empty reply and tries again by itself
        text = chat.channel._extract_content(last) if answered else "The reply did not finish."
        self.send_alert(
            "replies" if by_user else "reminders", chat.get("title"), text or "Reply ready",
            self._chat_path(chat_id), chat_id, always=not by_user,
        )

    async def _pushed(self, chat_id, message):
        chat = await self._sockets.channel.chats.get(chat_id)
        text = message.get("content")
        if chat is None or not isinstance(text, str) or not text.strip():
            return
        self.send_alert(
            "reminders", chat.get("title"), text, self._chat_path(chat_id), chat_id, always=chat_id == "calendar",
        )

    # ---- sending

    def _option(self, name):
        return self.saved["options"].get(name, DEFAULT_OPTIONS[name])

    def wants(self, kind):
        return bool(self.saved["devices"]) and self._option(kind)

    def send_alert(self, kind, title, text, path="/", tag=None, always=False):
        """For other modules too. Skipped while someone is using the page, unless always is set."""
        if self.wants(kind):
            self._spawn(self._send(title, text, path, tag, always))

    async def _send(self, title, text, path, tag, always):
        if not always and await self._someone_is_here():
            return
        body = _plain(text) if self._option("show_text") else "Open the app to see it."
        alert = {"title": _plain(title)[:80] or "New alert", "body": body, "path": path, "tag": str(tag or uuid.uuid4().hex)}
        await asyncio.gather(*(self._deliver(device_id, alert) for device_id in list(self.saved["devices"])))

    async def _someone_is_here(self):
        """Ask the open pages. A locked phone or an unattended PC does not answer."""
        if self._sockets is None or not self._sockets.active_connections:
            return False
        check_id, answered = uuid.uuid4().hex, asyncio.Event()
        self._checks[check_id] = answered
        try:
            await self._broadcast({"type": "phone_alert_check", "id": check_id})
            await asyncio.wait_for(answered.wait(), ANSWER_SECONDS)
            return True
        except asyncio.TimeoutError:
            return False
        finally:
            del self._checks[check_id]

    async def _deliver(self, device_id, alert):
        """Returns what went wrong, or an empty string."""
        device = self.saved["devices"][device_id]
        try:
            await pywebpush.webpush_async(
                device["subscription"],
                json.dumps(alert),
                vapid_private_key=self.saved["private_key"],
                # push servers insist on a contact; a real one would tell them whose server this is
                vapid_claims={"sub": "mailto:noreply@example.com"},
                ttl=KEEP_UNDELIVERED_SECONDS,
                headers={"Urgency": "high"},
                timeout=20,
            )
            return ""
        except pywebpush.WebPushException as error:
            status = error.response.status if error.response is not None else 0
            if status in (404, 410):
                self.saved["devices"].pop(device_id, None)
                self.saved.save()
                problem = "This device no longer accepts alerts. Turn them on again."
            else:
                problem = f"The push server refused the alert ({status or error.message})."
        except Exception as error:
            problem = f"Could not reach the push server: {core.detail_error(error)}"
        self.log("phone_alerts", f"{device['name']}: {problem}")
        return problem

    # ---- routes

    @webui.route("status")
    async def _route_status(self, body=None, query=None):
        key = ec.derive_private_key(int.from_bytes(_decode(self.saved["private_key"]), "big"), ec.SECP256R1())
        public_key = key.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        return {
            "public_key": _encode(public_key),
            "options": {name: self._option(name) for name in DEFAULT_OPTIONS},
            "devices": [
                {"id": device_id, "name": device["name"], "added": device["added"]}
                for device_id, device in self.saved["devices"].items()
            ],
        }

    @webui.route("subscribe", method="POST")
    async def _route_subscribe(self, body=None, query=None):
        try:
            endpoint, keys = body["subscription"]["endpoint"], body["subscription"]["keys"]
            address = urlsplit(endpoint)
            valid = (
                address.scheme == "https" and address.port in (None, 443) and address.username is None
                and f".{address.hostname}".endswith(PUSH_HOSTS)
                and len(_decode(keys["p256dh"])) == 65 and len(_decode(keys["auth"])) == 16
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            valid = False
        if not valid:
            return self.result("This browser's push address is not supported.", success=False)

        devices = self.saved["devices"]
        devices.pop(str(body.get("previous")), None)
        device_id = hashlib.sha256(endpoint.encode()).hexdigest()[:16]
        if len(devices) >= MAX_DEVICES and device_id not in devices:
            return self.result("Too many devices. Remove one first.", success=False)
        devices[device_id] = {
            "name": str(body.get("name") or "Device")[:60],
            "added": int(time.time()),
            "subscription": {"endpoint": endpoint, "keys": {name: keys[name] for name in ("p256dh", "auth")}},
        }
        self.saved.save()
        return device_id

    @webui.route("remove", method="POST")
    async def _route_remove(self, body=None, query=None):
        self.saved["devices"].pop(str((body or {}).get("device")), None)
        self.saved.save()
        return True

    @webui.route("test", method="POST")
    async def _route_test(self, body=None, query=None):
        device_id = str((body or {}).get("device"))
        if device_id not in self.saved["devices"]:
            return self.result("Alerts are not on for this device.", success=False)
        problem = await self._deliver(device_id, {
            "title": "Phone alerts", "body": "Alerts work on this device.", "path": "/", "tag": "test"})
        return self.result(problem or "sent", success=not problem)

    @webui.route("options", method="POST")
    async def _route_options(self, body=None, query=None):
        changed = {name: value for name, value in (body or {}).items() if name in DEFAULT_OPTIONS and isinstance(value, bool)}
        self.saved["options"].update(changed)
        self.saved.save()
        return True

    @webui.route("here", method="POST")
    async def _route_here(self, body=None, query=None):
        answered = self._checks.get((body or {}).get("id"))
        if answered:
            answered.set()
        return True
