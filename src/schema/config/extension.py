"""Configuration model for supported file extensions by input type."""

from pathlib import Path

from pydantic import BaseModel, Field


class InputExtensionsConfig(BaseModel):
    """Allowed file extensions for markup, image, and code inputs."""

    markup_exts: list[str] = Field(default_factory=lambda: [".md", ".docx", ".pdf"])
    image_exts: list[str] = Field(
        default_factory=lambda: [
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".gif",
            ".bmp",
            ".tif",
            ".tiff",
        ]
    )
    code_exts: list[str] = Field(default_factory=lambda: [".lua"])

    @staticmethod
    def _normalize(exts: list[str]) -> set[str]:
        """Normalize extension strings to dotted lowercase form."""
        return {f".{ext.lower().lstrip('.')}" for ext in exts if ext and ext.strip()}

    def normalized(self) -> tuple[set[str], set[str], set[str]]:
        """Return normalized extension sets for all input categories."""
        return (
            self._normalize(self.markup_exts),
            self._normalize(self.image_exts),
            self._normalize(self.code_exts),
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> "InputExtensionsConfig":
        """Load extension configuration from a YAML file.

        Args:
            path: Path to YAML mapping with extension lists.

        Returns:
            Parsed extension configuration.

        Raises:
            RuntimeError: If ``pyyaml`` is unavailable.
            FileNotFoundError: If config file does not exist.
            ValueError: If root YAML object is not a mapping.
        """
        try:
            import yaml
        except ImportError as exc:
            raise RuntimeError(
                "PyYAML is required to load extensions config. Install `pyyaml`."
            ) from exc

        p = Path(path).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Extensions config not found: {p}")

        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"Invalid YAML object in {p}: expected mapping at root")

        return cls(**raw)
