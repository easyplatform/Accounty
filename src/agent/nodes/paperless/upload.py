"""Workflow node for uploading an extracted document to paperless."""

from pathlib import Path

from src.agent.base.node import BaseTaskNode

from src.agent.constants.constants import NodeName, TaskName

from src.paperless.client import CustomField, PaperlessClient

from src.schema.agent.agent_state import PaperlessAgentState
from src.schema.paperless.paperless import (
    PaperlessExtractAnswer,
    PaperlessUploadAnswer,
)


class PaperlessUploadNode(BaseTaskNode[PaperlessAgentState]):
    """Send the document and its extracted metadata to paperless."""

    def _get_extract_answer(
        self, state: PaperlessAgentState
    ) -> PaperlessExtractAnswer:
        """Return the extract task result or raise when it is missing."""
        result = None

        if TaskName.PAPERLESS_EXTRACT in state.tasks:
            extract_result = state.tasks[TaskName.PAPERLESS_EXTRACT].result

            if isinstance(extract_result, PaperlessExtractAnswer):
                result = extract_result

        if not result:
            raise ValueError("Extract result missing")

        return result

    def _resolve_correspondent(
        self, client: PaperlessClient, name: str
    ) -> int | None:
        """Return the id of an existing or newly created correspondent."""
        name = name.strip()

        if not name:
            return None

        for correspondent in client.list_correspondents():
            if correspondent["name"].strip().lower() == name.lower():
                return correspondent["id"]

        return client.create_correspondent(name)["id"]

    def run(self, state: PaperlessAgentState) -> dict:
        """Upload the document with tag and created date to paperless.

        Args:
            state: Current agent state.

        Returns:
            Graph update payload containing updated task state and result.
        """
        extract = self._get_extract_answer(state=state)

        document_path = Path(state.document_path)

        serial = extract.serial_number.strip()

        custom_fields = None
        if serial:
            custom_fields = {CustomField.NUMBER: serial}

        client = PaperlessClient()

        correspondent = self._resolve_correspondent(
            client=client,
            name=extract.correspondent,
        )

        task_id = client.upload_document(
            local_path=document_path,
            title=extract.title or document_path.stem,
            tags=extract.tags,
            correspondent=correspondent,
            created=extract.date,
            content=extract.content,
            custom_fields=custom_fields,
        )

        task = self.get_task_state(state=state)
        task.result = PaperlessUploadAnswer(task_id=task_id)

        update = self.update_task_state(state=state, task_state=task)
        tag_names = ", ".join(tag.name for tag in extract.tags)

        update["result"] = (
            f"Uploaded '{extract.title}' to paperless "
            f"(correspondent={extract.correspondent or 'none'}, "
            f"tags={tag_names}, date={extract.date}, "
            f"serial={extract.serial_number or 'none'}, task={task_id})"
        )

        return update

    def get_node_name(self) -> NodeName:
        """Return this node's graph name."""
        return NodeName.PAPERLESS_UPLOAD

    def get_task_name(self) -> TaskName:
        """Return this node's task key."""
        return TaskName.PAPERLESS_UPLOAD

    def get_task_description(self) -> str:
        """Describe the task represented by this node."""
        return (
            "This Task uploads the document to paperless with the extracted "
            "direction tag, the document date, and the default category"
        )
