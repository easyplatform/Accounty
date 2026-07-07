"""Prompt-loading utilities for markdown prompt files."""

from __future__ import annotations
from pathlib import Path

from src.helper.register import get_required_config_value


class MarkdownPromptStore:
    """Load markdown prompts from ``base_dir/<prompt_type>/<filename>.md``."""

    def __init__(self, base_dir: str | Path | None = None) -> None:
        """Initialize the prompt store.

        Args:
            base_dir: Root folder containing prompt type subfolders.

        Raises:
            NotADirectoryError: If ``base_dir`` is not an existing directory.
        """
        self.base_dir = None
        if not base_dir:
            self.base_dir = Path(get_required_config_value("PROMPT_FOLDER")).resolve()
        else:
            self.base_dir = Path(base_dir).resolve()

        if not self.base_dir.is_dir():
            raise NotADirectoryError(
                f"Prompt base_dir is not a directory: {self.base_dir}"
            )

    def load(self, prompt_type: str, prompt: str) -> str:
        """Load a prompt file by type and name.

        Args:
            prompt_type: Prompt category subfolder name.
            prompt: Prompt file name with or without ``.md`` extension.

        Returns:
            UTF-8 prompt file content.

        Raises:
            ValueError: If resolved path escapes ``base_dir``.
            FileNotFoundError: If path does not exist or is not a file.
        """
        name = prompt if prompt.endswith(".md") else f"{prompt}.md"
        path = (self.base_dir / prompt_type / name).resolve()

        if self.base_dir not in path.parents:
            raise ValueError("Invalid prompt path (outside base_dir).")

        if not path.exists():
            raise FileNotFoundError(f"Prompt not found: {path}")
        if not path.is_file():
            raise FileNotFoundError(f"Prompt is not a file: {path}")

        return path.read_text(encoding="utf-8")
