# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:45 +08:00 harness:Claude
"""Makes Pi talk to a model of OpenLumara with the same options the chat uses."""

from typing import NamedTuple

import core

from .extensions import PiCoderError

THINKING_LEVELS = ("minimal", "low", "medium", "high", "xhigh", "max")
# the original OpenLumara has no such list
THINKING_PRESETS = getattr(core.api, "MODEL_OPTION_DEFAULTS", {}).get("thinking_effort", THINKING_LEVELS[1:])


class PiModel(NamedTuple):
    provider: str
    name: str
    thinking: str
    config: dict | None = None  # Pi's models.json; None for a provider Pi knows itself


def provider_and_options(api, name: str) -> tuple[dict, dict]:
    """Where a model is served and its saved options. The original OpenLumara has one endpoint and one set of options."""
    if hasattr(api, "find_provider_for_model"):
        provider, options = api.find_provider_for_model(name)
        if options:
            return provider, options
    model, endpoint = core.config.get("model", default={}), core.config.get("api", default={})
    effort = model.get("reasoning_effort")
    return endpoint, {
        "thinking_effort": "default" if effort == "none" else effort,
        "temperature": model.get("temperature"),
        "max_output_tokens": endpoint.get("max_output_tokens"),
        "use_developer_role": endpoint.get("use_developer_role"),
        "custom_fields": endpoint.get("custom_fields"),
    }


def thinking_options(options: dict) -> list[str]:
    """A model's thinking choices as the chat's thinking menu lists them: default, none, then its presets."""
    presets = options.get("thinking_effort_options")
    if not isinstance(presets, list):
        presets = [*THINKING_PRESETS, options.get("previous_thinking_effort")]
    choices = ["default", "none", *presets, options.get("thinking_effort")]
    return list(dict.fromkeys(str(choice) for choice in choices if choice not in (None, "")))


def _number(value, kind=int):
    try:
        return kind(value)
    except (TypeError, ValueError):  # "default" and nothing at all: the server decides
        return None


def pi_model(api, name: str, effort: str = "", vision: bool = True) -> PiModel:
    """effort replaces the model's own thinking effort."""
    provider, options = provider_and_options(api, name)
    if not name or not provider.get("url"):
        raise PiCoderError("Pick a model in OpenLumara first, or set a provider for Pi in its settings.")
    url = provider["url"].rstrip("/").removesuffix("/chat/completions")
    effort = effort or str(options.get("thinking_effort") or "default")
    thinks = core.config.get("model", "enable_thinking", default=True) if effort == "default" else effort != "none"

    # the chat's order: custom fields win, but not over the thinking options
    sampling = {key: value for key, value in (options.get("custom_fields") or {}).items()
                if key not in ("tools", "model", "messages", "stream")}
    temperature = _number(options.get("temperature"), float)
    if temperature is not None:
        sampling.setdefault("temperature", temperature)
    if not thinks:
        sampling.pop("reasoning_effort", None)
    elif effort != "default":
        sampling["reasoning_effort"] = int(effort) if effort.isascii() and effort.isdecimal() else effort
    # servers that refused this field; the original OpenLumara only remembers yes or no
    refused = getattr(api, "_extras_rejected", False)
    if refused is True or refused and (provider["url"].rstrip("/"), name) in refused:
        sampling.pop("chat_template_kwargs", None)
    else:
        sampling["chat_template_kwargs"] = {**(sampling.get("chat_template_kwargs") or {}), "enable_thinking": bool(thinks)}

    context = api.get_max_context(name) if hasattr(api, "get_max_context") else core.config.get("api", "max_context")
    context = max(8192, _number(context) or 131072)
    entry = {
        "id": name,
        "name": name,
        "reasoning": bool(thinks),
        "input": ["text", "image"] if vision else ["text"],
        "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
        "contextWindow": context,
        # Pi always sends a limit; the chat sends none by default, so let it fill the context
        "maxTokens": _number(options.get("max_output_tokens")) or context,
        # Pi lowers xhigh and max unless they are named here
        "thinkingLevelMap": {level: level for level in THINKING_LEVELS},
        "samplingParams": sampling,
    }
    return PiModel("openlumara", name, _level(effort, thinks), {"providers": {"openlumara": {
        "baseUrl": url,
        "api": "openai-completions",
        "apiKey": provider.get("key") or "openlumara-local",
        "headers": {"X-OpenLumara": "true"},
        "compat": {
            "supportsStore": False,
            "supportsDeveloperRole": bool(options.get("use_developer_role")),
            "supportsReasoningEffort": effort in THINKING_LEVELS,
            "supportsUsageInStreaming": True,
            "maxTokensField": "max_completion_tokens",
        },
        "models": [entry],
    }}})


def _level(effort: str, thinks: bool) -> str:
    """The nearest of Pi's own thinking levels; the exact effort goes along in samplingParams."""
    if not thinks:
        return "off"
    return effort if effort in THINKING_LEVELS else "medium" if effort == "default" else "high"
