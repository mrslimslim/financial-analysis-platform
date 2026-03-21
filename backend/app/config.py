"""Application configuration using pydantic-settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Application ---
    app_name: str = "Financial Analysis Platform"
    app_version: str = "0.2.0"
    debug: bool = False
    log_level: str = "INFO"

    # --- Database ---
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/finance_platform"

    # --- Redis ---
    redis_url: str = "redis://localhost:6379/0"

    # --- API Keys ---
    tushare_api_token: str = ""  # Tushare Pro 数据接口 Token
    fred_api_key: str = ""       # FRED 宏观数据 API Key（保留作为补充数据源）

    # --- CORS ---
    cors_origins: list[str] = [
        "http://localhost:5173", "http://localhost:3000"]

    # --- Cache TTLs (seconds) ---
    cache_ttl_quotes: int = 15
    cache_ttl_ohlcv: int = 3600       # 1 小时
    cache_ttl_macro: int = 86400      # 24 小时
    cache_ttl_news: int = 900         # 15 分钟
    cache_ttl_default: int = 300      # 5 分钟

    # --- DeepSeek / LLM (OpenAI 兼容模式) ---
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    deepseek_max_tokens: int = 4096

    # --- 新闻爬虫配置 ---
    news_crawl_timeout: int = 15          # 单个请求超时（秒）
    news_crawl_max_retries: int = 3       # 最大重试次数
    news_crawl_interval: int = 60         # 爬虫最小请求间隔（秒），防止被封
    news_crawl_user_agent: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
