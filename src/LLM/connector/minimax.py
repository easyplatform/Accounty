"""MiniMax connector implementation."""

from typing import Any, Dict

from src.LLM.connector.base import Connector

from src.schema.config.llm_config import MiniMaxConfig

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI


class MiniMaxConnector(Connector[MiniMaxConfig]):
    """Connector implementation for Minimax chat models."""

    def init_model(self) -> BaseChatModel:
        """Initialize an Minimax chat model instance.

        Returns:
            Configured ``ChatOpenAI`` model. MiniMax uses the OpenAI Chat API.
        """

        kwargs: Dict[str, Any] = {
            "model": self.cfg.model,
            "base_url": "https://api.minimax.io/v1",
            "api_key": self.cfg.api_key.get_secret_value(),
            "extra_body": {"reasoning_split": True},
        }

        return ChatOpenAI(**kwargs)
