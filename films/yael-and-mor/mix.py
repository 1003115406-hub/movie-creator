"""Suspenseful pizzicato mystery + synced Foley SFX + Hebrew voiceover for Yael & Mor (24s)."""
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
DUR = 24.0
N = int(round(DUR * SR))
music_buf = np.zeros((N, 2), dtype=np.float32)
voice_buf = np.zeros((N, 2), dtype=np.float32)


def pizzicato(freq, dur=0.35, amp=0.25):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2.0 * tt)
    env = np.minimum(1.0, tt / 0.005) * np.exp(-tt / 0.12)
    return sfx.lp(sig * env, 1600) * amp


def mystery_bass(freq, dur=0.5, amp=0.34):
    tt = sfx.t_(dur)
    sig = 0.8 * np.sin(2 * np.pi * freq * tt) + 0.2 * np.sin(2 * np.pi * freq * 2.0 * tt)
    env = np.minimum(1.0, tt / 0.015) * np.exp(-tt / 0.25)
    return sfx.lp(sig * env, 460) * amp


# 1. Act 1 (0-6s): Light schoolroom marimba/pizzicato
bright_notes = [261.63, 329.63, 392.00, 329.63]
t_cur = 0.2
step = 0
while t_cur < 5.8:
    f = bright_notes[step % len(bright_notes)]
    sfx.add(music_buf, pizzicato(f, 0.32, 0.22), t_cur, gain=0.8, pan=-0.15 if step % 2 == 0 else 0.15)
    t_cur += 0.5
    step += 1

# 2. Act 2 & 3 (6-18s): Tense minor mystery bassline
tense_bass = [110.00, 116.54, 110.00, 103.83]  # A - Bb - A - G#
t_cur = 6.0
step = 0
while t_cur < 17.8:
    bf = tense_bass[step % len(tense_bass)]
    sfx.add(music_buf, mystery_bass(bf, 0.48, 0.32), t_cur, gain=0.9, pan=0.0)
    if step % 2 == 1:
        sfx.add(music_buf, pizzicato(bf * 4, 0.25, 0.16), t_cur, gain=0.75, pan=0.3)
    t_cur += 0.5
    step += 1

# 3. Act 4 (18-24s): Triumphant C major resolution chord
for nf, pan in [(261.63, -0.3), (329.63, 0.0), (392.00, 0.3), (523.25, 0.0)]:
    sfx.add(music_buf, pizzicato(nf, 0.9, 0.22), 18.2, gain=0.85, pan=pan)

# 4. Synced Foley SFX
sfx.add(music_buf, sfx.ding(0.7), 0.3, gain=0.45, pan=0.0)          # School bell
sfx.add(music_buf, sfx.whoosh(0.45, 0.65), 5.9, gain=0.6, pan=0.0)   # Scene cut to office
sfx.add(music_buf, sfx.creak(0.8), 12.2, gain=0.7, pan=-0.5)         # Door creaks open
sfx.add(music_buf, sfx.pop(0.8), 13.0, gain=0.65, pan=-0.4)          # Realization '!'
sfx.add(music_buf, sfx.thump(0.9, 68), 18.0, gain=0.9, pan=-0.2)     # Door slams open
sfx.add(music_buf, sfx.ding(0.9), 18.25, gain=0.65, pan=0.2)         # Reveal chime

# 5. Hebrew Neural Voiceover (edge-tts)
VOICE_LINES = [
    (0.4,  "he-IL-AvriNeural", "+4%",  "+0Hz",  0.0,  "יעל ומור הן שתי מורות באותו בית ספר."),
    (2.9,  "he-IL-HilaNeural", "+5%",  "+6Hz",  -0.2, "מור, בואי תצפי בשיעורים שלי לתלמידים!"),
    (6.2,  "he-IL-AvriNeural", "+2%",  "-4Hz",  0.0,  "אבל מאחורי הגב, יעל זוממת עם המנהלת."),
    (9.4,  "he-IL-HilaNeural", "+8%",  "-6Hz",  0.2,  "נפיל את מור בפח!"),
    (12.8, "he-IL-HilaNeural", "+10%", "+10Hz", -0.3, "רגע... הן מנסות להפיל אותי בפח!"),
    (18.3, "he-IL-HilaNeural", "+4%",  "+8Hz",  -0.2, "עליתי עלייך, יעל!"),
    (20.7, "he-IL-AvriNeural", "-4%",  "-4Hz",  0.0,  "מור עלתה על יעל."),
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
            duck[s_idx:e_idx] = 0.32
            print(f"  voice[{idx}] @ {at_t}s ({len(data)/SR:.2f}s): {text}")

try:
    asyncio.run(synth_voices())
except Exception as exc:
    print(f"! Voiceover skipped ({exc}); continuing with music + SFX")

duck = sfx.lp(duck, 8.0)
duck = np.clip(duck, 0.32, 1.0)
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
