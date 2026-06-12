from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    internal_api_secret: str = "changeme"
    audio_storage_path: str = "/tmp/audio"


settings = Settings()
