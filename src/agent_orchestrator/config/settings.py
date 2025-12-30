"""Configuration management using Pydantic settings."""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMSettings(BaseSettings):
    """LLM provider configuration."""

    model_config = SettingsConfigDict(env_prefix="")

    # Anthropic settings
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    anthropic_default_model: str = "claude-sonnet-4-20250514"

    # AWS Bedrock settings
    aws_region: str = Field(default="us-east-1", alias="AWS_REGION")
    bedrock_claude_model: str = "anthropic.claude-sonnet-4-20250514-v1:0"
    use_bedrock: bool = Field(default=False, alias="USE_BEDROCK")

    # OpenAI settings
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_default_model: str = "gpt-4o"

    # Common settings
    default_max_tokens: int = Field(default=4096, alias="DEFAULT_MAX_TOKENS")
    default_temperature: float = Field(default=0.7, alias="DEFAULT_TEMPERATURE")
    request_timeout: int = Field(default=120, alias="REQUEST_TIMEOUT_SECONDS")


class StorageSettings(BaseSettings):
    """Storage configuration."""

    model_config = SettingsConfigDict(env_prefix="")

    storage_backend: Literal["memory", "redis"] = Field(
        default="memory", alias="STORAGE_BACKEND"
    )
    redis_url: str = Field(default="redis://localhost:6379", alias="REDIS_URL")
    redis_prefix: str = "agent_orchestrator:"
    conversation_ttl_hours: int = 24


class ObservabilitySettings(BaseSettings):
    """Observability configuration."""

    model_config = SettingsConfigDict(env_prefix="")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    enable_metrics: bool = Field(default=True, alias="ENABLE_METRICS")
    metrics_port: int = Field(default=9090, alias="METRICS_PORT")


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Nested settings
    llm: LLMSettings = Field(default_factory=LLMSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    observability: ObservabilitySettings = Field(default_factory=ObservabilitySettings)

    # Workspace configuration
    workspace_path: str = Field(default=".", alias="WORKSPACE_PATH")

    @classmethod
    def load(cls) -> "Settings":
        """Load settings from environment and .env file."""
        return cls(
            llm=LLMSettings(),
            storage=StorageSettings(),
            observability=ObservabilitySettings(),
        )
