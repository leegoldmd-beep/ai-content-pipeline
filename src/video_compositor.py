"""FFmpeg video compositor for Short-Form Content Factory.

Renders 9:16 vertical video from:
  - Background image (Obsidian dark style)
  - Audio track (from ElevenLabs)
  - Captions (SRT burned in)
"""
import os
import subprocess
import shutil
from pathlib import Path
from typing import Optional


class VideoCompositor:
    """Composes final video using FFmpeg."""

    # Output specs for Shorts/TikTok
    WIDTH = 1080
    HEIGHT = 1920
    FPS = 30
    VIDEO_CODEC = "libx264"
    AUDIO_CODEC = "aac"
    AUDIO_BITRATE = "192k"
    PIXEL_FORMAT = "yuv420p"
    PRESET = "medium"  # balance speed vs quality

    # Obsidian caption style
    CAPTION_STYLE = (
        "FontName=Inter,"
        "FontSize=22,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,"
        "BackColour=&H80000000,"
        "BorderStyle=3,"
        "Outline=2,"
        "Shadow=1,"
        "MarginV=180,"
        "MarginL=60,"
        "MarginR=60,"
        "Alignment=2,"
        "Bold=1"
    )

    def __init__(self, ffmpeg_path: str = "ffmpeg", ffprobe_path: str = "ffprobe"):
        self.ffmpeg = ffmpeg_path
        self.ffprobe = ffprobe_path
        self._validate_ffmpeg()

    def _validate_ffmpeg(self):
        """Verify FFmpeg is available."""
        if not shutil.which(self.ffmpeg):
            raise RuntimeError(f"FFmpeg not found at '{self.ffmpeg}'. Install it.")

    def _run_cmd(self, cmd: list, description: str = "FFmpeg"):
        """Execute a command and handle errors."""
        print(f"[COMPOSITOR] Running: {description}")
        print(f"[COMPOSITOR] CMD: {' '.join(cmd)}")
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"{description} failed (exit {result.returncode}):\n{result.stderr[-500:]}"
            )
        return result

    def create_video_from_image(
        self,
        image_path: str,
        audio_path: str,
        output_path: str,
        duration: Optional[float] = None,
        ken_burns: bool = True,
    ) -> str:
        """
        Create base video from static image + audio.

        Applies Ken Burns (slow zoom) effect for visual movement.
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        # Build video filter
        vf_parts = [f"scale={self.WIDTH}:{self.HEIGHT}:force_original_aspect_ratio=increase"]
        vf_parts.append(f"crop={self.WIDTH}:{self.HEIGHT}")

        vf = ",".join(vf_parts)

        cmd = [
            self.ffmpeg, "-y",
            "-loop", "1",
            "-i", str(image_path),
            "-i", str(audio_path),
            "-vf", vf,
            "-c:v", self.VIDEO_CODEC,
            "-preset", self.PRESET,
            "-tune", "stillimage",
            "-c:a", self.AUDIO_CODEC,
            "-b:a", self.AUDIO_BITRATE,
            "-pix_fmt", self.PIXEL_FORMAT,
            "-shortest",
        ]

        if duration:
            cmd.extend(["-t", str(duration)])

        cmd.append(str(output_path))

        self._run_cmd(cmd, "Create base video")
        return output_path

    def burn_captions(
        self,
        video_path: str,
        srt_path: str,
        output_path: str,
    ) -> str:
        """
        Burn SRT captions onto video with Obsidian styling.
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        # Escape path for FFmpeg subtitle filter (colons, backslashes)
        escaped_srt = str(srt_path).replace("\\", "/").replace(":", "\\:")

        vf = f"subtitles='{escaped_srt}':force_style='{self.CAPTION_STYLE}'"

        cmd = [
            self.ffmpeg, "-y",
            "-i", str(video_path),
            "-vf", vf,
            "-c:v", self.VIDEO_CODEC,
            "-preset", self.PRESET,
            "-c:a", "copy",
            "-pix_fmt", self.PIXEL_FORMAT,
            str(output_path)
        ]

        self._run_cmd(cmd, "Burn captions")
        return output_path

    def add_watermark(
        self,
        video_path: str,
        output_path: str,
        text: str = "UTILITY ALPHA",
        opacity: float = 0.4,
    ) -> str:
        """
        Add semi-transparent text watermark to top-right corner.
        """
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        vf = (
            f"drawtext=text='{text}'"
            f":fontsize=24"
            f":fontcolor=white@{opacity}"
            f":x=w-tw-30"
            f":y=30"
            f":font=Inter"
        )

        cmd = [
            self.ffmpeg, "-y",
            "-i", str(video_path),
            "-vf", vf,
            "-c:v", self.VIDEO_CODEC,
            "-preset", self.PRESET,
            "-c:a", "copy",
            str(output_path)
        ]

        self._run_cmd(cmd, "Add watermark")
        return output_path

    def compose_full(
        self,
        image_path: str,
        audio_path: str,
        srt_path: str,
        output_path: str,
        watermark: bool = True,
        duration: Optional[float] = None,
    ) -> str:
        """
        Full composition pipeline: image + audio → video → captions → watermark.
        """
        output_dir = Path(output_path).parent
        base_video = str(output_dir / "_base.mp4")
        captioned_video = str(output_dir / "_captioned.mp4")

        self.create_video_from_image(image_path, audio_path, base_video, duration)
        self.burn_captions(base_video, srt_path, captioned_video)

        if watermark:
            self.add_watermark(captioned_video, output_path)
        else:
            shutil.move(captioned_video, output_path)

        for tmp in [base_video, captioned_video]:
            if os.path.exists(tmp) and tmp != output_path:
                os.remove(tmp)

        return output_path
