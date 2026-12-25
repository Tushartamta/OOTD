from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./data/relish.db"
    tagger_provider: str = "mock"
    outfit_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_vision_model: str = "qwen3-vl:4b"
    ollama_text_model: str = ""
    gemini_api_key: str = ""
    enable_rembg: bool = False
    default_lat: float = 28.6139
    default_lon: float = 77.2090
    default_timezone: str = "Asia/Kolkata"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    upload_dir: str = "uploads"
    log_level: str = "INFO"
    log_file: str = "logs/relish.log"
    log_max_bytes: int = 5_000_000
    log_backup_count: int = 5

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()