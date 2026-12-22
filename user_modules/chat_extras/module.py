# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 20:00 +08:00 harness:Claude
"""Small chat conveniences for the WebUI. Everything except the AI chat names lives in webui/."""

import asyncio
import re

import core
import channels.webui.api as webui
import channels.webui.chat_ops as chat_ops

TITLE_PROMPT = (
    "Write a title for the conversation below: 2-6 words, in the user's language, "
    "no quotes, no final period. Reply with the title only."
)
TITLE_TIMEOUT_SECONDS = 120
MAX_TITLE_LENGTH = 80


class ChatExtras(core.module.Module):
    """Keeps a draft per chat, reopens the last chat, shows the chat name in the browser tab and lets the AI name new chats."""

    category = "utilities"
    settings = {
        "ai_titles": {
            "default": True,
            "description": "Let the active model name a new chat after its first reply (one short extra request). Names you type yourself are never replaced.",
        },
    }

    async def on_ready(self):
        self._named_chats = set()

    @staticmethod
    def _excerpt(chat):
        """Opening messages of a chat that still has its automatic title, else an empty string."""
        read_text = chat.channel._extract_content
        spoken = [
            (message["role"], read_text(message) or "")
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

    @staticmethod
    def _clean_title(reply):
        without_thoughts = re.sub(r"(?s)^.*</think>", "", reply or "").strip()
        first_line = without_thoughts.partition("\n")[0]
        title = re.sub(r"(?i)^title:\s*", "", first_line.strip(" #*\"'`“”")).strip(" *\"'`“”.")
        return title if len(title) <= MAX_TITLE_LENGTH and "<think" not in title else ""

    async def _ask_for_title(self, excerpt):
        api = self.manager.API
        await api.attempt_connect()
        provider, _ = api.find_provider_for_model(api.get_model())
        endpoint = {"api_url": provider.get("url"), "api_key": provider.get("key") or ""} if provider else {}
        payload = {
            "model": api.get_model(),
            "messages": [{"role": "user", "content": f"{TITLE_PROMPT}\n\n{excerpt}"}],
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

    @webui.route("name_chat", method="POST")
    async def _route_name_chat(self, body=None, query=None, chat=None):
        if chat is None or not self.config.get("ai_titles") or chat.get("id") in self._named_chats:
            return False
        excerpt = self._excerpt(chat)
        if not excerpt:
            return False

        chat_id, automatic_title = chat.get("id"), chat.get("title")
        self._named_chats.add(chat_id)
        try:
            title = await asyncio.wait_for(self._ask_for_title(excerpt), TITLE_TIMEOUT_SECONDS)
        except Exception as error:
            self._named_chats.discard(chat_id)
            self.log("chat_extras", f"could not name chat: {core.detail_error(error)}")
            return False

        # the user may have renamed it while the model was thinking
        if not title or chat.get("title") != automatic_title:
            return False
        return await chat_ops.op_chat_rename(chat.channel, title, chat_id)
