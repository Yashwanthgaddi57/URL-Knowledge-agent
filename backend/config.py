"""Application configuration loaded from environment variables."""

import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM Configuration
    llm_provider: str = "gemini"
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    llm_model: str = "gemini-2.0-flash"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 4096

    # Embedding Configuration
    embedding_provider: str = "sentence_transformer"
    embedding_model: str = "all-MiniLM-L6-v2"
    openai_embedding_model: str = "text-embedding-3-small"
    gemini_embedding_model: str = "text-embedding-004"

    # Vector DB Configuration
    vector_db_provider: str = "chroma"
    chroma_persist_directory: str = "./chroma_db"

    # Chunking Configuration
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Scraper Configuration
    max_crawl_depth: int = 3
    max_pages_per_domain: int = 50
    request_timeout: int = 30
    max_page_size_bytes: int = 5 * 1024 * 1024  # 5 MB

    # Cache Configuration
    cache_ttl_seconds: int = 3600  # 1 hour
    cache_enabled: bool = True

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    # Rate Limiting
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
