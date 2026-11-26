"""Salvador pelo Avesso — JOVEMRARO
Núcleo do pipeline: câmera POV, ruído, máscaras, simulação de derretimento,
morph líquido e pós-processamento. Tudo em espaço de pixels da imagem-fonte
(941x1672) e saída 1080x1920 @ 30 fps.
"""
import math
import os

import cv2
import numpy as np

cv2.setNumThreads(1)

W, H = 1080, 1920
FPS = 30
DUR = 60.0
SW, SH = 941, 1672
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KF = os.path.join(ROOT, "keyframes")


# ----------------------------------------------------------------- utilidades
def load(name):
    im = cv2.imread(os.path.join(KF, name), cv2.IMREAD_COLOR)[:, :, ::-1]
    return np.ascontiguousarray(im.astype(np.float32) / 255.0)


def sstep(e0, e1, x):
    t = np.clip((np.asarray(x, dtype=np.float32) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def fs(e0, e1, x):
    """smoothstep escalar"""
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def lerp(a, b, t):
    return a + (b - a) * t


def keys(t, ks):
    """Interpola uma trilha de keyframes [(t, valor), ...] com easing suave."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks[:-1], ks[1:]):
        if t <= t1:
            p = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            if isinstance(v0, tuple):
                return tuple(lerp(a, b, p) for a, b in zip(v0, v1))
            return lerp(v0, v1, p)
    return ks[-1][1]


# ------------------------------------------------------------------ grades
_u, _v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
DU = _u - W / 2 + 0.5
DV = _v - H / 2 + 0.5
GX, GY = np.meshgrid(np.arange(SW, dtype=np.float32), np.arange(SH, dtype=np.float32))
S0 = SW / W


def cam_maps(cx, cy, zoom, rot_deg=0.0):
    """Pixel de saída -> coordenada na fonte. rot_deg gira a visão."""
    s = S0 / zoom
    r = math.radians(rot_deg)
    c, sn = math.cos(r), math.sin(r)
    mx = cx + s * (c * DU - sn * DV)
    my = cy + s * (sn * DU + c * DV)
    return mx.astype(np.float32), my.astype(np.float32)


def clamp_center(cx, cy, zoom):
    hx, hy = SW / (2 * zoom), SH / (2 * zoom)
    return min(max(cx, hx), SW - hx), min(max(cy, hy), SH - hy)


def cover_zoom(rot_deg):
    """Zoom mínimo para que a janela girada não saia da imagem."""
    r = math.radians(rot_deg)
    c, s = abs(math.cos(r)), abs(math.sin(r))
    return max((W * c + H * s) / W, (W * s + H * c) / H)


def remap(img, mx, my, interp=cv2.INTER_CUBIC, border=cv2.BORDER_REFLECT_101):
    return cv2.remap(img, mx, my, interp, borderMode=border)


def sample(field, mx, my, interp=cv2.INTER_LINEAR):
    return cv2.remap(field, mx, my, interp, borderMode=cv2.BORDER_REPLICATE)


# ------------------------------------------------------------------ ruído
def pnoise(h, w, sigma, seed, aniso=(1.0, 1.0)):
    """Ruído gaussiano periódico (tileável), desvio padrão 1."""
    rng = np.random.default_rng(seed)
    n = rng.standard_normal((h, w)).astype(np.float32)
    F = np.fft.rfft2(n)
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    sx, sy = sigma * aniso[0], sigma * aniso[1]
    G = np.exp(-2 * (np.pi ** 2) * ((fx * sx) ** 2 + (fy * sy) ** 2))
    out = np.fft.irfft2(F * G, s=(h, w)).astype(np.float32)
    return out / (out.std() + 1e-8)


def scroll(tex, dx, dy, gx=None, gy=None):
    if gx is None:
        gx, gy = (GX, GY) if tex.shape == GX.shape else (_u, _v)
    return cv2.remap(tex, gx + np.float32(dx), gy + np.float32(dy), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_WRAP)


# ------------------------------------------------------------------ máscaras
def poly_mask(polys, feather=8.0, shape=(SH, SW)):
    m = np.zeros(shape, np.uint8)
    for p in polys:
        cv2.fillPoly(m, [np.array(p, np.int32)], 255)
    m = m.astype(np.float32) / 255.0
    if feather > 0:
        m = cv2.GaussianBlur(m, (0, 0), feather)
    return m


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def lum(img):
    return img[..., 0] * 0.2126 + img[..., 1] * 0.7152 + img[..., 2] * 0.0722


# ------------------------------------------------------ deslocamento (dolly)
def dolly(mx, my, vp, k, amap=None):
    """Avanço da câmera num corredor urbano: r' = r / (1 - k r).
    Mapeamento inverso: r = r' / (1 + k r'). amap modula k por pixel
    (céu ~ parado, pessoas que andam junto ~ paradas)."""
    dx = mx - vp[0]
    dy = my - vp[1]
    r = np.sqrt(dx * dx + dy * dy)
    kk = k if amap is None else k * sample(amap, mx, my)
    f = 1.0 / (1.0 + kk * r)
    return vp[0] + dx * f, vp[1] + dy * f


# ------------------------------------------------- simulação de derretimento
class MeltSim:
    """Advecção semi-lagrangiana da própria imagem: a matéria escorre de verdade
    quadro a quadro, carregando um campo de 'líquido' e um campo de altura que
    vira estrias especulares (gotas, fios, viscosidade)."""

    def __init__(self, img, flow=(0.0, 1.0), seed=1, streak_sigma=5.0):
        self.I = img.copy()
        self.L = np.zeros((SH, SW), np.float32)
        self.Hn = (0.6 * pnoise(SH, SW, 2.5, seed) + 0.4 * pnoise(SH, SW, 9, seed + 1)).astype(np.float32)
        st = pnoise(SH, SW, streak_sigma, seed + 2, aniso=(1.0, 14.0))
        self.streak = np.clip(0.25 + 0.75 * np.maximum(st, 0) ** 1.3, 0, 2.2).astype(np.float32)
        self.wob = pnoise(SH, SW, 30, seed + 3)
        self.flow = flow
        self.t = 0

    def step(self, inject, speed, lateral=0.25):
        self.L = np.maximum(self.L, inject)
        act = sstep(0.03, 0.45, self.L)
        sp = speed * act * self.streak
        w = scroll(self.wob, 0, -self.t * 0.7)
        vx = self.flow[0] * sp + lateral * sp * w
        vy = self.flow[1] * sp - self.flow[0] * lateral * sp * w * 0.0
        mx = GX - vx
        my = GY - vy
        self.I = cv2.remap(self.I, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        self.L = cv2.remap(self.L, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        self.Hn = cv2.remap(self.Hn, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        self.t += 1


WARM = np.array([1.0, 0.86, 0.66], np.float32)
COOL = np.array([0.55, 0.64, 0.75], np.float32)


def liquid_shade(I, L, Hn, light=(-0.45, -0.89), metal=None, glass=None, conc=None,
                 gain=1.0, extra_h=None):
    """Shading físico-aproximado: normal a partir do campo de altura do líquido,
    especular quente do pôr do sol, refração no vidro, cromo no metal,
    empastamento no concreto."""
    Lb = cv2.GaussianBlur(L, (0, 0), 2.0)
    h = 1.6 * Lb + 0.55 * Hn * Lb
    if extra_h is not None:
        h = h + extra_h
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * 0.125
    gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * 0.125
    d = gx * light[0] + gy * light[1]
    spec = np.clip(d * 3.2, 0, 1) ** 1.6
    back = np.clip(-d * 2.0, 0, 1)
    out = I.copy()
    Ln = Lb[..., None]
    if glass is not None:
        g = (glass * Lb)[..., None]
        refr = cv2.remap(I, GX + gx * 26, GY + gy * 26, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        out = out * (1 - 0.75 * g) + refr * 0.75 * g
    if conc is not None:
        c = (conc * Lb)[..., None]
        pasty = cv2.GaussianBlur(out, (0, 0), 2.2)
        out = out * (1 - 0.8 * c) + pasty * 0.8 * c
    if metal is not None:
        m = (metal * Lb)[..., None]
        y = lum(out)
        band = 0.5 + 0.5 * np.sin(y * 7.0 + h * 5.0)
        chrome = band[..., None] * WARM[None, None] * 0.95 + (1 - band[..., None]) * COOL[None, None] * 0.35
        chrome = chrome * (0.55 + 0.6 * y[..., None])
        out = out * (1 - 0.7 * m) + chrome * 0.7 * m
    out = out * (1 - 0.22 * Ln * back[..., None])
    sp = (spec * Lb * gain)[..., None]
    out = out + sp * WARM[None, None] * 1.15
    return np.clip(out, 0, 1.2)


# ---------------------------------------------------------- morph líquido
_MN = None


def _morph_noise():
    global _MN
    if _MN is None:
        a = pnoise(H, W, 70, 901)
        b = pnoise(H, W, 18, 902)
        n = 0.75 * a + 0.25 * b
        n = (n - n.min()) / (n.max() - n.min())
        dx = pnoise(H, W, 40, 903)
        dy = pnoise(H, W, 40, 904)
        _MN = (n.astype(np.float32), dx, dy)
    return _MN


def liquid_morph(I1, I2, p, sweep=(0.0, 1.0), amp=70.0, band_gain=1.0, flow=(0.0, 1.0)):
    """Transição líquida entre dois quadros já em espaço de saída.
    Uma frente de metal líquido percorre a imagem; o quadro antigo escorre
    e o novo se condensa a partir do líquido. Sem portais, sem explosões."""
    n, ndx, ndy = _morph_noise()
    if p <= 0:
        return I1
    if p >= 1:
        return I2
    sx, sy = sweep
    grad = (DU / W * sx + DV / H * sy)
    grad = (grad - grad.min()) / (grad.max() - grad.min() + 1e-6)
    F = 0.55 * n + 0.45 * grad
    w = 0.10
    q = p * (1 + 2 * w) - w
    m = sstep(F - w, F + w, q)
    e = ease(p)
    a1 = amp * e
    a2 = amp * (1 - e)
    I1w = cv2.remap(I1, _u + ndx * a1 * 0.35 + flow[0] * a1, _v + ndy * a1 * 0.35 - flow[1] * a1,
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    I2w = cv2.remap(I2, _u - ndx * a2 * 0.35 - flow[0] * a2, _v - ndy * a2 * 0.35 + flow[1] * a2,
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    mm = m[..., None]
    out = I1w * (1 - mm) + I2w * mm
    band = 4 * m * (1 - m)
    gx = cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=5) * 0.05
    gy = cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=5) * 0.05
    refr = cv2.remap(out, _u + gx * 140, _v + gy * 140, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    b3 = band[..., None]
    out = out * (1 - 0.8 * b3) + refr * 0.8 * b3
    y = lum(out)
    chrome = (0.45 + 0.75 * np.clip(y, 0, 1))[..., None] * WARM[None, None]
    spec = np.clip((gx * -0.45 + gy * -0.89) * 6, 0, 1)[..., None]
    out = out * (1 - 0.45 * b3 * band_gain) + chrome * 0.45 * b3 * band_gain + spec * b3 * 0.9 * band_gain
    return np.clip(out, 0, 1.2)


# ------------------------------------------------------- pós-processamento
_VIG = None


def _vig():
    global _VIG
    if _VIG is None:
        r = np.sqrt((DU / (W * 0.62)) ** 2 + (DV / (H * 0.62)) ** 2)
        _VIG = np.clip(1.0 - 0.55 * np.clip(r - 0.55, 0, None) ** 1.6, 0, 1).astype(np.float32)
    return _VIG


def finish(img, fidx, warm=0.0, contrast=1.0, sat=1.0, expo=1.0, vig=1.0, grain=0.022,
           sharpen=0.35, halation=0.10):
    """Grade unificado, nitidez leve, halation, vinheta e grão de película."""
    x = np.clip(img, 0, None) * expo
    if sharpen > 0:
        bl = cv2.GaussianBlur(x, (0, 0), 1.3)
        x = x + sharpen * (x - bl)
    if halation > 0:
        hi = np.clip(lum(x) - 0.72, 0, None)
        hb = cv2.GaussianBlur(hi, (0, 0), 18)
        x = x + halation * hb[..., None] * np.array([1.0, 0.62, 0.35], np.float32)[None, None]
    if warm != 0:
        x = x * np.array([1 + 0.06 * warm, 1 + 0.01 * warm, 1 - 0.07 * warm], np.float32)[None, None]
    y = lum(x)[..., None]
    if sat != 1.0:
        x = y + (x - y) * sat
    if contrast != 1.0:
        x = 0.5 + (x - 0.5) * contrast
    if vig > 0:
        v = _vig()
        x = x * (1 - vig + vig * v)[..., None]
    if grain > 0:
        rng = np.random.default_rng(1000 + fidx)
        g = rng.standard_normal((H // 2, W // 2)).astype(np.float32)
        g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        yl = np.clip(lum(x), 0, 1)
        amt = grain * (0.6 + 0.8 * yl * (1 - yl) * 4) * 0.7
        x = x + (g * amt)[..., None]
    return np.clip(x, 0, 1)


def to_u8(img):
    return (np.clip(img, 0, 1) * 255.0 + 0.5).astype(np.uint8)
