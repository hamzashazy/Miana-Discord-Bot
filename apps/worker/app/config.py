from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str
    database_url: str
    redis_url: str = "redis://localhost:6379"
    audio_storage_path: str = "/tmp/audio"
    audio_retention_hours: int = 24
    internal_api_secret: str = "changeme"
    api_base_url: str = "http://localhost:8000"


settings = Settings()
