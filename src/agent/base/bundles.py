"""Helpers for collecting and initializing workflow nodes."""

from src.agent.base.node import BaseNode, BaseTaskNode

from src.schema.agent.agent_state import AgentState, TaskState


class BaseNodeBundle:
    """Store node instances and expose common bundle operations."""

    def as_dict(self) -> dict[str, BaseNode]:
        """Return bundled node instances keyed by node name.

        Returns:
            Mapping of node name to node instance.
        """
        result: dict[str, BaseNode] = {}

        for value in self.__dict__.values():
            if isinstance(value, BaseNode):
                result[str(value.get_node_name())] = value

        return result

    def initialize_task_states(self, state: AgentState) -> AgentState:
        """Create default task entries for bundled task nodes.

        Args:
            state: Agent state to initialize.

        Returns:
            The same state instance with updated ``tasks`` mapping.
        """
        tasks = dict(state.tasks)

        for node in self.as_dict().values():
            if isinstance(node, BaseTaskNode):
                tasks.setdefault(str(node.get_task_name()), TaskState())

        state.tasks = tasks
        return state
