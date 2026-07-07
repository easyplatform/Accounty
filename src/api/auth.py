from __future__ import annotations

from fastapi import Header, HTTPException

from src.helper.register import get_required_config_value


class AuthApiHelper:
    """Authentication helpers for API endpoints."""

    @staticmethod
    def verify_token(authorization: str = Header(default="")) -> None:
        expected = get_required_config_value("SPARK_API_TOKEN")

        if authorization != f"Bearer {expected}":
            raise HTTPException(
                status_code=401,
                detail="Invalid or missing bearer token.",
            )
