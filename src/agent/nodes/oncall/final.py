"""Workflow node for final response assembly."""

from src.agent.base.node import BaseNode

from src.agent.constants.constants import NodeName

from src.schema.agent.agent_state import AgentState

from src.schema.output.output import Answer


class FinalNode(BaseNode[AgentState]):
    """Produce the final user-visible result."""

    def run(self, state: AgentState) -> dict:
        """Run finalization logic and return graph update payload.

        Args:
            state: Current agent state.

        Returns:
            Dictionary update containing the final ``result`` field.
        """
        result: Answer = self._build_answer(state=state)

        final_result = {
            "result": result.answer,
        }

        return final_result

    def _build_answer(self, state: AgentState) -> Answer:
        final_result = "The overall answer is seperated into parts. each part is gives you perepective on the given user query:\n\n"
        final_result += f"{state.user_query}\n\n"

        index = 1

        for key, value in state.tasks.items():

            final_result += "-------------------------------------------------------------------------\n\n"
            final_result += f"# {index}. Perspective\n\n"
            final_result += (
                f"## Description of Perspective:\n\n {value.description}\n\n"
            )
            final_result += f"## Perspective:\n\n {value.result}\n\n"

            index += 1

        return Answer(answer=final_result)

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.FINAL
