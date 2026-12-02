"""Cosmic synth pads, nuclear fusion SFX & ElevenLabs Hebrew voiceover for The Sun (38s)."""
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


def cosmic_pad(freq, dur=7.5, amp=0.16):
    tt = sfx.t_(dur)
    sig = (
        0.5 * np.sin(2 * np.pi * freq * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 1.004 * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * tt)
    )
    env = np.minimum(1.0, tt / 1.0) * np.minimum(1.0, (dur - tt) / 1.0)
    return sfx.lp(sig * np.maximum(0.0, env), 1100) * amp


def sub_drone(freq, dur=7.5, amp=0.22):
    tt = sfx.t_(dur)
    sig = np.sin(2 * np.pi * freq * tt)
    env = np.minimum(1.0, tt / 0.8) * np.minimum(1.0, (dur - tt) / 0.8)
    return sig * np.maximum(0.0, env) * amp


# 1. Cosmic ambient chord progression across 38s
chords = [
    (0.0,  7.5,  73.42, [220.00, 293.66, 349.23]),  # Dm
    (7.0,  8.5,  87.31, [261.63, 349.23, 440.00]),  # F
    (15.0, 9.5,  65.41, [261.63, 329.63, 392.00]),  # C
    (24.0, 8.0,  73.42, [293.66, 349.23, 440.00]),  # Dm
    (31.5, 6.5,  98.00, [246.94, 293.66, 392.00]),  # G
]
for t0, d, bass_f, notes in chords:
    sfx.add(music_buf, sub_drone(bass_f, d, 0.22), t0, gain=0.9, pan=0.0)
    for idx, nf in enumerate(notes):
        sfx.add(music_buf, cosmic_pad(nf, d, 0.14), t0, gain=0.85, pan=-0.35 + idx * 0.35)

# 2. Cosmic & Fusion SFX
sfx.add(music_buf, sfx.whoosh(1.2, 0.65), 15.0, gain=0.55, pan=-0.2)   # Cutaway opens
sfx.add(music_buf, sfx.rumble(2.0, 0.6), 24.2, gain=0.5, pan=-0.2)     # Core zoom
for ft in [25.3, 27.7, 30.1]:
    sfx.add(music_buf, sfx.ignite(0.85), ft, gain=0.75, pan=-0.2)      # Fusion flashes
    sfx.add(music_buf, sfx.ding(0.75), ft + 0.05, gain=0.5, pan=0.1)
sfx.add(music_buf, sfx.whoosh(1.0, 0.6), 31.8, gain=0.5, pan=0.0)      # Sunlight beam
sfx.add(music_buf, sfx.ding(0.95), 36.5, gain=0.65, pan=0.0)

# 3. Hebrew Narration (ElevenLabs when ELEVENLABS_API_KEY is set, else edge-tts)
VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "השמש היא כוכב ענק של פלזמה לוהטת במרכז מערכת השמש, בקוטר גדול פי מאה ותשעה מכדור הארץ."),
    (7.2,  "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "ממה היא עשויה? משבעים ושלושה אחוז מימן, עשרים וחמישה אחוז הליום, ושני אחוזים של יסודות כבדים."),
    (15.2, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "במבט חתך רואים את השכבות: הליבה הלוהטת בחמישה עשר מיליון מעלות, אזור הקרינה, אזור ההסעה והפוטוספירה."),
    (24.2, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "בליבה מתרחש היתוך גרעיני: אטומי מימן מתנגשים בעוצמה, הופכים להליום ומשחררים אנרגיה עצומה."),
    (31.8, "he-IL-AvriNeural", "+0%", "+0Hz", 0.15, "האור הזה עובר מאה וחמישים מיליון קילומטרים תוך שמונה דקות ועשרים שניות, ומאפשר חיים על כדור הארץ."),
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
