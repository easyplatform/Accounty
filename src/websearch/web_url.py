import re
from urllib.parse import urljoin

import trafilatura

from src.websearch.base.base import BaseWebURLClient
from src.schema.websearch.websearch import SearchResponseURL


class WebURLClient(BaseWebURLClient):

    def get_url(self, url: str) -> SearchResponseURL:
        """Run a search and return normalized results."""
        normalized_url = self._normailze_url(url)

        downloaded = trafilatura.fetch_url(normalized_url)
        if not downloaded:
            return SearchResponseURL(url=normalized_url, extracted_text="")

        try:
            extracted_text = (
                trafilatura.extract(
                    downloaded,
                    output_format="markdown",
                    include_links=True,
                )
                or ""
            )
        except TypeError:
            extracted_text = (
                trafilatura.extract(
                    downloaded,
                    output_format="markdown",
                )
                or ""
            )

        if not extracted_text:
            extracted_text = trafilatura.extract(downloaded) or ""

        if not extracted_text:
            links = []
            seen = set()
            for href in re.findall(
                r'href=["\']([^"\']+)["\']', downloaded, flags=re.IGNORECASE
            ):
                if href.startswith(("mailto:", "javascript:", "#")):
                    continue
                absolute_link = urljoin(normalized_url, href)
                if (
                    absolute_link.startswith(("http://", "https://"))
                    and absolute_link not in seen
                ):
                    seen.add(absolute_link)
                    links.append(absolute_link)
            extracted_text = "\n".join(f"- {link}" for link in links)

        return SearchResponseURL(url=normalized_url, extracted_text=extracted_text)
