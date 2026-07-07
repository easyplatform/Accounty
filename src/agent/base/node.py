"""Base node abstractions used by graph-driven agent workflows."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Generic, TypeVar
import asyncio
import os
import time

from src.agent.base.agent import AbstractAgent
from src.schema.agent.agent_state import AgentStateBase, AgentState, TaskState
from src.schema.output.output import EvalAnswer, Answer
from src.agent.constants.constants import NodeName, TaskName
from src.agent.base.exception import FatalException

from src.log.log import Logger

from src.helper.register import get_logger

from langgraph.types import Command

from pydantic import BaseModel, ValidationError

StateT = TypeVar("StateT", bound=AgentStateBase)
TaskNodeStateT = TypeVar("TaskNodeStateT", bound=AgentState)
SubAgentStateT = TypeVar("SubAgentStateT", bound=AgentStateBase)

if TYPE_CHECKING:
    from src.LLM.llm import LLMCaller


class BaseNode(ABC, Generic[StateT]):
    """Provide execution, logging, and error handling for graph nodes."""

    _default_logger: Logger | None = None

    def __call__(self, state: StateT):
        """Execute a node with lifecycle logging and error handling.

        Args:
            state: Current graph state.

        Returns:
            Output from :meth:`run` or non-fatal fallback data.

        Raises:
            FatalException: Propagated when :meth:`run` raises a fatal error.
        """

        get_logger().emit(
            level="INFO",
            event_type="node.started",
            message="Node started",
            component="node",
            name=str(self.get_node_name()),
            payload=self.get_log_text(input=state),
        )

        try:
            result = self.run(state)

            get_logger().emit(
                level="INFO",
                event_type="node.finished",
                message="Node finished",
                component="node",
                name=str(self.get_node_name()),
                payload=self.get_log_text(input=result),
            )

            return result

        except FatalException as fatal_exc:

            get_logger().emit(
                level="CRITICAL",
                event_type="node.fatal",
                message="Fatal exception in node",
                component="node",
                name=str(self.get_node_name()),
                error=str(fatal_exc),
            )

            raise

        except Exception as exc:

            get_logger().emit(
                level="WARNING",
                event_type="node.non_fatal",
                message="Non-fatal exception in node",
                component="node",
                name=str(self.get_node_name()),
                error=str(exc),
            )

            return self.handle_non_fatal_exception(state, exc)

    def handle_non_fatal_exception(self, state: StateT, exc: Exception):
        """Build fallback payload for non-fatal errors.

        Args:
            state: State being processed when the error occurred.
            exc: Exception raised by node execution.

        Returns:
            A minimal update payload containing an ``error_message`` field.
        """
        return {"error_message": f"{self.__class__.__name__}: {exc}"}

    @staticmethod
    def get_log_text(input: dict | BaseModel | Command) -> dict:
        """Normalize payload objects for structured logging.

        Args:
            input: Payload object captured during node execution.

        Returns:
            Dictionary payload used by the logger.
        """

        log_info = input

        if isinstance(input, Command):
            log_info = input.update

        elif isinstance(input, BaseModel):
            log_info = input.model_dump()

        return log_info

    @abstractmethod
    def run(self, state: StateT) -> StateT | Command | dict:
        """Run node-specific logic.

        Args:
            state: Input state for the node.

        Returns:
            A state update payload, state object, or command for graph control.
        """
        raise NotImplementedError

    @abstractmethod
    def get_node_name(self) -> NodeName:
        """Return the node identifier used in graph registration."""
        raise NotImplementedError


class BaseLLMNode(BaseNode[StateT], Generic[StateT]):
    """Node base for graph nodes that call an LLM."""

    def build_llm(self) -> LLMCaller:
        """Build an ``LLMCaller`` from this node's LLM configuration."""
        from src.LLM.llm import LLMCaller

        return LLMCaller(provider=self.llm_config.provider, model=self.llm_config.model)

    def write_result_to_file(
        self, state: AgentState, result: str, filename: str
    ) -> None:
        """Write text to ``$PROJECT_FOLDER/<project_name>/<filename>``."""
        folder = os.path.join(
            str(os.getenv("PROJECT_FOLDER", "project")), state.project_name
        )

        if not os.path.exists(folder):
            os.mkdir(folder)

        file_path = os.path.join(folder, filename)

        with open(file_path, "w") as file:
            file.write(result)

    def _save_call_llm_with_model_retry(
        self,
        *,
        output_model: BaseModel,
        prompt: str,
        system: str,
        params: dict[str, Any],
        input: list[Any] | None = None,
        max_retries: int = 3,
        retry_delay_seconds: int = 30,
    ) -> BaseModel:
        """Execute an LLM call and validate the response with retries."""
        from langchain_core.exceptions import OutputParserException
        from openai import APIStatusError

        last_exc: Exception | None = None

        for attempt in range(1, max_retries + 1):
            try:
                llm = self.build_llm()

                raw_result = llm.infer(
                    prompt=prompt,
                    system=system,
                    output_model=output_model,
                    files=input,
                    params=params,
                )

                return output_model.model_validate(raw_result)

            except ValidationError as exc:
                last_exc = exc

            except OutputParserException as exc:
                last_exc = exc

            except APIStatusError as exc:
                last_exc = exc
                status_code = getattr(exc, "status_code", None)

                if attempt < max_retries and status_code in {500, 502, 503, 504, 529}:
                    delay = retry_delay_seconds * attempt
                    time.sleep(delay)
                    continue

                raise

            except Exception:
                raise

            if attempt < max_retries and retry_delay_seconds > 0:
                time.sleep(retry_delay_seconds)

        if last_exc is not None:
            raise last_exc
        else:
            raise RuntimeError("Unexpected state, LLM Call did not respond properly.")


