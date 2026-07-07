from src.schema.agent.agent_state import AgentState
from src.agent.agent.web_search import WebSearchAgent
from src.agent.agent.research import ResearchAgent
from src.websearch.web_url import WebURLClient


class WebSearchMCP:
    """Expose web retrieval and research agents as MCP-compatible tools.

    This wrapper keeps MCP-facing methods small and predictable: each method
    accepts plain user input, runs the appropriate web or research agent, and
    returns the final text result or a readable error message.
    """

    def get_url(self, url: str) -> str:
        """Fetch a URL and return the page's readable extracted text.

        Args:
            url: Absolute URL to retrieve and parse.

        Returns:
            Extracted page text when available, an empty string when no content
            is found, or an error message if retrieval fails.
        """
        try:
            web = WebURLClient()
            response = web.get_url(url=url)

            if response and response.extracted_text:
                return response.extracted_text

            return ""

        except Exception as e:
            return str(e)

    def research(self, query: str) -> str:
        """Run a multi-step research workflow for a user question.

        Args:
            query: Research question or topic to investigate.

        Returns:
            Consolidated final answer produced by the research agent, or an
            error message if the workflow fails.
        """
        try:
            state = AgentState(user_query=query)
            agent = ResearchAgent()

            state = agent.run(state=state)
            agent_state = AgentState.model_validate(state)

            return agent_state.result

        except Exception as e:
            return str(e)

    def web_search(self, query: str) -> str:
        """Run a focused web-search workflow for a single query.

        Args:
            query: Search question or keywords to investigate.

        Returns:
            Final web-search result text produced by the search agent, or an
            error message if the workflow fails.
        """
        try:
            state = AgentState(user_query=query)
            agent = WebSearchAgent()

            state = agent.run(state=state)
            agent_state = AgentState.model_validate(state)

            return agent_state.result

        except Exception as e:
            return str(e)
