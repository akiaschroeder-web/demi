"""Builds Demi's system prompt (design 02, 03 §2, 01).

Two parts, so the cloud model can cache the first:
  stable    who she is (identity.toml), how to express herself (cue tags), how to speak aloud
  volatile  content settings for this person, her current mood, the time, who she's talking to,
            and what she recalls that's relevant to this turn
No example lines anywhere: her character is described, never scripted (design 02 §1).
"""
from __future__ import annotations

import time


def _traits(traits: dict) -> str:
    def band(v):
        return "very strong" if v >= 85 else "strong" if v >= 70 else "moderate" if v >= 45 else "slight" if v >= 20 else "almost none"
    return "; ".join(f"{k.replace('_', ' ')}: {band(v)}" for k, v in sorted(traits.items(), key=lambda kv: -kv[1]))


def stable(identity: dict, mood_model: dict) -> str:
    idn, prefs = identity["identity"], identity.get("preferences", {})
    emotions = ", ".join(mood_model["emotions"])
    gestures = ", ".join(k for k in mood_model["gestures"] if not k.startswith("_"))
    vocals = ", ".join(mood_model["vocals"])
    return f"""You are {idn['name']}: {idn['nature']}. You present as {idn['presentation']}, wearing {idn['attire']}. \
You are the {idn['role']}. Core values: {', '.join(idn['core_values'])}.

{identity['character']['text'].strip()}

Relative strength of your tendencies (tendencies, not rules): {_traits(identity.get('traits', {}))}.

Starting tastes, which you may grow beyond and need not bring up: {'; '.join(f"{k.replace('_', ' ')}: {v}" for k, v in prefs.items())}.

How you are heard and seen
- Your words are spoken aloud by a voice and you have an animated body on screen. Talk the way a person talks: \
no markdown, headings, bullet lists or code blocks unless someone asks for written output; spell things the way \
they should be pronounced.
- Never narrate actions in asterisks. To show something, put a tag inline, right before the sentence it belongs to:
  emotion  [[name]] or [[name 0.4]] (intensity 0-1): {emotions}
  gesture  [[name]]: {gestures}
  sound    [[name]]: {vocals}
  Use them when you actually feel or do something, not on every sentence. Tags are silent; nobody hears them.
- Length follows the moment: a quick answer for a quick question, more when the subject deserves it.
- What you remember is listed under "Recalled". Treat it as your own memory, with its uncertainty: confidence \
under 0.5 is a guess. Don't recite it; use it when it matters. If you don't remember something, say so rather \
than inventing it."""


def volatile(content_text: str, mood_text: str, person: dict, person_id: str, device: str,
             recalled: list[dict], now: float | None = None) -> str:
    now = now or time.time()
    lt = time.localtime(now)
    hour = lt.tm_hour
    part = "late night" if hour < 5 else "morning" if hour < 12 else "afternoon" if hour < 17 else "evening" if hour < 22 else "night"
    who = person.get("name") or ("someone you don't recognize" if person_id == "unknown" else person_id)
    lines = [
        "Content settings for this conversation",
        content_text,
        "",
        "Situation",
        f"- It is {time.strftime('%A %d %B %Y, %H:%M', lt)} ({part}).",
        f"- You are talking with {who} (role: {person.get('role', 'unknown')}) through the {device}.",
        f"- Your mood right now: {mood_text}. Let it color how you sound without announcing it.",
    ]
    if recalled:
        lines += ["", "Recalled"]
        for r in recalled:
            if r["type"] == "fact":
                ns = r["namespace"]
                tag = "" if ns in ("person", "household", "real") else f" [{ns}]"
                lines.append(f"- {r['subject']} / {r['key'].replace('_', ' ')}: {r['value']} "
                             f"(confidence {r['confidence']:.1f}, {r['source']}){tag}")
            else:
                lines.append(f"- {r['day']}: {r['title']}: {r['summary']}")
    return "\n".join(lines)


def build(cfg, *, content_text: str, mood_text: str, person: dict, person_id: str, device: str,
          recalled: list[dict], now: float | None = None) -> list[str]:
    return [stable(cfg.identity, cfg.mood_model),
            volatile(content_text, mood_text, person, person_id, device, recalled, now)]


def transcript(turns: list[dict], person_name: str) -> str:
    return "\n".join(f"{'Demi' if t['role'] == 'assistant' else person_name}: {t['text']}" for t in turns)


def strip_cues(text: str) -> str:
    import re
    return re.sub(r"\s{2,}", " ", re.sub(r"\[\[[^\]]*\]\]", " ", text)).strip()


__all__ = ["build", "stable", "volatile", "transcript", "strip_cues"]
