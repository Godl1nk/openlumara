# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:10 +08:00 harness:Claude
import aiohttp

import core
import channels.webui.api as webui


DEFAULT_INSTRUCTION = """Rewrite the text below so it reads like a person wrote it, not a language model.

Reorganize it as you see fit. Vary sentence length on purpose. Cut hedging,
throat-clearing, and any sentence that only announces what comes next.
Prefer the concrete word over the abstract one. It is fine to sound uneven.

Every fact, number, unit, date, name and quotation must survive unchanged."""

DEFAULT_SEPARATOR = "\n\n### Rewritten:\n\n"


class Humanizer(core.module.Module):
    """Rewrite AI-sounding drafts with jialinyyzz/humanizer while preserving facts."""

    category = "writing"

    settings = {
        "model": {
            "type": "model_select",
            "default": "",
            "description": "Model to use, picked from the models you have set up. For `jialinyyzz/humanizer`, add its server as a provider in Settings → API, then select the model here. Leave empty to use the active chat model."
        },
        "api_style": {
            "type": "select",
            "default": "openai",
            "options": {
                "openai": "OpenAI-compatible `/v1/completions` endpoint (llama-swap, vLLM, etc.)",
                "llama_cpp": "llama.cpp native `/completion` endpoint",
                "ollama": "Ollama `/api/generate` endpoint"
            },
            "description": "Completion API exposed by the selected model's provider. Humanizer models use text completion, not chat completions."
        },
        "base_url": {
            "type": "text",
            "default": "",
            "description": "Fallback endpoint used only when the selected model is not listed under any provider. Leave empty to use the core API URL."
        },
        "api_key": {
            "type": "text",
            "default": "",
            "description": "Fallback key for the fallback endpoint. Leave empty to use the core API key."
        },
        "request_timeout": {
            "type": "number",
            "default": 900,
            "min": 10,
            "step": 10,
            "description": "Maximum seconds to wait for a rewrite. Long local generations can take several minutes. AI tool calls are also capped by Core → Tool Timeout; use `/humanize` for long drafts or raise that limit."
        },
        "max_input_chars": {
            "type": "number",
            "default": 20000,
            "min": 1,
            "step": 1000,
            "description": "Reject drafts longer than this before sending them to the model. The default stays within the model's 8192-token context when combined with the default output limit."
        },
        "max_output_tokens": {
            "type": "number",
            "default": 2048,
            "min": 1,
            "step": 128,
            "description": "Maximum number of tokens generated for the rewritten text."
        },
        "temperature": {
            "type": "number",
            "default": 1.0,
            "min": 0.0,
            "max": 2.0,
            "step": 0.05,
            "description": "The model card recommends 1.0."
        },
        "top_p": {
            "type": "number",
            "default": 0.95,
            "min": 0.0,
            "max": 1.0,
            "step": 0.01,
            "description": "The model card recommends 0.95."
        },
        "top_k": {
            "type": "number",
            "default": 0,
            "min": 0,
            "step": 1,
            "description": "The model card requires top-k to be disabled (0)."
        },
        "min_p": {
            "type": "number",
            "default": 0.0,
            "min": 0.0,
            "max": 1.0,
            "step": 0.01,
            "description": "The model card requires min-p to be disabled (0)."
        },
        "repeat_penalty": {
            "type": "number",
            "default": 1.0,
            "min": 0.0,
            "step": 0.05,
            "description": "The model card recommends no repetition penalty (1.0)."
        },
        "prompt_instruction": {
            "type": "long_text",
            "default": DEFAULT_INSTRUCTION,
            "description": "Instruction prepended to every draft. The default is the exact instruction from the model repository."
        },
        "prompt_separator": {
            "type": "long_text",
            "default": DEFAULT_SEPARATOR,
            "description": "Text inserted after the draft. The default `### Rewritten:` marker comes from the model repository."
        }
    }

    def _target(self):
        """The model, its endpoint and key."""
        chat_model = core.config.get("model", "name")
        model = self.config.get("model") or chat_model
        if not model:
            raise ValueError("No model selected. Pick one in the Humanizer settings or a chat model.")

        # the original OpenLumara has one endpoint, under `api`, instead of providers
        api = self.manager.API
        if hasattr(api, "find_provider_for_model"):
            provider, entry = api.find_provider_for_model(model)
            if provider:
                return entry["id"], provider["url"], provider.get("key")
            if model == chat_model and core.config.get("model", "provider_id"):
                raise ValueError("Selected chat provider or model is unavailable.")

        if self.config.get("base_url"):
            return model, self.config.get("base_url"), self.config.get("api_key")
        return model, core.config.get("api", "url"), self.config.get("api_key") or core.config.get("api", "key")

    def _request(self, draft):
        """Where to send the draft, with which key and what body."""
        model, url, key = self._target()
        if not url:
            raise ValueError("No usable provider URL found. Add the model's provider in Settings → API, or set a base URL in the Humanizer settings.")
        url = url.strip().rstrip("/").removesuffix("/v1")
        body = {
            "prompt": f"{self.config.get('prompt_instruction').strip()}\n\n{draft}{self.config.get('prompt_separator')}",
            "stream": False,
        }
        sampling = {name: self.config.get(name) for name in ("temperature", "top_p", "top_k", "min_p")}
        penalty = self.config.get("repeat_penalty")
        limit = self.config.get("max_output_tokens")

        style = self.config.get("api_style")
        if style == "llama_cpp":
            return f"{url}/completion", key, {**body, **sampling, "repeat_penalty": penalty, "n_predict": limit}
        if style == "ollama":
            options = {**sampling, "repeat_penalty": penalty, "num_predict": limit}
            return f"{url.removesuffix('/api')}/api/generate", key, {**body, "model": model, "options": options}
        return f"{url}/v1/completions", key, {**body, **sampling, "model": model, "repetition_penalty": penalty, "max_tokens": limit}

    async def _humanize(self, draft):
        draft = draft.strip()
        if not draft:
            raise ValueError("Draft cannot be empty.")
        longest = self.config.get("max_input_chars")
        if len(draft) > longest:
            raise ValueError(f"Draft is too long ({len(draft)} characters); the limit is {longest}.")

        url, key, body = self._request(draft)
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        timeout = aiohttp.ClientTimeout(total=self.config.get("request_timeout"), connect=10)
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session, session.post(url, json=body, headers=headers) as response:
                if response.status != 200:
                    raise RuntimeError(f"The model's server answered HTTP {response.status}: {(await response.text())[:500]}")
                answer = await response.json(content_type=None)
        except TimeoutError:
            raise RuntimeError("The model took too long to answer.") from None

        text = answer["choices"][0]["text"] if "choices" in answer else answer.get("content") or answer.get("response")
        if not (text or "").strip():
            raise RuntimeError("The model returned an empty text.")
        return text.strip()

    @core.module.tool
    async def humanize(self, draft: str):
        """
        Rewrite an AI-generated draft so it sounds naturally human while preserving every fact.
        Use this when the user explicitly asks to humanize text, remove AI-sounding phrasing,
        or make an email, essay, report, or forum post feel less machine-written.

        Args:
            draft: The complete text to rewrite.
        """
        return self.result(await self._humanize(draft))

    @webui.route("humanize", method="POST", admin_only=True)
    async def _route_humanize(self, body=None, query=None):
        return await self._humanize(body["draft"])

    @core.module.command("humanize", help={
        "<text>": "Rewrite the given draft so it reads naturally while preserving its facts"
    })
    async def humanize_command(self, args: list):
        """Rewrite a draft from the command line."""
        if not args:
            return "Usage: `/humanize <text>`."
        try:
            return await self._humanize(" ".join(args))
        except Exception as error:
            return f"Humanization failed: {error}"
