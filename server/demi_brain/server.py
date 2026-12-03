"""Demi's brain: one Demi, many devices. Each avatar (PC page, phone, wall tablet) connects over a
WebSocket; they all share her mood and memory.

Protocol (JSON messages):
  device -> brain   hello {device, person, token?}   say {text}   interrupted {}   event {name}
  brain -> device   welcome {person, role, routes}   mood {values}   reply_start {}
                    segment {text, cues}   reply_end {route, interrupted?}   notice/error {message}
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid

from . import content, persona
from .cues import SegmentParser
from .llm import LLMError, Router
from .memory import CONSOLIDATE_PROMPT, Memory, parse_json_reply
from .mood import Mood

log = logging.getLogger("demi")

CONSOLIDATE_AFTER = 30         # unconsolidated turns before a stretch of conversation is digested


class Session:
    def __init__(self, brain: "Brain", send):
        self.id = uuid.uuid4().hex[:12]
        self.brain = brain
        self.send = send               # async callable(dict)
        self.device = "screen"
        self.person_id = "unknown"
        self.person = brain.person("unknown")
        self.task: asyncio.Task | None = None

    @property
    def role(self) -> str:
        return self.person.get("role", "unknown")

    def identify(self, person_id: str | None, token: str | None) -> None:
        people = self.brain.cfg.household.get("people", {})
        p = people.get(person_id or "")
        if p is None or (p.get("token") and p["token"] != token):
            person_id = "unknown"          # unknown name, or the token doesn't match
        self.person_id = person_id
        self.person = self.brain.person(person_id)

    def content_settings(self):
        return content.resolve(self.brain.cfg.content, self.person)


class Brain:
    def __init__(self, cfg, router: Router | None = None, memory: Memory | None = None, clock=time.time):
        self.cfg = cfg
        self.router = router or Router.from_config(cfg.brain)
        self.memory = memory or Memory(cfg.data_dir / "memory.sqlite3")
        self.mood = Mood(cfg.mood_model)
        self.sessions: set[Session] = set()
        self.clock = clock
        self.mem_cfg = cfg.brain.get("memory", {})
        self._consolidating: set[str] = set()

    def person(self, pid: str) -> dict:
        people = self.cfg.household.get("people", {})
        return people.get(pid) or people.get("unknown") or {"role": "unknown", "preset": "family"}

    def routes(self) -> list[str]:
        return [a.name for a in (self.router.local, self.router.cloud) if a is not None]

    # ------------------------------------------------------------ messages from a device
    async def handle(self, s: Session, m: dict) -> None:
        kind = m.get("type")
        if kind == "hello":
            s.device = str(m.get("device") or "screen")[:40]
            s.identify(m.get("person"), m.get("token"))
            await s.send({"type": "welcome", "person": s.person_id, "name": s.person.get("name"),
                          "role": s.role, "routes": self.routes()})
            await s.send({"type": "mood", "values": self.mood.snapshot()})
            if not self.routes():
                await s.send({"type": "notice", "message": "No language model is set up yet; see server/README.md."})
        elif kind == "say":
            text = str(m.get("text", "")).strip()[:8000]
            if text:
                self.cancel(s)
                s.task = asyncio.create_task(self.turn(s, text))
        elif kind == "interrupted":
            self.cancel(s)
        elif kind == "event":
            name = str(m.get("name", ""))
            if name in self.cfg.mood_model["events"]:
                self.mood.event(name)
                await self.broadcast_mood()

    def cancel(self, s: Session) -> None:
        if s.task and not s.task.done():
            s.task.cancel()

    async def broadcast_mood(self) -> None:
        msg = {"type": "mood", "values": self.mood.snapshot()}
        for s in list(self.sessions):
            try:
                await s.send(msg)
            except Exception:
                self.sessions.discard(s)

    # ------------------------------------------------------------ one conversational turn
    async def turn(self, s: Session, text: str, force: str | None = None) -> None:
        mem = self.memory
        mem.add_turn(s.id, s.person_id, "user", text)
        self.mood.event("spoken_to")
        if time.localtime(self.clock()).tm_hour < 5:
            self.mood.event("late_night", 0.3)

        recalled = mem.recall(text, s.person_id, s.role, self.mem_cfg.get("recall_limit", 8))
        cs = s.content_settings()
        system = persona.build(self.cfg, content_text=content.instructions(self.cfg.content, cs),
                               mood_text=self.mood.describe(), person=s.person, person_id=s.person_id,
                               device=s.device, recalled=recalled, now=self.clock())
        history = mem.recent_turns(s.id, self.mem_cfg.get("recent_turns", 24))
        messages = _alternate([{"role": t["role"], "content": t["text"]} for t in history])

        parser = SegmentParser(self.cfg.mood_model)
        said: list[str] = []
        route = {"name": None}
        cut = False

        async def emit(segs):
            for seg in segs:
                for c in seg.cues:
                    if c["kind"] == "emotion":
                        self.mood.emote(c["name"], c["intensity"])
                said.append(seg.text)
                await s.send({"type": "segment", **seg.as_dict()})

        await s.send({"type": "reply_start"})
        try:
            async for delta in self.router.stream(system, messages, text, force,
                                                  on_route=lambda name, heavy: route.update(name=name)):
                await emit(parser.feed(delta))
            await emit(parser.flush())
        except asyncio.CancelledError:
            cut = True
        except LLMError as e:
            log.warning("turn failed: %s", e)
            await s.send({"type": "error", "message": f"I couldn't think of a reply: {e}"})
            self.mood.event("task_failed", 0.5)
        reply = " ".join(t for t in said if t).strip()
        if reply:
            mem.add_turn(s.id, s.person_id, "assistant", reply + (" [interrupted]" if cut else ""))
        try:
            await s.send({"type": "reply_end", "route": route["name"], "interrupted": cut})
            await self.broadcast_mood()
        except Exception:
            pass
        if not cut and len(mem.unconsolidated(s.id)) >= CONSOLIDATE_AFTER:
            asyncio.create_task(self.consolidate(s))

    # ------------------------------------------------------------ memory consolidation
    async def consolidate(self, s: Session) -> dict:
        if s.id in self._consolidating:
            return {}
        self._consolidating.add(s.id)
        try:
            turns = self.memory.unconsolidated(s.id)
            if len(turns) < 2:
                return {}
            name = s.person.get("name") or s.person_id
            prompt = CONSOLIDATE_PROMPT.format(person=name, transcript=persona.transcript(turns, name))
            try:
                # private conversation stays on the local model when there is one
                out = await self.router.complete(["You turn conversations into memory records."],
                                                 [{"role": "user", "content": prompt}],
                                                 force="local" if self.router.local else None)
            except LLMError as e:
                log.warning("consolidation failed: %s", e)
                return {}
            result = parse_json_reply(out)
            if not result:
                return {}
            return self.memory.apply_consolidation(s.id, result, s.person_id,
                                                   keep_recent=self.mem_cfg.get("recent_turns", 24))
        finally:
            self._consolidating.discard(s.id)

    async def close(self, s: Session) -> None:
        self.cancel(s)
        self.sessions.discard(s)
        await self.consolidate(s)


def _alternate(msgs: list[dict]) -> list[dict]:
    """Merge same-role neighbours and make sure the list starts with the user (both APIs want that)."""
    out: list[dict] = []
    for m in msgs:
        if out and out[-1]["role"] == m["role"]:
            out[-1] = {"role": m["role"], "content": out[-1]["content"] + "\n" + m["content"]}
        else:
            out.append(dict(m))
    while out and out[0]["role"] != "user":
        out.pop(0)
    return out


async def serve(cfg, host: str | None = None, port: int | None = None, router: Router | None = None) -> None:
    import websockets

    brain = Brain(cfg, router=router)
    host = host or cfg.brain["server"].get("host", "0.0.0.0")
    port = port or cfg.brain["server"].get("port", 8765)

    async def conn(ws):
        async def send(msg):
            await ws.send(json.dumps(msg))
        s = Session(brain, send)
        brain.sessions.add(s)
        log.info("device connected (%s)", s.id)
        try:
            async for raw in ws:
                try:
                    m = json.loads(raw)
                except (TypeError, json.JSONDecodeError):
                    continue
                if isinstance(m, dict):
                    await brain.handle(s, m)
        except websockets.ConnectionClosed:
            pass
        finally:
            log.info("device disconnected (%s)", s.id)
            await brain.close(s)

    async def heartbeat():
        while True:
            await asyncio.sleep(60)
            brain.mood.event("idle_minute")
            await brain.broadcast_mood()

    async with websockets.serve(conn, host, port, max_size=1 << 20):
        log.info("Demi's brain listening on ws://%s:%s (models: %s)", host, port, ", ".join(brain.routes()) or "none")
        await heartbeat()
