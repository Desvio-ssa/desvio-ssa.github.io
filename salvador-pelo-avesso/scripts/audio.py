"""Desenho de som de 'Salvador pelo Avesso' — 100% sintetizado (sem amostras,
sem música de terceiros, sem narração). Saída: build/audio.wav 48 kHz estéreo."""
import math
import os
import sys

import numpy as np
from scipy import signal
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL  # noqa: E402

SR = 48000
DUR = 60.0
N = int(SR * DUR)
T = np.arange(N) / SR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(2026)


# ------------------------------------------------------------- utilidades
def stereo():
    return np.zeros((N, 2))


def env(pts, t=T):
    xs, ys = zip(*pts)
    return np.interp(t, xs, ys)


def sst(e0, e1, x):
    x = np.clip((x - e0) / (e1 - e0), 0, 1)
    return x * x * (3 - 2 * x)


def white(n):
    return rng.standard_normal(n)


def pink(n):
    w = rng.standard_normal(n)
    F = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1
    F = F / np.sqrt(f)
    x = np.fft.irfft(F, n)
    return x / (np.std(x) + 1e-9)


def brown(n):
    x = np.cumsum(rng.standard_normal(n))
    x = signal.sosfilt(signal.butter(1, 15, 'hp', fs=SR, output='sos'), x)
    return x / (np.std(x) + 1e-9)


def lp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, 'lp', fs=SR, output='sos'), x)


def hp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, 'hp', fs=SR, output='sos'), x)


def bp(x, f0, f1, order=2):
    return signal.sosfilt(signal.butter(order, [f0, f1], 'bp', fs=SR, output='sos'), x)


def reson(x, f, q):
    b, a = signal.iirpeak(f, q, fs=SR)
    return signal.lfilter(b, a, x)


def tv_lp(x, fc_fn, block=512):
    """Passa-baixas variante no tempo (fc em função do tempo em s)."""
    y = np.zeros_like(x)
    zi = None
    for i in range(0, len(x), block):
        fc = float(np.clip(fc_fn(i / SR), 40, SR / 2 - 200))
        sos = signal.butter(2, fc, 'lp', fs=SR, output='sos')
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        y[i:i + block], zi = signal.sosfilt(sos, x[i:i + block], zi=zi)
    return y


def tv_bp(x, fc_fn, rel_bw=0.6, block=512):
    y = np.zeros_like(x)
    zi = None
    for i in range(0, len(x), block):
        fc = float(np.clip(fc_fn(i / SR), 60, SR / 2 - 2000))
        sos = signal.butter(2, [fc * (1 - rel_bw / 2), fc * (1 + rel_bw / 2)], 'bp', fs=SR, output='sos')
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        y[i:i + block], zi = signal.sosfilt(sos, x[i:i + block], zi=zi)
    return y


def pan(x, p):
    """p em [-1, 1] (escalar ou vetor)."""
    a = (np.asarray(p) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=-1)


def place(bus, snd, t0, p=0.0, g=1.0):
    i0 = int(t0 * SR)
    if i0 >= N or i0 + len(snd) <= 0:
        return
    s = snd if snd.ndim == 2 else pan(snd, p)
    if i0 < 0:
        s = s[-i0:]
        i0 = 0
    n = min(len(s), N - i0)
    bus[i0:i0 + n] += s[:n] * g


def tl(dur):
    return np.arange(int(dur * SR)) / SR


def ir(dur, decay, seed, bright=6000, pre=0.012):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    L = r.standard_normal(n) * np.exp(-t / decay)
    R = r.standard_normal(n) * np.exp(-t / decay)
    L, R = lp(L, bright), lp(R, bright)
    p = int(pre * SR)
    out = np.zeros((n + p, 2))
    out[p:, 0], out[p:, 1] = L, R
    out[0, :] = 0
    return out / np.sqrt((out ** 2).sum() / 2)


def reverb(bus, irr, wet):
    y = np.zeros_like(bus)
    for c in range(2):
        y[:, c] = signal.fftconvolve(bus[:, c], irr[:, c])[:N]
    return y * wet


# ---------------------------------------------------------------- vozes
FORMANTS = {"a": (800, 1200, 2500), "e": (450, 1900, 2600), "i": (300, 2300, 3000),
            "o": (480, 850, 2500), "u": (330, 800, 2300), "ɛ": (600, 1700, 2500)}


