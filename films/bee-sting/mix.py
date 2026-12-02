"""Comedic Danny & Bee-Sting SFX + ElevenLabs Hebrew voiceover (38s)."""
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


def pulse(freq, dur=0.28, amp=0.16):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.01) * np.exp(-tt / 0.14)
    return sfx.lp(sig * env, 1300) * amp


t_cur = 0.2
step = 0
notes = [261.63, 329.63, 392.00, 329.63]
while t_cur < 37.4:
    sfx.add(music_buf, pulse(notes[step % len(notes)], 0.28, 0.15), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

# Bee buzz in Act 1
buzz_d = 5.8
tt = sfx.t_(buzz_d)
buzz_f = 168.0 + 14.0 * np.sin(2 * np.pi * 2.5 * tt)
buzz = 0.5 * np.sin(2 * np.pi * np.cumsum(buzz_f) / SR) + 0.3 * np.sin(2 * np.pi * 2 * np.cumsum(buzz_f) / SR)
buzz = sfx.bp(buzz, 120, 900) * np.minimum(1.0, tt / 0.5) * np.minimum(1.0, (buzz_d - tt) / 0.5) * 0.24
sfx.add(music_buf, buzz, 1.0, gain=0.75, pan=-0.2)

# Comic jump & sting at 7.0s
sfx.add(music_buf, sfx.click(1.4, 0.85), 7.0, gain=0.85, pan=-0.25)
sfx.add(music_buf, sfx.thump(0.9, 75), 7.05, gain=0.9, pan=-0.25)
sfx.add(music_buf, sfx.pop(0.9), 7.15, gain=0.75, pan=-0.2)

# Venom pulses & nerve alert
for vt in [14.8, 16.8, 18.8, 20.8]:
    sfx.add(music_buf, sfx.pop(0.7), vt, gain=0.55, pan=-0.25)
sfx.add(music_buf, sfx.whoosh(0.8, 0.65), 22.2, gain=0.55, pan=-0.2)
sfx.add(music_buf, sfx.whoosh(0.5, 0.7), 31.6, gain=0.65, pan=-0.2)
sfx.add(music_buf, sfx.ding(0.9), 36.2, gain=0.65, pan=0.0)

VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "דני סתם רצה ליהנות מיום רגוע בפארק, עד שהגיעה אורחת לא קרואה."),
    (7.2,  "he-IL-AvriNeural", "+8%", "+6Hz", 0.15, "איה! העוקץ המשונן נתקע לו בעור, וזו רק ההתחלה."),
    (14.5, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "בתוך היד של דני, שק הארס ממשיך לפעום ולהזריק ארס."),
    (22.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "העצבים שולחים אות כאב למוח, והגוף משחרר היסטמין שמנפח את היד."),
    (31.2, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "בלי פינצטה ובלי פאניקה: מגרדים עם כרטיס, שמים קרח וחוזרים לשגרה."),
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
