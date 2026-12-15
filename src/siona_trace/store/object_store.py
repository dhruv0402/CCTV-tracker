"""MinIO (S3) object store wrapper for thumbnails, clips, and audit snapshots."""

from io import BytesIO

from minio import Minio


class ObjectStore:
    """S3-compatible object store client."""

    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        *,
        secure: bool = False,
    ) -> None:
        self._client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self._bucket = bucket

    def ensure_bucket(self) -> None:
        if not self._client.bucket_exists(self._bucket):
            self._client.make_bucket(self._bucket)

    def put_bytes(
        self, object_name: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> str:
        self._client.put_object(
            self._bucket,
            object_name,
            BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"obj://{self._bucket}/{object_name}"
