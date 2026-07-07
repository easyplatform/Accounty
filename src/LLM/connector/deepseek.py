"""Deepseek connector implementations."""

from typing import Any, Dict

from src.LLM.connector.base import Connector

from src.schema.config.llm_config import DeepseekConfig
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI


class DeepseekConnector(Connector[DeepseekConfig]):
    """Connector implementation for Ollama chat models."""

    def init_model(self) -> BaseChatModel:
        """Initialize an Ollama chat model instance.

        Returns:
            Configured ``ChatOpenAI`` model for deepseek.
        """

        kwargs: Dict[str, Any] = {
            "model": self.cfg.model,
            "base_url": self.cfg.base_url,
            "api_key" : self.cfg.api_key.get_secret_value(),
            "reasoning_effort" : "high",
            "stream" : False,
            "extra_body" : {
                "thinking": {"type": "enabled"}
                }
        }

        return ChatOpenAI(**kwargs)

