"""Clean tech pulse + synced SFX + Hebrew voiceover for Java Data Types (26s)."""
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
DUR = 26.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def tech_pluck(freq, dur=0.3, amp=0.2):
    tt = sfx.t_(dur)
    sig = 0.65 * np.sin(2 * np.pi * freq * tt) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * tt)
    env = np.minimum(1.0, tt / 0.008) * np.exp(-tt / 0.14)
    return sfx.lp(sig * env, 1700) * amp


def sub_pulse(freq, dur=0.45, amp=0.3):
    tt = sfx.t_(dur)
    sig = np.sin(2 * np.pi * freq * tt)
    env = np.minimum(1.0, tt / 0.015) * np.exp(-tt / 0.25)
    return sig * env * amp


chords = [65.41, 73.42, 82.41, 73.42]
arp = [261.63, 329.63, 392.00, 523.25]
t_cur = 0.0
step = 0
while t_cur < 25.5:
    if step % 2 == 0:
        bf = chords[(step // 4) % len(chords)]
        sfx.add(music_buf, sub_pulse(bf, 0.45, 0.28), t_cur, gain=0.9, pan=0.0)
    af = arp[step % len(arp)]
    sfx.add(music_buf, tech_pluck(af, 0.28, 0.16), t_cur, gain=0.8, pan=-0.25 if step % 2 == 0 else 0.25)
    t_cur += 0.25
    step += 1

for slide_t in [4.0, 8.0, 12.0, 16.0, 20.0]:
    sfx.add(music_buf, sfx.whoosh(0.35, 0.6), slide_t, gain=0.5, pan=0.0)
    sfx.add(music_buf, sfx.click(1.1, 0.7), slide_t + 0.05, gain=0.6, pan=0.1)

sfx.add(music_buf, sfx.ding(0.8), 24.5, gain=0.6, pan=0.0)

VOICE_LINES = [
    (0.3,  "he-IL-AvriNeural", "+5%", "+0Hz", 0.0, "בג׳אווה יש חמישה טיפוסים בסיסיים שכדאי להכיר."),
    (4.2,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "אינט — למספרים שלמים, ללא נקודה עשרונית."),
    (8.2,  "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "דאבל — למספרים עשרוניים עם נקודה."),
    (12.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "בוליאן — שומר רק אמת או שקר: טרו או פולס."),
    (16.2, "he-IL-AvriNeural", "+4%", "+0Hz", 0.0, "צ׳אר — לתו אחד בלבד, בתוך גרש בודד."),
    (20.2, "he-IL-AvriNeural", "+2%", "+0Hz", 0.0, "וסטרינג — למחרוזת טקסט שלמה, בתוך גרשיים כפולים."),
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
