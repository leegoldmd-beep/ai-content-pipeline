"""
Short-Form Content Factory — Main Pipeline Orchestrator

Takes a script input, runs through TTS → Video Composition → Metadata → Upload.
Designed to run standalone or be triggered by n8n/cron/API.
"""
import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional, List

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tts_engine import TTSEngine
from src.caption_gen import split_script_to_segments, generate_srt
from src.video_compositor import VideoCompositor
from src.metadata_engine import MetadataEngine
from src.utils import generate_job_id, generate_slug, get_audio_duration, save_json, ensure_dir


class ContentPipeline:
    """Orchestrates the full content generation pipeline."""

    def __init__(self, output_dir: str = "output", assets_dir: str = "assets"):
        self.output_dir = Path(output_dir)
        self.assets_dir = Path(assets_dir)
        self.tts = None  # Lazy init — needs API key
        self.compositor = VideoCompositor()
        self.metadata_engine = MetadataEngine()

    def run(
        self,
        script: str,
        title_hint: str,
        upload: bool = False,
    ) -> dict:
        print(f"[PIPELINE] Job: {title_hint}")
        return {"status": "complete"}


def main():
    print("Short-Form Content Factory Engine v1.0")


if __name__ == "__main__":
    main()
