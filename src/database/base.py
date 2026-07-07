from __future__ import annotations

import importlib.util
import json
from typing import Any, ClassVar

from sqlalchemy import DateTime, create_engine, func, text
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from src.helper.register import get_config_value, get_required_config_value, register_config


class TimestampMixin:
    """Common created/updated timestamps for database rows."""

    created_at: Mapped[Any] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[Any] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class DatabaseStore:
    """Small shared PostgreSQL store base for Spark database classes."""

    db_env_prefix: ClassVar[str]
    model_base: ClassVar[type[DeclarativeBase]]

    def __init__(self, engine: Engine | None = None, create_tables: bool = True) -> None:
        self.engine = engine or self._create_engine()
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

        if create_tables:
            self.create_tables()

    def create_tables(self) -> None:
        self.model_base.metadata.create_all(bind=self.engine)

    def execute_ddl(self, statements: tuple[str, ...]) -> None:
        with self.engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))

    @classmethod
    def _create_engine(cls) -> Engine:
        return create_engine(cls._database_url(), pool_pre_ping=True)

    @classmethod
    def _database_url(cls) -> URL:
        return URL.create(
            cls._postgres_driver(),
            username=cls._env(f"POSTGRES_{cls.db_env_prefix}_USER"),
            password=cls._env(f"POSTGRES_{cls.db_env_prefix}_PWD"),
            host=cls._env("POSTGRES_HOST"),
            port=int(cls._env("POSTGRES_PORT")),
            database=cls._env(f"POSTGRES_{cls.db_env_prefix}_DB"),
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

        raise ModuleNotFoundError(
            "No PostgreSQL driver found. Install one with `pip install \"psycopg[binary]\"` "
            "or update the conda environment from requirements.yml."
        )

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

    @staticmethod
    def _json_safe(value: Any) -> Any:
        return json.loads(json.dumps(value, default=str))

    @staticmethod
    def _timestamp(value: Any) -> str | None:
        return value.isoformat() if value else None
