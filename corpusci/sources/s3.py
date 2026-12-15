"""Capture documents under a published S3 release prefix."""
from contextlib import closing

from corpusci.snapshot import SnapshotError


class S3Source:
    name = "s3"

    def __init__(self, bucket: str, prefix: str):
        self.bucket = bucket
        self.prefix = prefix

    def read_documents(self) -> dict[str, str]:
        if not self.prefix.endswith("/"):
            raise SnapshotError("S3 capture requires a non-empty prefix ending in '/'.")

        documents: dict[str, str] = {}
        try:
            try:
                import boto3
            except ImportError:
                raise SnapshotError("Install boto3 to capture from S3.") from None

            client = boto3.client("s3")
            paginator = client.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self.bucket, Prefix=self.prefix):
                for entry in page.get("Contents", ()):
                    key = entry["Key"]
                    if not key.endswith((".md", ".txt")):
                        continue
                    document_id = key[len(self.prefix):]
                    if document_id in documents:
                        raise SnapshotError("S3 listing contains a duplicate document ID.")
                    response = client.get_object(Bucket=self.bucket, Key=key, IfMatch=entry["ETag"])
                    with closing(response["Body"]) as body:
                        documents[document_id] = body.read().decode("utf-8")
        except SnapshotError:
            raise
        except UnicodeDecodeError:
            raise SnapshotError("S3 document contents must be UTF-8.") from None
        except Exception:
            # Provider and stream errors can contain credentials, keys, or content.
            raise SnapshotError("Cannot capture the S3 release. Check access and ensure the release is unchanged.") from None
        return documents
