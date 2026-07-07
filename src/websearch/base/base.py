"""Abstract interface for search provider clients."""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.schema.websearch.websearch import (
    SearchQuery,
    SearchResponse,
    SearchResponseURL,
)


class BaseSearchClient(ABC):
    """Define the minimum behavior for search clients."""

    @abstractmethod
    def search(self, query: SearchQuery) -> SearchResponse:
        """Run a search and return normalized results."""
        raise NotImplementedError


class BaseWebURLClient(ABC):
    def _normailze_url(self, url: str) -> str:
        normalized_url = (url or "").strip()
        if not normalized_url:
            raise ValueError("url must not be empty")
        if normalized_url.startswith("//"):
            normalized_url = f"https:{normalized_url}"
        elif "://" not in normalized_url:
            normalized_url = f"https://{normalized_url.lstrip('/')}"
        return normalized_url

    @abstractmethod
    def get_url(self, url: str) -> SearchResponseURL:
        """Run a search and return normalized results."""
        raise NotImplementedError
