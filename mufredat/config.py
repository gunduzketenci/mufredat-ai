from __future__ import annotations
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    env: str = "development"
    port: int = 8011
    db_path: str = "data/mufredat.db"
    groq_api_key: str = ""
    gemini_api_key: str = ""

    model_config = SettingsConfigDict(
        env_prefix="MUFREDAT_",
        env_file=".env",
        extra="ignore",
    )

    @property
    def db_url(self) -> str:
        path = Path(self.db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{path.resolve()}"


settings = Settings()
