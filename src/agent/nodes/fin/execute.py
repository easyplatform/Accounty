"""Workflow node for approving and executing FinTS money transfers."""

from __future__ import annotations

from src.agent.base.node import BaseTaskNode
from src.agent.constants.constants import NodeName, TaskName
from src.fin.fin import FinTS_Exception, FinTS_Wrapper
from src.schema.agent.agent_state import FinTransferAgentState
from src.schema.fin.fin import MoneyTransfer
from src.schema.output.output import (
    FinTransferExecutionAnswer,
    FinTransferExtractAnswer,
)


class FinTransferExecuteNode(BaseTaskNode[FinTransferAgentState]):
    """Execute the validated bank transfer."""

    def run(self, state: FinTransferAgentState) -> dict:
        transfer = self._get_transfer(state=state)

        fin = FinTS_Wrapper(iban=state.account_iban)

        try:
            response = fin.send_money(transfer=transfer)
        except FinTS_Exception as exc:
            if fin.last_tan_hook_id is not None:
                return self._rejected_update(
                    state=state,
                    hook_id=fin.last_tan_hook_id,
                    feedback=str(exc),
                )
            raise

        task = self.get_task_state(state=state)
        task.result = FinTransferExecutionAnswer(
            approved=True,
            hook_id=response.get("tan_hook_id"),
            transfer=transfer,
            response=response,
        )
        task.evaluation.ok = True
        task.evaluation.feedback = "Transfer execution finished."

        update = self.update_task_state(state=state, task_state=task)
        update["transfer_result"] = task.result
        update["result"] = "Executed FinTS transfer."

        return update

    def _get_transfer(self, state: FinTransferAgentState) -> MoneyTransfer:
        if state.transfer:
            return state.transfer

        task = state.tasks.get(TaskName.FIN_TRANSFER_EXTRACT)
        if task and isinstance(task.result, FinTransferExtractAnswer):
            return task.result.transfer

        raise ValueError("No validated transfer available for execution.")

    def _rejected_update(
        self,
        state: FinTransferAgentState,
        hook_id: int | None,
        feedback: str,
    ) -> dict:
        task = self.get_task_state(state=state)
        task.result = FinTransferExecutionAnswer(
            approved=False,
            hook_id=hook_id,
        )
        task.evaluation.ok = False
        task.evaluation.feedback = feedback

        update = self.update_task_state(state=state, task_state=task)
        update["transfer_result"] = task.result
        update["result"] = feedback

        return update

    def get_node_name(self) -> NodeName:
        return NodeName.FIN_TRANSFER_EXECUTE

    def get_task_name(self) -> TaskName:
        return TaskName.FIN_TRANSFER_EXECUTE

    def get_task_description(self) -> str:
        return "Approve and execute one FinTS money transfer with human-in-the-loop control"