def voice(dur, f0_fn, vowels, seed, breath=0.08, syl=(0.12, 0.26)):
    """Voz-fantasma formântica: murmúrio humano sem palavras inteligíveis."""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = f0_fn(t) * (1 + 0.012 * np.sin(2 * np.pi * 5.3 * t + r.uniform(0, 6)))
    ph = np.cumsum(f0 / SR)
    pulses = np.diff(np.floor(ph), prepend=0.0)
    src = lp(pulses, 2400, 1) * 3 + r.standard_normal(n) * breath
    out = np.zeros(n)
    i = 0
    while i < n:
        L = int(r.uniform(*syl) * SR)
        seg = src[i:i + L]
        v = vowels[r.integers(len(vowels))]
        f1, f2, f3 = FORMANTS[v]
        y = reson(seg, f1, 6) * 1.0 + reson(seg, f2, 9) * 0.55 + reson(seg, f3, 12) * 0.25
        e = np.sin(np.linspace(0, np.pi, len(seg))) ** 0.7
        out[i:i + L] = y * e * r.uniform(0.6, 1.0)
        i += L + int(r.uniform(0.0, 0.07) * SR)
    return out / (np.abs(out).max() + 1e-9)


def walla(t0, t1, nvoices, seed, gain=1.0, spread=0.8):
    bus = stereo()
    r = np.random.default_rng(seed)
    for k in range(nvoices):
        a = t0 + r.uniform(-0.5, 2.0)
        while a < t1:
            d = r.uniform(1.2, 3.2)
            base = r.uniform(105, 230)
            f = lambda tt, b=base, s=r.uniform(0, 6): b * (1 + 0.12 * np.sin(2 * np.pi * 0.7 * tt + s))
            v = voice(d, f, list(FORMANTS), seed * 100 + k * 7 + int(a * 10))
            e = sst(0, 0.15, tl(d)) * sst(0, 0.25, d - tl(d))
            place(bus, v * e * r.uniform(0.25, 0.6), a, r.uniform(-spread, spread))
            a += d + r.uniform(0.3, 1.8)
    return bus * gain


def vendor_call(seed, contour, vowels, dur):
    f = lambda tt: np.interp(tt, np.linspace(0, dur, len(contour)), contour)
    v = voice(dur, f, vowels, seed, breath=0.05, syl=(0.18, 0.34))
    e = sst(0, 0.05, tl(dur)) * sst(0, 0.2, dur - tl(dur))
    return v * e


# ---------------------------------------------------------------- objetos sonoros
def step_stone(seed, gain=1.0):
    r = np.random.default_rng(seed)
    t = tl(0.22)
    thump = np.sin(2 * np.pi * (70 * t - 60 * t * t)) * np.exp(-t / 0.035)
    click = bp(r.standard_normal(len(t)), 2200, 7000) * np.exp(-t / 0.010)
    scuff = bp(r.standard_normal(len(t)), 900, 3200) * np.exp(-((t - 0.05) / 0.03) ** 2)
    return (0.9 * thump + 0.55 * click + 0.18 * scuff) * gain


def step_street(seed, gain=1.0):
    r = np.random.default_rng(seed)
    t = tl(0.28)
    thump = np.sin(2 * np.pi * (60 * t - 50 * t * t)) * np.exp(-t / 0.04)
    grit = bp(r.standard_normal(len(t)), 700, 3500) * np.exp(-t / 0.03) * (0.6 + 0.4 * r.random(len(t)))
    scrape = bp(r.standard_normal(len(t)), 1500, 5000) * np.exp(-((t - 0.09) / 0.04) ** 2)
    return (0.8 * thump + 0.45 * grit + 0.22 * scrape) * gain


def chirp_seq(seed):
    r = np.random.default_rng(seed)
    out = np.zeros(int(0.9 * SR))
    pos = 0.0
    for _ in range(r.integers(2, 6)):
        d = r.uniform(0.04, 0.11)
        t = tl(d)
        f0 = r.uniform(2800, 5200)
        df = r.uniform(-1800, 1500)
        ph = 2 * np.pi * np.cumsum(f0 + df * t / d) / SR
        s = np.sin(ph) * np.sin(np.pi * t / d) ** 2
        i = int(pos * SR)
        out[i:i + len(s)] += s[:len(out) - i]
        pos += d + r.uniform(0.02, 0.09)
    return out


