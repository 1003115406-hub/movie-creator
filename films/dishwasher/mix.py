"""Dishwasher 42s hydraulic & thermal SFX + Hebrew voiceover (ElevenLabs / edge-tts)."""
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
DUR = 42.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def pulse(freq, dur=0.28, amp=0.17):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.01) * np.exp(-tt / 0.14)
    return sfx.lp(sig * env, 1300) * amp


t_cur = 0.2
step = 0
notes = [196.00, 246.94, 293.66, 246.94, 220.00, 261.63, 329.63, 261.63]
while t_cur < 41.4:
    sfx.add(music_buf, pulse(notes[step % len(notes)], 0.28, 0.16), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

sfx.add(music_buf, sfx.whoosh(1.6, 0.7), 7.2, gain=0.6, pan=-0.3)
sfx.add(music_buf, sfx.click(1.2, 0.8), 11.2, gain=0.75, pan=-0.4)
sfx.add(music_buf, sfx.pop(0.75), 12.6, gain=0.6, pan=-0.3)
for st in np.arange(15.2, 23.6, 0.8):
    sfx.add(music_buf, sfx.whoosh(0.55, 0.7), float(st), gain=0.55, pan=-0.25)
sfx.add(music_buf, sfx.rumble(2.5, 0.65), 24.2, gain=0.55, pan=-0.3)
sfx.add(music_buf, sfx.whoosh(0.9, 0.6), 29.0, gain=0.5, pan=-0.25)
sfx.add(music_buf, sfx.ding(0.95), 39.5, gain=0.75, pan=0.0)

VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "איך עובד מדיח כלים? בואו נציץ לתוך המערכת המכנית והתרמית."),
    (7.2,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "שלב ראשון — מילוי וחימום: שסתום המים נפתח, גוף החימום מעלה לשישים וחמש מעלות, וקפסולת הסבון משתחררת."),
    (15.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "שלב שני — התזה בלחץ: המשאבה מסתובבת במהירות, דוחפת מים לזרועות ההתזה, והזרמים מסירים את הלכלוך."),
    (24.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "שלב שלישי — סינון וניקוז: שאריות המזון נעצרות במסנן, המים המלוכלכים נשאבים החוצה, והכלים נשטפים במים נקיים."),
    (32.5, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "שלב רביעי — ייבוש תרמי: החום מאדה את הטיפות, והכלים יוצאים נקיים, מבריקים ויבשים."),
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
