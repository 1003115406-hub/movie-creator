"""Airy ambient synth pads, wind-tunnel & wingbeat whooshes + Hebrew narration (38s)."""
import os
import sys
import numpy as np
import soundfile as sf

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


def airy_pad(freq, dur=7.5, amp=0.14):
    tt = sfx.t_(dur)
    sig = (
        0.5 * np.sin(2 * np.pi * freq * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 1.003 * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * tt)
    )
    env = np.minimum(1.0, tt / 0.8) * np.minimum(1.0, (dur - tt) / 0.8)
    return sfx.lp(sig * np.maximum(0.0, env), 1200) * amp


chords = [
    (0.0,  8.0, [261.63, 329.63, 392.00]),  # C
    (7.5,  9.5, [293.66, 349.23, 440.00]),  # Dm
    (16.5, 9.5, [220.00, 261.63, 329.63]),  # Am
    (26.0, 7.0, [174.61, 220.00, 261.63]),  # F
    (32.5, 5.5, [196.00, 246.94, 293.66]),  # G
]
for t0, d, notes in chords:
    for idx, nf in enumerate(notes):
        sfx.add(music_buf, airy_pad(nf, d, 0.13), t0, gain=0.85, pan=-0.35 + idx * 0.35)

# Wind-tunnel & Wingbeat whooshes
sfx.add(music_buf, sfx.whoosh(1.2, 0.6), 7.6, gain=0.55, pan=-0.2)
for wt in [17.0, 19.0, 21.0, 23.0, 25.0]:
    sfx.add(music_buf, sfx.whoosh(0.45, 0.65), wt, gain=0.55, pan=-0.25)
sfx.add(music_buf, sfx.whoosh(1.4, 0.55), 32.8, gain=0.5, pan=0.0)
sfx.add(music_buf, sfx.ding(0.9), 36.5, gain=0.6, pan=0.0)

VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "איך ציפורים עפות? בזכות שיווי משקל בין ארבעה כוחות: עילוי, דחף, משקל וגרר."),
    (7.8,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "צורת הכנף הקמורה מאיצה את האוויר מעליה, יוצרת לחץ נמוך ודוחפת את הציפור מעלה."),
    (16.8, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "במכה מטה הכנף נפרסת ודוחפת קדימה; ובהרמה היא מתקפלת כדי להקטין התנגדות."),
    (26.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "העצמות החלולות מקטינות משקל, והזנב נפתח כמו הגה להיגוי ולבלימה."),
    (32.8, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "ובעזרת זרמי אוויר חם, הציפור דואה בשמיים כמעט בלי מאמץ."),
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

fade_n = int(0.4 * SR)
out[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

out_path = sys.argv[1] if len(sys.argv) > 1 else "out/mix.wav"
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
sf.write(out_path, out, SR, subtype="PCM_16")
print(f"wrote {out_path} ({DUR}s @ {SR}Hz)")
