"""Procedural soundtrack: dark synth pad + soft beat + whooshes at scene cuts + impacts.
usage: python3 gen_audio.py out.wav total_seconds cut1,cut2,... cta_start seed"""
import sys, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

out, total = sys.argv[1], float(sys.argv[2])
cuts = [float(c) for c in sys.argv[3].split(',') if c]
cta = float(sys.argv[4]); seed = int(sys.argv[5])
SR = 44100; n = int(SR * (total + 0.3)); t = np.arange(n) / SR
rs = np.random.RandomState(seed)
mix = np.zeros((n, 2))

def lp(x, f):
    b, a = butter(2, f / (SR / 2)); return lfilter(b, a, x)
def hp(x, f):
    b, a = butter(2, f / (SR / 2), 'high'); return lfilter(b, a, x)
def add(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR); j = min(n, i + len(sig))
    if i >= n: return
    s = sig[: j - i] * gain
    mix[i:j, 0] += s * (1 - pan) ** .5 * 1.0
    mix[i:j, 1] += s * (1 + pan) ** .5 * 1.0

bpm = [108, 112, 116, 120][seed % 4]; beat = 60 / bpm; bar = beat * 4
roots = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
if seed % 2: roots = [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]]  # Dm Bb F C
f = lambda m: 440 * 2 ** ((m - 69) / 12)

# pad
pad = np.zeros(n)
for k in range(int(total / bar) + 2):
    st = k * bar; i0 = int(st * SR); L = int(bar * SR); i1 = min(n, i0 + L)
    if i0 >= n: break
    tt = np.arange(i1 - i0) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, (bar - tt) / 0.5)
    ch = roots[k % 4]
    for m in ch + [ch[0] - 12]:
        for det in (-0.08, 0.08):
            ph = 2 * np.pi * f(m + det) * tt
            pad[i0:i1] += (2 * ((ph / (2 * np.pi)) % 1) - 1) * env * 0.05
pad = lp(pad, 1400)
mix[:, 0] += pad * 0.9; mix[:, 1] += np.roll(pad, 300) * 0.9

# kick on beats (starts after hook impact), soft hats on offbeats
kl = int(0.35 * SR); kt = np.arange(kl) / SR
kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
hl = int(0.06 * SR); hat = hp(rs.randn(hl), 7000) * np.exp(-np.arange(hl) / SR * 70)
bt = beat * 2
while bt < total - 0.2:
    add(kick, bt, 0.55)
    add(hat, bt + beat / 2, 0.10, pan=0.3)
    bt += beat

# whooshes before each cut
for c in cuts:
    L = int(0.55 * SR); nz = rs.randn(L)
    env = np.sin(np.linspace(0, np.pi, L)) ** 2
    sweep = np.zeros(L); fr = np.linspace(400, 5000, L)
    # crude sweep: blend lowpassed bands
    low, high = lp(nz, 900), hp(nz, 2500)
    mixw = low * (1 - np.linspace(0, 1, L)) + high * np.linspace(0, 1, L)
    add(mixw * env, c - 0.42, 0.22, pan=rs.uniform(-.4, .4))

# impacts: hook start and CTA
def impact():
    L = int(1.6 * SR); tt = np.arange(L) / SR
    boom = np.sin(2 * np.pi * (38 + 60 * np.exp(-tt * 12)) * tt) * np.exp(-tt * 2.6)
    shim = hp(rs.randn(L), 4000) * np.exp(-tt * 5) * 0.25
    return boom + shim
add(impact(), 0.05, 0.75)
add(impact(), cta, 0.7)
# CTA shimmer arpeggio
for i, m in enumerate([72, 76, 79, 84, 79, 76]):
    L = int(0.4 * SR); tt = np.arange(L) / SR
    add(np.sin(2 * np.pi * f(m) * tt) * np.exp(-tt * 7), cta + 0.25 + i * 0.16, 0.12, pan=(-.5 + i * .2))

# pops on item cues (promo engine)
pops = [float(p) for p in sys.argv[6].split(',') if p] if len(sys.argv) > 6 else []
for p in pops:
    L = int(0.18 * SR); tt = np.arange(L) / SR
    blip = np.sin(2 * np.pi * (900 + 700 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 28)
    click = hp(rs.randn(L), 3000) * np.exp(-tt * 120) * 0.6
    add(blip + click, p, 0.16, pan=rs.uniform(-.3, .3))

# fade + normalise peak; loudness done by ffmpeg
fo = int(0.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix /= np.max(np.abs(mix)) + 1e-9
wavfile.write(out, SR, (mix * 0.9 * 32767).astype(np.int16))
