# AI Content Pipeline

An automated short-form video pipeline that turns a **text script into a platform-ready vertical video** with AI voiceover, composited visuals, captions, and generated metadata — then publishes to YouTube Shorts and TikTok.

```
 ┌─────────┐   ┌────────────┐   ┌──────────────┐   ┌────────────┐   ┌──────────────┐
 │  SCRIPT  │──▶│ ElevenLabs │──▶│   FFmpeg      │──▶│  Metadata   │──▶│   Upload      │
 │  (text)  │   │   TTS       │   │  Compositor   │   │  Engine     │   │  Dispatcher   │
 └─────────┘   └────────────┘   └──────────────┘   └────────────┘   └──────────────┘
                   audio.mp3       final_video.mp4    title/desc/tags   YouTube + TikTok
                                   + captions
```

## What it does
1. **TTS** (`src/tts_engine.py`) — synthesizes voiceover from a script via the ElevenLabs API.
2. **Captions** (`src/caption_gen.py`) — generates time-aligned on-screen captions.
3. **Compositing** (`src/video_compositor.py`) — uses FFmpeg to assemble voiceover, background visuals, and captions into a 9:16 video.
4. **Metadata** (`src/metadata_engine.py`) — produces titles, descriptions, hashtags, and a thumbnail spec.
5. **Distribution** (`src/upload_youtube.py`, `src/upload_tiktok.py`) — dispatches the finished video to YouTube Shorts and TikTok.
6. **Orchestration** (`src/pipeline.py`) — runs the full script → published-video flow end to end.

## Tech
Python · ElevenLabs TTS API · FFmpeg · YouTube Data API · TikTok Content Posting API.

## Configuration
All credentials are read from environment variables — nothing is hardcoded:

| Variable | Purpose |
|---|---|
| `ELEVENLABS_API_KEY` | text-to-speech |
| `ELEVENLABS_VOICE_ID` | voice selection (defaults to a public stock voice) |
| `TIKTOK_ACCESS_TOKEN` / `TIKTOK_CLIENT_KEY` / `TIKTOK_CLIENT_SECRET` | TikTok publishing |
| YouTube OAuth | `config/client_secrets.json` (not included) |

## Tests
`tests/test_pipeline.py` covers the TTS engine, uploaders, and pipeline wiring (`pytest`).

## Notes
This is a focused, self-contained pipeline extracted from a larger personal content-automation project. Credentials, OAuth files, and rendered media are intentionally excluded.

---
**More of my work:** [vault-x](https://github.com/leegoldmd-beep/vault-x) (AI business-ops platform) · [honest-backtester](https://github.com/leegoldmd-beep/honest-backtester) · [all repos](https://github.com/leegoldmd-beep)
