# -- AI GENERATED CODE (GPT-6) :: 2026-11-21 16:39:24 +08:00 harness:Codex
"""Model selection and multi-provider management routes"""

import fastapi

import core

import channels.webui.utils as utils

def register(app, channel):
    @app.get("/api/models")
    async def models_get():
        """Returns a list of all available AI models"""
        try:
            choices = await channel.manager.API.model_choices()
        except core.api.APIError as error:
            return utils.api_result(str(error), success=False)

        return utils.api_result(list(dict.fromkeys(
            choice["id"] for choice in choices if choice["enabled"] and not choice["is_image"]
        )))

    @app.post("/api/model/set")
    async def model_set(request: fastapi.Request):
        """Saves the active chat model and reports any connection error separately."""
        data = await request.json()
        name = (data.get("name") or "").strip()
        if not name:
            return utils.api_result("Model name cannot be empty", success=False)

        api = channel.manager.API
        if not api.set_model(name, data.get("provider_id")):
            return utils.api_result("Choose an enabled chat model and its provider.", success=False)

        # -- AI GENERATED CODE (GPT-6) :: 2026-11-21 17:49:18 +08:00 harness:Codex
        connection_error = None
        try:
            await api.connect(silent=True)
        except core.api.APIError as error:
            connection_error = str(error)

        await channel.websocket_manager.push_context_update(data.get("chat_id"))
        await channel.websocket_manager.broadcast_stream_status()
        return utils.api_result({**channel.websocket_manager.selected_model(), "connection_error": connection_error})

    @app.post("/api/model/image/set")
    async def model_image_set(request: fastapi.Request):
        """Sets the default image model"""
        data = await request.json()
        name = (data.get("name") or "").strip()
        if not name:
            return utils.api_result("Image model name cannot be empty", success=False)

        if not channel.manager.API.set_image_model(name, data.get("provider_id")):
            return utils.api_result("Choose an enabled image model and its provider.", success=False)
        return utils.api_result({"image_model": channel.manager.API.get_image_model(),
                                 "provider_id": channel.manager.API.selected_provider_id(image=True)}, success=True)

    @app.post("/api/model/effort/set")
    async def model_effort_set(request: fastapi.Request):
        """Sets reasoning effort for the active model"""
        data = await request.json()
        try:
            channel.manager.API.set_reasoning_effort(str(data.get("effort") or "none"))
        except ValueError as error:
            return utils.api_result(str(error), success=False)
        return utils.api_result(channel.manager.API.get_reasoning_effort())

    @app.get("/api/providers")
    async def providers_get():
        """Returns configured providers, models, and current selections"""
        return utils.api_result({
            "providers": channel.manager.API.get_providers(),
            "model_picker_order": core.config.get("api", "model_picker_order", default=[]),
            "model_option_defaults": core.api.MODEL_OPTION_DEFAULTS,
            "current_model": channel.manager.API.get_model(),
            "provider_id": channel.manager.API.selected_provider_id(),
            "image_provider_id": channel.manager.API.selected_provider_id(image=True),
            "disabled_models": channel.manager.API.get_disabled_models(),
            "enable_thinking": core.config.get("model", "enable_thinking", default=True),
            "image_model": channel.manager.API.get_image_model()
        }, success=True)

    # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-12-06 18:42 +08:00 harness:Codex
    @app.post("/api/model/order")
    async def model_order(request: fastapi.Request):
        data = await request.json()
        order = data.get("order") if isinstance(data, dict) else None
        if not isinstance(order, list) or any(
            not isinstance(pair, list) or len(pair) != 2
            or any(not isinstance(value, str) for value in pair) or not pair[1]
            for pair in order
        ):
            return utils.api_result("Invalid model order.", success=False)
        unique = list(dict.fromkeys(map(tuple, order)))
        saved = [list(pair) for pair in unique]
        core.config.config["api"]["model_picker_order"] = saved
        core.config.config.save()
        return utils.api_result(saved, success=True)

    @app.post("/api/provider/test")
    async def provider_test(request: fastapi.Request):
        """Tests an endpoint connection and measures latency"""
        data = await request.json()
        res = await channel.manager.API.test_provider_connection(data.get("url", ""), data.get("key", ""))
        res.pop("models", None)
        return utils.api_result(res, success=res.get("success", False))

    @app.post("/api/provider/add")
    async def provider_add(request: fastapi.Request):
        """Adds a provider and queries its models"""
        data = await request.json()
        if not data.get("url"):
            return utils.api_result("Base URL cannot be empty", success=False)

        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-18 18:32 +08:00 harness:Antigravity
        try:
            provider = await channel.manager.API.add_provider(data.get("name", ""), data["url"], data.get("key", ""))
        except ValueError as error:
            return utils.api_result(str(error), success=False)
        # Provider creation persists independently of the active chat endpoint.
        return utils.api_result(provider, success=True)

    @app.post("/api/provider/update")
    async def provider_update(request: fastapi.Request):
        """Updates provider fields"""
        data = await request.json()
        pid = data.get("id")
        if not pid:
            return utils.api_result("Missing provider ID", success=False)
        try:
            provider = channel.manager.API.update_provider(pid, data.get("updates", {}))
        except ValueError as error:
            return utils.api_result(str(error), success=False)
        return utils.api_result(provider, success=bool(provider))

    @app.post("/api/provider/delete")
    async def provider_delete(request: fastapi.Request):
        """Deletes a provider"""
        data = await request.json()
        pid = data.get("id")
        if not pid:
            return utils.api_result("Missing provider ID", success=False)
        deleted = channel.manager.API.delete_provider(pid)
        return utils.api_result("Deleted" if deleted else "Unknown provider ID", success=bool(deleted))

    @app.post("/api/provider/refresh")
    async def provider_refresh(request: fastapi.Request):
        """Re-queries models for a provider"""
        data = await request.json()
        pid = data.get("id")
        if not pid:
            return utils.api_result("Missing provider ID", success=False)
        models = await channel.manager.API.refresh_provider_models(pid)
        if models is None:
            return utils.api_result("The provider sent no model list. Check the URL and API key, or type the model's name.", success=False)
        return utils.api_result(models, success=True)

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-26 08:50 +08:00 harness:Claude Code
    async def change_typed_models(request, change):
        data = await request.json()
        try:
            return utils.api_result(change(data.get("provider_id"), data.get("model_id")))
        except ValueError as error:
            return utils.api_result(str(error), success=False)

    @app.post("/api/provider/model/add")
    async def provider_model_add(request: fastapi.Request):
        return await change_typed_models(request, channel.manager.API.add_typed_model)

    @app.post("/api/provider/model/delete")
    async def provider_model_delete(request: fastapi.Request):
        return await change_typed_models(request, channel.manager.API.remove_typed_model)

    @app.post("/api/provider/model/update")
    async def provider_model_update(request: fastapi.Request):
        """Updates settings for a provider model"""
        data = await request.json()
        # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-23 21:59 +08:00 harness:Codex
        if not isinstance(data, dict) or not isinstance(data.get("settings", {}), dict):
            return utils.api_result("Model settings must be an object.", success=False)
        pid = data.get("provider_id")
        mid = data.get("model_id")
        settings = data.get("settings", {})
        if not pid or not mid:
            return utils.api_result("Missing provider_id or model_id", success=False)

        for key in ("max_output_tokens", "max_messages", "evict_block"):
            value = settings.get(key)
            if value in (None, "", "default"):
                continue
            try:
                valid = int(value) > 0
            except (ValueError, TypeError):
                valid = False
            if not valid:
                return utils.api_result(f"{key} must be a positive whole number or Default", success=False)

        if settings.get("custom_fields") not in (None, "default") and not isinstance(settings.get("custom_fields"), dict):
            return utils.api_result("Custom request fields must be a JSON object or Default", success=False)

        try:
            model = channel.manager.API.update_model_settings(pid, mid, settings)
        except ValueError as error:
            return utils.api_result(str(error), success=False)
        if model and channel.manager.API.is_selected_model(mid, pid):
            await channel.websocket_manager.push_context_update(data.get("chat_id"))
            await channel.websocket_manager.broadcast_stream_status()
        return utils.api_result({
            "model": model,
            "max_context": channel.manager.API.get_max_context()
        }, success=bool(model))
