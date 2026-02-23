from datetime import UTC, datetime
from uuid import uuid4

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings


class ObjectStorage:
    def __init__(self) -> None:
        self.client = boto3.client(
            "s3",
            endpoint_url=f"http://{settings.minio_endpoint}",
            aws_access_key_id=settings.minio_access_key,
            aws_secret_access_key=settings.minio_secret_key,
            config=Config(signature_version="s3v4"),
            region_name="us-east-1",
        )

    def ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=settings.minio_bucket)
        except ClientError:
            self.client.create_bucket(Bucket=settings.minio_bucket)

    def put_bytes(self, filename: str, payload: bytes) -> str:
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        key = f"{timestamp}-{uuid4()}-{filename}"
        try:
            self.ensure_bucket()
            self.client.put_object(Bucket=settings.minio_bucket, Key=key, Body=payload)
        except (ClientError, BotoCoreError):
            return f"local-fallback://{key}"
        return key
