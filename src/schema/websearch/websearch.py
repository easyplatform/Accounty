"""Schema models for search queries, results, and diversification output."""

from __future__ import annotations

from typing import Literal, List, Optional

from pydantic import BaseModel, Field, HttpUrl

from src.schema.output.output import AnswerBase


class SearchQuery(BaseModel):
    """Input query parameters for a web search provider."""

    query: str = Field(..., min_length=1)
    limit: int = Field(default=5, ge=1, le=20)
    category: Literal["general", "news", "it", "science"] = "general"
    language: str = "en"


class SearchResult(BaseModel):
    """Normalized representation of one search result entry."""

    title: str = Field(
        description="The title of the web page or search result.",
        examples=["SearXNG Search API documentation"],
    )

    url: HttpUrl = Field(
        description="The absolute URL of the result page.",
        examples=["https://docs.searxng.org/dev/search_api.html"],
    )

    pdf_url: Optional[HttpUrl] = Field(
        default=None,
        description=(
            "Direct link to a document version of the result (for example "
            "a paper PDF) when the search engine provides one."
        ),
        examples=["https://arxiv.org/pdf/2502.07864.pdf"],
    )

    content: str = Field(
        default="",
        description=(
            "A short snippet or preview text from the search engine result. "
            "This is not the full page content, only the text snippet returned "
            "by the search engine."
        ),
        examples=["Search API documentation for JSON output and parameters."],
    )
    extracted_text: str = Field(
        default="",
        description="Clean main text extracted from the target page with Trafilatura.",
    )
    use: bool = True


class SearchResponse(BaseModel):
    """Search response containing the originating query and results."""

    results: List[SearchResult] = []
    query: str = ""


class SearchResponseURL(BaseModel):
    """Search response containing the originating query and results."""

    url: HttpUrl = Field(
        description="The absolute URL of the result page.",
        examples=["https://docs.searxng.org/dev/search_api.html"],
    )

    extracted_text: str = Field(
        default="",
        description="Clean main text extracted from the target page with Trafilatura.",
    )


class SearchResultsMarkdown(BaseModel):
    """Markdown export plus enriched result objects."""

    markdown: str
    results: List[SearchResult]


class WebSearchAnswer(AnswerBase):
    """Web search answer enriched with the raw search responses."""

    answer: str = ""
    search_responses: List[SearchResponse] = Field(default_factory=list)


class WebDownloadAnswer(AnswerBase):
    """Download task answer holding the stored document file paths."""

    files: List[str] = Field(default_factory=list)


class BrainFilename(AnswerBase):
    """LLM output holding a filesystem-friendly markdown filename."""

    filename: str = Field(
        description=(
            "Short, descriptive kebab-case filename without extension that "
            "captures the main topic of the result. Use only lowercase "
            "letters, digits, and dashes."
        ),
        examples=["searxng-json-api-pagination"],
    )


class DiversificationOutput(BaseModel):
    """LLM output describing diversified search strategy."""

    search_queries: List[str] = Field(
        default_factory=list,
        description=(
            "A list of short search engine queries that cover different angles "
            "of the user's question. Each query should be useful as a direct "
            "input for a web search engine such as SearXNG."
        ),
        examples=[
            [
                "llm agent workflow web search",
                "python searxng integration",
                "trafilatura extract website text",
            ]
        ],
    )

    min_results: int = Field(
        default=5,
        description=(
            "The minimum number of search results to retrieve for each search query. "
            "Usually a small number between 3 and 5 is enough."
        ),
        examples=[5],
    )
