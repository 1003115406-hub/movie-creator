"""Satirical cartoon pizzicato, camera flashes, alarm clock & Hebrew narration (32s)."""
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
DUR = 32.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def pizz(freq, dur=0.3, amp=0.22):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.006) * np.exp(-tt / 0.11)
    return sfx.lp(sig * env, 1600) * amp


# 1. Playful satirical pizzicato rhythm
notes = [196.00, 246.94, 293.66, 261.63, 220.00, 261.63, 329.63, 293.66]
t_cur = 0.2
step = 0
while t_cur < 31.4:
    sfx.add(music_buf, pizz(notes[step % len(notes)], 0.28, 0.2), t_cur, gain=0.8, pan=-0.2 if step % 2 == 0 else 0.2)
    t_cur += 0.45
    step += 1

# 2. Comedic SFX
for ct in [8.5, 9.2, 10.1, 11.4, 12.8]:
    sfx.add(music_buf, sfx.click(1.3, 0.75), ct, gain=0.55, pan=0.2)   # Camera flashes
for at in [15.5, 15.7, 15.9, 16.1]:
    sfx.add(music_buf, sfx.ding(0.7), at, gain=0.5, pan=-0.4)          # Alarm clock
sfx.add(music_buf, sfx.creak(0.9), 16.4, gain=0.8, pan=-0.2)           # Sign cracks "ביחד" -> "לבד"
sfx.add(music_buf, sfx.crash(0.6), 16.8, gain=0.55, pan=-0.1)
sfx.add(music_buf, sfx.thump(0.85, 80), 25.2, gain=0.75, pan=0.0)
# Rimshot at end
sfx.add(music_buf, sfx.clack(1.4, 0.7), 30.6, gain=0.7, pan=0.0)
sfx.add(music_buf, sfx.ding(0.85), 30.85, gain=0.65, pan=0.2)

# 3. Hebrew Satirical News Narration (ElevenLabs eleven_v3 when ELEVENLABS_API_KEY is set)
VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "לפי דיווחי וואלה ודה מרקר, בנט הציג לסיעת ביחד נאום דרמטי, וששת הח״כים צעקו פה אחד: לא!"),
    (8.4,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "אבל בנט עלה לבמה ונאם בדיוק כפי שתכנן, מול כל המצלמות."),
    (16.0, "he-IL-AvriNeural", "+6%", "+4Hz", 0.0, "למחרת בבוקר השעון צלצל, ובנט גילה שביחד הפך ללבד: כל השישה המשיכו למו״מ עצמאי מול איזנקוט."),
    (25.4, "he-IL-AvriNeural", "+2%", "+0Hz", 0.0, "וכך, לפי הדיווחים, סיעת ביחד התפצלה בין היו״ר לששת חבריה."),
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
