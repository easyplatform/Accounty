"""Base classes for MCP server entrypoints."""

from typing import Literal
from pydantic import BaseModel, Field


class MCPServerRunConfig(BaseModel):
    """Data-only runtime configuration for an MCP server."""

    transport: Literal["stdio", "http", "sse"]
    host: str

    # Use either `port` directly or `port_config_key`.
    # Only needed for HTTP-like transports.
    port: int | None = None
    port_config_key: str | None = Field(default=None)