def plip(seed, f0=900, f1=320, d=0.05):
    t = tl(d * 3)
    f = f1 + (f0 - f1) * np.exp(-t / (d * 0.5))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / d)


def glop(seed):
    r = np.random.default_rng(seed)
    t = tl(0.35)
    f = 90 + 120 * np.exp(-t / 0.06)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09)
    body = lp(r.standard_normal(len(t)), 500) * np.exp(-t / 0.12)
    return 0.7 * tone + 0.5 * body


def boom(f0=50, f1=28, dur=1.8, seed=0):
    t = tl(dur)
    f = f1 + (f0 - f1) * np.exp(-t / 0.25)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur * 0.35))
    trans = lp(np.random.default_rng(seed).standard_normal(len(t)), 220) * np.exp(-t / 0.04)
    return s + 0.6 * trans


def whoosh(dur, f0, f1, seed):
    t = tl(dur)
    n = np.random.default_rng(seed).standard_normal(len(t))
    y = tv_bp(n, lambda s: f0 * (f1 / f0) ** (s / dur), 0.7)
    return y * np.sin(np.pi * t / dur) ** 1.5


def breath(dur, inhale=True, seed=0, gain=1.0):
    t = tl(dur)
    n = np.random.default_rng(seed).standard_normal(len(t))
    shape = (t / dur) ** 0.6 * np.exp(-((t / dur - 0.7) / 0.35) ** 2) if inhale else np.exp(-((t / dur - 0.25) / 0.3) ** 2)
    y = bp(n, 500, 2600) * 0.7 + reson(n, 1100 if inhale else 800, 4) * 0.25
    return y * shape * gain


def horn(dur, freqs=(392, 466), seed=0):
    t = tl(dur)
    s = sum(signal.sawtooth(2 * np.pi * f * t) for f in freqs)
    s = lp(s, 2200) * sst(0, 0.02, t) * sst(0, 0.04, dur - t)
    return s


def pneumatic(seed):
    t = tl(0.9)
    n = np.random.default_rng(seed).standard_normal(len(t))
    hiss = hp(n, 2500) * (np.exp(-t / 0.25) * sst(0, 0.02, t))
    thunk = np.sin(2 * np.pi * 85 * t) * np.exp(-((t - 0.55) / 0.03) ** 2)
    return 0.6 * hiss + 0.8 * thunk


def diesel(dur, f0, seed, rough=0.3):
    t = tl(dur)
    r = np.random.default_rng(seed)
    f = f0 * (1 + 0.03 * np.sin(2 * np.pi * 0.4 * t) + 0.01 * r.standard_normal(len(t)).cumsum() / np.sqrt(len(t)))
    ph = np.cumsum(f / SR)
    pulses = np.diff(np.floor(ph * 4), prepend=0.0)  # 4 cilindros
    x = lp(pulses, 320, 2) * 6 + rough * lp(r.standard_normal(len(t)), 600)
    x = x + 0.4 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR)
    return x / (np.std(x) + 1e-9)


def metal_partials(dur, base, ratios, seed, attack=0.5, decay=2.5):
    t = tl(dur)
    r = np.random.default_rng(seed)
    y = np.zeros(len(t))
    for i, k in enumerate(ratios):
        f = base * k * (1 + r.uniform(-0.002, 0.002))
        y += np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * (0.75 ** i) * np.exp(-t / (decay * (1 - 0.1 * i)))
    return y * sst(0, attack, t)


# =================================================================== MIX
dry = stereo()
st_bus = stereo()     # reverb de rua
melt_bus = stereo()   # reverb escura/longa
in_bus = stereo()     # interior do ônibus
logo_bus = stereo()   # reverb ampla da assinatura

# ---------- 00–10s: o privilégio (passos tranquilos, pássaros, vento, motores distantes)
f0s = int(TL.WALK_A[0] * TL.STEP_HZ) + 1
k = f0s
while k / TL.STEP_HZ < TL.WALK_A[1]:
    ts = k / TL.STEP_HZ
    v = min(1.0, ts / 0.8) * (1 - sst(TL.WALK_A[1] - 1.3, TL.WALK_A[1], ts))
    if v > 0.25:
        snd = step_stone(100 + k, 0.55 * v)
        place(dry, snd, ts, -0.12 if k % 2 else 0.12)
        place(st_bus, snd, ts, 0, 0.5)
    k += 1

