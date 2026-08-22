"""
Configuration management for Best Buy Catalog Comparison Agent.
Loads settings from environment variables and GCP Secret Manager.
"""
import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "/usr/local/google/home/udaylunawat/Desktop/l300/.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Application & Environment
    app_name: str = "Best Buy Catalog Comparison Agent"
    app_version: str = "1.0.0"
    agent_mode: str = os.getenv("AGENT_MODE", "enterprise")
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    port: int = int(os.getenv("PORT", "8080"))

    # GCP Project & Region
    project_id: str = os.getenv("GOOGLE_CLOUD_PROJECT", "fde-bestbuy-sandbox-dev")
    region: str = os.getenv("GOOGLE_CLOUD_REGION", "us-central1")

    # BigQuery Settings
    bigquery_dataset: str = os.getenv("BIGQUERY_DATASET", "catalog")
    bigquery_table: str = os.getenv("BIGQUERY_TABLE", "products")
    use_mock_data_fallback: bool = os.getenv("USE_MOCK_DATA_FALLBACK", "true").lower() == "true"

    # AI Model Settings - Using Gemini Flash 3.5
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    eval_model: str = os.getenv("EVAL_MODEL", "gemini-3.5-flash")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    use_vertexai: bool = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "false").lower() == "true"
    enable_google_search_grounding: bool = os.getenv("ENABLE_GOOGLE_SEARCH_GROUNDING", "true").lower() == "true"
    max_output_tokens: int = int(os.getenv("MAX_OUTPUT_TOKENS", "2048"))
    temperature: float = float(os.getenv("TEMPERATURE", "0.2"))

    # Observability
    enable_otel_tracing: bool = os.getenv("ENABLE_OTEL_TRACING", "false").lower() == "true"
    otel_service_name: str = "bestbuy-versus-catalog-agent"

settings = Settings()
