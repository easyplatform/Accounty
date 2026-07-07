"""High-level LLM caller that resolves provider config and executes inference."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Any

from src.schema.config.extension import InputExtensionsConfig
from src.schema.input.input_loader import ChatRequestBuilder
from src.schema.config.llm_config import (
    OllamaConfig,
    OpenAIConfig,
    LangfuseConfig,
    MiniMaxConfig,
    DeepseekConfig,
)
from src.schema.output.output import AnswerBase
from src.LLM.connector.ollama import (
    OllamaConnector,
    OllamaTokenConnector,
    OllamaPangolinConnector,
)
from src.LLM.connector.minimax import MiniMaxConnector
from src.LLM.connector.openai import OpenAIConnector
from src.LLM.connector.constants import ConnectorType
from src.LLM.connector.deepseek import DeepseekConnector


class LLMCaller:
    """Resolve configuration, build connector, and run structured inference."""

    def __init__(
        self,
        provider: ConnectorType,
        model: str,
    ) -> None:
        """Initialize provider settings, extension config, and connector.

        Args:
            provider: Provider identifier (for example ``openai`` or ``ollama``).
            model: Model name for the selected provider.

        Raises:
            RuntimeError: If required environment variables are missing.
            ValueError: If provider is unsupported.
        """
        self.provider = provider
        self.model = model
        self.extensions_path = Path(self._require_env("EXTENSION_YAML"))

        self.langfuse_config = None
        if self._exist_env("LANGFUSE_BASE_URL"):
            self.langfuse_config = self._build_langfuse_config()

        self.extensions_config = self._load_extensions_config(self.extensions_path)

        self.connector = self._create_connector()

        self.chat_builder = ChatRequestBuilder(extensions=self.extensions_config)

    def _require_env(self, name: str) -> str:
        value = os.getenv(name)
        if not value:
            raise RuntimeError(f"Missing required environment variable: {name}")
        return value

    def _exist_env(self, name: str) -> bool:
        result = False
        value = os.getenv(name)
        if value:
            result = True
        return result

    def _build_langfuse_config(self) -> LangfuseConfig:
        return LangfuseConfig(
            secret_key=self._require_env("LANGFUSE_SECRET_KEY"),
            public_key=self._require_env("LANGFUSE_PUBLIC_KEY"),
            base_url=self._require_env("LANGFUSE_BASE_URL"),
        )

    def _build_ollama_config(self) -> OllamaConfig:
        return OllamaConfig(
            base_url=self._require_env("OLLAMA_BASE_URL"),
            model=self.model,
            langfuse=self.langfuse_config,
        )

    def _build_ollama_token_config(self) -> OllamaConfig:
        return OllamaConfig(
            base_url=self._require_env("OLLAMA_TOKEN_BASE_URL"),
            model=self.model,
            token=self._require_env("OLLAMA_TOKEN"),
            langfuse=self.langfuse_config,
        )

    def _build_ollama_pangolin_config(self) -> OllamaConfig:
        return OllamaConfig(
            base_url=self._require_env("OLLAMA_PANGOLIN_URL"),
            model=self.model,
            user=self._require_env("OLLAMA_PANGOLIN_USER"),
            pwd=self._require_env("OLLAMA_PANGOLIN_PWD"),
            langfuse=self.langfuse_config,
        )

    def _build_openai_config(self) -> OpenAIConfig:
        return OpenAIConfig(
            model=self.model,
            api_key=self._require_env("OPENAI_API_KEY"),
            langfuse=self.langfuse_config,
        )
    
    def _build_deepseek_config(self) -> DeepseekConfig:
        return DeepseekConfig(
            model=self.model,
            base_url=self._require_env("DEEPSEEK_URL"),
            api_key=self._require_env("DEEPSEEK_API_KEY"),
            langfuse=self.langfuse_config,
        )

    def _build_minimax_config(self) -> OpenAIConfig:

        return MiniMaxConfig(
            model=self.model,
            url=self._require_env("MINIMAX_URL"),
            api_key=self._require_env("MINIMAX_API_KEY"),
            langfuse=self.langfuse_config,
        )

    def _load_extensions_config(self, path: str | Path) -> InputExtensionsConfig:
        return InputExtensionsConfig.from_yaml(path)

    def _create_connector(self):
        match self.provider:
            case ConnectorType.OLLAMA_LOCAL:
                cfg = self._build_ollama_config()
                return OllamaConnector(cfg=cfg)

            case ConnectorType.OLLAMA_VAST:
                cfg = self._build_ollama_token_config()
                return OllamaTokenConnector(cfg=cfg)

            case ConnectorType.OLLAMA_PANGOLIN:
                cfg = self._build_ollama_pangolin_config()
                return OllamaPangolinConnector(cfg=cfg)

            case ConnectorType.OPENAI:
                cfg = self._build_openai_config()
                return OpenAIConnector(cfg=cfg)

            case ConnectorType.MINIMAX:
                cfg = self._build_minimax_config()
                return MiniMaxConnector(cfg=cfg)
            
            case ConnectorType.DEEPSEEK:
                cfg = self._build_deepseek_config()
                return DeepseekConnector(cfg=cfg)

            case _:
                raise ValueError(f"Unsupported provider: {self.provider}")

    def build_request(
        self,
        prompt: str,
        system: str | None = None,
        files: list[str] | None = None,
        params: Dict[str, Any] | None = None,
    ):
        """Build a ``ChatRequest`` from prompt text and optional files.

        Args:
            prompt: User prompt text.
            system: Optional system prompt text.
            files: Optional file paths to load as request inputs.
            params: Optional model runtime parameters.

        Returns:
            Chat request object consumed by the connector.
        """
        return self.chat_builder.create_chat_request(
            prompt=prompt, system=system, files=files or [], params=params or {}
        )

    def infer(
        self,
        prompt: str,
        system: str,
        output_model: AnswerBase,
        files: list[str] | None = None,
        params: Dict[str, Any] | None = None,
    ):
        """Run connector inference and parse output with ``output_model``.

        Args:
            prompt: User prompt text.
            system: System prompt text.
            output_model: Pydantic model that defines expected output shape.
            files: Optional file paths to include as input context.
            params: Optional model runtime parameters.

        Returns:
            Parsed model output returned by the active connector.
        """
        request = self.build_request(
            prompt=prompt, system=system, files=files, params=params
        )

        return self.connector.inference(input=request, output=output_model)
