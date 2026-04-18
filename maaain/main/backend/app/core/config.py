from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "YouFirst"
    api_prefix: str = ""
    database_url: str = Field(
        default="postgresql+psycopg2://youfirst:youfirst@localhost:5432/youfirst",
        validation_alias="DATABASE_URL",
    )
    reports_dir: str = Field(default="backend/storage/reports", validation_alias="REPORTS_DIR")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    baseline_window_size: int = Field(default=7, validation_alias="BASELINE_WINDOW_SIZE")
    rolling_window_days: int = Field(default=7, validation_alias="ROLLING_WINDOW_DAYS")
    gemini_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("GEMINI_API_KEY", "geminiapi_key"),
        repr=False,
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
