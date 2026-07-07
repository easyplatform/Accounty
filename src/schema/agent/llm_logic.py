"""Configuration model for selecting default logic provider and model."""

from __future__ import annotations

import os

from pydantic import BaseModel, Field, model_validator

from src.LLM.connector.constants import ConnectorType

from src.helper.register import get_required_config_value


class LLMLogicConfig(BaseModel):
    """LLM provider/model settings with environment fallbacks."""

    provider: ConnectorType | None = Field(
        default=None,
        description="LLM provider name, e.g. 'ollama' or 'openai'.",
    )
    model: str | None = Field(
        default=None,
        description="Model id for the selected provider.",
    )

    @model_validator(mode="after")
    def apply_env_defaults(self) -> "LLMLogicConfig":
        """Populate unset values from ``DEFAULT_PROVIDER`` and ``DEFAULT_MODEL``."""
        if self.provider is None:
            self.provider = ConnectorType(
                str(get_required_config_value("DEFAULT_PROVIDER"))
            )

        if self.model is None:
            self.model = str(get_required_config_value("DEFAULT_MODEL"))

        return self


__all__ = ["LLMLogicConfig"]
