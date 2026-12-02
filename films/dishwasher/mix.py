"""Dishwasher 42s hydraulic & thermal SFX + unhurried Hebrew neural voiceover."""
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
DUR = 42.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def pulse(freq, dur=0.28, amp=0.17):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
    env = np.minimum(1.0, tt / 0.01) * np.exp(-tt / 0.14)
    return sfx.lp(sig * env, 1300) * amp


# 1. Clean rhythmic tech pulse across 42s
t_cur = 0.2
step = 0
notes = [196.00, 246.94, 293.66, 246.94, 220.00, 261.63, 329.63, 261.63]
while t_cur < 41.4:
    sfx.add(music_buf, pulse(notes[step % len(notes)], 0.28, 0.16), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

# 2. Appliance Foley SFX synced to the 5 acts
sfx.add(music_buf, sfx.whoosh(1.6, 0.7), 7.2, gain=0.6, pan=-0.3)      # Water inlet fill
sfx.add(music_buf, sfx.click(1.2, 0.8), 11.2, gain=0.75, pan=-0.4)    # Soap latch snaps open
sfx.add(music_buf, sfx.pop(0.75), 12.6, gain=0.6, pan=-0.3)           # Pod drops into water
# Spray wash rhythmic jets (15.0s - 23.8s)
for st in np.arange(15.2, 23.6, 0.8):
    sfx.add(music_buf, sfx.whoosh(0.55, 0.7), float(st), gain=0.55, pan=-0.25)
sfx.add(music_buf, sfx.rumble(2.5, 0.65), 24.2, gain=0.55, pan=-0.3)  # Drain pump
sfx.add(music_buf, sfx.whoosh(0.9, 0.6), 29.0, gain=0.5, pan=-0.25)   # Clean rinse
sfx.add(music_buf, sfx.ding(0.95), 39.5, gain=0.75, pan=0.0)          # Cycle complete chime

# 3. Unhurried Hebrew Neural Voiceover (edge-tts)
VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "איך עובד מדיח כלים? בואו נציץ לתוך המערכת המכנית והתרמית."),
    (7.2,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "שלב ראשון — מילוי וחימום: שסתום המים נפתח, גוף החימום מעלה לשישים וחמש מעלות, וקפסולת הסבון משתחררת."),
    (15.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "שלב שני — התזה בלחץ: המשאבה מסתובבת במהירות, דוחפת מים לזרועות ההתזה, והזרמים מסירים את הלכלוך."),
    (24.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.15, "שלב שלישי — סינון וניקוז: שאריות המזון נעצרות במסנן, המים המלוכלכים נשאבים החוצה, והכלים נשטפים במים נקיים."),
    (32.5, "he-IL-AvriNeural", "+2%", "+0Hz", 0.15, "שלב רביעי — ייבוש תרמי: החום מאדה את הטיפות, והכלים יוצאים נקיים, מבריקים ויבשים."),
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

fade_n = int(0.4 * SR)
out[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

out_path = sys.argv[1] if len(sys.argv) > 1 else "out/mix.wav"
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
sf.write(out_path, out, SR, subtype="PCM_16")
print(f"wrote {out_path} ({DUR}s @ {SR}Hz)")
