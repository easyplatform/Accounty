"""Ollama connector implementations."""

from typing import Any, Dict

from src.LLM.connector.base import Connector

from src.schema.config.llm_config import OllamaConfig
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama

import base64


class OllamaConnector(Connector[OllamaConfig]):
    """Connector implementation for Ollama chat models."""

    def init_model(self) -> BaseChatModel:
        """Initialize an Ollama chat model instance.

        Returns:
            Configured ``ChatOllama`` model.
        """

        kwargs: Dict[str, Any] = {
            "model": self.cfg.model,
            "base_url": self.cfg.base_url,
            "think": True,
        }

        return ChatOllama(**kwargs)


class OllamaTokenConnector(Connector[OllamaConfig]):
    """Connector implementation for Ollama chat models with token required."""

    def init_model(self) -> BaseChatModel:
        """Initialize an authenticated Ollama chat model instance.

        Returns:
            Configured ``ChatOllama`` model with authorization headers.
        """
        kwargs: Dict[str, Any] = {
            "model": self.cfg.model,
            "base_url": self.cfg.base_url,
            "think": True,
            "client_kwargs": {
                "headers": {
                    "Authorization": f"Bearer {self.cfg.token.get_secret_value()}",
                }
            },
        }

        return ChatOllama(**kwargs)


class OllamaPangolinConnector(Connector[OllamaConfig]):
    """Connector implementation for Ollama chat models with token required."""

    def init_model(self) -> BaseChatModel:
        """Initialize an authenticated Ollama chat model instance.

        Returns:
            Configured ``ChatOllama`` model with authorization headers.
        """
        auth = f"{self.cfg.user}:{self.cfg.pwd.get_secret_value()}"
        token = base64.b64encode(auth.encode("utf-8")).decode("utf-8")

        kwargs: Dict[str, Any] = {
            "model": self.cfg.model,
            "base_url": self.cfg.base_url,
            "think": True,
            "client_kwargs": {
                "headers": {
                    "Authorization": f"Basic {token}",
                }
            },
        }

        return ChatOllama(**kwargs)
