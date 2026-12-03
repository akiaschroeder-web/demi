"""Operational safety: what Demi may DO, for whom (design 04 §14, §16; 01).

Independent of the content settings: someone whose conversations are uncensored gets no extra
power over locks, purchases or accounts. The only content setting consulted is the person's
confirmation preference, and it can only remove confirmations for low-risk, reversible actions.
High and critical actions always need verification beyond recognising a voice or a face.
"""
from __future__ import annotations

from dataclasses import dataclass

SENSITIVITY = ["minimal", "low", "moderate", "elevated", "high", "critical"]


@dataclass(frozen=True)
class Action:
    name: str
    sensitivity: str          # one of SENSITIVITY
    reversible: bool = True
    about: str = ""


@dataclass(frozen=True)
class Decision:
    allowed: bool
    confirm: bool = False     # ask "are you sure?" first
    verify: bool = False      # needs a real check (PIN / approval on a trusted phone)
    reason: str = ""


def authorize(action: Action, role: str, roles_cfg: dict, confirmations: str = "normal",
              verified: bool = False, ambiguous: bool = False) -> Decision:
    level = SENSITIVITY.index(action.sensitivity)
    cap = SENSITIVITY.index(roles_cfg.get(role, {}).get("max_sensitivity", "minimal"))
    if level > cap:
        return Decision(False, reason=f"the {role} role can't do {action.sensitivity}-sensitivity actions")
    if action.sensitivity in ("high", "critical"):
        if not verified:
            return Decision(False, verify=True, confirm=True, reason="needs verification")
        return Decision(True, confirm=True)
    if action.sensitivity == "elevated":
        return Decision(True, confirm=ambiguous or not action.reversible or confirmations != "minimal")
    # minimal / low / moderate
    confirm = ambiguous or (confirmations == "cautious" and level >= 1) or (not action.reversible and level >= 2)
    return Decision(True, confirm=confirm)
