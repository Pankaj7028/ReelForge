"""Optional: temporary public URL via Cloudflare R2 (only for instagram.mode=public_url)."""
from __future__ import annotations

from pathlib import Path

from .. import secrets
from .errors import NotConfigured


def presigned_upload(video: Path, expires: int = 3600) -> str:
    try:
        import boto3
    except ImportError as e:
        raise NotConfigured("r2", "install extra: uv sync --extra r2") from e
    acct, key, sec, bucket = (secrets.get_secret(n) for n in
                              ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET"))
    if not all((acct, key, sec, bucket)):
        raise NotConfigured("r2", "R2 secrets missing")
    s3 = boto3.client("s3", endpoint_url=f"https://{acct}.r2.cloudflarestorage.com", aws_access_key_id=key,
                      aws_secret_access_key=sec, region_name="auto")
    s3.upload_file(str(video), bucket, video.name, ExtraArgs={"ContentType": "video/mp4"})
    return s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": video.name}, ExpiresIn=expires)
