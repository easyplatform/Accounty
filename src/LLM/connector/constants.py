"""Shared enum constants for LLM connector selection."""

from enum import StrEnum


class ConnectorType(StrEnum):
    """Supported connector identifiers for ``LLMCaller``."""

    OLLAMA_LOCAL = "ollama"
    OLLAMA_VAST = "ollama_token"
    OLLAMA_PANGOLIN = "ollama_pangolin"
    OPENAI = "openai"
    MINIMAX = "minimax"
    DEEPSEEK = "deepseek"