class BaseTaskNode(BaseNode[TaskNodeStateT], Generic[TaskNodeStateT]):
    """Specialized node base class for task-oriented state updates."""

    def get_task_state(self, state: TaskNodeStateT) -> TaskState:
        """Return the task state for this node.

        Args:
            state: Agent state containing task entries.

        Returns:
            Existing task state, or a new default ``TaskState`` when missing.
        """
        return state.tasks.get(self.get_task_name(), TaskState())

    def update_task_state(self, state: TaskNodeStateT, task_state: TaskState) -> dict:
        """Build graph update payload for this task.

        Args:
            state: Current agent state.
            task_state: Task state to persist into ``state.tasks``.

        Returns:
            Update dictionary containing the full ``tasks`` mapping.
        """
        tasks = dict(state.tasks)
        tasks[self.get_task_name()] = task_state
        task_state.description = self.get_task_description()
        task_state.node = self.get_task_name()
        return {"tasks": tasks}

    def handle_non_fatal_exception(self, state: TaskNodeStateT, exc: Exception):
        """Store non-fatal task errors in the task result payload.

        Args:
            state: State being processed when the error occurred.
            exc: Exception raised during task node execution.

        Returns:
            Task update payload with an error-marked ``Answer``.
        """
        task_state = self.get_task_state(state).model_copy(deep=True)
        task_state.result = Answer(
            answer=f"{self.__class__.__name__}: {exc}",
        )
        task_state.evaluation.ok = False
        task_state.evaluation.feedback = str(exc)

        return self.update_task_state(state, task_state)

    @abstractmethod
    def get_task_name(self) -> TaskName:
        """Return the task identifier this node updates."""
        raise NotImplementedError

    @abstractmethod
    def get_task_description(self) -> str:
        """Return a human-readable task description."""
        raise NotImplementedError


class BaseLLMTaskNode(
    BaseTaskNode[TaskNodeStateT],
    BaseLLMNode[TaskNodeStateT],
    Generic[TaskNodeStateT],
):
    """Task node base for nodes that call an LLM."""


