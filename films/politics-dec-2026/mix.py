"""Broadcast News Package pulse, transition SFX & Hebrew narration (32s)."""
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


def news_pulse(freq, dur=0.22, amp=0.14):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.008) * np.exp(-tt / 0.11)
    return sfx.lp(sig * env, 1400) * amp


# 1. Clean newsroom rhythmic pulse
t_cur = 0.0
step = 0
notes = [146.83, 220.00, 196.00, 220.00]
while t_cur < 31.5:
    f = notes[step % len(notes)]
    sfx.add(music_buf, news_pulse(f, 0.22, 0.14), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

# 2. Broadcast transition SFX
sfx.add(music_buf, sfx.ding(0.7), 0.25, gain=0.5, pan=0.0)
sfx.add(music_buf, sfx.whoosh(0.45, 0.65), 8.0, gain=0.6, pan=0.0)
sfx.add(music_buf, sfx.thump(0.85, 70), 16.0, gain=0.75, pan=0.0)
sfx.add(music_buf, sfx.whoosh(0.55, 0.7), 16.1, gain=0.6, pan=0.2)
sfx.add(music_buf, sfx.ding(0.8), 25.0, gain=0.5, pan=0.0)

# 3. Balanced Hebrew News Narration (ElevenLabs eleven_v3 when ELEVENLABS_API_KEY is set)
VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "לפי דיווחי וואלה ודה מרקר, התפתחות דרמטית התרחשה בסיעת ביחד בדצמבר אלפיים עשרים ושש."),
    (8.2,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "בשני בדצמבר הציג נפתלי בנט נאום לחסימת ממשלת ארבעים ושמונה, ששת הח״כים התנגדו פה אחד, אך הוא נאם כמתוכנן."),
    (16.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "למחרת בבוקר פרסמו ששת חברי הכנסת הודעה משותפת על משא ומתן עצמאי מול מפלגת ישר של גדי איזנקוט."),
    (25.2, "he-IL-AvriNeural", "+2%", "+0Hz", 0.0, "וכך התפצלה סיעת ביחד בין היו״ר לששת חברי הכנסת שלה."),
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
