"""Runtime configuration, read from environment / .env (never committed)."""

from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_model_debrief: str = "claude-sonnet-5-5"
    anthropic_model_chat: str = "claude-haiku-5-5"
    english_level: Literal["A2", "B1", "B2"] = "A2"
    meeting_source: Literal["manual", "granola_mcp", "granola_api", "teams_graph"] = "manual"
    timezone: str = "America/Sao_Paulo"
    data_retention_days: int = 30
    monthly_budget_usd: float | None = None
    bizeng_db_path: str = "data/bizeng.db"

    @field_validator("monthly_budget_usd", mode="before")
    @classmethod
    def _empty_is_none(cls, v: object) -> object:
        return None if v == "" else v
