from __future__ import annotations

import re
import tempfile
from pathlib import Path

import requests
from fastapi import HTTPException, UploadFile

from src.agent.agent.paperless import PaperlessAgent
from src.agent.constants.constants import TaskName
from src.helper.filesystem import FileSystemHelper
from src.paperless.client import CustomField, PaperlessClient, Tag
from src.schema.agent.agent_state import PaperlessAgentState
from src.schema.paperless.paperless import PaperlessUploadAnswer


class PaperlessApiHelper:
    """Endpoint logic for Paperless document operations."""

    tag_names = {int(tag): tag.name.capitalize() for tag in Tag}

    def upload_document(self, document: UploadFile) -> dict:
        filename = self._validate_pdf_upload(document, default_filename="document.pdf")
        agent = PaperlessAgent()

        with tempfile.TemporaryDirectory(prefix="spark_paperless_") as folder:
            local_path = Path(folder) / filename
            FileSystemHelper.save_upload_file(document, local_path)

            final = agent.run(
                PaperlessAgentState(
                    user_query="Upload the document to paperless.",
                    document_path=str(local_path),
                )
            )

        upload_task = final.tasks.get(TaskName.PAPERLESS_UPLOAD)
        ok = bool(upload_task) and isinstance(upload_task.result, PaperlessUploadAnswer)
        response = {"ok": ok, "message": final.result}

        if ok:
            response["task_id"] = upload_task.result.task_id
            return response

        errors = self.workflow_errors(final)
        duplicate_id = self._extract_duplicate_document_id(
            "\n".join([final.result or "", *errors])
        )
        if duplicate_id is not None:
            return {
                "ok": True,
                "duplicate": True,
                "document_id": duplicate_id,
                "message": "Document already exists in paperless.",
                "errors": errors,
            }

        response["errors"] = errors
        return response

    def search_document(
        self,
        query: str | None = None,
        tag: list[str] | None = None,
        limit: int = 25,
    ) -> dict:
        client = PaperlessClient()
        documents = client.search_documents(
            query=query,
            tags=self.resolve_tags(tag),
            page_size=limit,
        )
        correspondents = self.get_correspondent_names(client)
        results = [
            self.document_summary(document, correspondents)
            for document in documents
        ]

        return {"ok": True, "count": len(results), "results": results}

    def get_document(self, document_id: int) -> dict:
        client = PaperlessClient()

        try:
            document = client.get_document(document_id)
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 404:
                raise HTTPException(
                    status_code=404,
                    detail=f"Document {document_id} not found.",
                ) from exc
            raise

        result = self.document_summary(document, self.get_correspondent_names(client))
        result["number"] = next(
            (
                field["value"]
                for field in document.get("custom_fields", [])
                if field["field"] == int(CustomField.NUMBER)
            ),
            None,
        )
        result["content"] = document.get("content", "")

        return {"ok": True, "document": result}

    @classmethod
    def resolve_tags(cls, names: list[str] | None) -> list[Tag] | None:
        if not names:
            return None

        tags = []
        for name in names:
            key = (
                name.strip()
                .upper()
                .replace("Ö", "OE")
                .replace("Ä", "AE")
                .replace("Ü", "UE")
            )

            if key not in Tag.__members__:
                valid = ", ".join(member.capitalize() for member in Tag.__members__)
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown tag '{name}'. Valid tags: {valid}",
                )

            tags.append(Tag[key])

        return tags

    @classmethod
    def document_summary(cls, document: dict, correspondents: dict[int, str]) -> dict:
        return {
            "id": document["id"],
            "title": document["title"],
            "created": document["created"],
            "correspondent": correspondents.get(document["correspondent"]),
            "tags": [cls.tag_names.get(tag, str(tag)) for tag in document["tags"]],
        }

    @staticmethod
    def get_correspondent_names(client: PaperlessClient) -> dict[int, str]:
        return {item["id"]: item["name"] for item in client.list_correspondents()}

    @staticmethod
    def workflow_errors(final: PaperlessAgentState) -> list[str]:
        errors = [final.error_message] if final.error_message else []

        for task in final.tasks.values():
            if task.evaluation.ok is False:
                errors.append(f"{task.node}: {task.evaluation.feedback}")

        return errors

    @staticmethod
    def _validate_pdf_upload(file: UploadFile, default_filename: str) -> str:
        filename = FileSystemHelper.upload_filename(file.filename, default_filename)
        try:
            return FileSystemHelper.require_extension(filename, ".pdf")
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail="Only PDF documents are accepted.",
            ) from exc

    @staticmethod
    def _extract_duplicate_document_id(message: str) -> int | None:
        if "duplicate" not in message.lower():
            return None

        match = re.search(r"#(\d+)", message)
        if match:
            return int(match.group(1))

        return None
