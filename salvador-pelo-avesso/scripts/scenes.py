"""Os seis blocos de render do filme. Cada bloco recebe o tempo global t (s)
e devolve a imagem de saída (1080x1920, float RGB) antes do acabamento."""
import math

import cv2
import numpy as np

from common import (DU, DV, FPS, GX, GY, H, SH, SW, W, _u, _v, clamp_center, cam_maps,
                    cover_zoom, dolly, ease, finish, fs, keys, lerp, liquid_morph, liquid_shade,
                    load, lum, pnoise, poly_mask, rect, remap, sample, scroll, sstep, MeltSim, WARM)
import timeline as TL

LANCZOS = cv2.INTER_LANCZOS4


# ------------------------------------------------------------ movimento POV
def handheld(t, amp, seed=0.0):
    s = seed * 1.7
    x = amp * (math.sin(1.31 * t + s) + 0.6 * math.sin(2.77 * t + 1.3 + s) + 0.3 * math.sin(6.1 * t + 2.1 + s))
    y = amp * (math.sin(1.07 * t + 0.5 + s) + 0.6 * math.sin(3.13 * t + 2.2 + s) + 0.3 * math.sin(5.3 * t + 0.7 + s))
    r = amp * 0.10 * (math.sin(0.93 * t + 1.1 + s) + 0.5 * math.sin(2.41 * t + 0.3 + s))
    return x, y, r


def walk_bob(t, v):
    ph = 2 * math.pi * TL.STEP_HZ * t
    bx = 3.2 * math.sin(ph / 2) * v
    by = -4.2 * math.cos(ph) * v
    br = 0.32 * math.sin(ph / 2) * v
    return bx, by, br


def walk_speed_A(t):
    a, b = TL.WALK_A
    return fs(0.0, 0.8, t) * (1 - fs(b - 1.3, b, t))


def walk_dist_A(t):
    # integral numérica (barata) da velocidade
    n = max(2, int(t * 20))
    ts = np.linspace(0, t, n)
    return float(np.trapezoid([walk_speed_A(x) for x in ts], ts))


def dir_blur(img, length, angle_deg):
    """Borrão direcional (chicote de câmera) para cortes invisíveis."""
    L = int(round(length))
    if L < 3:
        return img
    k = np.zeros((L, L), np.float32)
    c = (L - 1) / 2.0
    a = math.radians(angle_deg)
    for i in range(L):
        s = i - c
        x = int(round(c + s * math.cos(a)))
        y = int(round(c + s * math.sin(a)))
        k[y, x] = 1.0
    k /= k.sum()
    return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REFLECT_101)


def lids(img, o, soft=90.0):
    """Pálpebras: abertura o em [0,1]."""
    if o >= 0.999:
        return img
    if o <= 0.001:
        return np.zeros_like(img)
    ax = o * (H * 0.62) * np.sqrt(np.clip(1 - (DU / (W * 0.98)) ** 2, 0.0, 1.0))
    d = ax - np.abs(DV)
    m = sstep(-soft, soft * 0.4, d)
    return img * (m * (0.35 + 0.65 * o))[..., None]


def haze_field(seed):
    a = pnoise(SH, SW, 4.0, seed, aniso=(1.0, 2.2))
    b = pnoise(SH, SW, 4.0, seed + 1, aniso=(1.0, 2.2))
    return a, b


# =============================================================== SHOT A
VP_A = (450.0, 705.0)


def cam_B(t):
    """Câmera da cena da dissolução (fonte B na orientação nativa;
    exibida girada 180° até a queda)."""
    rot = 180.0 * (1 - ease((t - TL.ROTATE[0]) / (TL.ROTATE[1] - TL.ROTATE[0])))
    cx, cy, z, r = keys(t, [
        (18.9, (470.0, 836.0, 1.08, 0.0)),
        (20.2, (470.0, 836.0, 1.10, 0.0)),
        (21.6, (330.0, 560.0, 1.32, 3.0)),    # tenta se apoiar na parede que derrete
        (22.6, (360.0, 600.0, 1.36, 4.0)),
        (23.6, (520.0, 800.0, 1.14, -2.0)),
        (24.5, (470.0, 900.0, 1.10, 3.0)),
        (25.2, (470.0, 980.0, 1.28, -4.0)),   # o chão cede
        (26.5, (470.0, 836.0, 1.10, 0.0)),
    ])
    amp = 1.2 + 3.5 * fs(20.2, 24.5, t) + 6.0 * fs(24.4, 24.8, t) * (1 - fs(25.6, 27.0, t))
    hx, hy, hr = handheld(t * 1.6, amp, 2.0)
    return cx + hx, cy + hy, z, rot + r + hr


