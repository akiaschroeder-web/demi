"""Splits Demi's streamed reply into sentence segments carrying her expression cues.

She tags her own replies inline with [[name]] or [[name 0.6]]: an emotion (shown on her face and
nudging her mood), a gesture (a pose) or a vocal sound (laugh, sigh…). The tags never reach the
spoken text. A cue belongs to the sentence it appears in or just before, so her face changes as
that sentence starts. Narrated actions like *smiles* are dropped (her body shows those).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

TAG = re.compile(r"\[\[\s*([a-zA-Z_]+)(?:\s+([0-9.]+))?\s*\]\]")
STARS = re.compile(r"\*[^*\n]{1,60}\*")
END = re.compile(r"([.!?…]+[\"')\]]*)(\s+)|(\n+)")


@dataclass
class Segment:
    text: str
    cues: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"text": self.text, "cues": self.cues}


class SegmentParser:
    def __init__(self, mood_model: dict):
        self.emotions = set(mood_model["emotions"])
        self.gestures = {k for k in mood_model["gestures"] if not k.startswith("_")}
        self.vocals = set(mood_model["vocals"])
        self.buf = ""
        self.pending: list[dict] = []
        self.all_cues: list[dict] = []

    def _cue(self, name: str, k: str | None) -> dict | None:
        name = name.lower()
        intensity = max(0.0, min(1.0, float(k))) if k else 0.7
        if name in self.emotions:
            return {"kind": "emotion", "name": name, "intensity": intensity}
        if name in self.gestures:
            return {"kind": "gesture", "name": name}
        if name in self.vocals:
            return {"kind": "vocal", "name": name}
        return None

    def _take_tags(self, text: str) -> str:
        def sub(m):
            c = self._cue(m.group(1), m.group(2))
            if c:
                self.pending.append(c); self.all_cues.append(c)
            return " "
        return re.sub(r"\s{2,}", " ", STARS.sub(" ", TAG.sub(sub, text)))

    def feed(self, delta: str) -> list[Segment]:
        self.buf += delta
        out = []
        while True:
            # don't cut inside an unfinished [[tag
            safe = self.buf
            open_at = safe.rfind("[[")
            if open_at != -1 and "]]" not in safe[open_at:]:
                safe = safe[:open_at]
            m = END.search(safe)
            if not m:
                break
            cut = m.end()
            piece, self.buf = self.buf[:cut], self.buf[cut:]
            seg = self._segment(piece)
            if seg:
                out.append(seg)
        return out

    def flush(self) -> list[Segment]:
        piece, self.buf = self.buf, ""
        seg = self._segment(piece, final=True)
        return [seg] if seg else []

    def _segment(self, piece: str, final: bool = False) -> Segment | None:
        text = self._take_tags(piece).strip()
        if not text and not (final and self.pending):
            return None            # cues alone wait for the next sentence
        seg = Segment(text, self.pending)
        self.pending = []
        return seg
