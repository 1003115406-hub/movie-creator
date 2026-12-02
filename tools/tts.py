"""Unified Hebrew TTS helper: uses ElevenLabs eleven_v3 when ELEVENLABS_API_KEY is set, else edge-tts."""
import asyncio
import json
import os
import subprocess
import tempfile
import urllib.request
import numpy as np
import soundfile as sf

DEFAULT_ELEVEN_MALE = "JBFqnCBsd6RMkjVDRZzb"    # George
DEFAULT_ELEVEN_FEMALE = "EXAVITQu4vr4xnSDxMaL"  # Sarah


def _elevenlabs_tts(text: str, voice_id: str, api_key: str, mp3_path: str) -> None:
    model_id = os.environ.get("ELEVENLABS_MODEL_ID", "eleven_v3")
    lang_code = os.environ.get("ELEVENLABS_LANG", "he")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload_obj = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.78,
        },
    }
    if lang_code:
        payload_obj["language_code"] = lang_code
    payload = json.dumps(payload_obj).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        with open(mp3_path, "wb") as f:
            f.write(resp.read())


async def _edge_tts(text: str, voice: str, rate: str, pitch: str, mp3_path: str) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await comm.save(mp3_path)


def render_voice_lines(voice_lines, voice_buf, duck, sfx, sr: int, duck_level: float = 0.28) -> None:
    """Render [(at_t, edge_voice, rate, pitch, pan, text), ...] into voice_buf without overlaps."""
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    custom_voice = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
    n_samples = len(duck)
    prev_end_t = 0.0

    with tempfile.TemporaryDirectory() as tmp:
        for idx, (at_t, edge_voice, rate, pitch, pan, text) in enumerate(voice_lines):
            mp3_p = os.path.join(tmp, f"v_{idx}.mp3")
            wav_p = os.path.join(tmp, f"v_{idx}.wav")

            used = "edge-tts"
            if api_key:
                vid = custom_voice or (
                    DEFAULT_ELEVEN_FEMALE if "Hila" in edge_voice else DEFAULT_ELEVEN_MALE
                )
                try:
                    _elevenlabs_tts(text, vid, api_key, mp3_p)
                    used = f"elevenlabs:{vid}"
                except Exception as exc:
                    print(f"! ElevenLabs failed for line {idx} ({exc}); falling back to edge-tts")

            if used == "edge-tts":
                try:
                    asyncio.run(_edge_tts(text, edge_voice, rate, pitch, mp3_p))
                except Exception as exc:
                    print(f"! TTS skipped for line {idx} ({exc})")
                    continue

            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", mp3_p, "-ar", str(sr), "-ac", "1", wav_p],
                check=True,
            )
            data, _ = sf.read(wav_p, dtype="float32")
            if data.ndim > 1:
                data = data[:, 0]
            data = sfx.norm(data, 0.92)

            start_t = max(at_t, prev_end_t + 0.3)
            dur_s = len(data) / sr
            prev_end_t = start_t + dur_s

            sfx.add(voice_buf, data, start_t, gain=1.0, pan=pan)
            s_idx = max(0, int((start_t - 0.15) * sr))
            e_idx = min(n_samples, int(start_t * sr) + len(data) + int(0.2 * sr))
            duck[s_idx:e_idx] = duck_level
            print(f"  voice[{idx}] ({used}) @ {start_t:.2f}s ({dur_s:.2f}s): {text}")
