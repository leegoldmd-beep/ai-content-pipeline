"""TikTok Content Posting API upload module."""
import os
import time
import json
import requests
from pathlib import Path
from typing import Optional


class TikTokUploader:
    """Handles video upload to TikTok via Content Posting API."""

    BASE_URL = "https://open.tiktokapis.com/v2"

    def __init__(
        self,
        access_token: Optional[str] = None,
        client_key: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.access_token = access_token or os.getenv("TIKTOK_ACCESS_TOKEN")
        self.client_key = client_key or os.getenv("TIKTOK_CLIENT_KEY")
        self.client_secret = client_secret or os.getenv("TIKTOK_CLIENT_SECRET")

        if not self.access_token:
            raise ValueError("TIKTOK_ACCESS_TOKEN required")

        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        }

    def _init_upload(self, video_size: int, metadata: dict) -> dict:
        """Initialize the upload and get upload URL."""
        url = f"{self.BASE_URL}/post/publish/video/init/"

        # Chunk size: 10MB
        chunk_size = 10 * 1024 * 1024
        total_chunks = max(1, (video_size + chunk_size - 1) // chunk_size)

        payload = {
            "post_info": {
                "title": metadata.get("title", "")[:150],
                "privacy_level": metadata.get("privacy_level", "PUBLIC_TO_EVERYONE"),
                "disable_duet": metadata.get("disable_duet", False),
                "disable_comment": metadata.get("disable_comment", False),
                "disable_stitch": metadata.get("disable_stitch", False),
                "video_cover_timestamp_ms": metadata.get("video_cover_timestamp_ms", 1000),
            },
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": video_size,
                "chunk_size": chunk_size,
                "total_chunk_count": total_chunks,
            },
        }

        response = requests.post(url, json=payload, headers=self.headers, timeout=30)
        if response.status_code != 200:
            raise RuntimeError(f"TikTok init failed: {response.status_code} {response.text}")

        data = response.json()
        if data.get("error", {}).get("code") != "ok":
            raise RuntimeError(f"TikTok init error: {data}")

        return data["data"]

    def _upload_chunks(self, upload_url: str, video_path: str, chunk_size: int = 10 * 1024 * 1024):
        """Upload video in chunks."""
        file_size = os.path.getsize(video_path)

        with open(video_path, "rb") as f:
            offset = 0
            chunk_num = 0
            while offset < file_size:
                chunk = f.read(chunk_size)
                end = offset + len(chunk) - 1

                headers = {
                    "Content-Range": f"bytes {offset}-{end}/{file_size}",
                    "Content-Type": "video/mp4",
                }

                response = requests.put(
                    upload_url, data=chunk, headers=headers, timeout=120
                )

                if response.status_code not in (200, 201, 206):
                    raise RuntimeError(
                        f"TikTok chunk upload failed: {response.status_code} {response.text}"
                    )

                chunk_num += 1
                pct = int((end + 1) / file_size * 100)
                print(f"[TT] Chunk {chunk_num} uploaded ({pct}%)")
                offset = end + 1

    def _poll_status(self, publish_id: str, max_wait: int = 120, interval: int = 5) -> dict:
        """Poll until publishing is complete."""
        url = f"{self.BASE_URL}/post/publish/status/fetch/"
        payload = {"publish_id": publish_id}

        elapsed = 0
        while elapsed < max_wait:
            response = requests.post(url, json=payload, headers=self.headers, timeout=30)
            if response.status_code != 200:
                raise RuntimeError(f"TikTok status check failed: {response.status_code}")

            data = response.json()
            status = data.get("data", {}).get("status")
            print(f"[TT] Publish status: {status}")

            if status == "PUBLISH_COMPLETE":
                return data["data"]
            elif status in ("FAILED", "PUBLISH_CANCELED"):
                raise RuntimeError(f"TikTok publish failed: {data}")

            time.sleep(interval)
            elapsed += interval

        raise TimeoutError(f"TikTok publish timed out after {max_wait}s")

    def upload(self, video_path: str, metadata: dict) -> dict:
        """
        Full upload flow: init → upload chunks → poll for completion.

        Args:
            video_path: Path to MP4 file.
            metadata: TikTok metadata dict from MetadataEngine.

        Returns:
            Publish status response.
        """
        video_size = os.path.getsize(video_path)
        print(f"[TT] Starting upload: {video_path} ({video_size} bytes)")

        # Step 1: Init
        init_data = self._init_upload(video_size, metadata)
        publish_id = init_data["publish_id"]
        upload_url = init_data["upload_url"]
        print(f"[TT] Publish ID: {publish_id}")

        # Step 2: Upload
        self._upload_chunks(upload_url, video_path)

        # Step 3: Poll
        result = self._poll_status(publish_id)
        print(f"[TT] Upload complete!")
        return result
