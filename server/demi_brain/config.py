"""Loads the brain's configuration files (server/config/*.toml) and the shared mood model."""
from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = SERVER_DIR.parent


def _toml(path: Path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


@dataclass
class Config:
    identity: dict
    content: dict
    household: dict
    brain: dict
    mood_model: dict
    config_dir: Path

    @property
    def data_dir(self) -> Path:
        d = Path(self.brain["server"].get("data_dir", "data"))
        return d if d.is_absolute() else SERVER_DIR / d


def load(config_dir: Path | None = None) -> Config:
    d = Path(config_dir) if config_dir else SERVER_DIR / "config"
    return Config(
        identity=_toml(d / "identity.toml"),
        content=_toml(d / "content.toml"),
        household=_toml(d / "household.toml"),
        brain=_toml(d / "brain.toml"),
        mood_model=json.loads((REPO_DIR / "shared" / "mood.json").read_text()),
        config_dir=d,
    )
