from __future__ import annotations

from typing import Any

__all__ = ["HookBridge", "HookKind", "HookMessage", "HookStatus"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from src.hook.hook import HookBridge, HookKind, HookMessage, HookStatus

        values = {
            "HookBridge": HookBridge,
            "HookKind": HookKind,
            "HookMessage": HookMessage,
            "HookStatus": HookStatus,
        }
        return values[name]

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
