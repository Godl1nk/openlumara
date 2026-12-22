# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 09:10 +08:00 harness:Claude
"""Follow the engine log that llama-swap serves over HTTP (the same lines as its `docker logs`)."""

import asyncio
import json
import re
import time

import aiohttp

GENERATING = re.compile(r"\[strata\] (.+?): ([\d,]+) of (?:max|budget) .*?tokens, ([\d.]+) tok/s")
READING = re.compile(r"\[strata\] reading the prompt: ([\d,]+) of ([\d,]+) tokens")
DONE = re.compile(r"\[strata\] done: ([\d,]+) tokens in .*?\(([\d.]+) tok/s\)(?:.*expert cache ([\d.]+)% hit)?")

RETRY_SECONDS = 10
NOT_LLAMA_SWAP_RETRY_SECONDS = 300
MODELS_CACHE_SECONDS = 2
STALE_SECONDS = 5


def count(text):
    return int(text.replace(",", ""))


class LlamaSwap:
    def __init__(self):
        self.root = None
        self.key = None
        self.follower = None
        self._reset()

    def _reset(self):
        self.live = None
        self.last = None
        self.status = "unknown"
        self.models = []
        self.models_read_at = float("-inf")
        self.retry_at = 0

    def watch(self, url, key, ssl_context=None):
        """Follow this server's log, unless that is already happening."""
        root = (url or "").rstrip("/").removesuffix("/v1")
        if (root, key) != (self.root, self.key):
            self.close()
            self.root, self.key = root, key
            self._reset()
        self.request_options = {
            "headers": {"Authorization": f"Bearer {key}"} if key else {},
            "ssl": ssl_context or True,
            "allow_redirects": False,
        }
        if root and (self.follower is None or self.follower.done()) and time.monotonic() >= self.retry_at:
            self.follower = asyncio.create_task(self._follow())

    def close(self):
        if self.follower:
            self.follower.cancel()
            self.follower = None

    async def _follow(self):
        await self.read_models()
        if self.status == "unsupported":
            return
        self.retry_at = time.monotonic() + RETRY_SECONDS
        try:
            timeout = aiohttp.ClientTimeout(total=None, sock_connect=5)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"{self.root}/logs/stream/upstream?no-history", **self.request_options) as response:
                    if response.status == 200:
                        async for line in response.content:
                            self.read_line(line.decode(errors="replace"))
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            pass
        finally:
            self.live = None

    async def read_models(self):
        """Refresh the loaded models. Status is online, unreachable or unsupported (some other API server)."""
        now = time.monotonic()
        if now - self.models_read_at < MODELS_CACHE_SECONDS or (self.status == "unsupported" and now < self.retry_at):
            return
        self.models_read_at = now
        root, models, status = self.root, [], "unsupported"
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3)) as session:
                async with session.get(f"{root}/running", **self.request_options) as response:
                    if response.status == 200:
                        running = json.loads(await response.text())["running"]
                        models = [{"model": str(entry["model"]), "state": str(entry["state"])} for entry in running]
                        status = "online"
        except (aiohttp.ClientError, asyncio.TimeoutError):
            status = "unreachable"
        except (ValueError, TypeError, KeyError):
            pass
        if root != self.root:
            return
        self.models, self.status = models, status
        if status == "unsupported":
            self.retry_at = now + NOT_LLAMA_SWAP_RETRY_SECONDS

    def read_line(self, line):
        if match := DONE.search(line):
            self.live = None
            self.last = {
                "output": count(match[1]),
                "decode_rate": float(match[2]),
                "expert_cache": float(match[3]) if match[3] else None,
            }
        elif match := READING.search(line):
            self.live = {"at": time.monotonic(), "phase": "reading the prompt", "read": count(match[1]), "prompt": count(match[2])}
        elif match := GENERATING.search(line):
            self.live = {"at": time.monotonic(), "phase": match[1], "output": count(match[2]), "decode_rate": float(match[3])}

    def current(self):
        """The newest progress line, or None when the engine is not working."""
        if self.live and time.monotonic() - self.live["at"] < STALE_SECONDS:
            return self.live
        return None
