"""Pydantic configuration models for supported LLM providers."""

from typing import Optional

from pydantic import BaseModel, Field, HttpUrl, SecretStr

from src.schema.agent.llm_logic import LLMLogicConfig


class LangfuseConfig(BaseModel):
    """Credentials and endpoint configuration for Langfuse tracing."""

    secret_key: SecretStr
    public_key: SecretStr
    base_url: HttpUrl


class BaseModelConfig(BaseModel):
    """Common model configuration shared by provider configs."""

    model: str
    langfuse: Optional[LangfuseConfig] = None


class OllamaConfig(BaseModelConfig):
    """Ollama-specific connection settings."""

    base_url: str
    token: Optional[SecretStr] = None
    user: str = None
    pwd: Optional[SecretStr] = None


class DeepseekConfig(BaseModelConfig):
    """Ollama-specific connection settings."""

    base_url: str
    api_key: SecretStr

class MiniMaxConfig(BaseModelConfig):
    """MiniMax-specific connection settings."""

    api_key: SecretStr
    url: HttpUrl


class OpenAIConfig(BaseModelConfig):
    """OpenAI-specific API settings."""

    api_key: SecretStr | None = Field(
        default=None,
        description="OpenAI API key",
    )


__all__ = [
    "LangfuseConfig",
    "BaseModelConfig",
    "OllamaConfig",
    "OpenAIConfig",
    "LLMLogicConfig",
]