t_b = 0.3
while t_b < 12.5:
    g = 0.16 * (1 - sst(10.4, 12.5, t_b))
    snd = chirp_seq(int(t_b * 1000))
    place(dry, snd, t_b, rng.uniform(-0.9, 0.9), g)
    place(st_bus, snd, t_b, 0, g * 1.4)
    t_b += rng.uniform(0.6, 1.7)

wind = lp(pink(N), 700) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * T)) * 0.045
wind *= env([(0, 0), (1, 1), (20, 1.3), (24.6, 1.6), (25.2, 0), (60, 0)])
dry += pan(wind, 0.2 * np.sin(2 * np.pi * 0.05 * T))
traffic_far = lp(brown(N), 180) * 0.05 * env([(0, 0.8), (10, 0.8), (13, 0.3), (20, 0.0), (60, 0)])
dry += pan(traffic_far, -0.3)
for tc, d, p in ((2.3, 4.5, -0.6), (6.8, 5.0, 0.7)):  # carros importados passando ao longe
    snd = lp(white(int(d * SR)), 900) * np.sin(np.pi * tl(d) / d) ** 3 * 0.05
    place(dry, pan(snd, np.linspace(p, -p, len(snd))), tc)

# ---------- 10–20s: distorções, concreto, graves crescentes
drone_e = env([(0, 0), (10.6, 0), (15, 0.35), (19.5, 0.9), (20.2, 1.0), (24.6, 1.15), (25.5, 0.7), (30.4, 0.9), (30.62, 0), (60, 0)])
drone = (np.sin(2 * np.pi * 41.2 * T + 0.6 * np.sin(2 * np.pi * 0.11 * T))
         + 0.7 * np.sin(2 * np.pi * 55.0 * T * (1 + 0.004 * np.sin(2 * np.pi * 0.07 * T)))
         + 0.45 * np.sin(2 * np.pi * 61.7 * T)
         + 0.25 * np.sin(2 * np.pi * 82.4 * T + 1.0))
drone = np.tanh(drone * (1 + 2.0 * drone_e)) * 0.16 * drone_e
dry += pan(drone, 0)
for i, tg in enumerate((11.8, 13.2, 15.5, 16.8, 18.0, 19.1, 21.4, 23.0)):
    d = 1.6
    n = brown(int(d * SR))
    g = tv_bp(n, lambda s, a=rng.uniform(280, 420): a * (0.55 ** (s / d)), 0.5)
    g = g * np.sin(np.pi * tl(d) / d) ** 2 * (0.12 + 0.05 * i / 8)
    place(melt_bus, g, tg, rng.uniform(-0.6, 0.6))
    place(dry, g, tg, rng.uniform(-0.6, 0.6), 0.6)
# estalos/rangidos granulares com densidade crescente
crk = np.zeros(N)
dens = env([(0, 0), (10.8, 0), (15, 8), (19.5, 40), (24.6, 70), (25.5, 20), (30.4, 30), (30.62, 0), (60, 0)])
p_ev = dens / SR
ev = rng.random(N) < p_ev
crk[ev] = rng.uniform(-1, 1, ev.sum())
crk = reson(lp(crk, 4000), 650, 3) * 0.6 + reson(crk, 1800, 8) * 0.25
dry += pan(crk * 0.22, 0.3 * np.sin(2 * np.pi * 0.3 * T))
melt_bus += pan(crk * 0.15, 0)
# gotas e massa viscosa
drips = [11.05, 11.62, 12.08, 12.9, 13.4, 14.1, 14.6]
tt = 15.0
while tt < 25.0:
    drips.append(tt)
    tt += rng.uniform(0.07, 0.35) * (1.4 - 0.9 * sst(15, 20, tt))
for i, td in enumerate(drips):
    if rng.random() < 0.7:
        snd = plip(i, rng.uniform(700, 1400), rng.uniform(250, 420), rng.uniform(0.03, 0.06))
        g = 0.1
    else:
        snd = glop(i)
        g = 0.14
    place(dry, snd, td, rng.uniform(-0.8, 0.8), g)
    place(melt_bus, snd, td, 0, g * 0.8)
