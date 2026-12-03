"""Atlantic orchestral synth, ship horn, iceberg impact SFX & English narration (38s)."""
import os
import sys
import numpy as np
import soundfile as sf

os.environ.setdefault("ELEVENLABS_LANG", "en")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LIB = os.environ.get("LEMO_OPUSCAR_HOME", os.path.expanduser("~/lemo-opuscar"))
for p in (ROOT, LIB):
    if p not in sys.path:
        sys.path.insert(0, p)

from core.audio import sfx  # noqa: E402
from tools.tts import render_voice_lines  # noqa: E402

SR = sfx.SR
DUR = 38.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def ocean_pad(freq, dur=7.5, amp=0.16):
    tt = sfx.t_(dur)
    sig = (
        0.5 * np.sin(2 * np.pi * freq * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 1.003 * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * tt)
    )
    env = np.minimum(1.0, tt / 0.9) * np.minimum(1.0, (dur - tt) / 0.9)
    return sfx.lp(sig * np.maximum(0.0, env), 950) * amp


chords = [
    (0.0,  8.0, [146.83, 220.00, 261.63]),  # Dm7
    (7.5,  8.5, [130.81, 196.00, 246.94]),  # Cmaj7
    (15.5, 9.5, [110.00, 164.81, 196.00]),  # Am7
    (24.5, 8.5, [116.54, 174.61, 220.00]),  # Bbmaj7
    (32.5, 5.5, [130.81, 196.00, 261.63]),  # C
]
for t0, d, notes in chords:
    for idx, nf in enumerate(notes):
        sfx.add(music_buf, ocean_pad(nf, d, 0.14), t0, gain=0.85, pan=-0.35 + idx * 0.35)

# Ship horn & Iceberg impact SFX
sfx.add(music_buf, sfx.rumble(2.2, 0.65), 0.6, gain=0.45, pan=0.0)    # Deep ship horn ambience
sfx.add(music_buf, sfx.creak(1.0), 18.2, gain=0.85, pan=0.2)          # Hull scrape
sfx.add(music_buf, sfx.thump(0.95, 55), 18.5, gain=0.95, pan=0.1)     # Iceberg impact
sfx.add(music_buf, sfx.crash(0.65), 18.6, gain=0.55, pan=0.2)
sfx.add(music_buf, sfx.whoosh(1.4, 0.6), 24.8, gain=0.55, pan=0.0)    # Flooding spill
sfx.add(music_buf, sfx.ding(0.9), 36.2, gain=0.55, pan=0.0)

# English Narration (ElevenLabs eleven_v3 or edge-tts en-US-GuyNeural)
VOICE_LINES = [
    (0.4,  "en-US-GuyNeural", "+0%", "+0Hz", 0.0, "In April 1912, the RMS Titanic set sail as the largest, most luxurious ship ever built, widely called unsinkable."),
    (7.8,  "en-US-GuyNeural", "+0%", "+0Hz", 0.0, "Her steel hull was divided into sixteen watertight compartments, engineered to stay afloat even with four flooded."),
    (15.8, "en-US-GuyNeural", "+0%", "+0Hz", 0.0, "On April fourteenth, Titanic struck an iceberg, tearing a ninety-meter gash across six forward compartments."),
    (24.8, "en-US-GuyNeural", "+0%", "+0Hz", 0.0, "Because the watertight walls stopped below the top deck, water spilled over from one compartment to the next, pulling the bow down."),
    (32.8, "en-US-GuyNeural", "+0%", "+0Hz", 0.0, "Her loss transformed maritime law forever, establishing lifeboats for all and the International Ice Patrol."),
]

duck = np.ones(N, dtype=np.float32)
render_voice_lines(VOICE_LINES, voice_buf, duck, sfx, SR, duck_level=0.28)

duck = sfx.lp(duck, 8.0)
duck = np.clip(duck, 0.28, 1.0)
buf = music_buf * duck[:, None] + voice_buf

out = np.zeros_like(buf)
for ch in range(2):
    c = sfx.compress(buf[:, ch], thr=0.35, ratio=3.0)
    out[:, ch] = sfx.limit(c, ceil=0.92)

fade_n = int(0.5 * SR)
out[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

out_path = sys.argv[1] if len(sys.argv) > 1 else "out/mix.wav"
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
sf.write(out_path, out, SR, subtype="PCM_16")
print(f"wrote {out_path} ({DUR}s @ {SR}Hz)")
