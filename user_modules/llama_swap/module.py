# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:10 +08:00 harness:Claude
"""Adds /unload (and /ul) to unload the models of a llama-swap server."""

import urllib.parse

import aiohttp

import core


class LlamaSwap(core.module.Module):
    """Manage loaded models on a llama-swap inference router via slash commands."""

    category = "utilities"
    settings = {
        "router_url": {
            "default": "",
            "description": "Optional llama-swap base URL (blank auto-discovers from configured providers).",
        },
        "api_key": {
            "default": "",
            "description": "Optional llama-swap API key (blank inherits from matching provider).",
        },
        "timeout_seconds": {
            "default": 30,
            "min": 5,
            "max": 120,
            "description": "How long to wait for the models to unload, in seconds.",
        },
    }

    @staticmethod
    def _origin(url) -> str:
        return (url or "").strip().rstrip("/").removesuffix("/v1")

    def _servers(self) -> dict[str, str]:
        """The addresses that may be a llama-swap server, with their keys."""
        api = self.manager.API
        known = [(core.config.get("api", "url"), core.config.get("api", "key"))]
        # the original OpenLumara has one endpoint, under `api`, instead of providers
        if hasattr(api, "get_providers"):
            known = [(provider["url"], provider.get("key")) for provider in api.get_providers() if provider["enabled"]] + known
        servers = {}
        for url, key in known:
            if url:
                servers.setdefault(self._origin(url), key)

        if self.config.get("router_url"):
            origin = self._origin(self.config.get("router_url"))
            return {origin: self.config.get("api_key") or servers.get(origin)}
        return servers

    async def _running(self, session, origin) -> list[str] | None:
        """Names of the loaded models, None if this is not a llama-swap server."""
        try:
            async with session.get(f"{origin}/running", timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status in (401, 403):
                    raise PermissionError(f"llama-swap did not accept the API key (HTTP {response.status}).")
                return [entry["model"] for entry in (await response.json(content_type=None))["running"]]
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError):
            return None

    async def _unload(self, origin, key, model) -> str | None:
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        async with aiohttp.ClientSession(headers=headers) as session:
            loaded = await self._running(session, origin)
            if loaded is None:
                return None
            if not loaded:
                return "llama-swap is already idle (no loaded models)."
            path = "/api/models/unload" + (f"/{urllib.parse.quote(model, safe='')}" if model else "")
            timeout = aiohttp.ClientTimeout(total=self.config.get("timeout_seconds"))
            async with session.post(origin + path, timeout=timeout) as response:
                if response.status != 200:
                    return f"llama-swap could not unload (HTTP {response.status}): {(await response.text())[:300]}"
            left = await self._running(session, origin) or []
            gone = [name for name in loaded if name not in left]
            return " ".join(filter(None, [
                f"Unloaded {', '.join(gone)} on llama-swap." if gone else "",
                f"Still running: {', '.join(left)}." if left else "",
            ]))

    @core.module.command("unload", send_to_ai=False, help={
        "": "Unload all currently loaded models on llama-swap",
        "<model>": "Unload a specific model on llama-swap",
    })
    async def unload(self, args: list):
        """Unload the models that llama-swap has loaded."""
        answers, problems = [], []
        for origin, key in self._servers().items():
            try:
                answers.append(await self._unload(origin, key, " ".join(args)))
            except (aiohttp.ClientError, TimeoutError, PermissionError) as error:
                problems.append(str(error) or "llama-swap took too long to answer.")
        # other servers may refuse the question too, so problems only count when no llama-swap answered
        return "\n".join(list(filter(None, answers)) or problems) or "No reachable llama-swap server found."

    @core.module.command("ul", send_to_ai=False, help="Alias for /unload")
    async def unload_alias(self, args: list):
        return await self.unload(args)
