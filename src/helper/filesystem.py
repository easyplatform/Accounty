from pathlib import Path
from typing import Any, Iterable


class FileSystemHelper:
    """Static filesystem helper utilities."""

    @staticmethod
    def to_path(path: str | Path) -> Path:
        """Convert a string or Path into a Path object."""
        return Path(path)

    @staticmethod
    def join_path(*parts: str | Path) -> Path:
        """
        Join path parts into one Path object.

        Similar to os.path.join(), but returns pathlib.Path.
        """
        if not parts:
            raise ValueError("At least one path part is required")

        return Path(*parts)

    @staticmethod
    def exists(path: str | Path) -> bool:
        """Check if a file or folder exists."""
        return Path(path).exists()

    @staticmethod
    def is_file(path: str | Path) -> bool:
        """Check if path exists and is a file."""
        return Path(path).is_file()

    @staticmethod
    def is_folder(path: str | Path) -> bool:
        """Check if path exists and is a folder."""
        return Path(path).is_dir()

    @staticmethod
    def create_folder(
        path: str | Path,
        parents: bool = True,
        exist_ok: bool = True,
    ) -> Path:
        """
        Create a folder.

        parents=True creates missing parent folders.
        exist_ok=True avoids errors if the folder already exists.
        """
        folder = Path(path)
        folder.mkdir(parents=parents, exist_ok=exist_ok)
        return folder

    @staticmethod
    def ensure_folder(path: str | Path) -> Path:
        """Create folder if it does not exist, then return the Path."""
        return FileSystemHelper.create_folder(path, parents=True, exist_ok=True)

    @staticmethod
    def delete_file(path: str | Path, missing_ok: bool = True) -> bool:
        """
        Delete a file.

        Returns True if deleted.
        Returns False if file did not exist and missing_ok=True.
        """
        file_path = Path(path)

        if not file_path.exists():
            if missing_ok:
                return False
            raise FileNotFoundError(file_path)

        if not file_path.is_file():
            raise IsADirectoryError(f"Not a file: {file_path}")

        file_path.unlink()
        return True

    @staticmethod
    def get_file_content(
        path: str | Path,
        encoding: str = "utf-8",
        default: str | None = None,
    ) -> str | None:
        """
        Read text from a file if it exists.

        Returns default if the file does not exist.
        """
        file_path = Path(path)

        if not file_path.exists():
            return default

        if not file_path.is_file():
            raise IsADirectoryError(f"Not a file: {file_path}")

        return file_path.read_text(encoding=encoding)

    @staticmethod
    def read_file(path: str | Path, encoding: str = "utf-8") -> str:
        """Read text from a file. Raises if it does not exist."""
        file_path = Path(path)

        if not file_path.is_file():
            raise FileNotFoundError(f"File does not exist: {file_path}")

        return file_path.read_text(encoding=encoding)

    @staticmethod
    def write_file(
        path: str | Path,
        content: str,
        encoding: str = "utf-8",
        create_parent: bool = True,
    ) -> Path:
        """Write text to a file, optionally creating parent folders."""
        file_path = Path(path)

        if create_parent:
            file_path.parent.mkdir(parents=True, exist_ok=True)

        file_path.write_text(content, encoding=encoding)
        return file_path

    @staticmethod
    def write_bytes(
        path: str | Path,
        content: bytes,
        create_parent: bool = True,
    ) -> Path:
        """Write binary content to a file, optionally creating parent folders."""
        file_path = Path(path)

        if create_parent:
            file_path.parent.mkdir(parents=True, exist_ok=True)

        file_path.write_bytes(content)
        return file_path

    @staticmethod
    def append_file(
        path: str | Path,
        content: str,
        encoding: str = "utf-8",
        create_parent: bool = True,
    ) -> Path:
        """Append text to a file, optionally creating parent folders."""
        file_path = Path(path)

        if create_parent:
            file_path.parent.mkdir(parents=True, exist_ok=True)

        with file_path.open("a", encoding=encoding) as file:
            file.write(content)

        return file_path

    @staticmethod
    def read_lines(
        path: str | Path,
        encoding: str = "utf-8",
        strip_newlines: bool = True,
    ) -> list[str]:
        """Read a file into a list of lines."""
        content = FileSystemHelper.read_file(path, encoding=encoding)

        if strip_newlines:
            return content.splitlines()

        return content.splitlines(keepends=True)

    @staticmethod
    def write_lines(
        path: str | Path,
        lines: Iterable[str],
        encoding: str = "utf-8",
        create_parent: bool = True,
        newline: str = "\n",
    ) -> Path:
        """Write a list of lines to a file."""
        content = newline.join(lines)
        return FileSystemHelper.write_file(
            path,
            content,
            encoding=encoding,
            create_parent=create_parent,
        )

    @staticmethod
    def touch_file(path: str | Path, create_parent: bool = True) -> Path:
        """Create an empty file if it does not exist."""
        file_path = Path(path)

        if create_parent:
            file_path.parent.mkdir(parents=True, exist_ok=True)

        file_path.touch(exist_ok=True)
        return file_path

    @staticmethod
    def file_size(path: str | Path) -> int:
        """Return file size in bytes."""
        file_path = Path(path)

        if not file_path.is_file():
            raise FileNotFoundError(f"File does not exist: {file_path}")

        return file_path.stat().st_size

    @staticmethod
    def upload_filename(filename: str | None, default_filename: str) -> str:
        """Return only the filename part for an uploaded file."""
        return Path(filename or default_filename).name

    @staticmethod
    def require_extension(filename: str, extension: str) -> str:
        """Validate a filename extension and return the filename."""
        expected = extension.lower()
        if not expected.startswith("."):
            expected = f".{expected}"

        if not filename.lower().endswith(expected):
            raise ValueError(f"Only {expected} files are accepted.")

        return filename

    @staticmethod
    def save_upload_file(upload_file: Any, path: str | Path) -> int:
        """Save an UploadFile-like object and return the written size in bytes."""
        import shutil

        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        upload_file.file.seek(0)
        with file_path.open("wb") as output:
            shutil.copyfileobj(upload_file.file, output)

        return file_path.stat().st_size

    @staticmethod
    def build_zip_bytes(
        files: Iterable[tuple[str | Path, str | None]],
        json_files: dict[str, Any] | None = None,
    ) -> Any:
        """Build a ZIP archive in memory from files and optional JSON entries."""
        import json
        import zipfile
        from io import BytesIO

        archive = BytesIO()
        with zipfile.ZipFile(archive, mode="w", compression=zipfile.ZIP_DEFLATED) as zipped:
            for name, data in (json_files or {}).items():
                zipped.writestr(
                    name,
                    json.dumps(data, ensure_ascii=False, indent=2),
                )

            for source, arcname in files:
                source_path = Path(source)
                zipped.write(source_path, arcname=arcname or source_path.name)

        archive.seek(0)
        return archive

    @staticmethod
    def list_files(
        folder: str | Path,
        pattern: str = "*",
        recursive: bool = False,
    ) -> list[Path]:
        """
        List files in a folder.

        Example:
            FileSystemHelper.list_files("data", "*.txt")
            FileSystemHelper.list_files("data", "*.py", recursive=True)
        """
        folder_path = Path(folder)

        if not folder_path.is_dir():
            raise NotADirectoryError(f"Folder does not exist: {folder_path}")

        paths = folder_path.rglob(pattern) if recursive else folder_path.glob(pattern)

        return [path for path in paths if path.is_file()]

    @staticmethod
    def list_folders(folder: str | Path, recursive: bool = False) -> list[Path]:
        """List folders inside a folder."""
        folder_path = Path(folder)

        if not folder_path.is_dir():
            raise NotADirectoryError(f"Folder does not exist: {folder_path}")

        paths = folder_path.rglob("*") if recursive else folder_path.glob("*")

        return [path for path in paths if path.is_dir()]

    @staticmethod
    def copy_file(
        source: str | Path,
        destination: str | Path,
        overwrite: bool = True,
        create_parent: bool = True,
    ) -> Path:
        """Copy a file from source to destination."""
        import shutil

        source_path = Path(source)
        destination_path = Path(destination)

        if not source_path.is_file():
            raise FileNotFoundError(f"Source file does not exist: {source_path}")

        if destination_path.exists() and not overwrite:
            raise FileExistsError(f"Destination already exists: {destination_path}")

        if create_parent:
            destination_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(source_path, destination_path)
        return destination_path

    @staticmethod
    def move_file(
        source: str | Path,
        destination: str | Path,
        overwrite: bool = True,
        create_parent: bool = True,
    ) -> Path:
        """Move a file from source to destination."""
        import shutil

        source_path = Path(source)
        destination_path = Path(destination)

        if not source_path.is_file():
            raise FileNotFoundError(f"Source file does not exist: {source_path}")

        if destination_path.exists():
            if overwrite:
                destination_path.unlink()
            else:
                raise FileExistsError(f"Destination already exists: {destination_path}")

        if create_parent:
            destination_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.move(str(source_path), str(destination_path))
        return destination_path

    @staticmethod
    def safe_filename(name: str, replacement: str = "_") -> str:
        """Convert a string into a safer filename."""
        invalid_chars = '<>:"/\\|?*'
        result = name

        for char in invalid_chars:
            result = result.replace(char, replacement)

        return result.strip()

    @staticmethod
    def ensure_json_file(path: str | Path, default_data: Any = None) -> Path:
        """
        Create a JSON file with default data if it does not exist.
        """
        import json

        file_path = Path(path)

        if file_path.exists():
            return file_path

        if default_data is None:
            default_data = {}

        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(
            json.dumps(default_data, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

        return file_path

    @staticmethod
    def read_json(path: str | Path, default: Any = None) -> Any:
        """
        Read JSON from a file.

        Returns default if file does not exist.
        """
        import json

        file_path = Path(path)

        if not file_path.exists():
            return default

        if not file_path.is_file():
            raise IsADirectoryError(f"Not a file: {file_path}")

        return json.loads(file_path.read_text(encoding="utf-8"))

    @staticmethod
    def write_json(
        path: str | Path,
        data: Any,
        indent: int = 4,
        ensure_ascii: bool = False,
    ) -> Path:
        """Write data to a JSON file."""
        import json

        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        file_path.write_text(
            json.dumps(data, indent=indent, ensure_ascii=ensure_ascii),
            encoding="utf-8",
        )

        return file_path
