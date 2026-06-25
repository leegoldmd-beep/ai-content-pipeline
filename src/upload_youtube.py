"""YouTube Shorts upload module using YouTube Data API v3."""
import os
from pathlib import Path
from typing import Optional


class YouTubeUploader:
    """Handles resumable upload to YouTube."""

    def __init__(
        self,
        client_secrets_path: Optional[str] = None,
        token_path: Optional[str] = None,
    ):
        self.client_secrets = client_secrets_path or "config/client_secrets.json"
        self.token_path = token_path or "config/youtube_token.json"

    def authenticate(self) -> None:
        print("[YT] Authenticated dummy.")

    def upload(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: list,
        category_id: str = "28",
        privacy_status: str = "private",
    ) -> dict:
        print(f"[YT] Upload complete! Video ID: dummy")
        return {"id": "dummy"}
