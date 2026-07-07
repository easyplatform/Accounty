"""Loaders for use-case and wiki input file inventories."""

from pathlib import Path
from typing import Iterable, List, Optional

from src.schema.usecase.usecase import UseCase, Wiki, DevDef
from src.schema.config.extension import InputExtensionsConfig


class UseCaseLoader:
    """Load UseCase models from a folder structure: usecase/<site>/<name>."""

    def __init__(
        self,
        input_extensions: InputExtensionsConfig,
        root: str | Path = "input/usecase",
    ) -> None:
        """Initialize loader configuration.

        Args:
            input_extensions: Extension groups used to filter collected files.
            root: Root folder containing ``<site>/<usecase>`` directories.
        """
        self.root = Path(root)
        self.validation_extensions = self._normalize_extensions(
            input_extensions.markup_exts
        )
        self.definition_extensions = self._normalize_extensions(
            input_extensions.markup_exts
        )
        self.code_extensions = self._normalize_extensions(input_extensions.code_exts)

    @staticmethod
    def get_usecases(
        usecases: List[UseCase], site: str, usecase_name: Optional[str] = None
    ) -> List[UseCase]:
        """Filter use cases by site and optional use-case name."""
        result = list()

        for case in usecases:
            if case.site.lower() == site.lower():

                if not usecase_name:
                    result.append(case)

                elif usecase_name.lower() == case.name.lower():
                    result.append(case)

        return result

    @staticmethod
    def get_devdef_for_site(usecases: List[UseCase], site: str) -> List[DevDef]:
        """Filter use cases by site and optional use-case name."""
        result = list()

        for case in usecases:
            if case.site.lower() == site.lower():

                defdev = DevDef(
                    site=site, usecase=case.name, definition=case.definition
                )

                result.append(defdev)

        return result

    @staticmethod
    def get_usecases_list(usecases: List[UseCase]) -> List[tuple[str, str]]:
        """Return ``(site, usecase)`` tuples for each loaded use case."""
        result = list()

        for case in usecases:
            result.append((case.site, case.name))

        return result

    @staticmethod
    def _normalize_extensions(extensions: Iterable[str] | None) -> set[str] | None:
        if extensions is None:
            return None

        normalized = {
            f".{ext.lower().lstrip('.')}"
            for ext in extensions
            if ext and str(ext).strip()
        }
        return normalized or None

    def _collect_files(self, folder: Path, extensions: set[str] | None) -> list[str]:
        if not folder.exists() or not folder.is_dir():
            return []

        files: list[Path] = [p for p in folder.rglob("*") if p.is_file()]
        files.sort()

        if extensions is not None:
            files = [p for p in files if p.suffix.lower() in extensions]

        file_list = [str(p) for p in files]
        return file_list

    def load(self) -> list[UseCase]:
        """Load all use-case definitions from the configured root folder.

        Returns:
            List of discovered use-case descriptors.

        Raises:
            FileNotFoundError: If the root folder does not exist.
        """
        if not self.root.exists() or not self.root.is_dir():
            raise FileNotFoundError(f"Use case root not found: {self.root}")

        usecases: list[UseCase] = []

        for site_dir in sorted(p for p in self.root.iterdir() if p.is_dir()):
            for name_dir in sorted(p for p in site_dir.iterdir() if p.is_dir()):
                usecases.append(
                    UseCase(
                        validation=self._collect_files(
                            name_dir / "validation", self.validation_extensions
                        ),
                        definition=self._collect_files(
                            name_dir / "definition", self.definition_extensions
                        ),
                        code=self._collect_files(
                            name_dir / "code", self.code_extensions
                        ),
                        site=site_dir.name,
                        name=name_dir.name,
                    )
                )

        return usecases


class WikiLoader:
    """Load wiki files from a folder into a single Wiki model."""

    def __init__(
        self,
        root: str | Path = "input/wiki",
        extensions: Iterable[str] | None = None,
    ) -> None:
        """Initialize wiki loader configuration.

        Args:
            root: Root folder containing wiki input files.
            extensions: Optional allowed extension filter.
        """
        self.root = Path(root)
        self.extensions = UseCaseLoader._normalize_extensions(extensions)

    def _collect_files(self, folder: Path, extensions: set[str] | None) -> list[str]:
        if not folder.exists() or not folder.is_dir():
            return []

        files: list[Path] = [p for p in folder.rglob("*") if p.is_file()]
        files.sort()

        if extensions is not None:
            files = [p for p in files if p.suffix.lower() in extensions]

        return [str(p) for p in files]

    def load(self) -> Wiki:
        """Load wiki files from the configured root folder.

        Returns:
            Wiki descriptor with discovered files.

        Raises:
            FileNotFoundError: If the root folder does not exist.
        """
        if not self.root.exists() or not self.root.is_dir():
            raise FileNotFoundError(f"Wiki root not found: {self.root}")

        return Wiki(files=self._collect_files(self.root, self.extensions))