class ShotA:
    def __init__(self):
        self.src = load("01_privilegio_invertido.png")
        self.B = load("02_dissolucao.png")
        s = self.src
        feet = [
            [(170, 0), (432, 0), (412, 140), (398, 232), (395, 302), (316, 302), (298, 222), (238, 120)],
            [(425, 0), (672, 0), (642, 200), (608, 332), (603, 458), (498, 458), (478, 332), (452, 162)],
            [(0, 238), (112, 255), (168, 322), (172, 422), (142, 482), (70, 508), (0, 498)],
        ]
        self.body = poly_mask(feet, 5)
        r, g, b = s[..., 0], s[..., 1], s[..., 2]
        skyc = ((b > r + 0.06) & (b > 0.42)).astype(np.float32)
        skyc *= poly_mask([rect(90, 940, 640, 1672)], 0)
        self.sky = cv2.GaussianBlur(skyc, (0, 0), 6)
        fol = ((g > r * 0.95) & (g > b * 1.02) & (g > 0.12)).astype(np.float32)
        fol *= poly_mask([rect(0, 480, 430, 1560)], 0)
        self.fol = cv2.GaussianBlur(fol, (0, 0), 3)
        self.amap = np.clip(1.0 - 0.8 * self.sky - 1.0 * self.body, 0, 1).astype(np.float32)
        # materiais
        self.glass = poly_mask([rect(598, 870, 941, 1672), rect(598, 140, 941, 872)], 10)
        self.conc = poly_mask([rect(402, 700, 612, 1292)], 10)
        self.metal = poly_mask([rect(0, 498, 292, 772)], 10)
        pave = poly_mask([[(0, 0), (941, 0), (941, 140), (705, 150), (600, 560), (0, 560)]], 14)
        self.pave = np.clip(pave - self.body * 1.2, 0, 1)
        self.glass *= (1 - self.body)
        self.metal *= np.clip(1 - self.fol * 0.6, 0, 1)
        self.region = np.clip(self.glass + self.conc + self.metal + self.pave, 0, 1) * (1 - self.body)
        d = np.sqrt((GX - 790) ** 2 + (GY - 1030) ** 2) / 1100.0
        self.O = (d + 0.10 * pnoise(SH, SW, 40, 77) + 0.38 * self.pave).astype(np.float32)
        self.speedmap = (1.0 * self.glass + 1.35 * self.metal + 0.55 * self.conc + 0.10 * self.pave).astype(np.float32)
        self.sim = MeltSim(s, flow=(0.0, -1.0), seed=11, streak_sigma=4.0)
        self.fol_n = pnoise(SH, SW, 10, 5)
        self.ripple_r = np.sqrt((GX - 450) ** 2 + (GY - 300) ** 2) + 1e-3
        self.ripple_rn = (self.ripple_r + 22.0 * pnoise(SH, SW, 26, 78)).astype(np.float32)
        self.shaded = s
        self.Bstatic = self.B

    # progresso do derretimento
    def thr(self, t):
        if t < TL.MELT_START:
            return -0.1
        if t < 15.0:
            return lerp(-0.02, 0.12, ((t - TL.MELT_START) / (15.0 - TL.MELT_START)) ** 1.4)
        return lerp(0.12, 1.2, min((t - 15.0) / 4.6, 1.0) ** 1.35)

    def base_speed(self, t):
        if t < 15.0:
            return 0.55 + 0.5 * fs(TL.MELT_START, 15.0, t)
        return 1.05 + 2.6 * fs(15.0, 19.0, t)

    def ripple_amp(self, t):
        return 1.5 * fs(TL.RIPPLE_START, 15.0, t) + 3.6 * fs(15.0, 19.5, t)

    def advance(self, t):
        if t >= TL.MELT_START:
            inj = np.clip((self.thr(t) - self.O) / 0.06, 0, 1) * self.region
            self.sim.step(inj.astype(np.float32), (self.speedmap * self.base_speed(t)).astype(np.float32))
            hR, ph = self._ripple(t)
            self.shaded = liquid_shade(self.sim.I, self.sim.L, self.sim.Hn, light=(-0.3, 0.95),
                                       metal=self.metal, glass=self.glass, conc=self.conc, gain=1.0)
            if hR is not None:
                gx = cv2.Sobel(hR, cv2.CV_32F, 1, 0, ksize=3) * 0.125
                gy = cv2.Sobel(hR, cv2.CV_32F, 0, 1, ksize=3) * 0.125
                sp = np.clip((gx * -0.3 + gy * 0.95) * 0.8, 0, 1) ** 1.6
                self.shaded = self.shaded + (sp * self.pave)[..., None] * WARM[None, None] * 0.35
        else:
            self.shaded = self.src

    def _ripple(self, t):
        a = self.ripple_amp(t)
        if a <= 0.01:
            return None, None
        r = self.ripple_rn
        ph = 2 * math.pi * (r - 75.0 * (t - TL.RIPPLE_START)) / 58.0
        env = np.exp(-self.ripple_r / 650.0) * self.pave
        return (np.sin(ph) * a * env).astype(np.float32), ph

    def camera(self, t):
        cx, cy, z, r = keys(t, [
            (0.0, (470.0, 836.0, 1.12, 0.0)),
            (5.2, (470.0, 836.0, 1.12, 0.0)),
            (7.2, (610.0, 930.0, 1.28, -1.6)),   # contempla edifícios e portaria
            (8.6, (600.0, 900.0, 1.27, -1.2)),
            (9.8, (520.0, 860.0, 1.18, -0.4)),
            (10.6, (530.0, 880.0, 1.2, -0.3)),
            (11.8, (640.0, 1010.0, 1.46, -1.0)),  # primeiro sinal na fachada
            (12.7, (630.0, 1010.0, 1.5, -0.8)),
            (13.7, (470.0, 560.0, 1.5, 0.6)),     # olha para os próprios pés
            (14.9, (470.0, 560.0, 1.53, 0.4)),
            (15.9, (470.0, 836.0, 1.08, 0.0)),
            (16.9, (390.0, 760.0, 1.18, 1.4)),
            (17.9, (560.0, 900.0, 1.15, -1.2)),
            (18.9, (470.0, 836.0, 1.08, 0.0)),
        ])
        v = walk_speed_A(t)
        bx, by, br = walk_bob(t, v)
        amp = 0.9 + 0.5 * fs(10.0, 15.0, t) + 2.3 * fs(15.0, 19.5, t)
        hx, hy, hr = handheld(t, amp, 0.0)
        return cx + bx + hx, cy + by + hy, z, r + br + hr

    def view(self, t, src_override=None):
        cx, cy, z, r = self.camera(t)
        cx, cy = clamp_center(cx, cy, z)
        mx, my = cam_maps(cx, cy, z, r)
        k = 1.1e-5 * walk_dist_A(t)
        mx, my = dolly(mx, my, VP_A, k, self.amap)
        # vegetação balança, céu respira
        w = scroll(self.fol_n, 0, t * 9.0) * 1.6 * self.fol
        dx = sample(w, mx, my) + sample(self.sky, mx, my) * 2.5 * math.sin(0.3 * t)
        dy = sample(w, mx, my) * 0.5
        hR, _ = self._ripple(t)
        if hR is not None:
            rx = (GX - 450) / self.ripple_r * hR
            ry = (GY - 300) / self.ripple_r * hR
            dx = dx + sample(rx, mx, my)
            dy = dy + sample(ry, mx, my)
        img = self.shaded if src_override is None else src_override
        return remap(img, mx + dx, my + dy, LANCZOS)

    def view_B(self, t):
        cx, cy, z, r = cam_B(t)
        z = max(z, cover_zoom(r) * 1.01)
        mx, my = cam_maps(*_clamp_rot(cx, cy, z, r), z, r)
        return remap(self.Bstatic, mx, my, LANCZOS)

    def render(self, t):
        img = self.view(t)
        a, b = TL.MORPH_AB
        if t >= a:
            p = (t - a) / (b - a)
            img = liquid_morph(img, self.view_B(t), p, sweep=(0.0, 1.0), amp=90, flow=(0.0, -1.0))
        return img

    def post(self, img, fidx, t):
        return finish(img, fidx, warm=lerp(-0.2, 0.25, fs(15, 20, t)), contrast=1.04, sat=1.0)


