"""Procedural stereo soundtrack & synced Foley SFX for Base Builder // Online."""
import sys
import os
import numpy as np
import soundfile as sf

LIB = os.environ.get("LEMO_OPUSCAR_HOME", os.path.expanduser("~/lemo-opuscar"))
if LIB not in sys.path:
    sys.path.insert(0, LIB)

from core.audio import sfx  # noqa: E402

SR = sfx.SR
DUR = 24.0
N = int(round(DUR * SR))
buf = np.zeros((N, 2), dtype=np.float32)


def synth_note(freq, dur, kind="pad", amp=0.25):
    tt = sfx.t_(dur)
    if kind == "bass":
        sig = 0.7 * np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(2 * np.pi * freq * 2 * tt)
        env = np.minimum(1.0, tt / 0.02) * np.exp(-tt / (dur * 0.65))
        return sfx.lp(sig * env, 420) * amp
    if kind == "arp":
        sig = (
            0.6 * np.sin(2 * np.pi * freq * tt)
            + 0.25 * np.sin(2 * np.pi * freq * 2.0 * tt)
            + 0.15 * np.sin(2 * np.pi * freq * 3.0 * tt)
        )
        env = np.minimum(1.0, tt / 0.008) * sfx.env_exp(dur, 0.14)
        return sig * env * amp
    det = 1.003
    sig = (
        0.5 * np.sin(2 * np.pi * freq * tt)
        + 0.25 * np.sin(2 * np.pi * freq * det * tt)
        + 0.25 * np.sin(2 * np.pi * freq * 2.0 * tt)
    )
    env = np.minimum(1.0, tt / 0.6) * np.minimum(1.0, (dur - tt) / 0.8)
    return sfx.lp(sig * np.maximum(0.0, env), 1400) * amp


chords = [
    (0.0,  6.0, 73.42, [293.66, 349.23, 440.00]),
    (6.0,  6.0, 58.27, [233.08, 293.66, 349.23]),
    (12.0, 6.0, 87.31, [349.23, 440.00, 523.25]),
    (18.0, 6.0, 65.41, [261.63, 329.63, 392.00]),
]

for t0, d, bass_f, notes in chords:
    for idx, nf in enumerate(notes):
        pan = -0.35 + idx * 0.35
        sfx.add(buf, synth_note(nf, d, "pad", 0.14), t0, gain=0.9, pan=pan)
    step_t = t0
    while step_t < t0 + d - 0.1:
        sfx.add(buf, synth_note(bass_f, 0.45, "bass", 0.38), step_t, gain=1.0, pan=0.0)
        step_t += 0.5

arp_freqs = [293.66, 349.23, 440.00, 523.25, 587.33, 440.00]
t_arp = 6.0
i = 0
while t_arp < 18.0:
    f = arp_freqs[i % len(arp_freqs)]
    pan = -0.4 if (i % 2 == 0) else 0.4
    sfx.add(buf, synth_note(f, 0.28, "arp", 0.18), t_arp, gain=0.85, pan=pan)
    t_arp += 0.25
    i += 1

sfx.add(buf, sfx.whoosh(0.5, 0.7), 0.2, gain=0.55, pan=0.0)
sfx.add(buf, sfx.thump(0.9, 65), 1.2, gain=0.85, pan=0.0)

module_times = [6.2, 6.5, 6.8, 7.1, 7.4, 7.7, 8.0, 8.3, 8.6, 9.0, 9.5, 9.8, 10.1]
for idx, mt in enumerate(module_times):
    pan = -0.5 + (idx % 5) * 0.25
    if mt == 9.0:
        sfx.add(buf, sfx.ignite(0.85), mt, gain=0.75, pan=0.0)
    else:
        sfx.add(buf, sfx.clack(0.9 + (idx % 3) * 0.15, 0.7), mt, gain=0.65, pan=pan)

for st in [12.0, 13.1, 14.2]:
    sfx.add(buf, sfx.whoosh(0.45, 0.75), st, gain=0.6, pan=0.0)
    sfx.add(buf, sfx.ding(0.65), st + 0.05, gain=0.45, pan=0.2)

sfx.add(buf, sfx.pop(0.75), 13.4, gain=0.6, pan=0.6)
sfx.add(buf, sfx.pop(0.75), 14.0, gain=0.6, pan=-0.6)
sfx.add(buf, sfx.ding(0.9), 18.4, gain=0.7, pan=0.0)

out = np.zeros_like(buf)
for ch in range(2):
    c = sfx.compress(buf[:, ch], thr=0.35, ratio=3.0)
    out[:, ch] = sfx.limit(c, ceil=0.9)

fade_n = int(0.4 * SR)
out[-fade_n:, :] *= np.linspace(1.0, 0.0, fade_n)[:, None]

out_path = sys.argv[1] if len(sys.argv) > 1 else "out/mix.wav"
os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
sf.write(out_path, out, SR, subtype="PCM_16")
print(f"wrote {out_path} ({DUR}s @ {SR}Hz)")
