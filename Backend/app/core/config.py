"""
Application configuration using Pydantic Settings
Loads from environment variables and .env file
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    APP_NAME: str = "AutoGenPub+ Pro"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    
    # Scopus API
    SCOPUS_API_KEY: str
    SCOPUS_INST_TOKEN: Optional[str] = None
    SCOPUS_TIMEOUT: int = 30
    SCOPUS_MAX_RETRIES: int = 3
    
    # LLM Provider Selection
    LLM_PROVIDER: str = "gemini"  # Options: gemini, openai
    
    # Gemini API
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_MAX_TOKENS: int = 950_000
    GEMINI_TIMEOUT: int = 60
    
    # OpenAI API
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    OPENAI_MAX_TOKENS: int = 1500  # Max tokens for response generation
    OPENAI_TEMPERATURE: float = 0.7  # Creativity level (0.0-1.0)
    OPENAI_TIMEOUT: int = 60
    
    # Cache
    CACHE_DB_PATH: str = "cache.db"
    CACHE_TTL_SECONDS: int = 86400  # 24 hours
    CACHE_TTL_GEMINI_SECONDS: int = 604800  # 7 days
    
    # Rate Limiting
    RATE_LIMIT: str = "10/minute"  # Format: "requests/time_unit"
    
    # GITAM Scraper
    GITAM_BASE_URL: str = "https://www.gitam.edu/faculty"
    GITAM_TIMEOUT: int = 10
    SCRAPING_ENABLED: bool = True  # Can disable web scraping
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"
    
    # API Server
    HOST: str = "127.0.0.1"  # localhost for Windows compatibility
    PORT: int = 8000
    RELOAD: bool = False
    
    # PostgreSQL Database
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "autogenpub_db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    @property
    def scopus_headers(self) -> dict:
        """Generate Scopus API headers with authentication"""
        headers = {
            "X-ELS-APIKey": self.SCOPUS_API_KEY,
            "Accept": "application/json"
        }
        if self.SCOPUS_INST_TOKEN:
            headers["X-ELS-Insttoken"] = self.SCOPUS_INST_TOKEN
        return headers


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses lru_cache to ensure settings are loaded only once.
    """
    return Settings()


# Convenience export
settings = get_settings()
