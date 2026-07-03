from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    app_name: str = Field(default="Document Intelligence Platform")
    environment: str = Field(default="development")
    log_level: str = Field(default="INFO")

    database_url: str = Field(
        default="sqlite+aiosqlite:///./dev.db",
    )

    blob_storage_path: str = Field(
        default="./local_blobs",
    )

    openai_api_key: str | None = Field(
        default=None,
    )

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"   # <-- THIS LINE IS CRITICAL


settings = Settings()
