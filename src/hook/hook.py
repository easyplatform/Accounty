from __future__ import annotations

import argparse
import hashlib
import hmac
import importlib.util
import json
import time
import uuid
from enum import StrEnum
from typing import Any, Mapping

import requests
from sqlalchemy import DateTime, Integer, String, Text, create_engine, func, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from src.helper.register import get_config_value, get_required_config_value, register_config


class HookKind(StrEnum):
    INFO = "info"
    APPROVAL = "approval"
    REQUEST_FOR_INFO = "request_for_info"


class HookStatus(StrEnum):
    UNPROCESSED = "unprocessed"
    COMPLETED = "completed"


class Base(DeclarativeBase):
    pass


class HookMessage(Base):
    __tablename__ = "hook_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        index=True,
        default=HookStatus.UNPROCESSED.value,
        nullable=False,
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    answer: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[Any] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class HookBridge:
    """Requester-side Postgres message bridge with an optional webhook nudge.

    This side only creates requests and waits. The receiver completes a request
    by setting ``status`` to ``completed`` and writing any response into
    ``answer``.
    """

    def __init__(
        self,
        engine: Engine | None = None,
        webhook_url: str | None = None,
        create_tables: bool = True,
    ) -> None:
        self.engine = engine or self._create_engine()
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.webhook_url = webhook_url if webhook_url is not None else self._env_optional("HOOK_AGENT_WEBHOOK_URL")

        if create_tables:
            Base.metadata.create_all(bind=self.engine)

    def info(self, message: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return self.create(HookKind.INFO, message, payload, wait=False)

    def request_approval(
        self,
        message: str,
        payload: Mapping[str, Any] | None = None,
        *,
        wait: bool = True,
        timeout_seconds: float | None = None,
    ) -> dict[str, Any]:
        return self.create(HookKind.APPROVAL, message, payload, wait=wait, timeout_seconds=timeout_seconds)

    def request_info(
        self,
        message: str,
        payload: Mapping[str, Any] | None = None,
        *,
        wait: bool = True,
        timeout_seconds: float | None = None,
    ) -> dict[str, Any]:
        return self.create(HookKind.REQUEST_FOR_INFO, message, payload, wait=wait, timeout_seconds=timeout_seconds)

    def create(
        self,
        kind: HookKind | str,
        message: str,
        payload: Mapping[str, Any] | None = None,
        *,
        wait: bool | None = None,
        timeout_seconds: float | None = None,
        notify: bool = True,
    ) -> dict[str, Any]:
        hook_kind = self._kind(kind)

        with self.session_factory() as session:
            row = HookMessage(
                kind=hook_kind.value,
                status=HookStatus.UNPROCESSED.value,
                message=message,
                payload=self._json_dict(payload),
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            result = self._row(row)

        if notify:
            self.notify(result["id"])

        should_wait = hook_kind != HookKind.INFO if wait is None else wait
        if should_wait:
            return self.wait_for_completion(result["id"], timeout_seconds=timeout_seconds)

        return self.get(result["id"]) or result

    def notify(self, hook_id: int) -> bool:
        if not self.webhook_url:
            return False

        hook = self.get(hook_id)
        if hook is None:
            raise KeyError(f"Hook message {hook_id} was not found.")

        body = self._webhook_body({"event": "hook.created", "hook_id": hook_id, "hook": hook})
        response = requests.post(
            self.webhook_url,
            data=body,
            headers=self._webhook_headers(body),
            timeout=self._env_float("HOOK_WEBHOOK_TIMEOUT_SECONDS", 10.0),
        )
        response.raise_for_status()
        return True

    def unprocessed(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(HookMessage)
                .where(HookMessage.status == HookStatus.UNPROCESSED.value)
                .order_by(HookMessage.created_at, HookMessage.id)
                .limit(limit)
            ).all()
            return [self._row(row) for row in rows]

    def wait_for_completion(
        self,
        hook_id: int,
        *,
        timeout_seconds: float | None = None,
        poll_seconds: float | None = None,
    ) -> dict[str, Any]:
        timeout = timeout_seconds if timeout_seconds is not None else self._env_float("HOOK_WAIT_TIMEOUT_SECONDS", 300.0)
        poll = poll_seconds if poll_seconds is not None else self._env_float("HOOK_WAIT_POLL_SECONDS", 2.0)
        deadline = time.monotonic() + timeout

        while True:
            hook = self.get(hook_id)
            if hook is None:
                raise KeyError(f"Hook message {hook_id} was not found.")
            if hook["status"] == HookStatus.COMPLETED.value:
                return hook

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Timed out waiting for hook message {hook_id}.")
            time.sleep(min(poll, remaining))

    def get(self, hook_id: int) -> dict[str, Any] | None:
        with self.session_factory() as session:
            row = session.get(HookMessage, hook_id)
            return self._row(row) if row else None

    @classmethod
    def _create_engine(cls) -> Engine:
        return create_engine(cls._database_url(), pool_pre_ping=True)

    @classmethod
    def _database_url(cls) -> URL:
        return URL.create(
            cls._postgres_driver(),
            username=cls._env("POSTGRES_HOOK_USER"),
            password=cls._env("POSTGRES_HOOK_PWD"),
            host=cls._env("POSTGRES_HOST"),
            port=int(cls._env("POSTGRES_PORT")),
            database=cls._env("POSTGRES_HOOK_DB"),
        )

    @staticmethod
    def _postgres_driver() -> str:
        for module_name, driver_name in (
            ("psycopg", "postgresql+psycopg"),
            ("psycopg2", "postgresql+psycopg2"),
            ("pg8000", "postgresql+pg8000"),
        ):
            if importlib.util.find_spec(module_name):
                return driver_name

        raise ModuleNotFoundError("No PostgreSQL driver found. Install `psycopg[binary]`.")

    @classmethod
    def _env(cls, key: str) -> str:
        try:
            return get_required_config_value(key)
        except RuntimeError:
            register_config()
            return get_required_config_value(key)

    @classmethod
    def _env_optional(cls, key: str) -> str | None:
        try:
            value = get_config_value(key)
        except RuntimeError:
            register_config()
            value = get_config_value(key)
        return value or None

    @classmethod
    def _env_float(cls, key: str, default: float) -> float:
        value = cls._env_optional(key)
        return default if value is None else float(value)

    @classmethod
    def _webhook_headers(cls, body: bytes) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "X-GitHub-Event": "hook.created",
            "X-GitHub-Delivery": str(uuid.uuid4()),
        }
        secret = cls._env_optional("HOOK_SECRET")
        if not secret:
            return headers

        signature = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        headers["X-Hub-Signature-256"] = f"sha256={signature}"
        return headers

    @staticmethod
    def _webhook_body(payload: Mapping[str, Any]) -> bytes:
        return json.dumps(payload, separators=(",", ":"), default=str).encode("utf-8")

    @staticmethod
    def _kind(kind: HookKind | str) -> HookKind:
        if isinstance(kind, HookKind):
            return kind
        return HookKind("info" if kind == "information" else kind)

    @staticmethod
    def _json_dict(value: Mapping[str, Any] | None) -> dict[str, Any]:
        return json.loads(json.dumps(dict(value or {}), default=str))

    @staticmethod
    def _row(row: HookMessage) -> dict[str, Any]:
        return {
            "id": row.id,
            "kind": row.kind,
            "status": row.status,
            "message": row.message,
            "payload": row.payload or {},
            "answer": row.answer,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }


def _json_arg(value: str | None) -> dict[str, Any]:
    return {} if value is None else json.loads(value)


def main() -> None:
    parser = argparse.ArgumentParser(description="Tiny requester-side Postgres hook bridge.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name in ("info", "approval", "request-info"):
        subparser = subparsers.add_parser(name)
        subparser.add_argument("message")
        subparser.add_argument("--payload-json")
        subparser.add_argument("--no-wait", action="store_true")

    subparsers.add_parser("unprocessed")

    args = parser.parse_args()
    hook = HookBridge()

    if args.command == "info":
        result = hook.info(args.message, _json_arg(args.payload_json))
    elif args.command == "approval":
        result = hook.request_approval(args.message, _json_arg(args.payload_json), wait=not args.no_wait)
    elif args.command == "request-info":
        result = hook.request_info(args.message, _json_arg(args.payload_json), wait=not args.no_wait)
    elif args.command == "unprocessed":
        result = hook.unprocessed()

    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
