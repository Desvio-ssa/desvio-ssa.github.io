"""Linha do tempo compartilhada entre imagem e som (segundos)."""

STEP_HZ = 1.9  # cadência dos passos (passos por segundo)

# Cenas do roteiro (para exportar clipes individuais)
SCENES = [
    ("01_o_privilegio", 0.0, 5.0),
    ("02_a_contemplacao", 5.0, 10.0),
    ("03_o_primeiro_sinal", 10.0, 15.0),
    ("04_a_dissolucao", 15.0, 20.0),
    ("05_a_perda_do_chao", 20.0, 25.0),
    ("06_a_queda", 25.0, 30.0),
    ("07_a_aterrissagem", 30.0, 35.0),
    ("08_o_outro_lado", 35.0, 40.0),
    ("09_o_cotidiano", 40.0, 45.0),
    ("10_a_experiencia", 45.0, 50.0),
    ("11_a_consciencia", 50.0, 55.0),
    ("12_a_assinatura", 55.0, 60.0),
]

# Unidades de render (quadros inclusivos, 30 fps)
SHOTS = {
    "A": (0, 605),      # 00.0–20.2  privilégio invertido, contemplação, derretimento
    "B": (606, 917),    # 20.2–30.6  perda do chão, queda, giro de 180°, aterrissagem
    "D": (918, 1171),   # 30.6–39.05 apagão, despertar, levantar
    "E": (1172, 1420),  # 39.05–47.35 rua comercial, cotidiano, ônibus
    "F": (1421, 1673),  # 47.35–55.8 dentro do ônibus, consciência
    "L": (1674, 1799),  # 55.8–60.0 assinatura JOVEMRARO
}

# Eventos
WALK_A = (0.15, 11.6)       # caminhada tranquila (desacelera até parar)
MELT_START = 10.6
RIPPLE_START = 12.8
SPREAD = (15.0, 19.5)
MORPH_AB = (18.9, 20.2)
COLLAPSE = 24.6
ROTATE = (25.0, 28.0)
MORPH_BC = (26.0, 27.6)
FALL = (27.6, 30.45)
MORPH_CD = (29.85, 30.55)
BLINK_CLOSE = (30.40, 30.62)
BLACK = (30.62, 31.45)
BLINK_OPEN = (31.45, 32.10)
RISE = (33.4, 36.6)
WHIP_DE = (38.7, 39.5)
WALK_E = (39.5, 46.9)
BUS_DOOR = 46.85
WHIP_EF = (47.0, 47.75)
BUS = (47.6, 55.0)
FADE_SOUND = (50.0, 55.0)
FADE_BLACK = (55.0, 55.8)
LOGO_PULSE_1 = 56.0
LOGO_SHIMMER = 56.2
LOGO_GLINT = 56.9
LOGO_PULSE_2 = 58.4
SILENCE_FROM = 59.45
