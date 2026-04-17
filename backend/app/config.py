from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "reddit-research/0.1"

    anthropic_api_key: str = ""

    database_url: str = f"sqlite:///{BACKEND_ROOT / 'data' / 'research.db'}"
    exports_dir: Path = BACKEND_ROOT / "data" / "exports"
    default_synth_model: str = "claude-sonnet-4-6"


settings = Settings()
settings.exports_dir.mkdir(parents=True, exist_ok=True)