# vidro "cantando" ao derreter
gl = metal_partials(6.0, 1180, (1.0, 1.93, 3.11, 4.27), 7, attack=2.5, decay=4.0)
place(melt_bus, gl * 0.05, 14.5, 0.5)
place(dry, gl * 0.025, 14.5, 0.5)
# ondulação da calçada
rip = np.sin(2 * np.pi * 58 * T) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.3 * T)) * env([(0, 0), (12.8, 0), (15, 0.04), (19.5, 0.09), (20.5, 0.06), (24.6, 0.1), (25, 0), (60, 0)])
dry += pan(rip, 0)
# transição para a perda do chão
place(dry, whoosh(2.2, 200, 1400, 3)[::-1] * 0.25, 18.4, 0)

# ---------- 20–30s: respiração acelerada, instabilidade, deslocamento de ar
tb = 20.3
while tb < 30.3:
    rate = 0.55 + 0.75 * sst(20, 24.6, tb) + 0.4 * sst(25, 30, tb)
    per = 1.0 / rate
    gi = 0.13 + 0.07 * sst(20, 25, tb)
    place(dry, breath(per * 0.5, True, int(tb * 100), gi), tb, 0)
    place(dry, breath(per * 0.42, False, int(tb * 100) + 1, gi * 0.9), tb + per * 0.52, 0)
    tb += per
place(dry, breath(0.45, True, 999, 0.35), TL.COLLAPSE - 0.1, 0)              # arfada
place(dry, boom(52, 26, 2.2, 4) * 0.55, TL.COLLAPSE, 0)                      # o chão cede
place(melt_bus, boom(52, 26, 2.2, 4) * 0.4, TL.COLLAPSE, 0)
slosh = lp(white(N), 420) * (0.6 + 0.4 * np.sin(2 * np.pi * 4.2 * T)) * env([(0, 0), (20.2, 0.05), (24.4, 0.12), (25.2, 0.18), (27, 0.05), (30.4, 0.06), (30.62, 0), (60, 0)])
dry += pan(slosh, 0.25 * np.sin(2 * np.pi * 0.4 * T))
metg = tv_bp(brown(N), lambda s: 220 + 60 * math.sin(2 * math.pi * 0.23 * s), 0.25) * env([(0, 0), (20.2, 0.0), (21, 0.05), (24.6, 0.09), (26, 0), (60, 0)])
dry += pan(metg, -0.4)
# queda: vento no rosto com turbulência, passagens de detritos, giro
fall_e = env([(0, 0), (24.8, 0), (25.3, 0.25), (27, 0.45), (30.4, 0.75), (30.6, 0), (60, 0)])
air = tv_bp(white(N), lambda s: 300 + 1300 * sst(25, 30.4, s), 0.9)
air = air * (0.75 + 0.25 * np.sin(2 * np.pi * (9 + 3 * np.sin(2 * np.pi * 0.5 * T)) * T)) * fall_e * 0.22
dry += pan(air, 0.5 * np.sin(2 * np.pi * 0.33 * (T - 25)))
for tw, p in ((25.9, -0.8), (26.6, 0.7), (27.3, -0.5), (28.3, 0.8), (29.2, -0.7), (29.9, 0.5)):
    w = whoosh(0.7, 400, 2200, int(tw * 10))
    place(dry, pan(w, np.linspace(p, -p, len(w))) * 0.2, tw)
lo = lp(brown(N), 90) * env([(0, 0), (24.6, 0), (25, 0.25), (30.4, 0.35), (30.62, 0), (60, 0)])
dry += pan(lo, 0)
# a cidade popular se anuncia durante a queda (cresce por um filtro que abre)
city_pre = walla(27.5, 30.6, 5, 77, 0.6) + pan(lp(pink(N), 1200) * 0.05, 0)
city_pre[:, 0] = tv_bp(city_pre[:, 0], lambda s: 300 + 900 * sst(27.5, 30.5, s), 0.9)
city_pre[:, 1] = tv_bp(city_pre[:, 1], lambda s: 300 + 900 * sst(27.5, 30.5, s), 0.9)
city_pre *= env([(0, 0), (27.6, 0), (30.4, 1.0), (30.62, 0), (60, 0)])[:, None] * 0.6
dry += city_pre
place(dry, boom(70, 40, 0.6, 9) * 0.5, 30.56, 0)  # impacto abafado

