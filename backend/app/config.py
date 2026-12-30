from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MEDINSIGHT_", env_file=".env", extra="ignore")

    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    max_file_mb: int = 10
    # Analyses live in memory only and are forgotten after this long.
    keep_minutes: int = 60
    max_stored: int = 500
    # Off by default. When set, test names and numbers (nothing else) are sent to OpenAI for the summary.
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"


settings = Settings()
