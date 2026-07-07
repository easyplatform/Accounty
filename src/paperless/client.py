from __future__ import annotations

import time

from enum import IntEnum
from pathlib import Path

import requests

from src.helper.register import get_required_config_value


class Category(IntEnum):
    EASY_PLATFORM = 1


class CustomField(IntEnum):
    NUMBER = 1


class Tag(IntEnum):
    EINGANG = 1
    AUSGANG = 2
    STEUER = 3
    GUTSCHRIFT = 4
    BANK = 5
    SONSTIGE = 6
    VERSICHERUNG = 7
    RECHNUNG = 8
    VERTRAG = 9
    BEHOERDE = 10


class PaperlessClient:
    def __init__(self) -> None:
        self.base_url = get_required_config_value("PAPERLESS_BASE_URL").rstrip("/")
        self.api_token = get_required_config_value("PAPERLESS_API_TOKEN")

        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Token {self.api_token}",
                "Accept": "application/json",
            }
        )

    def upload_document(
        self,
        local_path: str | Path,
        title: str | None = None,
        category: Category = Category.EASY_PLATFORM,
        tags: list[Tag] | None = None,
        correspondent: int | None = None,
        created: str | None = None,
        content: str | None = None,
        custom_fields: dict[CustomField, str] | None = None,
        timeout_seconds: int = 120,
    ) -> str:
        """Upload a document and return the task id of the consume task.

        When content or custom_fields are given, wait for the consume task
        to finish and patch them onto the new document.
        """
        local_path = Path(local_path)

        data = [
            ("title", title or local_path.stem),
            ("document_type", int(category)),
        ]

        if correspondent is not None:
            data.append(("correspondent", correspondent))

        if created is not None:
            data.append(("created", created))

        for tag in tags or []:
            data.append(("tags", int(tag)))

        with local_path.open("rb") as file:
            response = self.session.post(
                f"{self.base_url}/api/documents/post_document/",
                data=data,
                files={"document": (local_path.name, file)},
            )

        response.raise_for_status()

        task_id = response.json()

        if content is not None or custom_fields:
            document_id = self.wait_for_document(
                task_id=task_id,
                timeout_seconds=timeout_seconds,
            )
            self.update_document(
                document_id=document_id,
                content=content,
                custom_fields=custom_fields,
            )

        return task_id

    def list_correspondents(self) -> list[dict]:
        """Return all correspondents as a list of dicts."""
        correspondents = []

        url = f"{self.base_url}/api/correspondents/"
        params: dict[str, int] | None = {"page_size": 100}

        while url:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            payload = response.json()
            correspondents.extend(payload.get("results", []))

            url = payload.get("next")
            params = None

        return correspondents

    # paperless matching algorithm "None: disable matching"
    MATCH_NONE = 0

    def create_correspondent(self, name: str) -> dict:
        """Create a shared correspondent without matching and return it."""
        response = self.session.post(
            f"{self.base_url}/api/correspondents/",
            json={
                "name": name,
                "matching_algorithm": self.MATCH_NONE,
                "owner": None,
            },
        )

        response.raise_for_status()

        return response.json()

    def get_task(self, task_id: str) -> dict | None:
        """Return the consume task for a task id or None when not found."""
        response = self.session.get(
            f"{self.base_url}/api/tasks/",
            params={"task_id": task_id},
        )

        response.raise_for_status()

        tasks = response.json()

        if isinstance(tasks, dict):
            tasks = tasks.get("results", [])

        return tasks[0] if tasks else None

    def wait_for_document(
        self,
        task_id: str,
        timeout_seconds: int = 120,
        poll_seconds: float = 2.0,
    ) -> int:
        """Wait until a consume task finished and return the document id."""
        deadline = time.monotonic() + timeout_seconds

        while time.monotonic() < deadline:
            task = self.get_task(task_id)

            if task and task.get("status") == "SUCCESS":
                return int(task["related_document"])

            if task and task.get("status") == "FAILURE":
                raise RuntimeError(f"Paperless consume failed: {task.get('result')}")

            time.sleep(poll_seconds)

        raise TimeoutError(f"Paperless consume task {task_id} did not finish.")

    def update_document(
        self,
        document_id: int,
        title: str | None = None,
        content: str | None = None,
        created: str | None = None,
        custom_fields: dict[CustomField, str] | None = None,
    ) -> dict:
        """Update document fields and return the updated document."""
        payload = {}

        if title is not None:
            payload["title"] = title

        if content is not None:
            payload["content"] = content

        if created is not None:
            payload["created"] = created

        if custom_fields:
            payload["custom_fields"] = [
                {"field": int(field), "value": value}
                for field, value in custom_fields.items()
            ]

        response = self.session.patch(
            f"{self.base_url}/api/documents/{document_id}/",
            json=payload,
        )

        response.raise_for_status()

        return response.json()

    def search_documents(
        self,
        query: str | None = None,
        category: Category | None = None,
        tags: list[Tag] | None = None,
        page_size: int = 25,
    ) -> list[dict]:
        """Search documents and return the result list."""
        params: dict[str, str | int] = {"page_size": page_size}

        if query is not None:
            params["query"] = query

        if category is not None:
            params["document_type__id"] = int(category)

        if tags:
            params["tags__id__in"] = ",".join(str(int(tag)) for tag in tags)

        response = self.session.get(
            f"{self.base_url}/api/documents/",
            params=params,
        )

        response.raise_for_status()

        return response.json().get("results", [])

    def download_document_bytes(self, document_id: int) -> bytes:
        """Download a document file and return its content as bytes."""
        response = self.session.get(
            f"{self.base_url}/api/documents/{document_id}/download/",
        )

        response.raise_for_status()

        return response.content

    def download_document(
        self,
        document_id: int,
        local_path: str | Path,
    ) -> Path:
        """Download a document file and store it under local_path."""
        local_path = Path(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)

        local_path.write_bytes(self.download_document_bytes(document_id))

        return local_path

    def get_document(self, document_id: int) -> dict:
        response = self.session.get(
            f"{self.base_url}/api/documents/{document_id}/",
        )

        response.raise_for_status()

        return response.json()
