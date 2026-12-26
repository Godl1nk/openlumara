import core
import json
import json_repair
import asyncio
import copy
import inspect

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-26 15:48 +08:00 harness:Claude
MAX_RESULT_CHARS = 50_000

def _shorten(data, limit):
    if isinstance(data, dict):
        return {key: _shorten(value, limit) for key, value in data.items()}
    if not isinstance(data, str) or len(data) <= limit:
        return data
    half = limit // 2
    return (f"{data[:half]}\n[... {len(data) - 2 * half} characters left out, result too long. "
            f"Ask for smaller part if needed ...]\n{data[-half:]}")

def _without_half_emoji(text):
    """they can't be saved or sent"""
    return text.encode("utf-8", "replace").decode("utf-8")

def encode_result(result, limit):
    """turns a tool result into text for the model. too long results keep their start and end"""
    encode = lambda data: data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    text = encode(result)
    if len(text) > limit:
        shorter = encode(_shorten(result, limit))
        if len(shorter) > limit * 1.5:
            # many small parts instead of one long text
            status = result.get("status", "success") if isinstance(result, dict) else "success"
            shorter = encode({"status": status, "content": _shorten(text, limit)})
        text = shorter
    return _without_half_emoji(text)

class ToolcallManager:
    def __init__(self, channel):
        self.channel = channel

    def display_call(self, tool_data):
        """format a toolcalling response into a nice string for display to the user"""

        try:
            if 'function' in tool_data:
                func_name = tool_data['function'].get('name', 'unknown')
                raw_args = tool_data['function'].get('arguments', '{}')
            else:
                return "🔧 Calling tool..."

            if isinstance(raw_args, str):
                try:
                    args_dict = json_repair.loads(raw_args)
                except Exception:
                    args_dict = {}
            elif isinstance(raw_args, dict):
                args_dict = raw_args
            else:
                args_dict = {}

            arg_strs = []
            for key, value in args_dict.items():
                value_str = str(value)
                if len(value_str) > 30:
                    value_str = value_str[:30] + ".."
                value_str = value_str.replace('"', "'")
                arg_strs.append(f'{key}="{value_str}"')

            return f"🔧 {func_name}({', '.join(arg_strs)})"
        except Exception as e:
            self.channel.log("toolcall", f"Error formatting tool call: {e}")
            return "🔧 Calling tool..."

    def _repair_tool_calls(self, tool_calls):
        repaired_tool_calls = []
        for tool_call in tool_calls:
            raw_args = tool_call['function']['arguments']

            if isinstance(raw_args, dict):
                modified_args = raw_args
            elif isinstance(raw_args, str):
                try:
                    modified_args = json_repair.loads(raw_args)
                except Exception as e:
                    self.channel.log("error", f"JSON repair failed: {e}")
                    modified_args = {}
            else:
                self.channel.log("error", f"unexpected arguments type: {type(raw_args)}")
                modified_args = {}

            if not isinstance(modified_args, dict):
                self.channel.log("error", f"Arguments not a dict: {modified_args}")
                modified_args = {}

            tool_call['function']['arguments'] = _without_half_emoji(json.dumps(modified_args, ensure_ascii=False))
            repaired_tool_calls.append(tool_call)
        return repaired_tool_calls

    async def _repair_toolcall_token(self, token):
        repaired_tool_calls = []
        tool_calls = token.get("tool_calls")

        if tool_calls:
            repaired_tool_calls = self._repair_tool_calls(copy.deepcopy(tool_calls))
            repaired_token = token.copy()
            repaired_token["tool_calls"] = repaired_tool_calls
            return repaired_token
        else:
            return token

    async def _build_recursive_request(self, token, final_content="", final_reasoning=""):
        repaired_token = await self._repair_toolcall_token(token)

        toolcall_request = {"role": "assistant"}
        if final_content:
            toolcall_request["content"] = "".join(final_content)
        if final_reasoning:
            toolcall_request["reasoning_content"] = "".join(final_reasoning)

        toolcall_request["tool_calls"] = repaired_token.get("tool_calls")

        return toolcall_request

    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-04 07:48 +08:00 harness:Antigravity
    async def process(self, assistant_message, chat=None, context=None, push=False, tools=None):
        """
        process tool calls from an API response..
        assistant_content is the "normal" non-toolcall content, the text that the AI wants to say that's not toolcalls
        """

        # this is, once again, a very badly documented thing in openAI's chat completions docs
        # and so i had to use a ton of AI assistance to get this to work well
        # if you ask me, this stuff should be handled in inference servers like llamacpp,
        # NOT by the frontends, because this is just reinventing the wheel..
        # like why do **i** need to repair the json? that should be the server's responsibility...
        # whatever. we deal with it as best we can here

        # fix broken JSON and convert things where needed
        if not assistant_message.get("tool_calls"):
            return

        repaired_tool_calls = self._repair_tool_calls(assistant_message["tool_calls"])

        # target either the channel's context or a custom context array
        if context is None:
            if chat is None:
                raise Exception("what do you think you're doing")

            raw_add = chat.messages.add
        else:
            raw_add = context.append

        async def ctx_add(msg, _fn=raw_add):
            result = _fn(msg)
            if inspect.isawaitable(result):
                await result
            return result

        # add it to context
        if push:
            # dont defer, so that it shows up mid-toolcall-chain
            await chat.push(assistant_message, defer=False)
        else:
            await ctx_add(assistant_message)

        timeout_val = float(core.config.get("core", "tool_timeout", default=10.0))
        tool_loader = self.channel.tool_loader

        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 18:59 +08:00 harness:Antigravity
        def _is_turn_cancelled():
            return chat._cancel_requested or self.channel.manager.API.is_cancelled(chat)

        cancelled_payload = json.dumps({"status": "error", "content": "Cancelled by user."})

        # execute each tool and add their responses
        for tool_idx, tool_call_dict in enumerate(repaired_tool_calls):
            # a cancel that arrives mid-batch must not
            # fire the remaining tools first, and must still close pending tool_call_ids in context.
            if _is_turn_cancelled():
                for pending_call in repaired_tool_calls[tool_idx:]:
                    await ctx_add({
                        "role": "tool",
                        "tool_call_id": pending_call["id"],
                        "content": cancelled_payload
                    })
                    yield {"type": "tool", "tool_call_id": pending_call["id"], "content": cancelled_payload}
                return

            tool_name = tool_call_dict["function"]["name"]
            options = {"tools": tools}
            fixed = self.channel._apply_request_tool_policy(options, chat=chat)
            allowed_names = {tool["function"]["name"] for tool in options["tools"]}
            if tool_name not in allowed_names:
                rejected_msg = json.dumps({"status": "error", "content": f"Tool {tool_name} unavailable for this request."})
                await ctx_add({
                    "role": "tool",
                    "tool_call_id": tool_call_dict["id"],
                    "content": rejected_msg
                })
                yield {"type": "tool", "tool_call_id": tool_call_dict["id"], "content": rejected_msg}
                continue

            tool_args = json_repair.loads(tool_call_dict['function']['arguments'])

            # check for meta tools (like tools_load) if dynamic tool loading is enabled
            dynamic_loading = core.config.get("model", "dynamic_tool_loading", default=True)
            if tool_name in tool_loader.meta_tool_names:
                if chat.override_tools and dynamic_loading:
                    rejected_msg = json.dumps({
                        "content": "Tool loading is unavailable right now: only a fixed set of tools is accessible.",
                        "status": "error"
                    })
                    await ctx_add({
                        "role": "tool",
                        "tool_call_id": tool_call_dict['id'],
                        "content": rejected_msg
                    })
                    yield {"type": "tool", "tool_call_id": tool_call_dict['id'], "content": rejected_msg}
                    continue
                if not dynamic_loading:
                    rejected_msg = json.dumps({
                        "content": "Dynamic tool loading is disabled. The meta tool (tools_load) is not available. You have access to all available tools without needing to load them.",
                        "status": "error"
                    })
                    await ctx_add({
                        "role": "tool",
                        "tool_call_id": tool_call_dict['id'],
                        "content": rejected_msg
                    })
                    yield {"type": "tool", "tool_call_id": tool_call_dict['id'], "content": rejected_msg}
                    continue
                func_callable = tool_loader.get_meta_callable(tool_name)
                make_result = lambda msg, success=False: {"status": "success" if success else "error", "content": msg}
                # fall through to shared execution block
            else:
                # scan each module to see if one of them contains the requested tool
                module_instance = None
                method_name = None

                if tool_name in self.channel.tool_loader.catalog:
                    entry = self.channel.tool_loader.catalog[tool_name]
                    module_instance = self.channel.manager.modules.get(entry["module"])
                    if module_instance is not None:
                        method_name = entry["method"]

                if module_instance is None or method_name is None:
                    # no matching module found
                    self.channel.log("toolcall", f"tried to call tool {tool_name} but couldn't find it")

                    if not dynamic_loading:
                        rejected_msg = json.dumps({
                            "content": f"Tool named {tool_name} does not exist.",
                            "status": "error"
                        })
                    else:
                        rejected_msg = json.dumps({
                            "content": f"No tool named {tool_name} exists. Use tools_load with the module name to load that module's tools.",
                            "status": "error"
                        })

                    await ctx_add({
                        "role": "tool",
                        "tool_call_id": tool_call_dict['id'],
                        "content": rejected_msg
                    })
                    yield {"type": "tool", "tool_call_id": tool_call_dict['id'], "content": rejected_msg}
                    continue

                # check for disabled tools and block calls to them
                if method_name in module_instance.disabled_tools:
                    rejected_msg = json.dumps({"content": "That tool has been disabled by the user.", "status": "error"})
                    await ctx_add({
                        "role": "tool",
                        "tool_call_id": tool_call_dict['id'],
                        "content": rejected_msg
                    })
                    yield {"type": "tool", "tool_call_id": tool_call_dict['id'], "content": rejected_msg}
                    continue

                # check if tool is loaded
                if chat.override_tools:
                    loaded_names = [t["function"]["name"] for t in chat.override_tools]
                else:
                    loaded_names = self.channel.manager.tool_names
                if tool_name not in loaded_names:
                    if not dynamic_loading:
                        rejected_msg = json.dumps({
                            "content": f"Tool {tool_name} is not available. This tool may be disabled or unavailable.",
                            "status": "error"
                        })
                    else:
                        rejected_msg = json.dumps({
                            "content": f"Tool {tool_name} is not loaded. Load it first by calling tools_load with module_names=[\"{tool_name.split('_')[0]}\"], then call it again.",
                            "status": "error"
                        })

                    await ctx_add({
                        "role": "tool",
                        "tool_call_id": tool_call_dict['id'],
                        "content": rejected_msg
                    })

                    yield {"type": "tool", "tool_call_id": tool_call_dict['id'], "content": rejected_msg}
                    continue

                func_callable = getattr(module_instance, method_name)

            # execute the tool function/method
            tool_call_str = self.display_call(tool_call_dict)
            self.channel.log("toolcall", tool_call_str)

            func_response = None
            try:
                # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-26 15:48 +08:00 harness:Claude
                if tool_name not in tool_loader.meta_tool_names:
                    tool_args, problem = tool_loader._preflight_args(func_callable, tool_name, tool_args, chat)
                    if problem:
                        raise ValueError(problem)

                accepts_chat = "chat" in inspect.signature(func_callable).parameters
                if accepts_chat:
                    tool_args.pop("chat", None)

                async def _run_tool():
                    # Each tool runs in its own task. Its children inherit the channel.
                    core.module.current_tool_channel.set(self.channel)
                    if not chat.temporary:
                        core.module.current_tool_chat.set(chat)
                    with core.tool_loader.limit_tools(allowed_names if fixed is not None else None):
                        if accepts_chat:
                            return await func_callable(chat=chat, **tool_args)
                        return await func_callable(**tool_args)

                tool_task = asyncio.create_task(_run_tool())
                # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 18:59 +08:00 harness:Antigravity
                chat._active_tool_task = tool_task
                try:
                    if not getattr(func_callable, "_bypass_timeout", False):
                        func_response = await asyncio.wait_for(tool_task, timeout=timeout_val)
                    else:
                        func_response = await tool_task
                finally:
                    chat._active_tool_task = None

            except asyncio.CancelledError:
                if not tool_task.done():
                    tool_task.cancel()
                try:
                    await tool_task
                except asyncio.CancelledError:
                    pass
                if _is_turn_cancelled():
                    self.channel.log("toolcall", f"Cancelled tool: {tool_call_str}")
                    for pending_call in repaired_tool_calls[tool_idx:]:
                        await ctx_add({
                            "role": "tool",
                            "tool_call_id": pending_call["id"],
                            "content": cancelled_payload
                        })
                        yield {"type": "tool", "tool_call_id": pending_call["id"], "content": cancelled_payload}
                    return
                raise
            except asyncio.TimeoutError as e:
                # actually cancel the running task so it doesn't continue in the background
                tool_task.cancel()
                try:
                    await tool_task
                except asyncio.CancelledError:
                    pass
                err_msg = core.detail_error(e) if core.debug else str(e)

                # For meta tools, we don't have module_instance.result(), so format manually
                if tool_name in tool_loader.meta_tool_names:
                    func_response = {"status": "error", "content": f"Tool timed out after {timeout_val}s"}
                else:
                    func_response = module_instance.result(f"Tool timed out after {timeout_val}s", success=False)

                self.channel.log("toolcall", func_response.get("content"))
            except Exception as e:
                err_msg = core.detail_error(e) if core.debug else str(e)

                if tool_name in tool_loader.meta_tool_names:
                    func_response = {"status": "error", "content": f"Error while executing tool: {err_msg}"}
                else:
                    func_response = module_instance.result(f"Error while executing tool: {err_msg}", success=False)

                self.channel.log("toolcall", func_response.get("content"))

            # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:28 +08:00 harness:Antigravity
            ephemeral_images = []
            if isinstance(func_response, dict):
                raw_images = None
                if "_images" in func_response:
                    func_response = dict(func_response)
                    raw_images = func_response.pop("_images", None)
                elif isinstance(func_response.get("content"), dict) and "_images" in func_response["content"]:
                    func_response = {**func_response, "content": dict(func_response["content"])}
                    raw_images = func_response["content"].pop("_images", None)
                if isinstance(raw_images, list):
                    for item in raw_images[:6]:
                        url = item if isinstance(item, str) else (item.get("url") if isinstance(item, dict) else None)
                        if isinstance(url, str) and url.startswith("data:image/"):
                            ephemeral_images.append({"type": "image_url", "image_url": {"url": url}})

            # -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-12-08 08:04 +08:00 harness:Codex
            try:
                func_response_str = encode_result(
                    func_response, min(MAX_RESULT_CHARS, self.channel.manager.API.get_max_context()))
            except (TypeError, ValueError, RecursionError) as error:
                detail = core.detail_error(error) if core.debug else str(error)
                message = f"Tool returned an invalid result: {detail}"
                self.channel.log("toolcall", message)
                func_response_str = json.dumps({"status": "error", "content": message})

            if ephemeral_images:
                chat.set_ephemeral_tool_images(tool_call_dict['id'], ephemeral_images)

            tool_response = {
                "role": "tool",
                "tool_call_id": tool_call_dict['id'],
                "content": func_response_str
            }

            await ctx_add(tool_response)
            yield {"type": "tool", "tool_call_id": tool_call_dict['id'], "content": func_response_str}

        if _is_turn_cancelled():
            await chat.push("toolcalling chain cancelled", defer=False)
            return

        final_content = []
        final_reasoning = []
        had_recursive_call = False

        reasoning_push_buffer = ""

        # this is the point where it's safe to auto-compact
        if await chat.context.is_over_threshold():
            await chat.context.compress()

        try:
            had_tool_images = bool(chat._ephemeral_tool_images)
            for vision_attempt in range(2):
                request_context = context if context is not None else await chat.context.get(
                    system_prompt=True, end_prompt=False, include_tool_images=(vision_attempt == 0)
                )
                tool_options = {
                    "use_tools": not chat.force_disable_tools,
                    "tools": tools if tools is not None else chat.override_tools,
                }
                fixed = self.channel._apply_request_tool_policy(tool_options, chat=chat)
                round_timings = None
                round_cache = None
                retry_without_images = False
                async for token in self.channel.manager.API.send_stream(request_context, owner=chat, **tool_options):
                    token_type = token.get("type")

                    # If active model rejects multimodal tool images (e.g. text-only model), fall back once to text-only context.
                    if token_type == "error":
                        if vision_attempt == 0 and had_tool_images and not final_content and not final_reasoning:
                            chat._ephemeral_tool_images.clear()
                            had_tool_images = False
                            retry_without_images = True
                            self.channel.log("toolcall", "Model rejected tool images; retrying turn without vision attachments.")
                            break
                        # keep what it wrote so far, like a reply that fails before any tool
                        if (final_content or final_reasoning) and not had_recursive_call:
                            await ctx_add(chat._build_final_assistant_message(final_content, final_reasoning))
                        yield await chat.throw_stream_error(token.get("content"))
                        return

                    cache_sample = chat.extract_cache_sample(token)
                    if cache_sample is not None:
                        round_cache = cache_sample
                    if token_type == "timings" and isinstance(token.get("content"), dict):
                        round_timings = token.get("content")

                    if token_type == "content":
                        final_content.append(token.get("content"))
                        yield token
                    elif token_type == "reasoning":
                        final_reasoning.append(token.get("content"))
                        yield token
                    elif token_type in ["tool_call_delta", "tool", "tool_calls", "prompt_progress", "timings", "model_load_progress"]:
                        yield token
                    elif token_type == "token_usage":
                        # report token usage during recursive toolcalls
                        usage = token.get("content")
                        if token.get("source") == "API" and usage > 0:
                            await chat.record_api_usage(usage)
                        yield token

                    if token_type == "tool_calls":
                        await chat.record_request_metrics(round_timings, round_cache)
                        round_timings = round_cache = None
                        # re-calculate current token use and yield it
                        yield {"type": "token_usage", "content": await chat.context.get_total_tokens(), "source": "estimation"}

                        had_recursive_call = True
                        toolcall_request = await self._build_recursive_request(token, final_content, final_reasoning)

                        async for sub_token in self.process(
                            toolcall_request,
                            chat=chat,
                            push=push,
                            context=context,
                            tools=fixed
                        ):
                            yield sub_token

                if retry_without_images:
                    continue
                break

            await chat.record_request_metrics(round_timings, round_cache)

            # if we're finally out of the recursive call loop (so, this was the last toolcall)
            # we return the final message for the caller (usually the channel) to do stuff with
            if not had_recursive_call and (final_content or final_reasoning):
                final_msg = {"role": "assistant", "content": "".join(final_content)}
                if final_reasoning:
                    final_msg["reasoning_content"] = "".join(final_reasoning)

                yield {"type": "final", "content": final_msg}

        except asyncio.CancelledError:
            # cancellation during recursive toolcalling, so we just take the content/reasoning accumulated so far and add it to context
            if final_content or final_reasoning:
                final_msg = {"role": "assistant", "content": "".join(final_content)}
                if final_reasoning:
                    final_msg["reasoning_content"] = "".join(final_reasoning)

                await ctx_add(final_msg)
        except Exception as e:
            self.channel.log_error(f"Error while handling tool calls", e)
            await chat.push(
                f"Error while handling tool calls: {e}",
                defer=False
            )
