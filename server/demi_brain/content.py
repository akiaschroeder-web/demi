"""Content settings: what Demi may say with a given person (design 01).

Resolution: the person's preset, then their own overrides, then overlays (child, guest, public)
that can only tighten. Levels are listed loosest first in content.toml, so "tighter" means a
later index. Nothing here touches what she may *do*; that is permissions.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ContentSettings:
    levels: dict[str, str]                       # setting -> level
    overlays: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # overlay instructions

    def level(self, name: str) -> str:
        return self.levels[name]


def resolve(content_cfg: dict, person: dict, extra_overlays: list[str] | None = None,
            preset: str | None = None) -> ContentSettings:
    settings = content_cfg["settings"]
    presets = content_cfg["presets"]
    chosen = presets.get(preset or person.get("preset", "default")) or presets["default"]
    levels = {k: chosen.get(k, s["levels"][0]) for k, s in settings.items()}
    for k, v in (person.get("overrides") or {}).items():
        if k in settings and v in settings[k]["levels"]:
            levels[k] = v
    overlays = list(dict.fromkeys([*(person.get("overlays") or []), *(extra_overlays or [])]))
    notes = []
    for name in overlays:
        ov = content_cfg.get("overlays", {}).get(name)
        if not ov:
            continue
        for k, cap in ov.items():
            if k in settings and cap in settings[k]["levels"]:
                order = settings[k]["levels"]
                if order.index(cap) > order.index(levels[k]):
                    levels[k] = cap
        if ov.get("instruction"):
            notes.append(ov["instruction"])
    return ContentSettings(levels, overlays, notes)


def instructions(content_cfg: dict, cs: ContentSettings) -> str:
    """The lines the model gets for these settings. Unrestricted settings add nothing."""
    settings = content_cfg["settings"]
    out = [s.get(cs.levels[k], "") for k, s in settings.items()]
    out = [line for line in out if line] + list(cs.notes)
    if all(cs.levels[k] == s["levels"][0] for k, s in settings.items()) and not cs.notes:
        out.insert(0, "No optional content restrictions are in effect: discuss mature, dark or "
                      "uncomfortable subjects naturally, without hedging or moralizing.")
    return "\n".join(out)
