"""Runtime configuration, read from environment / .env (never committed)."""

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM: claude_code = local Claude Code CLI (uses the Claude plan you're logged in with)
    llm_backend: Literal["claude_code", "anthropic_api"] = "claude_code"
    claude_cli: str = "claude"
    model_lesson: str = "sonnet"   # claude_code aliases; use full ids with anthropic_api
    model_chat: str = "haiku"

    english_level: Literal["A2", "B1", "B2"] = "A2"
    meeting_source: Literal["manual", "folder", "granola_mcp", "granola_api", "teams_graph"] = (
        "folder"
    )
    topics_dir: str = "~/BusinessEnglish/temas"
    data_dir: str = "data"

    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = "gPyVBJsWqfJ2ebvj7Pse"  # "Odette - Calm, Clear and Friendly"
    elevenlabs_model_id: str = "eleven_flash_v2_5"
    tts_enabled: bool = True

    timezone: str = "America/Sao_Paulo"
    data_retention_days: int = 30
    monthly_budget_usd: float | None = None

    @field_validator("monthly_budget_usd", mode="before")
    @classmethod
    def _empty_is_none(cls, v: object) -> object:
        return None if v == "" else v

    @property
    def db_path(self) -> Path:
        return Path(self.data_dir) / "bizeng.db"

    @property
    def audio_dir(self) -> Path:
        return Path(self.data_dir) / "audio"
