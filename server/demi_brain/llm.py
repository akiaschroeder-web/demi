"""Language models behind Demi: a local one through Ollama, Claude in the cloud, and a stand-in
for tests. The router picks one per turn and falls back to the other if it fails.

Every adapter streams text deltas through `stream(system, messages, heavy)`:
  system    [stable_text, volatile_text]  (the stable part is cached on the cloud side)
  messages  [{"role": "user"|"assistant", "content": str}, ...]
After the stream ends, `adapter.last_refused` says whether the model declined.
"""
from __future__ import annotations

import json
import os
import re
from typing import AsyncIterator

import httpx


class LLMError(Exception):
    pass


class OllamaAdapter:
    name = "local"

    def __init__(self, cfg: dict):
        self.url = cfg.get("url", "http://127.0.0.1:11434").rstrip("/")
        self.model = cfg.get("model", "qwen3:14b")
        self.options = {"temperature": cfg.get("temperature", 0.8), "num_ctx": cfg.get("context_tokens", 16384)}
        self.last_refused = False

    async def stream(self, system: list[str], messages: list[dict], heavy: bool = False) -> AsyncIterator[str]:
        self.last_refused = False
        body = {"model": self.model, "stream": True, "options": self.options, "think": False,
                "messages": [{"role": "system", "content": "\n\n".join(s for s in system if s)}, *messages]}
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120, connect=5)) as c:
                async with c.stream("POST", f"{self.url}/api/chat", json=body) as r:
                    if r.status_code != 200:
                        raise LLMError(f"ollama {r.status_code}: {(await r.aread())[:200]!r}")
                    in_think = False
                    async for line in r.aiter_lines():
                        if not line:
                            continue
                        chunk = json.loads(line)
                        text = chunk.get("message", {}).get("content", "")
                        # some models still print <think>...</think>; she shouldn't say it aloud
                        while text:
                            if in_think:
                                end = text.find("</think>")
                                if end < 0:
                                    text = ""
                                else:
                                    in_think, text = False, text[end + 8:]
                            else:
                                start = text.find("<think>")
                                if start < 0:
                                    yield text; text = ""
                                else:
                                    if start:
                                        yield text[:start]
                                    in_think, text = True, text[start + 7:]
                        if chunk.get("done"):
                            break
        except httpx.HTTPError as e:
            raise LLMError(f"ollama unreachable at {self.url}: {e}") from e


class ClaudeAdapter:
    name = "cloud"

    def __init__(self, cfg: dict):
        from anthropic import AsyncAnthropic          # imported here so the local-only setup needs no key
        self.client = AsyncAnthropic()
        self.model = cfg.get("model", "claude-opus-5-5")
        self.effort_chat = cfg.get("effort_chat", "low")
        self.effort_heavy = cfg.get("effort_heavy", "high")
        self.max_tokens = cfg.get("max_tokens", 4096)
        self.last_refused = False

    async def stream(self, system: list[str], messages: list[dict], heavy: bool = False) -> AsyncIterator[str]:
        import anthropic
        self.last_refused = False
        blocks = [{"type": "text", "text": system[0], "cache_control": {"type": "ephemeral"}}]
        blocks += [{"type": "text", "text": s} for s in system[1:] if s]
        try:
            async with self.client.beta.messages.stream(
                model=self.model,
                max_tokens=self.max_tokens,
                system=blocks,
                messages=messages,
                output_config={"effort": self.effort_heavy if heavy else self.effort_chat},
                # if this model is overloaded or unavailable, the API answers with a fallback model
                fallbacks="default",
                betas=["server-side-fallback-2026-07-01"],
            ) as s:
                async for text in s.text_stream:
                    yield text
                final = await s.get_final_message()
                self.last_refused = final.stop_reason == "refusal"
        except anthropic.APIError as e:
            raise LLMError(f"claude: {e}") from e


class MockAdapter:
    """Stand-in model for tests and for trying the protocol without any model installed."""

    def __init__(self, name: str = "mock", reply=None, refuse: bool = False, fail: bool = False):
        self.name = name
        self.reply = reply or (lambda system, messages: "[[happy]] Hi! I'm only the stand-in brain. "
                               "[[nod]] Plug in a real model and I'll have more to say.")
        self.refuse, self.fail = refuse, fail
        self.last_refused = False
        self.calls: list[dict] = []

    async def stream(self, system: list[str], messages: list[dict], heavy: bool = False) -> AsyncIterator[str]:
        self.calls.append({"system": system, "messages": messages, "heavy": heavy})
        if self.fail:
            raise LLMError(f"{self.name} is down")
        self.last_refused = self.refuse
        text = self.reply(system, messages) if callable(self.reply) else self.reply
        for piece in re.findall(r".{1,7}", text, re.S):   # arrive in small chunks like a real stream
            yield piece


class Router:
    def __init__(self, cfg: dict, local=None, cloud=None):
        self.cfg = cfg.get("routing", {})
        self.local = local
        self.cloud = cloud
        self.heavy_words = [w.lower() for w in self.cfg.get("heavy_words", [])]

    @classmethod
    def from_config(cls, brain_cfg: dict) -> "Router":
        local = cloud = None
        if brain_cfg.get("local", {}).get("enabled"):
            local = OllamaAdapter(brain_cfg["local"])
        if brain_cfg.get("cloud", {}).get("enabled"):
            if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_PROFILE") or _has_ant_profile():
                cloud = ClaudeAdapter(brain_cfg["cloud"])
        return cls(brain_cfg, local, cloud)

    def is_heavy(self, text: str) -> bool:
        t = text.lower()
        return len(text) >= self.cfg.get("heavy_chars", 600) or any(w in t for w in self.heavy_words)

    def order(self, text: str, force: str | None = None) -> tuple[list, bool]:
        heavy = self.is_heavy(text)
        mode = force or self.cfg.get("mode", "auto")
        if mode == "cloud":
            first, second = self.cloud, self.local
        elif mode == "local":
            first, second = self.local, self.cloud
        else:
            first, second = (self.cloud, self.local) if heavy else (self.local, self.cloud)
        return [a for a in (first, second) if a is not None], heavy

    async def stream(self, system: list[str], messages: list[dict], text: str,
                     force: str | None = None, on_route=None) -> AsyncIterator[str]:
        """Streams from the first model that works. A model that fails before saying anything is
        skipped; one that refuses is retried on the local model when local_on_refusal is set."""
        adapters, heavy = self.order(text, force)
        if not adapters:
            raise LLMError("no language model is configured or reachable")
        errors = []
        for i, a in enumerate(adapters):
            said = False
            try:
                if on_route:
                    on_route(a.name, heavy)
                buf = []
                async for d in a.stream(system, messages, heavy):
                    if a is self.cloud and self.local is not None and self.cfg.get("local_on_refusal", True) \
                            and i + 1 < len(adapters):
                        buf.append(d)          # hold cloud text until we know it wasn't a refusal
                        continue
                    said = True
                    yield d
                if buf:
                    if a.last_refused:
                        errors.append(f"{a.name} declined")
                        continue
                    said = True
                    yield "".join(buf)
                return
            except LLMError as e:
                errors.append(str(e))
                if said:
                    raise
        raise LLMError("; ".join(errors))

    async def complete(self, system: list[str], messages: list[dict], text: str = "", force: str | None = None) -> str:
        return "".join([d async for d in self.stream(system, messages, text, force)])


def _has_ant_profile() -> bool:
    cfg = os.environ.get("ANTHROPIC_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".config", "anthropic")
    return os.path.isdir(cfg)
