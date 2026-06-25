"""ElevenLabs TTS integration for Short-Form Content Factory."""
import os
import time
import requests
from pathlib import Path
from typing import Optional


class TTSEngine:
    """Generates audio from text using ElevenLabs API."""

    BASE_URL = "https://api.elevenlabs.io/v1"

    def __init__(self, api_key: Optional[str] = None, voice_config: Optional[dict] = None):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY required — set in env or pass directly")

        self.voice_config = voice_config or {
            "voice_id": os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB"),
            "stability": 0.50,
            "similarity_boost": 0.75,
            "style": 0.30,
            "model": "eleven_flash_v2_5"
        }
        self.headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }

    def generate_audio(self, text: str, output_path: str, max_retries: int = 3) -> str:
        """
        Generate MP3 audio from text script.
        """
        voice_id = self.voice_config["voice_id"]
        url = f"{self.BASE_URL}/text-to-speech/{voice_id}"

        payload = {
            "text": text,
            "model_id": self.voice_config.get("model", "eleven_flash_v2_5"),
            "voice_settings": {
                "stability": self.voice_config.get("stability", 0.50),
                "similarity_boost": self.voice_config.get("similarity_boost", 0.75),
                "style": self.voice_config.get("style", 0.30),
                "use_speaker_boost": True
            },
            "output_format": "mp3_44100_128"
        }

        for attempt in range(max_retries):
            try:
                response = requests.post(url, json=payload, headers=self.headers, timeout=120)
                if response.status_code == 200:
                    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    return output_path
                elif response.status_code == 429:
                    time.sleep(2 ** (attempt + 1))
                    continue
                else:
                    raise RuntimeError(f"ElevenLabs API error {response.status_code}")
            except requests.exceptions.Timeout:
                time.sleep(2 ** (attempt + 1))

        raise RuntimeError(f"TTS generation failed after {max_retries} attempts")