def _clamp_rot(cx, cy, z, r):
    rr = abs(((r + 180) % 360) - 180)
    if rr < 0.5 or abs(rr - 180) < 0.5:
        return clamp_center(cx, cy, z)
    # durante o giro, mantém o centro perto do meio da imagem
    return lerp(cx, SW / 2, 0.85), lerp(cy, SH / 2, 0.85)


# =============================================================== SHOT B
VP_C = (420.0, 1120.0)


class ShotB:
    def __init__(self):
        self.B = load("02_dissolucao.png")
        self.C = load("03_queda.png")
        self.D = load("04_aterrissagem.png")
        hands_B = [
            [(0, 800), (100, 640), (200, 600), (300, 612), (402, 690), (404, 764), (300, 804), (212, 862),
             (132, 952), (92, 1242), (0, 1252)],
            [(650, 880), (760, 858), (862, 900), (941, 958), (941, 1205), (860, 1185), (780, 1102), (700, 1012), (640, 950)],
            [(0, 1120), (941, 1120), (941, 1672), (0, 1672)],
            [(420, 1008), (572, 1008), (582, 1262), (420, 1262)],
        ]
        self.bodyB = poly_mask(hands_B, 6)
        self.bldB = poly_mask([rect(250, 0, 941, 525), [(0, 0), (272, 0), (302, 700), (0, 722)]], 10) * (1 - self.bodyB)
        self.carB = poly_mask([rect(590, 368, 941, 732)], 10) * (1 - self.bodyB)
        self.streetB = poly_mask([rect(0, 690, 941, 1122)], 14) * (1 - self.bodyB)
        self.simB = MeltSim(self.B, flow=(0.0, 1.0), seed=21, streak_sigma=4.5)
        self.ripB = np.sqrt((GX - 490) ** 2 + (GY - 1000) ** 2) + 1e-3
        self.shB = self.B

        hands_C = [
            [(0, 600), (120, 585), (260, 600), (382, 700), (382, 780), (300, 830), (150, 875), (0, 880)],
            [(585, 990), (700, 905), (820, 900), (941, 1000), (941, 1210), (820, 1150), (700, 1080), (600, 1050)],
            [(0, 1030), (180, 1000), (330, 1080), (520, 1250), (520, 1672), (0, 1672)],
        ]
        self.bodyC = poly_mask(hands_C, 6)
        self.meltC = poly_mask([[(0, 0), (941, 0), (941, 540), (600, 600), (0, 640)],
                                [(0, 0), (250, 0), (252, 1000), (0, 960)]], 14) * (1 - self.bodyC)
        self.simC = MeltSim(self.C, flow=(0.0, 1.0), seed=31, streak_sigma=5.0)
        self.shC = self.C
        a = np.clip((GY - 620) / 380.0, -1, 1)
        self.amapC = np.clip(np.where(a > 0, a, 0.35 * a) * (1 - self.bodyC), -0.4, 1).astype(np.float32)
        self.amapD = np.ones((SH, SW), np.float32)

    def advance(self, t):
        if t < TL.MORPH_BC[1] + 0.1:
            col = fs(TL.COLLAPSE - 0.3, TL.COLLAPSE + 0.6, t)
            ramp = fs(20.2, 21.8, t)
            inj = np.clip((self.bldB + self.carB * 0.9) * ramp + self.streetB * (0.2 + 0.8 * fs(20.2, 24.0, t)), 0, 1)
            spd = (self.bldB * (0.45 + 1.1 * col) + self.carB * (0.35 + 1.0 * col) + self.streetB * (0.12 + 2.4 * col))
            self.simB.step(inj.astype(np.float32), spd.astype(np.float32), lateral=0.10)
            a = 2.0 + 6.0 * fs(22.0, 24.6, t)
            ph = 2 * math.pi * (self.ripB - 95.0 * (t - 20.0)) / 64.0
            hR = (np.sin(ph) * a * np.exp(-self.ripB / 700.0) * self.streetB).astype(np.float32)
            self.shB = liquid_shade(self.simB.I, self.simB.L, self.simB.Hn * 0.4, light=(-0.35, -0.94),
                                    metal=self.carB * 0.5, glass=self.bldB * 0.35, conc=self.bldB * 0.2,
                                    gain=0.5, extra_h=hR * 0.05)
            self.hRB = hR
        if t >= TL.MORPH_BC[0]:
            spd = 0.45 + 0.85 * fs(TL.MORPH_BC[0], TL.FALL[1], t)
            inj = self.meltC * fs(TL.MORPH_BC[0], TL.MORPH_BC[0] + 1.2, t)
            self.simC.step(inj.astype(np.float32), (self.meltC * spd).astype(np.float32), lateral=0.10)
            self.shC = liquid_shade(self.simC.I, self.simC.L, self.simC.Hn * 0.4, light=(-0.4, -0.9),
                                    metal=self.meltC * 0.35, glass=self.meltC * 0.3, gain=0.55)

    def view_B(self, t, cam=None):
        cx, cy, z, r = cam if cam is not None else cam_B(t)
        z = max(z, cover_zoom(r) * 1.01)
        cx, cy = _clamp_rot(cx, cy, z, r)
        mx, my = cam_maps(cx, cy, z, r)
        hR = getattr(self, "hRB", None)
        if hR is not None and t < TL.MORPH_BC[1]:
            rx = (GX - 490) / self.ripB * hR
            ry = (GY - 1000) / self.ripB * hR
            mx = mx + sample(rx, mx, my)
            my = my + sample(ry, mx, my)
        return remap(self.shB, mx, my, LANCZOS)

    def cam_C(self, t):
        rot = 180.0 * (1 - ease((t - TL.ROTATE[0]) / (TL.ROTATE[1] - TL.ROTATE[0])))
        amp = 3.0 + 5.0 * fs(27.6, 30.4, t)
        hx, hy, hr = handheld(t * 2.2, amp, 4.0)
        wob = 2.5 * math.sin(2 * math.pi * 0.6 * t) * fs(27.4, 28.5, t)
        z = 1.06 + 0.05 * fs(27.6, 30.4, t)
        return 470.0 + hx, 836.0 + hy, z, rot + wob + hr * 1.5

    def kC(self, t):
        p = fs(27.4, 30.55, t)
        return 3.6e-4 * p * p

    def view_C(self, t):
        cx, cy, z, r = self.cam_C(t)
        z = max(z, cover_zoom(r) * 1.01)
        cx, cy = _clamp_rot(cx, cy, z, r)
        mx, my = cam_maps(cx, cy, z, r)
        mx, my = dolly(mx, my, VP_C, self.kC(t), self.amapC)
        return remap(self.shC, mx, my, LANCZOS)

    def view_D(self, t):
        hx, hy, hr = handheld(t * 2.2, 4.0, 6.0)
        mx, my = cam_maps(470 + hx, 836 + hy, 1.0 + 0.0, hr)
        k = 2.8e-4 * (1 - fs(TL.MORPH_CD[0], TL.MORPH_CD[1] + 0.05, t))
        mx, my = dolly(mx, my, (450.0, 470.0), k)
        return remap(self.D, mx, my, LANCZOS)

    def frame(self, t):
        if t < TL.MORPH_BC[0]:
            return self.view_B(t)
        if t < TL.MORPH_BC[1]:
            p = (t - TL.MORPH_BC[0]) / (TL.MORPH_BC[1] - TL.MORPH_BC[0])
            return liquid_morph(self.view_B(t), self.view_C(t), p, sweep=(0.0, 1.0), amp=80, flow=(0.0, 1.0),
                                band_gain=0.7)
        if t < TL.MORPH_CD[0]:
            return self.view_C(t)
        p = (t - TL.MORPH_CD[0]) / (TL.MORPH_CD[1] - TL.MORPH_CD[0])
        return liquid_morph(self.view_C(t), self.view_D(t), p, sweep=(0.0, -1.0), amp=100, flow=(0.0, 1.0),
                            band_gain=0.9)

    def render(self, t):
        # borrão de movimento por subquadros no giro e na queda
        rot_v = fs(TL.ROTATE[0], TL.ROTATE[0] + 0.4, t) * (1 - fs(TL.ROTATE[1] - 0.3, TL.ROTATE[1], t))
        fall_v = fs(TL.FALL[0] + 1.0, TL.FALL[1], t)
        n = 1
        if rot_v > 0.05 or fall_v > 0.05:
            n = 5
        if n == 1:
            img = self.frame(t)
        else:
            sh = 0.5 / FPS
            acc = None
            for i in range(n):
                ti = t + (i / (n - 1) - 0.5) * sh
                f = self.frame(ti)
                acc = f if acc is None else acc + f
            img = acc / n
        a, b = TL.BLINK_CLOSE
        if t >= a:
            img = lids(img, 1 - fs(a, b, t))
        return img

    def post(self, img, fidx, t):
        return finish(img, fidx, warm=0.25 + 0.25 * fs(28, 30.5, t), contrast=1.05, sat=1.0)


