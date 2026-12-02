"""Procedural comedic restaurant jazz + synced Foley SFX for 3 Meatballs (22s)."""
import sys
import os
import numpy as np
import soundfile as sf

LIB = os.environ.get("LEMO_OPUSCAR_HOME", os.path.expanduser("~/lemo-opuscar"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)

from core.audio import sfx  # noqa: E402

SR = sfx.SR
DUR = 22.0
N = int(round(DUR * SR))
buf = np.zeros((N, 2), dtype=np.float32)


def pizzicato(freq, dur=0.35, amp=0.28):
    tt = sfx.t_(dur)
    sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2.0 * tt)
    env = np.minimum(1.0, tt / 0.005) * np.exp(-tt / 0.11)
    return sfx.lp(sig * env, 1800) * amp


def upright_bass(freq, dur=0.45, amp=0.36):
    tt = sfx.t_(dur)
    sig = 0.8 * np.sin(2 * np.pi * freq * tt) + 0.2 * np.sin(2 * np.pi * freq * 2.0 * tt)
    env = np.minimum(1.0, tt / 0.015) * np.exp(-tt / 0.22)
    return sfx.lp(sig * env, 500) * amp


# 1. Playful restaurant pizzicato & walking bass (0.0s - 15.8s, stops abruptly on shock!)
bass_line = [130.81, 164.81, 196.00, 174.61, 146.83, 174.61, 196.00, 164.81]
mel_line = [523.25, 659.25, 587.33, 523.25, 440.00, 523.25, 587.33, 659.25]
t_cur = 0.2
step = 0
while t_cur < 15.6:
    bf = bass_line[step % len(bass_line)]
    sfx.add(buf, upright_bass(bf, 0.42, 0.34), t_cur, gain=0.9, pan=-0.1)
    if step % 2 == 0:
        mf = mel_line[(step // 2) % len(mel_line)]
        sfx.add(buf, pizzicato(mf, 0.3, 0.22), t_cur, gain=0.85, pan=0.2)
    t_cur += 0.45
    step += 1

# 2. Act 1: Cheerful glass clink at birthday table
sfx.add(buf, sfx.ding(0.65), 1.8, gain=0.4, pan=-0.3)
sfx.add(buf, sfx.ding(0.55), 1.92, gain=0.35, pan=0.3)

# 3. Act 2: Waitress footsteps + placing plate + lifting cloche
for ft in [5.5, 5.9, 6.3, 6.7, 7.1, 7.5]:
    sfx.add(buf, sfx.step(0.65), ft, gain=0.6, pan=0.4)
sfx.add(buf, sfx.clack(1.1, 0.7), 8.2, gain=0.75, pan=0.0)      # Plate placed
sfx.add(buf, sfx.whoosh(0.45, 0.65), 9.0, gain=0.55, pan=0.0)   # Lid lifted

# 4. Act 3: Dramatic zoom sting + 80 NIS price pop
sfx.add(buf, sfx.thump(0.95, 58), 11.2, gain=0.95, pan=0.0)
sfx.add(buf, sfx.pop(0.85), 11.6, gain=0.7, pan=0.2)

# 5. Act 4: Record-scratch / chair scrape + shocked jump + comedic rimshot ending!
sfx.add(buf, sfx.creak(0.9), 16.0, gain=0.85, pan=-0.2)
sfx.add(buf, sfx.thump(0.9, 75), 16.1, gain=0.9, pan=0.0)
sfx.add(buf, sfx.crash(0.6), 16.25, gain=0.55, pan=0.1)

# Comedic rimshot ("ba-dum-tss") at 20.6s
sfx.add(buf, sfx.clack(1.4, 0.7), 20.5, gain=0.7, pan=0.0)
sfx.add(buf, sfx.thump(0.7, 95), 20.68, gain=0.75, pan=0.0)
sfx.add(buf, sfx.ding(0.8), 20.88, gain=0.65, pan=0.25)

# Master compress & limit
out = np.zeros_like(buf)
for ch in range(2):
    c = sfx.compress(buf[:, ch], thr=0.35, ratio=3.0)
    out[:, ch] = sfx.limit(c, ceil=0.9)

fade_n = int(0.3 * SR)
out[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

out_path = sys.argv[1] if len(sys.argv) > 1 else "out/mix.wav"
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
sf.write(out_path, out, SR, subtype="PCM_16")
print(f"wrote {out_path} ({DUR}s @ {SR}Hz)")