# ---------- 31.45–50s: retorno da cidade (motores, ambulantes, passos, trânsito)
city = stereo()
city += pan(lp(pink(N), 1500) * 0.06, 0.1)
city += pan(lp(brown(N), 220) * 0.07, -0.1)
city += walla(31.0, 48.0, 9, 31, 0.32, 0.9)
bus1 = diesel(10.0, 9.0, 1) * sst(0, 2.5, tl(10.0)) * sst(0, 3.0, 10.0 - tl(10.0))
place(city, pan(bus1, np.linspace(0.7, 0.2, len(bus1))), 31.0, g=0.13)          # ônibus amarelo
bus2 = diesel(9.0, 8.2, 2, 0.4)
place(city, pan(bus2 * np.linspace(0.35, 1.0, len(bus2)), 0.65), 38.6, g=0.15)  # Integra, à direita
for th, d, fr, p in ((34.2, 0.18, (392, 466), 0.5), (34.45, 0.22, (392, 466), 0.5), (41.8, 0.55, (330, 415), -0.4),
                     (44.9, 0.15, (440, 523), 0.3), (45.1, 0.2, (440, 523), 0.3)):
    place(city, horn(d, fr), th, p, 0.05)
# carrinho de água (rodas batendo nas pedras)
cart_t = tl(4.0)
cart = lp(white(len(cart_t)), 350) * 0.5 + (np.sin(2 * np.pi * 6 * cart_t) > 0.92) * lp(white(len(cart_t)), 1800)
place(city, cart * np.sin(np.pi * cart_t / 4.0) * 0.08, 35.5, 0.45)
# ambulantes
calls = [(36.3, 0.55, [240, 300, 262, 220, 200], ["a", "u", "a"], 1.3),
         (40.6, -0.75, [260, 330, 300, 250], ["a", "e", "a"], 1.2),
         (42.5, -0.65, [230, 290, 310, 270, 210], ["a", "ɛ", "a", "e"], 1.6),
         (45.6, 0.2, [280, 340, 260], ["o", "a"], 0.9)]
for i, (tc, p, cont, vw, d) in enumerate(calls):
    vc = vendor_call(500 + i, cont, vw, d)
    place(city, vc, tc, p, 0.11 if i != 2 else 0.16)
# passos na calçada popular
k = int(TL.WALK_E[0] * TL.STEP_HZ) + 1
while k / TL.STEP_HZ < TL.WALK_E[1]:
    ts = k / TL.STEP_HZ
    snd = step_street(300 + k, 0.5)
    place(city, snd, ts, -0.1 if k % 2 else 0.1)
    k += 1
tt = 31.5
while tt < 47.5:  # passos de outros pedestres
    place(city, step_street(int(tt * 77), rng.uniform(0.08, 0.2)), tt, rng.uniform(-0.9, 0.9))
    tt += rng.uniform(0.12, 0.5)
place(city, pneumatic(5), TL.BUS_DOOR, 0.5, 0.2)
# retorno abafado depois do apagão + zumbido no ouvido
city *= env([(0, 0), (31.0, 0), (31.45, 0.0), (31.6, 0.6), (33.5, 1.0), (47.4, 1.0), (47.9, 0.0), (60, 0)])[:, None]
for c in range(2):
    city[:, c] = tv_lp(city[:, c], lambda s: 250 * (16000 / 250) ** float(sst(31.45, 33.6, s)) if s > 31.0 else 16000)
place(city, np.sin(2 * np.pi * 4200 * tl(2.4)) * np.exp(-tl(2.4) / 0.8) * 0.018, 31.45, 0)
place(city, breath(0.8, True, 4242, 0.18), 31.7, 0)
place(city, breath(0.9, False, 4243, 0.15), 32.6, 0)
dry += city
st_bus += city * 0.35
place(dry, whoosh(0.5, 300, 1200, 71) * 0.12, TL.WHIP_DE[0] + 0.1, 0)
place(dry, whoosh(0.55, 500, 1800, 72) * 0.14, TL.WHIP_EF[0] + 0.05, 0.5)

# ---------- 47.6–55s: dentro do ônibus, depois a redução progressiva
inside = stereo()
eng = diesel(8.6, 9.5, 3, 0.5)
eng = lp(eng, 260)
place(inside, pan(eng, 0.05), 47.3, g=0.2)
road = lp(brown(int(8.6 * SR)), 300)
place(inside, pan(road, 0), 47.3, g=0.07)
inside += walla(47.3, 56.0, 6, 47, 0.22, 0.6)
rt = 47.6
while rt < 55.5:  # chocalhos metálicos
    t = tl(0.05)
    c = bp(white(len(t)), 2800, 6000) * np.exp(-t / 0.008)
    place(inside, c, rt, rng.uniform(-0.8, 0.8), rng.uniform(0.02, 0.06))
    rt += rng.exponential(0.18)