class BaseSubAgentNode(
    BaseLLMTaskNode[TaskNodeStateT],
    Generic[TaskNodeStateT, SubAgentStateT],
):
    """Task node base for nodes that delegate work to subagents."""

    def _build_sub_agent(self) -> AbstractAgent[SubAgentStateT]:
        """Create a subagent for nodes that delegate work."""
        raise NotImplementedError

    async def _run_sub_agent(self, state: SubAgentStateT) -> SubAgentStateT:
        """Run one subagent call in a worker thread."""
        agent = self._build_sub_agent()

        return await asyncio.to_thread(agent.run, state=state)

    async def _run_sub_agents_parallel(
        self, states: list[SubAgentStateT]
    ) -> list[SubAgentStateT]:
        """Run one subagent per state and return their results."""
        tasks = [self._run_sub_agent(state=state) for state in states]
        return await asyncio.gather(*tasks)

    def _run_sub_agents_parallel_sync(
        self, states: list[SubAgentStateT]
    ) -> list[SubAgentStateT]:
        """Run subagents in parallel from synchronous node code."""
        return asyncio.run(self._run_sub_agents_parallel(states=states))


class BaseEvaluatedTaskNode(BaseLLMTaskNode[AgentState]):
    """Task node that generates, evaluates, and retries answers when needed."""

    def run(self, state: AgentState) -> Command:
        """Generate an answer, evaluate it, and route based on retry state.

        Args:
            state: Current agent state.

        Returns:
            Command that updates task state and routes to the next node.
        """

        task_state = self.get_task_state(state).model_copy(deep=True)
        next_command = None

        if task_state.evaluation.retry_count <= task_state.evaluation.max_retries:

            task_state.result = self.generate_answer(state, task_state)

            get_logger().emit(
                level="INFO",
                event_type="node.intermediate",
                message="Node Intermediate",
                component="node",
                name=str(self.get_node_name()),
                payload=self.get_log_text(input=task_state.result),
            )

            eval_answer: EvalAnswer = self.evaluate_answer(state, task_state)
            task_state.evaluation.ok = eval_answer.ok
            task_state.evaluation.feedback = eval_answer.feedback

            get_logger().emit(
                level="INFO",
                event_type="node.intermediate",
                message="Node Intermediate",
                component="node",
                name=str(self.get_node_name()),
                payload=self.get_log_text(input=eval_answer),
            )

            if not eval_answer.ok:
                task_state.result.answer = "Answer unreliable."

                task_state.evaluation.retry_count += 1

                next_command = Command(
                    update=self.update_task_state(state, task_state),
                    goto=self.get_node_name(),
                )
            else:
                next_command = Command(
                    update=self.update_task_state(state, task_state),
                    goto=self.get_success_node_name(),
                )
        else:
            next_command = Command(
                update=self.update_task_state(state, task_state),
                goto=self.get_success_node_name(),
            )

        return next_command

    def handle_non_fatal_exception(self, state: AgentState, exc: Exception) -> Command:
        """Record a non-fatal error and continue to success node.

        Args:
            state: State being processed when the error occurred.
            exc: Exception raised during node execution.

        Returns:
            Command that stores an error result and jumps to success node.
        """
        task_state = self.get_task_state(state).model_copy(deep=True)
        task_state.result = Answer(
            answer=f"{self.__class__.__name__}: {exc}",
        )
        task_state.evaluation.ok = False
        task_state.evaluation.feedback = str(exc)

        return Command(
            update=self.update_task_state(state, task_state),
            goto=self.get_success_node_name(),
        )

    @abstractmethod
    def generate_answer(self, state: AgentState, task_state: TaskState) -> Answer:
        """Generate a task answer.

        Args:
            state: Current agent state.
            task_state: Mutable task snapshot for this run.

        Returns:
            Task answer to be persisted into ``task_state.result``.
        """
        raise NotImplementedError

    @abstractmethod
    def evaluate_answer(self, state: AgentState, task_state: TaskState) -> EvalAnswer:
        """Evaluate the latest task answer.

        Args:
            state: Current agent state.
            task_state: Task snapshot containing the latest answer.

        Returns:
            Evaluation outcome that drives retry and routing decisions.
        """
        raise NotImplementedError

    @abstractmethod
    def get_success_node_name(self) -> NodeName:
        """Return the node to visit after completion or retry exhaustion."""
        raise NotImplementedError
