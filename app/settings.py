from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"

    azure_search_endpoint: str
    azure_search_index_name: str = "sharepoint-index"
    azure_search_query_key: str
    azure_search_admin_key: str | None = None
    azure_search_api_version: str = "2026-05-01-preview"
    azure_search_query_type: str = "simple"
    azure_search_semantic_config: str | None = None

    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_chat_deployment: str

    rag_top_k: int = Field(default=5, ge=1, le=20)
    rag_max_source_chars: int = Field(default=2500, ge=500, le=10000)


@lru_cache
def get_settings() -> Settings:
    return Settings()
