"""SearXNG-backed implementation of the search client interface."""

from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

from src.websearch.base.base import BaseSearchClient
from src.schema.websearch.websearch import SearchQuery, SearchResult, SearchResponse

from src.helper.filesystem import FileSystemHelper
from src.helper.register import get_required_config_value


class SearxngSearchClient(BaseSearchClient):
    """Fetch search results from a SearXNG instance and download documents."""

    # File types the LLM input loaders can handle (see extensions.yml).
    KNOWN_SUFFIXES = {
        ".pdf",
        ".docx",
        ".md",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".bmp",
        ".tif",
        ".tiff",
        ".lua",
    }

    CONTENT_TYPE_SUFFIXES = {
        "application/pdf": ".pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        "text/markdown": ".md",
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }

    def __init__(self, base_url: str | None = None, timeout: int = 20):
        """Initialize client settings.

        Args:
            base_url: Base URL of the SearXNG instance.
            timeout: Request timeout in seconds.
        """
        self.base_url = base_url
        if not self.base_url:
            self.base_url = get_required_config_value("SEARXNG_URL")
        self.base_url = self.base_url.rstrip("/")

        self.timeout = timeout

    def search(self, query: SearchQuery) -> SearchResponse:
        """Execute one search request and normalize the response.

        Args:
            query: Search query parameters.

        Returns:
            Normalized search response limited by ``query.limit``.

        Raises:
            requests.HTTPError: If the HTTP response is not successful.
        """
        params = {
            "q": query.query,
            "format": "json",
            "language": query.language,
            "categories": query.category,
        }

        response = requests.get(
            f"{self.base_url}/search",
            params=params,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()

        raw_results = data.get("results", [])[: query.limit]

        results = []

        for item in raw_results:
            if item.get("url"):
                result = SearchResult(
                    title=item.get("title", ""),
                    url=item["url"],
                    pdf_url=item.get("pdf_url") or None,
                )
                results.append(result)

        return SearchResponse(
            query=query.query,
            results=results,
        )

    def resolve_document_url(self, result: SearchResult) -> str | None:
        """Return the document URL of a search result, or None.

        Prefers the direct document link provided by the search engine
        (``pdf_url``), since the result ``url`` is often only an HTML
        landing page. Falls back to the result ``url`` when it points to
        a supported file type.
        """
        if result.pdf_url:
            return str(result.pdf_url)

        suffix = Path(urlparse(str(result.url)).path).suffix.lower()
        if suffix in self.KNOWN_SUFFIXES:
            return str(result.url)

        return None

    def download(self, url: str, folder: str | Path) -> Path:
        """Download one document file and return its local path.

        Direct document links often have no usable file extension (for
        example ``https://arxiv.org/pdf/2502.07864v1``), so the extension
        is derived from the response content type when needed.

        Args:
            url: Absolute URL of the document.
            folder: Destination folder for the stored file.

        Returns:
            Path of the stored file.

        Raises:
            requests.HTTPError: If the HTTP response is not successful.
            ValueError: If the response is not a supported document type.
        """
        response = requests.get(url, timeout=self.timeout)
        response.raise_for_status()

        content_type = (
            response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        )

        # An HTML response is a landing, viewer, or error page — never a
        # supported document, even when the URL ends in a file extension
        # (for example GitHub ``blob`` pages for PDF files).
        if content_type == "text/html":
            raise ValueError(f"Not a downloadable document: {content_type}")

        filename = unquote(Path(urlparse(url).path).name) or "download"
        filename = FileSystemHelper.safe_filename(filename)

        if Path(filename).suffix.lower() not in self.KNOWN_SUFFIXES:
            suffix = self.CONTENT_TYPE_SUFFIXES.get(content_type)

            if not suffix:
                raise ValueError(f"Not a downloadable document: {content_type}")

            filename = f"{filename}{suffix}"

        file_path = FileSystemHelper.join_path(folder, filename)

        counter = 1
        while FileSystemHelper.exists(file_path):
            file_path = FileSystemHelper.join_path(folder, f"{counter}_{filename}")
            counter += 1

        return FileSystemHelper.write_bytes(file_path, response.content)
