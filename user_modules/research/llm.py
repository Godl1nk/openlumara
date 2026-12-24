# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 15:20 +08:00 harness:Claude
"""Talks to one model for a whole research run and makes sure its answers are complete."""

import asyncio
import json
import re
from dataclasses import dataclass, field

import aiohttp

from .reports import ResearchError

THINKING_ROOM = 12000
SILENCE_SECONDS = 600  # loading a big model takes minutes
CONTINUE = ("You were cut off by the length limit. Continue right where the text above stops, starting with the next line. "
            "Don't repeat anything and don't comment on this.")


class _Busy(Exception):
    pass


def count_tokens(text):
    """rough, but on the safe side: about 4 letters, or 1 Chinese character, per token"""
    letters = len(text.encode("ascii", "ignore"))
    return letters // 4 + len(text) - letters + 1


def fit(text, tokens):
    size = count_tokens(text)
    return text if size <= tokens else whole_lines(text[:int(len(text) * tokens / size)])


def whole_lines(text):
    """drops a last line that stops in the middle"""
    return text[:text.rfind("\n") + 1] or text


def _without_thoughts(text):
    text = re.sub(r"(?is)^.*?</(?:think|thought|reasoning)>", "", text, count=1)
    return "" if re.match(r"(?i)\s*<(?:think|thought|reasoning)>", text) else text.strip()


def _join(text, more):
    """models like to repeat the last lines before they go on"""
    before, after = text.rstrip().splitlines(), more.splitlines()
    repeated = next((count for count in range(min(6, len(before), len(after)), 0, -1) if before[-count:] == after[:count]), 0)
    return text + "\n".join(after[repeated:])


@dataclass
class Model:
    name: str
    url: str
    key: str = ""
    ssl: object = None
    context: int = 32768
    thinks: bool = True
    effort: object = None
    answer_limit: int = 0
    extra_fields: dict = field(default_factory=dict)
    always_thinks: bool = False
    knows_thinking_switch: bool = True

    def room_for_answer(self, budget, thinking=False):
        budget += THINKING_ROOM if thinking or self.always_thinks else 0
        return min(budget, self.context // 2, self.answer_limit or budget)

    async def write(self, prompt, budget, on_text=None):
        """a long text, continued as often as needed; returns it and whether its end is still missing"""
        messages = [{"role": "user", "content": prompt}]
        text, cut = await self.ask(messages, budget, self.thinks, on_text)
        for _ in range(4):
            if not cut:
                break
            text = whole_lines(text)
            follow_up = [*messages, {"role": "assistant", "content": text}, {"role": "user", "content": CONTINUE}]
            try:
                more, cut = await self.ask(follow_up, budget, on_text=on_text)
            except ResearchError:
                break
            text = _join(text, more)
        return whole_lines(text) if cut else text, cut

    async def ask(self, prompt, budget, thinking=False, on_text=None):
        """returns the answer and whether the length limit cut it off"""
        messages = prompt if isinstance(prompt, list) else [{"role": "user", "content": prompt}]
        while True:
            text, cut = await self._request(messages, budget, thinking, on_text)
            if text or not cut:
                return text, cut
            # everything went into thinking: go without it, or give a model that can't stop thinking more room
            if thinking:
                thinking = False
            elif not self.always_thinks:
                self.always_thinks = True
            else:
                raise ResearchError(f"{self.name} used its whole answer for thinking.")

    async def _request(self, messages, budget, thinking, on_text):
        payload = {**self.extra_fields, "model": self.name, "messages": messages, "stream": True,
                   "max_completion_tokens": self.room_for_answer(budget, thinking)}
        if self.knows_thinking_switch:
            payload["chat_template_kwargs"] = {**(self.extra_fields.get("chat_template_kwargs") or {}), "enable_thinking": thinking}
        if thinking and self.effort is not None:
            payload["reasoning_effort"] = self.effort
        for pause in (5, 20, None):
            try:
                return await self._stream(payload, on_text)
            except asyncio.TimeoutError as error:
                raise ResearchError(f"{self.name} didn't answer for {SILENCE_SECONDS // 60} minutes.") from error
            except (_Busy, aiohttp.ClientError, json.JSONDecodeError) as error:
                if pause is None:
                    raise ResearchError(f"{self.name} didn't answer: {error}") from error
                await asyncio.sleep(pause)

    async def _stream(self, payload, on_text):
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        options = {"ssl": self.ssl} if self.ssl is not None else {}
        timeout = aiohttp.ClientTimeout(total=None, sock_connect=15, sock_read=SILENCE_SECONDS)
        text, finish, ended = "", None, False
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session, \
                session.post(f"{self.url}/chat/completions", json=payload, **options) as response:
            if response.status == 400 and "chat_template_kwargs" in payload:
                # some cloud APIs refuse the llama.cpp-only field
                answer = await self._stream({key: value for key, value in payload.items() if key != "chat_template_kwargs"}, on_text)
                self.knows_thinking_switch = False
                return answer
            if response.status != 200:
                problem = f"HTTP {response.status}: {(await response.text())[:200].strip()}"
                if response.status == 429 or response.status >= 500:
                    raise _Busy(problem)
                raise ResearchError(f"{self.name} refused the request ({problem})")
            async for line in response.content:
                if not line.startswith(b"data:"):
                    continue
                if line[5:].strip() == b"[DONE]":
                    ended = True
                    break
                packet = json.loads(line[5:])
                if packet.get("error"):
                    raise _Busy(str(packet["error"])[:200])
                for choice in packet.get("choices") or ():
                    text += (choice.get("delta") or {}).get("content") or ""
                    finish = choice.get("finish_reason") or finish
                if on_text:
                    on_text(text)
        return _without_thoughts(text), finish == "length" or not (finish or ended)
