from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import boto3
from botocore.client import BaseClient

from src.helper.register import get_required_config_value


class S3Storage:
    def __init__(self) -> None:
        self.endpoint_url = get_required_config_value("S3_ENDPOINT_URL")
        self.region = get_required_config_value("S3_REGION")
        self.bucket = get_required_config_value("S3_BUCKET")
        self.access_key_id = get_required_config_value("S3_ACCESS_KEY_ID")
        self.secret_access_key = get_required_config_value("S3_SECRET_ACCESS_KEY")

        self.client: BaseClient = boto3.client(
            "s3",
            endpoint_url=self.endpoint_url,
            region_name=self.region,
            aws_access_key_id=self.access_key_id,
            aws_secret_access_key=self.secret_access_key,
        )

    def upload_file(
        self,
        local_path: str | Path,
        key: str | None = None,
        content_type: str | None = None,
    ) -> str:
        local_path = Path(local_path)

        if key is None:
            key = f"uploads/{uuid4()}-{local_path.name}"

        extra_args = {}

        if content_type is not None:
            extra_args["ContentType"] = content_type

        self.client.upload_file(
            Filename=str(local_path),
            Bucket=self.bucket,
            Key=key,
            ExtraArgs=extra_args or None,
        )

        return key

    def download_file(
        self,
        key: str,
        local_path: str | Path,
    ) -> Path:
        local_path = Path(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)

        self.client.download_file(
            Bucket=self.bucket,
            Key=key,
            Filename=str(local_path),
        )

        return local_path

    def upload_bytes(
        self,
        data: bytes,
        key: str,
        content_type: str | None = None,
    ) -> str:
        extra_args = {}

        if content_type is not None:
            extra_args["ContentType"] = content_type

        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            **extra_args,
        )

        return key

    def download_bytes(self, key: str) -> bytes:
        response = self.client.get_object(
            Bucket=self.bucket,
            Key=key,
        )

        return response["Body"].read()

    def list_files(self, prefix: str = "") -> list[str]:
        response = self.client.list_objects_v2(
            Bucket=self.bucket,
            Prefix=prefix,
        )

        return [
            item["Key"]
            for item in response.get("Contents", [])
        ]

    def delete_file(self, key: str) -> None:
        self.client.delete_object(
            Bucket=self.bucket,
            Key=key,
        )

    def make_key(self, filename: str, folder: str = "uploads") -> str:
        return f"{folder}/{uuid4()}-{filename}"