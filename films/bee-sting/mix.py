"""Microscopic bee-sting SFX & ElevenLabs Hebrew voiceover (36s)."""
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
DUR = 36.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def pulse(freq, dur=0.28, amp=0.16):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.01) * np.exp(-tt / 0.14)
    return sfx.lp(sig * env, 1300) * amp


# 1. Clean science pulse
t_cur = 0.2
step = 0
notes = [220.00, 261.63, 329.63, 261.63]
while t_cur < 35.4:
    sfx.add(music_buf, pulse(notes[step % len(notes)], 0.28, 0.15), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

# 2. Bee buzz in Act 1 (0.5s - 6.8s)
buzz_d = 6.0
tt = sfx.t_(buzz_d)
buzz_f = 165.0 + 14.0 * np.sin(2 * np.pi * 2.5 * tt)
buzz = 0.5 * np.sin(2 * np.pi * np.cumsum(buzz_f) / SR) + 0.3 * np.sin(2 * np.pi * 2 * np.cumsum(buzz_f) / SR)
buzz = sfx.bp(buzz, 120, 900) * np.minimum(1.0, tt / 0.5) * np.minimum(1.0, (buzz_d - tt) / 0.5) * 0.25
sfx.add(music_buf, buzz, 0.5, gain=0.75, pan=-0.2)

# 3. Sting, venom pump, histamine & removal SFX
sfx.add(music_buf, sfx.click(1.4, 0.85), 7.2, gain=0.8, pan=-0.25)      # Stinger pierces
sfx.add(music_buf, sfx.thump(0.85, 70), 7.25, gain=0.85, pan=-0.25)
for vt in [15.5, 17.5, 19.5, 21.5]:
    sfx.add(music_buf, sfx.pop(0.7), vt, gain=0.55, pan=-0.25)         # Venom sac pulses
sfx.add(music_buf, sfx.whoosh(0.9, 0.65), 23.2, gain=0.55, pan=-0.2)   # Histamine burst
sfx.add(music_buf, sfx.whoosh(0.5, 0.7), 31.4, gain=0.65, pan=-0.2)    # Card flick
sfx.add(music_buf, sfx.ding(0.9), 34.5, gain=0.65, pan=0.0)

# 4. Hebrew Voiceover (ElevenLabs eleven_v3 when ELEVENLABS_API_KEY is set)
VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "איך פועלת עקיצת דבורה? בואו נסתכל במיקרוסקופ."),
    (7.2,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "העוקץ המשונן חודר לעור, והזיזים שלו נאחזים ברקמה ומונעים ממנו לצאת."),
    (15.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "הדבורה עפה, אבל שק הארס שנשאר ממשיך לפעום ולהזריק ארס."),
    (23.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "תאי החיסון משחררים היסטמין, כלי הדם מתרחבים והעור מתנפח ומאדים."),
    (30.4, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "לכן מוציאים את העוקץ בגירוד עדין הצידה, בלי ללחוץ על שק הארס."),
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