# =============================================================== SHOT D
VP_D = (450.0, 462.0)


class ShotD:
    def __init__(self):
        self.D = load("04_aterrissagem.png")
        self.E = load("05_outro_lado.png")
        self.people = poly_mask([
            [(225, 280), (300, 268), (332, 350), (322, 520), (312, 662), (250, 662), (235, 520), (220, 380)],
            [(520, 300), (640, 280), (780, 320), (792, 702), (640, 712), (520, 692), (510, 450)],
        ], 10)
        self.worker = poly_mask([[(520, 300), (640, 280), (780, 320), (792, 702), (640, 712), (520, 692), (510, 450)]], 10)
        self.woman = poly_mask([[(225, 280), (300, 268), (332, 350), (322, 520), (312, 662), (250, 662), (235, 520), (220, 380)]], 10)
        self.hands = poly_mask([[(0, 1000), (340, 1010), (340, 1300), (0, 1320)],
                                [(520, 1060), (860, 1060), (941, 1300), (941, 1672), (430, 1672), (430, 1300)]], 10)
        self.bus = poly_mask([rect(565, 0, 941, 655)], 8) * (1 - self.worker)
        self.amap = np.clip(1.0 - 0.85 * self.people - self.hands, 0, 1).astype(np.float32)
        self.haze = poly_mask([rect(0, 330, 941, 760)], 40)
        self.puddle = poly_mask([[(480, 790), (700, 760), (941, 800), (941, 1100), (700, 1080), (520, 900)]], 12)
        self.hz = haze_field(41)
        self.pn = pnoise(SH, SW, 3.5, 44)

    def camera(self, t):
        breath = 0.012 * math.sin(2 * math.pi * 0.42 * (t - 31.4)) * (1 - fs(33.4, 34.5, t))
        cx, cy, z, r = keys(t, [
            (31.4, (470.0, 836.0, 1.0, 1.5)),
            (33.4, (470.0, 840.0, 1.02, 1.0)),
            (36.6, (470.0, 500.0, 1.68, 0.0)),    # levanta, recupera a altura dos olhos
            (37.6, (520.0, 500.0, 1.68, -0.6)),
            (38.7, (570.0, 505.0, 1.68, -0.3)),
            (39.05, (540.0, 820.0, 1.50, 0.5)),   # olha para o chão (corte invisível)
        ])
        amp = 1.6 + 1.2 * fs(33.4, 34.6, t) * (1 - fs(35.8, 36.6, t))
        hx, hy, hr = handheld(t, amp, 8.0)
        return cx + hx, cy + hy, z + breath, r + hr

    def view(self, t):
        cx, cy, z, r = self.camera(t)
        cx, cy = clamp_center(cx, cy, z)
        mx, my = cam_maps(cx, cy, z, r)
        k = 6e-5 * fs(36.4, 39.0, t)
        mx, my = dolly(mx, my, VP_D, k, self.amap)
        # pessoas vivas: passos e deslocamento
        tt = t - 31.4
        wx = (-1.4 * tt) * self.worker + (0.25 * tt) * self.woman
        wy = (0.9 * math.sin(2 * math.pi * 1.7 * t)) * self.worker + (1.6 * math.sin(2 * math.pi * 1.9 * t + 1.0) - 0.6 * tt) * self.woman
        bv = 0.7 * math.sin(2 * math.pi * 8.0 * t) * self.bus
        h1 = scroll(self.hz[0], 0, t * 45.0) * 1.3 * self.haze
        h2 = scroll(self.hz[1], 0, t * 45.0) * 1.0 * self.haze
        p1 = scroll(self.pn, t * 16, t * 6) * 1.4 * self.puddle
        dx = sample(wx.astype(np.float32) + h1 + p1, mx, my)
        dy = sample(wy.astype(np.float32) + h2 + bv + p1, mx, my)
        src = self.D
        spark = np.clip(scroll(self.pn, -t * 11, t * 4) - 1.9, 0, None) * self.puddle * 0.35
        src = src + spark[..., None] * WARM[None, None]
        return remap(src, mx - dx, my - dy, LANCZOS)

    def render(self, t):
        if t < TL.BLINK_OPEN[0]:
            return np.zeros((H, W, 3), np.float32)
        img = self.view(t)
        # despertar: pálpebras, desfoque, superexposição e visão dupla
        o0, o1 = TL.BLINK_OPEN
        if t < o1 + 0.9:
            p = (t - o0) / (o1 - o0)
            o = 0.0 if p <= 0 else (0.5 * fs(0, 0.35, p) - 0.18 * fs(0.35, 0.55, p) + 0.68 * fs(0.55, 1.0, p))
            sig = 16.0 * (1 - fs(o0, o1 + 0.8, t))
            if sig > 0.4:
                img = cv2.GaussianBlur(img, (0, 0), sig)
            gh = 14.0 * (1 - fs(o0, o1 + 0.7, t))
            if gh > 0.5:
                sh = cv2.remap(img, _u + gh, _v + gh * 0.3, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                img = img * 0.6 + sh * 0.4
            img = img * (1.0 + 0.35 * (1 - fs(o0, o1 + 0.9, t)))
            img = lids(img, min(max(o, 0.0), 1.0) if t < o1 else 1.0)
        # levantar: borrão vertical
        rv = fs(33.6, 34.3, t) * (1 - fs(35.6, 36.6, t))
        if rv > 0.05:
            img = dir_blur(img, 2 + 16 * rv, 90)
        # chicote para baixo antes do corte
        wv = fs(TL.WHIP_DE[0], 39.05, t)
        if wv > 0.02:
            img = dir_blur(img, 3 + 150 * wv ** 1.5, 90)
        return img

    def post(self, img, fidx, t):
        return finish(img, fidx, warm=0.5, contrast=1.06, sat=1.03)


# =============================================================== SHOT E
VP_E = (470.0, 560.0)


class ShotE:
    def __init__(self):
        self.E = load("05_outro_lado.png")
        bp = [(170, 470), (260, 440), (350, 470), (372, 620), (362, 800), (332, 1000), (312, 1112), (240, 1112),
              (200, 900), (150, 700), (160, 560)]
        wo = [(370, 500), (420, 480), (475, 510), (492, 640), (472, 800), (452, 902), (400, 902), (385, 760), (370, 620)]
        on = [(555, 510), (620, 498), (662, 560), (668, 700), (642, 812), (600, 812), (570, 760), (550, 640)]
        self.bp = poly_mask([bp], 9)
        self.wo = poly_mask([wo], 7)
        self.on = poly_mask([on], 7)
        self.handshoe = poly_mask([[(0, 1120), (420, 1110), (420, 1470), (0, 1480)], rect(300, 1390, 440, 1672)], 10)
        self.bus = poly_mask([rect(662, 150, 941, 930)], 8)
        a = 1.0 - 0.9 * self.bp - 0.9 * self.wo + 1.2 * self.on - self.handshoe
        self.amap = np.clip(a, 0, 2.2).astype(np.float32)
        self.haze = poly_mask([rect(0, 380, 941, 720)], 40)
        self.puddle = poly_mask([[(600, 1170), (700, 1160), (770, 1250), (760, 1400), (650, 1390), (600, 1300)]], 10)
        self.hz = haze_field(51)
        self.pn = pnoise(SH, SW, 3.5, 54)
        r2 = (GX - 870) ** 2 + (GY - 140) ** 2
        self.sun = np.exp(-r2 / (2 * 95.0 ** 2)).astype(np.float32)

    def walk_v(self, t):
        a, b = TL.WALK_E
        return fs(a - 0.4, a + 0.5, t) * (1 - fs(b - 0.6, b, t))

    def dist(self, t):
        a = TL.WALK_E[0] - 0.4
        n = max(2, int((t - a) * 20))
        if t <= a:
            return 0.0
        ts = np.linspace(a, t, n)
        return float(np.trapezoid([self.walk_v(x) for x in ts], ts))

    def camera(self, t):
        cx, cy, z, r = keys(t, [
            (39.05, (470.0, 1150.0, 1.25, 0.6)),
            (39.55, (470.0, 836.0, 1.10, 0.0)),
            (41.4, (470.0, 836.0, 1.10, 0.0)),
            (42.4, (340.0, 800.0, 1.30, 1.5)),     # vendedora de acarajé
            (43.6, (345.0, 790.0, 1.32, 1.2)),
            (44.6, (480.0, 820.0, 1.12, 0.0)),
            (45.6, (600.0, 780.0, 1.30, -1.4)),    # o ônibus lotado
            (46.6, (640.0, 720.0, 1.60, -1.0)),    # aproxima da porta
            (47.35, (700.0, 700.0, 1.85, -7.0)),   # entra (chicote)
        ])
        v = self.walk_v(t)
        bx, by, br = walk_bob(t, v)
        hx, hy, hr = handheld(t, 1.3, 10.0)
        return cx + bx + hx, cy + by + hy, z, r + br + hr

    def view(self, t):
        cx, cy, z, r = self.camera(t)
        cx, cy = clamp_center(cx, cy, z)
        mx, my = cam_maps(cx, cy, z, r)
        k = 1.05e-5 * self.dist(t) + 1.2e-4 * fs(46.2, 47.35, t)
        mx, my = dolly(mx, my, VP_E if t < 46.2 else (lerp(470, 745, fs(46.2, 46.9, t)), lerp(560, 700, fs(46.2, 46.9, t))), k, self.amap)
        ph = 2 * math.pi * t
        wy = (2.6 * math.sin(ph * 1.8 + 1.0)) * self.bp + (2.0 * math.sin(ph * 1.95 + 2.2)) * self.wo + (2.2 * math.sin(ph * 2.05)) * self.on
        wx = (0.9 * math.sin(ph * 0.9 + 1.0)) * self.bp + (0.8 * math.sin(ph * 0.97 + 2.2)) * self.wo
        bv = 0.6 * math.sin(2 * math.pi * 9.0 * t) * self.bus
        h1 = scroll(self.hz[0], 0, t * 45.0) * 1.3 * self.haze
        h2 = scroll(self.hz[1], 0, t * 45.0) * 1.0 * self.haze
        p1 = scroll(self.pn, t * 16, t * 6) * 1.3 * self.puddle
        dx = sample((wx + h1 + p1).astype(np.float32), mx, my)
        dy = sample((wy + h2 + bv + p1).astype(np.float32), mx, my)
        glow = self.sun * (0.07 + 0.025 * math.sin(2 * math.pi * 0.7 * t))
        spark = np.clip(scroll(self.pn, -t * 11, t * 4) - 1.9, 0, None) * self.puddle * 0.35
        src = self.E + (glow + spark)[..., None] * WARM[None, None]
        return remap(src, mx - dx, my - dy, LANCZOS)

    def render(self, t):
        img = self.view(t)
        # entrada vinda do chicote vertical
        v = 1 - fs(39.05, 39.5, t)
        if v > 0.02:
            img = dir_blur(img, 3 + 150 * v ** 1.5, 90)
        w = fs(TL.WHIP_EF[0], 47.35, t)
        if w > 0.02:
            img = dir_blur(img, 3 + 170 * w ** 1.6, 0)
        return img

    def post(self, img, fidx, t):
        return finish(img, fidx, warm=0.5, contrast=1.06, sat=1.03)


# =============================================================== SHOT F
class ShotF:
    def __init__(self):
        F = load("06_onibus_consciencia.png")
        # remove a palavra impressa na base (não faz parte da cena)
        kill = poly_mask([rect(0, 1430, 941, 1560)], 12)
        F = F * (1 - kill[..., None])
        self.F = F
        self.win = poly_mask([rect(642, 245, 941, 775), rect(482, 380, 640, 660), rect(420, 430, 482, 640)], 6)
        self.street = poly_mask([rect(642, 610, 941, 775), rect(482, 560, 640, 660)], 6)
        self.tree = poly_mask([rect(800, 245, 941, 610)], 8) * self.win
        y = lum(F)
        self.lit = (sstep(0.28, 0.7, y) * (1 - self.win)).astype(np.float32)
        self.dapple = pnoise(SH, SW, 22, 61, aniso=(3.0, 1.0))
        self.tn = pnoise(SH, SW, 8, 62)
        y0, y1, x0, x1 = 612, 776, 642, 941
        self.band_box = (y0, y1, x0, x1)
        band = F[y0:y1, x0:x1]
        tile = np.concatenate([band, band[:, ::-1]], axis=1)
        tp = np.concatenate([tile[:, -40:], tile, tile[:, :40]], axis=1)
        self.tile = cv2.filter2D(tp, -1, np.ones((1, 41), np.float32) / 41.0)[:, 40:-40]
        self.bw = x1 - x0
        self.bandm = self.street[y0:y1, x0:x1]

    def camera(self, t):
        cx, cy, z, r = keys(t, [
            (47.35, (300.0, 700.0, 1.30, 6.0)),
            (47.95, (380.0, 720.0, 1.15, 0.0)),
            (49.8, (400.0, 720.0, 1.18, 0.0)),
            (52.0, (700.0, 520.0, 1.85, -1.0)),    # olha pela janela
            (55.8, (730.0, 495.0, 2.06, -0.5)),
        ])
        sway_r = 0.55 * math.sin(2 * math.pi * 0.33 * t) + 0.22 * math.sin(2 * math.pi * 0.87 * t + 1)
        sway_x = 4.0 * math.sin(2 * math.pi * 0.33 * t + 0.4)
        vib = 0.9 * math.sin(2 * math.pi * 7.3 * t) + 0.5 * math.sin(2 * math.pi * 11.1 * t)
        bump = 9.0 * math.exp(-max(t - 49.2, 0) * 5.0) * math.sin(max(t - 49.2, 0) * 18) if t > 49.2 else 0.0
        hx, hy, hr = handheld(t, 1.0, 12.0)
        return cx + sway_x + hx, cy + vib + bump + hy, z, r + sway_r + hr

    def view(self, t):
        cx, cy, z, r = self.camera(t)
        cx, cy = clamp_center(cx, cy, z)
        mx, my = cam_maps(cx, cy, z, r)
        # paisagem passando lá fora: rua com borrão de movimento, árvore balançando
        src = self.F.copy()
        off = int(t * 240.0) % self.tile.shape[1]
        band = np.roll(self.tile, -off, axis=1)[:, :self.bw]
        y0, y1, x0, x1 = self.band_box
        m = self.bandm[..., None]
        src[y0:y1, x0:x1] = src[y0:y1, x0:x1] * (1 - 0.7 * m) + band * 0.7 * m
        tw = scroll(self.tn, t * 6, 0) * 2.0 * self.tree
        dx = sample(tw, mx, my)
        # luz do sol filtrada pelas árvores varrendo o interior
        dp = scroll(self.dapple, -t * 260.0, 0)
        light = 1.0 + 0.13 * np.tanh(dp * 1.4) * self.lit
        src = src * light[..., None]
        return remap(src, mx - dx, my, LANCZOS)

    def render(self, t):
        img = self.view(t)
        w = 1 - fs(47.35, TL.WHIP_EF[1], t)
        if w > 0.02:
            img = dir_blur(img, 3 + 170 * w ** 1.6, 0)
        a, b = TL.FADE_BLACK
        if t > a:
            img = img * (1 - fs(a, b, t))
        return img

    def post(self, img, fidx, t):
        return finish(img, fidx, warm=0.5, contrast=1.06, sat=lerp(1.03, 0.9, fs(50, 55, t)))


# =============================================================== SHOT L
class ShotL:
    """Assinatura: usa a imagem oficial da logo, sem redesenhar.
    Animação apenas por luz, revelação e escala uniforme (não deforma letras)."""

    def __init__(self):
        lg = load("08_logo_oficial_recorte.png")   # 941x350
        lg = np.clip((lg - 0.035) / 0.965, 0, 1)    # fundo do recorte -> preto puro
        sc = 1.75
        lw, lh = int(round(lg.shape[1] * sc)), int(round(lg.shape[0] * sc))
        lg = cv2.resize(lg, (lw, lh), interpolation=cv2.INTER_LANCZOS4)
        yy = np.arange(lh, dtype=np.float32)[:, None]
        fe = np.clip(yy / 90.0, 0, 1) * np.clip((lh - 1 - yy) / 140.0, 0, 1)
        lg = lg * fe[..., None]
        self.y0 = (H - lh) // 2 + 20
        xo = (lw - W) // 2
        canvas = np.zeros((H, W, 3), np.float32)
        canvas[self.y0:self.y0 + lh] = lg[:, xo:xo + W]
        self.canvas = canvas
        # máscara das letras (protegidas) em coordenadas da tela
        lx0, ly0, lx1, ly1 = 232 * sc - xo, 122 * sc + self.y0, 730 * sc - xo, 216 * sc + self.y0
        m = np.zeros((H, W), np.float32)
        m[int(ly0):int(ly1), int(lx0):int(lx1)] = 1
        self.letters = cv2.GaussianBlur(m, (0, 0), 10)
        y = lum(canvas)
        self.ribbon = (sstep(0.06, 0.25, y) * (1 - np.clip(self.letters * 1.3, 0, 1))).astype(np.float32)
        self.ribbon = cv2.GaussianBlur(self.ribbon, (0, 0), 6)
        self.n1 = pnoise(H, W, 60, 81)
        self.n2 = pnoise(H, W, 60, 82)
        self.rn = pnoise(H, W, 50, 83)
        self.rr = np.sqrt(DU ** 2 + (DV + 0) ** 2)

    def render(self, t):
        if t < TL.LOGO_PULSE_1:
            return np.zeros((H, W, 3), np.float32)
        tt = t - TL.LOGO_PULSE_1
        # escala uniforme, sem distorção das letras
        s = 0.93 + 0.07 * ease(tt / 2.2) + 0.012 * fs(2.2, 4.0, tt)
        # a fita (só a fita) ondula organicamente; letras intactas
        amp = 5.0 * (1 - 0.6 * fs(1.8, 2.6, tt))
        fx = scroll(self.n1, tt * 14, tt * 6, _u, _v) * amp * self.ribbon
        fy = scroll(self.n2, -tt * 10, tt * 9, _u, _v) * amp * self.ribbon
        mx = W / 2 + DU / s - fx
        my = H / 2 + DV / s - fy
        img = cv2.remap(self.canvas, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LANCZOS4,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        # emerge da escuridão: revelação orgânica a partir do centro
        R = 1150 * ease(tt / 1.7)
        rev = sstep(-160, 40, R - self.rr + self.rn * 70)
        expo = 0.15 + 0.85 * fs(0.0, 1.5, tt)
        img = img * (rev * expo)[..., None]
        # brilhos especulares percorrendo o cromo
        y = np.clip(lum(img), 0, 1)
        for t0, dur, gain in ((TL.LOGO_GLINT, 0.9, 0.9), (TL.LOGO_PULSE_2, 0.8, 0.55)):
            if t0 <= t <= t0 + dur:
                pos = lerp(-300, W + 300, (t - t0) / dur)
                band = np.exp(-(((_u - pos) + 0.45 * (_v - H / 2)) / 55.0) ** 2)
                img = img + (band * y ** 1.4 * gain)[..., None] * np.array([1.0, 0.93, 0.82], np.float32)[None, None]
        pulse = 1.0 + 0.07 * math.exp(-max(t - TL.LOGO_PULSE_2, 0) * 5.0) * (t >= TL.LOGO_PULSE_2)
        return img * pulse

    def post(self, img, fidx, t):
        return finish(img, fidx, warm=0.0, contrast=1.02, sat=1.0, vig=0.5, grain=0.010, sharpen=0.25,
                      halation=0.14)


SHOT_CLASSES = {"A": ShotA, "B": ShotB, "D": ShotD, "E": ShotE, "F": ShotF, "L": ShotL}
