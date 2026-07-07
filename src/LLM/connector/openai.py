"""OpenAI connector implementation."""

from typing import Any, Dict

from src.LLM.connector.base import Connector

from src.schema.config.llm_config import OpenAIConfig
from langchain_core.language_models import BaseChatModel


class OpenAIConnector(Connector[OpenAIConfig]):
    """Connector implementation for OpenAI chat models."""

    def init_model(self) -> BaseChatModel:
        """Initialize an OpenAI chat model instance.

        Returns:
            Configured ``ChatOpenAI`` model.
        """
        from langchain_openai import ChatOpenAI

        kwargs: Dict[str, Any] = {
            "model": self.cfg.model,
            "api_key": self.cfg.api_key,
            "reasoning": {"effort": "medium"},
            "use_responses_api": True,
        }

        return ChatOpenAI(**kwargs)
