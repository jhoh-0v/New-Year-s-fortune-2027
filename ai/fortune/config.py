import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    mode: str = "jitda"
    api_key: str = field(default="", repr=False)
    model: str = "jitda-chat"
    internal_token: str = field(default="", repr=False)

    @classmethod
    def load(cls) -> "Settings":
        env = dotenv_values(ROOT / ".env", interpolate=False)

        def read(name: str, default: str = "") -> str:
            return (os.getenv(name, env.get(name)) or default).strip()

        settings = cls(
            mode=read("FORTUNE_MODE", "jitda"),
            api_key=read("JITDA_API_KEY"),
            model=read("JITDA_MODEL", "jitda-chat"),
            internal_token=read("AI_INTERNAL_TOKEN"),
        )
        if settings.mode not in {"local", "jitda"}:
            raise ValueError("FORTUNE_MODE must be local or jitda")
        return settings
