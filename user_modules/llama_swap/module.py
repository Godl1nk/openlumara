# -- AI GENERATED CODE (Gemini 4 Hydrogen) :: 2026-12-15 15:08 +08:00 harness:Antigravity
"""Standalone OpenLumara user module adding /unload (and /ul) to unload llama-swap models."""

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
            "description": "HTTP timeout in seconds when unloading models (5-120).",
        },
    }

    @staticmethod
    def _normalize_origin(raw_url: str) -> str:
        parsed = urllib.parse.urlsplit((raw_url or "").strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return ""
        base_path = parsed.path.rstrip("/")
        if base_path.endswith("/v1"):
            base_path = base_path[:-3]
        return f"{parsed.scheme}://{parsed.netloc}{base_path}"

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:20 +08:00 harness:Claude
    def _providers(self) -> list[dict]:
        """Every configured provider. The original OpenLumara has one endpoint instead, under `api`."""
        api = getattr(self.manager, "API", None)
        return (api.get_providers() or []) if hasattr(api, "get_providers") else []

    def _candidate_targets(self) -> list[tuple[str, str]]:
        """Collect deduplicated (origin, api_key) candidates starting with explicit settings."""
        explicit_url = self._normalize_origin(self.config.get("router_url") or "")
        explicit_key = (self.config.get("api_key") or "").strip()
        if explicit_url:
            if not explicit_key:
                for provider in self._providers():
                    if self._normalize_origin(provider.get("url") or "") == explicit_url:
                        explicit_key = (provider.get("key") or "").strip()
                        if explicit_key:
                            break
            if not explicit_key and self._normalize_origin(core.config.get("api", "url") or "") == explicit_url:
                explicit_key = (core.config.get("api", "key") or "").strip()
            return [(explicit_url, explicit_key)]

        candidates: list[tuple[str, str]] = []
        seen_origins: set[str] = set()

        def add_candidate(raw_url: str, raw_key: str):
            origin = self._normalize_origin(raw_url)
            if not origin or origin in seen_origins:
                return
            seen_origins.add(origin)
            candidates.append((origin, (raw_key or "").strip()))

        api = getattr(self.manager, "API", None)
        if api:
            active_model = api.get_model()
            if active_model and hasattr(api, "find_provider_for_model"):
                provider, _ = api.find_provider_for_model(active_model)
                if provider:
                    add_candidate(provider.get("url") or "", provider.get("key") or "")
            router_origin = getattr(api, "_router_origin", None)
            if router_origin:
                add_candidate(router_origin, core.config.get("api", "key") or "")

        add_candidate(core.config.get("api", "url") or "", core.config.get("api", "key") or "")

        for provider in self._providers():
            if provider.get("enabled", True) and not provider.get("is_image_provider", False):
                add_candidate(provider.get("url") or "", provider.get("key") or "")

        return candidates

    @staticmethod
    def _auth_headers(api_key: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {api_key}"} if api_key else {}

    async def _probe_running(self, session: aiohttp.ClientSession, origin: str, api_key: str) -> tuple[str, list[dict] | str]:
        """Return ('ok', running_list) for llama-swap endpoints, or ('auth'|'skip', reason)."""
        try:
            async with session.get(
                f"{origin}/running",
                headers=self._auth_headers(api_key),
                timeout=aiohttp.ClientTimeout(total=5),
            ) as response:
                if response.status in (401, 403):
                    return "auth", f"llama-swap authentication failed (HTTP {response.status})."
                if response.status != 200:
                    return "skip", ""
                payload = await response.json(content_type=None)
                if isinstance(payload, dict) and isinstance(payload.get("running"), list):
                    return "ok", [item for item in payload["running"] if isinstance(item, dict)]
        except (aiohttp.ClientError, ValueError, TimeoutError):
            pass
        return "skip", ""

    async def _unload_endpoint(
        self,
        session: aiohttp.ClientSession,
        origin: str,
        api_key: str,
        running_items: list[dict],
        target_model: str,
        timeout_sec: int,
    ) -> str:
        before_models = [str(item.get("model")) for item in running_items if item.get("model")]
        if target_model:
            encoded_model = urllib.parse.quote(target_model, safe="")
            endpoint = f"{origin}/api/models/unload/{encoded_model}"
        else:
            endpoint = f"{origin}/api/models/unload"

        try:
            async with session.post(
                endpoint,
                headers=self._auth_headers(api_key),
                timeout=aiohttp.ClientTimeout(total=timeout_sec),
            ) as response:
                body_text = (await response.text()).strip()
                if response.status != 200:
                    detail = f" — {body_text}" if body_text else ""
                    return f"Failed to unload on llama-swap (HTTP {response.status}){detail}"
        except (aiohttp.ClientError, TimeoutError) as error:
            return f"Failed to reach llama-swap ({type(error).__name__})."

        _, remaining_items = await self._probe_running(session, origin, api_key)
        remaining_models = (
            [str(item.get("model")) for item in remaining_items if item.get("model")]
            if isinstance(remaining_items, list)
            else []
        )

        if target_model:
            if target_model in before_models and target_model not in remaining_models:
                return f"Unloaded `{target_model}` on llama-swap."
            if target_model not in before_models and not remaining_models:
                return f"`{target_model}` was not loaded on llama-swap."
            if remaining_models:
                return f"Requested unload of `{target_model}` on llama-swap; still running: {', '.join(remaining_models)}."
            return f"Unloaded `{target_model}` on llama-swap."

        if before_models:
            stopped_list = ", ".join(before_models)
            if remaining_models:
                return f"Unloaded {stopped_list} on llama-swap; still stopping: {', '.join(remaining_models)}."
            return f"Unloaded all models on llama-swap: {stopped_list}."
        return "llama-swap is already idle (no loaded models)."

    async def _run_unload(self, args: list) -> str:
        candidates = self._candidate_targets()
        if not candidates:
            return "No llama-swap endpoint configured. Set `router_url` in llama_swap settings or configure an API provider."

        raw_timeout = self.config.get("timeout_seconds")
        timeout_sec = max(5, min(120, int(raw_timeout if raw_timeout is not None else 30)))
        target_model = " ".join(str(part) for part in (args or [])).strip()

        async with aiohttp.ClientSession() as session:
            llama_swap_targets: list[tuple[str, str, list[dict]]] = []
            auth_errors: list[str] = []

            for origin, api_key in candidates:
                status, info = await self._probe_running(session, origin, api_key)
                if status == "ok":
                    llama_swap_targets.append((origin, api_key, info))
                elif status == "auth":
                    auth_errors.append(str(info))

            if not llama_swap_targets:
                if auth_errors:
                    return "\n".join(dict.fromkeys(auth_errors))
                return "No reachable llama-swap server found."

            messages = []
            for origin, api_key, running_items in llama_swap_targets:
                messages.append(
                    await self._unload_endpoint(session, origin, api_key, running_items, target_model, timeout_sec)
                )
            return "\n".join(messages)

    @core.module.command(
        "unload",
        send_to_ai=False,
        help={
            "": "Unload all currently loaded models on llama-swap",
            "<model>": "Unload a specific model on llama-swap",
        },
    )
    async def unload(self, args: list):
        """Unload all currently loaded models on llama-swap."""
        return await self._run_unload(args)

    @core.module.command(
        "ul",
        send_to_ai=False,
        help="Alias for /unload — unload all loaded models on llama-swap",
    )
    async def unload_alias(self, args: list):
        """Alias for /unload."""
        return await self._run_unload(args)
