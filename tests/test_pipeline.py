"""Tests for Short-Form Content Factory components."""
import os
import sys
import json
import tempfile
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.utils import generate_slug, generate_job_id, load_json, save_json
from src.caption_gen import (
    format_srt_timestamp,
    split_script_to_segments,
    segments_from_alignment,
    generate_srt,
)
from src.metadata_engine import MetadataEngine


# ── Utils Tests ──

class TestUtils:
    def test_generate_slug_basic(self):
        slug = generate_slug("Why Dry Ice Blasting Destroys Pressure Washing")
        assert slug == "why-dry-ice-blasting-destroys-pressure-washing"

    def test_generate_slug_special_chars(self):
        slug = generate_slug("Test: This & That! (2026)")
        assert ":" not in slug
        assert "&" not in slug
        assert "(" not in slug

    def test_generate_slug_max_length(self):
        long_title = "A" * 200
        slug = generate_slug(long_title)
        assert len(slug) <= 60

    def test_generate_job_id_unique(self):
        id1 = generate_job_id("test")
        id2 = generate_job_id("test2")
        assert id1 != id2

    def test_generate_job_id_format(self):
        job_id = generate_job_id("test title")
        parts = job_id.split("_")
        assert len(parts) == 3  # date_time_hash

    def test_save_and_load_json(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            path = f.name
        try:
            data = {"key": "value", "num": 42}
            save_json(data, path)
            loaded = load_json(path)
            assert loaded == data
        finally:
            os.unlink(path)


# ── Caption Generation Tests ──

class TestCaptionGen:
    def test_format_srt_timestamp_zero(self):
        assert format_srt_timestamp(0.0) == "00:00:00,000"

    def test_format_srt_timestamp_complex(self):
        ts = format_srt_timestamp(3661.5)  # 1hr 1min 1.5sec
        assert ts == "01:01:01,500"

    def test_format_srt_timestamp_fractional(self):
        ts = format_srt_timestamp(5.123)
        assert ts == "00:00:05,123"

    def test_split_script_basic(self):
        text = "This is a test script with multiple words for segmentation testing purposes."
        segments = split_script_to_segments(text, audio_duration=10.0, max_words_per_segment=4)
        assert len(segments) > 0
        assert segments[0]["start"] == 0.0
        assert segments[-1]["end"] == 10.0

    def test_split_script_preserves_all_words(self):
        text = "Word one two three four five six seven eight nine ten"
        segments = split_script_to_segments(text, audio_duration=5.0, max_words_per_segment=3)
        reconstructed = " ".join(seg["text"] for seg in segments)
        assert reconstructed == text

    def test_split_script_empty(self):
        segments = split_script_to_segments("", audio_duration=5.0)
        assert segments == []

    def test_split_script_single_word(self):
        segments = split_script_to_segments("Hello", audio_duration=2.0)
        assert len(segments) == 1
        assert segments[0]["text"] == "Hello"
        assert segments[0]["start"] == 0.0

    def test_split_script_timing_monotonic(self):
        text = "This is a longer test script with many words to ensure timing is correct and monotonically increasing throughout all segments."
        segments = split_script_to_segments(text, audio_duration=15.0)
        for i in range(1, len(segments)):
            assert segments[i]["start"] >= segments[i - 1]["start"]
            assert segments[i]["start"] >= segments[i - 1]["end"] - 0.01  # small float tolerance

    def test_generate_srt_file(self):
        segments = [
            {"text": "Hello world", "start": 0.0, "end": 2.0},
            {"text": "This is a test", "start": 2.0, "end": 4.5},
        ]
        with tempfile.NamedTemporaryFile(suffix=".srt", delete=False, mode="w") as f:
            path = f.name
        try:
            generate_srt(segments, path)
            content = Path(path).read_text()
            assert "1\n" in content
            assert "00:00:00,000 --> 00:00:02,000" in content
            assert "Hello world" in content
            assert "2\n" in content
            assert "This is a test" in content
        finally:
            os.unlink(path)

    def test_segments_from_alignment(self):
        alignment = {
            "characters": list("Hello World"),
            "character_start_times_seconds": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
            "character_end_times_seconds": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
        }
        segments = segments_from_alignment("Hello World", alignment)
        assert len(segments) >= 1
        assert "Hello" in segments[0]["text"]

    def test_segments_from_alignment_empty(self):
        segments = segments_from_alignment("", {})
        assert segments == []


# ── Metadata Engine Tests ──

class TestMetadataEngine:
    def setup_method(self):
        self.engine = MetadataEngine()
        self.sample_script = (
            "Here's what nobody tells you about dry ice blasting. "
            "It doesn't just clean surfaces — it strips contaminants "
            "at a molecular level without damaging the substrate. "
            "Pressure washing can't touch this level of precision."
        )

    def test_extract_keywords(self):
        keywords = self.engine.extract_keywords(self.sample_script)
        assert len(keywords) > 0
        assert isinstance(keywords[0], str)

    def test_detect_niche_dry_ice(self):
        niches = self.engine.detect_niche(self.sample_script)
        assert "dry_ice" in niches

    def test_detect_niche_diesel(self):
        niches = self.engine.detect_niche("Diesel engine repair and truck fleet maintenance")
        assert "diesel" in niches

    def test_detect_niche_fallback(self):
        niches = self.engine.detect_niche("Random unrelated content about cooking pasta")
        assert "general" in niches

    def test_detect_niche_with_seed_tags(self):
        niches = self.engine.detect_niche(
            "Check this out", tags_seed=["dry ice blasting"]
        )
        assert "dry_ice" in niches

    def test_generate_tags(self):
        tags = self.engine.generate_tags(
            self.sample_script,
            tags_seed=["dry ice blasting", "industrial cleaning"]
        )
        assert len(tags) > 0
        assert len(tags) <= 20
        assert "dry ice blasting" in tags

    def test_generate_tags_no_duplicates(self):
        tags = self.engine.generate_tags(
            self.sample_script,
            tags_seed=["dry ice blasting", "dry ice blasting", "DRY ICE BLASTING"]
        )
        lowercase_tags = [t.lower() for t in tags]
        assert len(lowercase_tags) == len(set(lowercase_tags))

    def test_generate_description_youtube(self):
        tags = ["dry ice blasting", "industrial cleaning"]
        desc = self.engine.generate_description_youtube(
            "Why Dry Ice Blasting Destroys Pressure Washing",
            self.sample_script,
            tags
        )
        assert "Content Factory" in desc
        assert len(desc) > 50

    def test_generate_caption_tiktok(self):
        caption = self.engine.generate_caption_tiktok(
            "Dry Ice vs Pressure Washing",
            self.sample_script,
            ["dry ice blasting"]
        )
        assert len(caption) <= 2200
        assert "#" in caption

    def test_generate_metadata_full(self):
        metadata = self.engine.generate_metadata(
            title_hint="Why Dry Ice Blasting Destroys Pressure Washing",
            script=self.sample_script,
            tags_seed=["dry ice blasting", "industrial cleaning"],
            platforms=["youtube_shorts", "tiktok"],
        )
        assert "youtube" in metadata
        assert "tiktok" in metadata
        assert "tags" in metadata
        assert "niches" in metadata
        assert metadata["youtube"]["title"].endswith("#Shorts")
        assert metadata["youtube"]["categoryId"] == "28"
        assert metadata["tiktok"]["privacy_level"] == "PUBLIC_TO_EVERYONE"

    def test_generate_metadata_youtube_only(self):
        metadata = self.engine.generate_metadata(
            title_hint="Test",
            script="Test script content",
            platforms=["youtube_shorts"],
        )
        assert "youtube" in metadata
        assert "tiktok" not in metadata

    def test_youtube_title_length(self):
        long_title = "A" * 120
        metadata = self.engine.generate_metadata(
            title_hint=long_title,
            script="Test",
            platforms=["youtube_shorts"],
        )
        assert len(metadata["youtube"]["title"]) <= 100


# ── TTS Engine Tests (Mocked) ──

class TestTTSEngine:
    def test_init_requires_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            # Remove any existing key
            env = {k: v for k, v in os.environ.items() if k != "ELEVENLABS_API_KEY"}
            with patch.dict(os.environ, env, clear=True):
                from src.tts_engine import TTSEngine
                with pytest.raises(ValueError, match="ELEVENLABS_API_KEY"):
                    TTSEngine()

    def test_init_with_key(self):
        from src.tts_engine import TTSEngine
        engine = TTSEngine(api_key="test-key-123")
        assert engine.api_key == "test-key-123"

    @patch("src.tts_engine.requests.post")
    def test_generate_audio_success(self, mock_post):
        from src.tts_engine import TTSEngine
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"fake-audio-data"
        mock_post.return_value = mock_response

        engine = TTSEngine(api_key="test-key")
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            path = f.name
        try:
            result = engine.generate_audio("Test text", path)
            assert result == path
            assert Path(path).read_bytes() == b"fake-audio-data"
            mock_post.assert_called_once()
        finally:
            os.unlink(path)

    @patch("src.tts_engine.requests.post")
    def test_generate_audio_rate_limit_retry(self, mock_post):
        from src.tts_engine import TTSEngine
        rate_limit_response = MagicMock()
        rate_limit_response.status_code = 429

        success_response = MagicMock()
        success_response.status_code = 200
        success_response.content = b"audio-after-retry"

        mock_post.side_effect = [rate_limit_response, success_response]

        engine = TTSEngine(api_key="test-key")
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            path = f.name
        try:
            result = engine.generate_audio("Test", path, max_retries=3)
            assert result == path
            assert mock_post.call_count == 2
        finally:
            os.unlink(path)


# ── Video Compositor Tests ──

class TestVideoCompositor:
    def test_init_validates_ffmpeg(self):
        from src.video_compositor import VideoCompositor
        # Should succeed if ffmpeg is installed
        try:
            comp = VideoCompositor()
            assert comp.ffmpeg == "ffmpeg"
        except RuntimeError:
            pytest.skip("FFmpeg not installed")

    def test_caption_style_configured(self):
        from src.video_compositor import VideoCompositor
        try:
            comp = VideoCompositor()
            assert "FontName" in comp.CAPTION_STYLE
            assert "PrimaryColour" in comp.CAPTION_STYLE
            assert comp.WIDTH == 1080
            assert comp.HEIGHT == 1920
        except RuntimeError:
            pytest.skip("FFmpeg not installed")


# ── Upload Module Tests (Mocked) ──

class TestUploadYouTube:
    def test_import_without_google_libs(self):
        """Verify graceful handling when google libs not installed."""
        from src.upload_youtube import GOOGLE_API_AVAILABLE
        # Just check it's a boolean — either state is fine
        assert isinstance(GOOGLE_API_AVAILABLE, bool)


class TestUploadTikTok:
    def test_init_requires_token(self):
        with patch.dict(os.environ, {}, clear=True):
            env = {k: v for k, v in os.environ.items() if k != "TIKTOK_ACCESS_TOKEN"}
            with patch.dict(os.environ, env, clear=True):
                from src.upload_tiktok import TikTokUploader
                with pytest.raises(ValueError, match="TIKTOK_ACCESS_TOKEN"):
                    TikTokUploader()

    def test_init_with_token(self):
        from src.upload_tiktok import TikTokUploader
        uploader = TikTokUploader(access_token="test-token")
        assert uploader.access_token == "test-token"
        assert "Bearer test-token" in uploader.headers["Authorization"]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])
