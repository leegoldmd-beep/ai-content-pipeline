"""Caption/subtitle generation for Short-Form Content Factory."""
import re
import math
from typing import List


def format_srt_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def split_script_to_segments(
    text: str,
    audio_duration: float,
    max_words_per_segment: int = 6,
) -> List[dict]:
    """
    Split script text into timed caption segments.
    """
    words = text.split()
    total_words = len(words)
    if total_words == 0:
        return []

    segments = []
    idx = 0
    while idx < total_words:
        chunk_end = min(idx + max_words_per_segment, total_words)
        chunk_words = words[idx:chunk_end]
        segments.append({
            "text": " ".join(chunk_words),
            "word_count": len(chunk_words)
        })
        idx = chunk_end

    time_per_word = audio_duration / total_words
    current_time = 0.0
    timed_segments = []

    for seg in segments:
        duration = seg["word_count"] * time_per_word
        timed_segments.append({
            "text": seg["text"],
            "start": round(current_time, 3),
            "end": round(current_time + duration, 3)
        })
        current_time += duration

    return timed_segments


def generate_srt(segments: List[dict], output_path: str) -> str:
    """
    Write timed segments to an SRT subtitle file.
    """
    lines = []
    for i, seg in enumerate(segments, 1):
        start_ts = format_srt_timestamp(seg["start"])
        end_ts = format_srt_timestamp(seg["end"])
        lines.extend([f"{i}", f"{start_ts} --> {end_ts}", seg["text"], ""])

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return output_path