place(inside, boom(90, 50, 0.5, 11) * 0.3, 49.2, 0)  # buraco na via
inside *= env([(0, 0), (47.3, 0), (47.8, 1.0), (60, 1.0)])[:, None]
dry += inside
in_bus += inside * 0.6

# redução progressiva de tudo (50–55s)
fade_g = env([(0, 1), (50, 1), (55, 0.08), (55.8, 0.0), (60, 0)])
dry *= fade_g[:, None]
st_bus *= fade_g[:, None]
in_bus *= fade_g[:, None]
melt_bus *= fade_g[:, None]
for c in range(2):
    dry[:, c] = tv_lp(dry[:, c], lambda s: 18000 if s < 50 else 18000 * (600 / 18000) ** float(sst(50, 55.2, s)))
# pad mínimo e grave de consciência (sem trilha épica)
pad = (np.sin(2 * np.pi * 55 * T) + 0.5 * np.sin(2 * np.pi * 82.4 * T) + 0.25 * np.sin(2 * np.pi * 110 * T + 0.3))
pad = lp(pad, 300) * env([(0, 0), (51.5, 0), (54.0, 0.045), (55.6, 0.05), (56.2, 0.0), (60, 0)])
dry += pan(pad, 0)

# silêncio do apagão (corte seco, com micro-fades)
gate = env([(0, 1), (30.60, 1), (30.625, 0.0), (31.44, 0.0), (31.46, 1.0), (60, 1)])
for b in (dry, melt_bus, st_bus):
    b *= gate[:, None]

# ---------- 55.8–60s: identidade sonora JOVEMRARO
place(logo_bus, boom(58, 37, 2.6, 21) * 0.55, TL.LOGO_PULSE_1, 0)
shim = metal_partials(3.2, 523.25, (1.0, 2.76, 4.07, 5.4, 6.93), 22, attack=0.7, decay=1.4)
place(logo_bus, pan(shim * 0.06, 0.2 * np.sin(2 * np.pi * 0.6 * tl(3.2))), TL.LOGO_SHIMMER)
swirl = whoosh(1.6, 700, 3200, 23) * 0.08
place(logo_bus, pan(swirl, np.linspace(-0.6, 0.6, len(swirl))), TL.LOGO_SHIMMER + 0.1)
glint = hp(white(int(0.3 * SR)), 6000) * np.exp(-tl(0.3) / 0.06) * 0.06 + np.sin(2 * np.pi * 5230 * tl(0.3)) * np.exp(-tl(0.3) / 0.09) * 0.02
place(logo_bus, pan(glint, np.linspace(-0.7, 0.7, len(glint))), TL.LOGO_GLINT + 0.3)
place(logo_bus, boom(46, 31, 1.4, 24) * 0.5, TL.LOGO_PULSE_2, 0)
place(logo_bus, metal_partials(1.2, 261.6, (1.0, 2.76, 5.4), 25, attack=0.05, decay=0.5) * 0.03, TL.LOGO_PULSE_2, 0)

# ---------- reverbs e master
mix = dry.copy()
mix += reverb(st_bus, ir(0.9, 0.22, 1, 5000), 0.35)
mix += reverb(melt_bus, ir(2.2, 0.6, 2, 2500), 0.55)
mix += reverb(in_bus, ir(0.4, 0.08, 3, 4000), 0.4)
logo_wet = reverb(logo_bus, ir(3.0, 0.75, 4, 7000), 0.45)
mix += logo_bus + logo_wet
mix = hp(mix.T, 25).T
tail = env([(0, 1), (TL.SILENCE_FROM - 0.4, 1), (TL.SILENCE_FROM, 0.0), (60, 0)])
mix *= tail[:, None]
mix = np.tanh(mix * 1.4) / 1.4
peak = np.abs(mix).max()
mix = mix / peak * 10 ** (-1.0 / 20)
os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
wavfile.write(os.path.join(ROOT, 'build', 'audio.wav'), SR, (mix * 32767).astype(np.int16))
print('audio ok, pico', peak)
