# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 10:48 +08:00 harness:Claude
"""Lets the active model give a chat a short name after its first reply."""

import asyncio
import re

import core
import channels.webui.chat_ops as chat_ops

PROMPT = (
    "Write a title for the conversation below: 2-6 words, in the user's language, "
    "no quotes, no final period. Reply with the title only."
)
TIMEOUT_SECONDS = 120
MAX_LENGTH = 80


class ChatNamer:
    def __init__(self, channel):
        self.channel = channel
        self._asked = set()
        self._tasks = set()

    def start(self, chat_id):
        """call this when a reply is done; asks the model once per chat"""
        if chat_id in self._asked or not self.channel.config.get("ai_chat_names"):
            return
        self._asked.add(chat_id)
        task = asyncio.create_task(self._name_chat(chat_id))
        # asyncio itself does not keep running tasks alive
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _name_chat(self, chat_id):
        named = False
        try:
            chat = await self.channel.chats.get(chat_id)
            excerpt = self._excerpt(chat) if chat is not None else ""
            if not excerpt:
                return
            automatic_title = chat.get("title")
            title = await asyncio.wait_for(self._ask_for_title(excerpt), TIMEOUT_SECONDS)
            named = True
            # the user may have renamed it while the model was thinking
            if title and chat.get("title") == automatic_title:
                await chat_ops.op_chat_rename(self.channel, title, chat_id)
        except Exception as error:
            self.channel.log(self.channel.name, f"could not name chat: {core.detail_error(error)}")
        finally:
            if not named:
                self._asked.discard(chat_id)

    def _excerpt(self, chat):
        """opening messages of a chat that still has its automatic title, else an empty string"""
        spoken = [
            (message["role"], self.channel._extract_content(message) or "")
            for message in chat.messages.data
            if message.get("role") in ("user", "assistant") and not (message.get("_metadata") or {}).get("is_cmd")
        ]
        questions = [text for role, text in spoken if role == "user" and text.strip()]

        # same rule core/messages.py uses to name a new chat after its first message
        automatic_titles = [text[:100] + ".." if len(text) > 100 else text for text in questions]
        # a bare "hi" says nothing about the topic, so wait for the next message
        if chat.get("title") not in automatic_titles or len("".join(questions).strip()) < 6:
            return ""

        opening = [(role, text) for role, text in spoken if text.strip()][:4]
        return "\n\n".join(f"{role}: {text[:600]}" for role, text in opening)

    async def _ask_for_title(self, excerpt):
        api = self.channel.manager.API
        await api.attempt_connect()
        model = api.get_model()
        provider, _ = api.find_provider_for_model(model)
        endpoint = {"api_url": provider.get("url"), "api_key": provider.get("key") or ""} if provider else {}
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": f"{PROMPT}\n\n{excerpt}"}],
            "max_completion_tokens": 60,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        try:
            response = await api._post_chat_completion(payload, **endpoint)
        except core.api.APIHTTPError as error:
            if error.status != 400:
                raise
            # some cloud APIs refuse the llama.cpp-only field
            del payload["chat_template_kwargs"]
            response = await api._post_chat_completion(payload, **endpoint)
        return self._clean_title(response["choices"][0]["message"].get("content"))

    @staticmethod
    def _clean_title(reply):
        without_thoughts = re.sub(r"(?s)^.*</think>", "", reply or "").strip()
        first_line = without_thoughts.partition("\n")[0]
        title = re.sub(r"(?i)^title:\s*", "", first_line.strip(" #*\"'`“”")).strip(" *\"'`“”.")
        return title if len(title) <= MAX_LENGTH and "<think" not in title else ""
