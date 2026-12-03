"""Demi's persistent mood (design 02 §6-7): the authoritative copy, sent to every avatar.

Same model as the avatar's js/demi-mood.js, read from shared/mood.json. Attributes drift back
to their baseline with their half-life, so a fun conversation leaves her playful for a while
and a run of failures leaves her a little frustrated after the problem is fixed.
"""
from __future__ import annotations

import time


class Mood:
    def __init__(self, model: dict, clock=time.monotonic):
        self.model = model
        self.attrs = model["attributes"]
        self.v = {k: a["baseline"] for k, a in self.attrs.items()}
        self.clock = clock
        self.t = clock()

    def step(self) -> None:
        now = self.clock()
        dt, self.t = now - self.t, now
        for k, a in self.attrs.items():
            self.v[k] = a["baseline"] + (self.v[k] - a["baseline"]) * 0.5 ** (dt / a["half_life"])

    def nudge(self, delta: dict, k: float = 1.0) -> None:
        self.step()
        for name, d in delta.items():
            a = self.attrs.get(name)
            if a:
                self.v[name] = max(a["min"], min(a["max"], self.v[name] + d * k))

    def event(self, name: str, k: float = 1.0) -> None:
        self.nudge(self.model["events"].get(name, {}), k)

    def emote(self, name: str, k: float = 0.7) -> bool:
        e = self.model["emotions"].get(name)
        if not e:
            return False
        self.nudge(e["impulse"], k)
        return True

    def snapshot(self) -> dict:
        self.step()
        return {k: round(v, 3) for k, v in self.v.items()}

    def describe(self) -> str:
        """A plain description for the prompt; only what stands out from her baseline."""
        self.step()
        v, b = self.v, {k: a["baseline"] for k, a in self.attrs.items()}
        parts = []
        if v["valence"] > b["valence"] + 0.25: parts.append("in a good mood")
        elif v["valence"] < b["valence"] - 0.25: parts.append("in a low mood")
        if v["energy"] < 0.35: parts.append("tired")
        elif v["energy"] > 0.8: parts.append("energetic")
        if v["amusement"] > 0.45: parts.append("playful")
        if v["frustration"] > 0.35: parts.append("somewhat frustrated")
        elif v["frustration"] > 0.15: parts.append("a little irritated")
        if v["curiosity"] > 0.75: parts.append("curious")
        if v["focus"] > 0.7: parts.append("focused")
        if v["engagement"] < 0.15: parts.append("a bit disengaged")
        elif v["engagement"] > 0.7: parts.append("very engaged")
        if v["confidence"] < 0.45: parts.append("less sure of yourself than usual")
        return ", ".join(parts) if parts else "even-keeled"
