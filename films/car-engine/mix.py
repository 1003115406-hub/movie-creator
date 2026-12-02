"""Mechanical 4-stroke engine audio, synced SFX, and Hebrew voiceover (28s)."""
import asyncio
import os
import subprocess
import sys
import tempfile
import numpy as np
import soundfile as sf

LIB = os.environ.get("LEMO_OPUSCAR_HOME", os.path.expanduser("~/lemo-opuscar"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)

from core.audio import sfx  # noqa: E402

SR = sfx.SR
DUR = 28.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def pulse(freq, dur=0.25, amp=0.2):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.01) * np.exp(-tt / 0.14)
    return sfx.lp(sig * env, 1200) * amp


# 1. Subtle mechanical clockwork pulse (0-24s)
t_cur = 0.2
step = 0
while t_cur < 23.8:
    f = 110.0 if step % 4 == 0 else 164.81
    sfx.add(music_buf, pulse(f, 0.28, 0.18), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

# 2. Stroke-synced Foley SFX
# Intake (4.5s - 9.5s)
sfx.add(music_buf, sfx.whoosh(0.8, 0.75), 5.2, gain=0.65, pan=-0.3)
# Compression (9.5s - 14.5s)
sfx.add(music_buf, sfx.rumble(1.6, 0.7), 10.5, gain=0.6, pan=-0.2)
# Power / Ignition (14.5s - 19.5s)
sfx.add(music_buf, sfx.click(1.5, 0.8), 14.65, gain=0.7, pan=-0.3)   # Spark plug
sfx.add(music_buf, sfx.ignite(0.95), 14.72, gain=0.95, pan=-0.25)    # Combustion blast
sfx.add(music_buf, sfx.thump(0.95, 55), 14.75, gain=0.9, pan=-0.25)
# Exhaust (19.5s - 24.0s)
sfx.add(music_buf, sfx.whoosh(0.75, 0.75), 20.2, gain=0.65, pan=-0.2)

# Continuous accelerating engine hum (24.0s - 28.0s)
t_eng = 24.0
dt = 0.16
while t_eng < 27.6:
    sfx.add(music_buf, sfx.thump(0.55, 65), t_eng, gain=0.65, pan=-0.25)
    t_eng += dt
    dt = max(0.055, dt * 0.91)

# 3. Hebrew Neural Voiceover (edge-tts)
VOICE_LINES = [
    (0.3,  "he-IL-AvriNeural", "+5%", "+0Hz", 0.15, "איך עובד מנוע של רכב? הכירו את מחזור ארבע הפעימות."),
    (4.6,  "he-IL-AvriNeural", "+6%", "+0Hz", 0.15, "פעימה ראשונה — יניקה: השסתום נפתח, והבוכנה שואבת אוויר ודלק."),
    (9.6,  "he-IL-AvriNeural", "+6%", "+0Hz", 0.15, "פעימה שנייה — דחיסה: השסתומים נסגרים, והבוכנה דוחסת את התערובת."),
    (14.6, "he-IL-AvriNeural", "+6%", "+2Hz", 0.15, "פעימה שלישית — עבודה: המצת יורה ניצוץ, והפיצוץ דוחף את הבוכנה."),
    (19.6, "he-IL-AvriNeural", "+6%", "+0Hz", 0.15, "פעימה רביעית — פליטה: שסתום הפליטה נפתח, והגזים יוצאים החוצה."),
    (24.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "כך המנוע הופך בעירה לתנועה סיבובית שמניעה את הרכב."),
]

duck = np.ones(N, dtype=np.float32)

async def synth_voices():
    try:
        import edge_tts
    except ImportError:
        print("! edge-tts not installed; skipping voiceover")
        return

    with tempfile.TemporaryDirectory() as tmp:
        for idx, (at_t, voice, rate, pitch, pan, text) in enumerate(VOICE_LINES):
            mp3_p = os.path.join(tmp, f"v_{idx}.mp3")
            wav_p = os.path.join(tmp, f"v_{idx}.wav")
            comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
            await comm.save(mp3_p)
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", mp3_p, "-ar", str(SR), "-ac", "1", wav_p],
                check=True,
            )
            data, _ = sf.read(wav_p, dtype="float32")
            if data.ndim > 1:
                data = data[:, 0]
            data = sfx.norm(data, 0.92)
            sfx.add(voice_buf, data, at_t, gain=1.0, pan=pan)
            s_idx = max(0, int((at_t - 0.15) * SR))
            e_idx = min(N, int(at_t * SR) + len(data) + int(0.2 * SR))
            duck[s_idx:e_idx] = 0.28
            print(f"  voice[{idx}] @ {at_t}s ({len(data)/SR:.2f}s): {text}")

try:
    asyncio.run(synth_voices())
except Exception as exc:
    print(f"! Voiceover skipped ({exc}); continuing with music + SFX")

duck = sfx.lp(duck, 8.0)
duck = np.clip(duck, 0.28, 1.0)
buf = music_buf * duck[:, None] + voice_buf

out = np.zeros_like(buf)
for ch in range(2):
    c = sfx.compress(buf[:, ch], thr=0.35, ratio=3.0)
    out[:, ch] = sfx.limit(c, ceil=0.92)

fade_n = int(0.35 * SR)
out[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

out_path = sys.argv[1] if len(sys.argv) > 1 else "out/mix.wav"
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
sf.write(out_path, out, SR, subtype="PCM_16")
print(f"wrote {out_path} ({DUR}s @ {SR}Hz)")
