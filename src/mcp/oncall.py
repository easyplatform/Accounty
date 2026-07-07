from src.schema.agent.agent_state import AgentState, Input, DevInput
from src.schema.usecase.usecase_loader import WikiLoader, UseCaseLoader
from src.schema.config.extension import InputExtensionsConfig
from src.agent.agent.oncall import OnCallAgent
from src.agent.agent.devdef_site import DevDefAgent


class OnCallMCP:
    """Expose site and use-case analysis agents as MCP-compatible tools.

    The class loads wiki, use-case, and development-definition inputs once at
    startup, then provides tool methods for listing available targets and
    running site-specific analysis workflows.
    """

    def __init__(self):
        self.extensions = InputExtensionsConfig()
        self.wiki = WikiLoader(extensions=self.extensions.markup_exts).load()
        self.usecases = UseCaseLoader(input_extensions=self.extensions).load()

    def get_sites_usecases(self) -> str:
        """Return the available site and use-case combinations.

        Returns:
            Human-readable list of tuples in the form ``(site, usecase)``.
        """
        result = (
            "The result shows a list of tuples, where the first value is the "
            "site name and the second is the usecase name."
        )

        result += f"\n{str(UseCaseLoader.get_usecases_list(usecases=self.usecases))}"

        return result

    def run_site_dev_analysis(self, site: str, query: str) -> str:
        """Analyze one site using its development-definition documents.

        Args:
            site: Site identifier to analyze.
            query: User question to answer from the site's development
                definition context.

        Returns:
            Analysis result text when the site is available, an availability
            message with valid options, or an error message if the workflow
            fails.
        """
        try:
            devdef = UseCaseLoader.get_devdef_for_site(
                usecases=self.usecases,
                site=site,
            )

            if len(devdef) == 0:
                return (
                    "Usecase and/or site not available, use one of the below\n"
                    + self.get_sites_usecases()
                )

            state = AgentState(
                input=DevInput(devdef=devdef),
                user_query=query,
            )

            agent = DevDefAgent()
            state = agent.run(state=state)
            agent_state = AgentState.model_validate(state)

            return agent_state.result

        except Exception as e:
            return str(e)

    def run_agent_deep_analysis(self, site: str, my_usecase: str, query: str) -> str:
        """Run deep analysis for one site/use-case pair and question.

        Args:
            site: Site identifier to analyze.
            my_usecase: Use-case identifier within the selected site.
            query: User question to answer from wiki and use-case context.

        Returns:
            Deep analysis result text when exactly one matching use case is
            found, an availability message with valid options, or an error
            message if the workflow fails.
        """
        try:
            single_usecase = UseCaseLoader.get_usecases(
                usecases=self.usecases,
                site=site,
                usecase_name=my_usecase,
            )

            if len(single_usecase) != 1:
                return (
                    "Usecase and/or site not available, use one of the below\n"
                    + self.get_sites_usecases()
                )

            state = AgentState(
                input=Input(
                    wiki=self.wiki,
                    usecase=single_usecase[0],
                ),
                user_query=query,
            )

            agent = OnCallAgent()
            state = agent.run(state=state)
            agent_state = AgentState.model_validate(state)

            return agent_state.result

        except Exception as e:
            return str(e)
