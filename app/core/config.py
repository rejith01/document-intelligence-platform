from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    app_name: str = Field(default="Document Intelligence Platform")
    environment: str = Field(default="development")
    log_level: str = Field(default="INFO")

    class Config:
        env_file = ".env"
        extra = "ignore"   # <-- THIS LINE IS CRITICAL


settings = Settings()
