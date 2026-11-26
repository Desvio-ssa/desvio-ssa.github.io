"""Controle de qualidade: folha de contato (1 quadro por cena) tirada do MP4 final,
e checagens objetivas (duração, quadros, resolução, áudio, apagão silencioso)."""
import os, subprocess, sys, json
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, 'entregas', 'SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4')
cap = cv2.VideoCapture(F)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS)
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
thumbs = []
pick = {'01_o_privilegio': 2.5, '02_a_contemplacao': 7.5, '03_o_primeiro_sinal': 12.3, '04_a_dissolucao': 18.0,
        '05_a_perda_do_chao': 22.5, '06_a_queda': 28.6, '07_a_aterrissagem': 33.0, '08_o_outro_lado': 37.8,
        '09_o_cotidiano': 42.8, '10_a_experiencia': 48.6, '11_a_consciencia': 53.5, '12_a_assinatura': 59.0}
lum = []
for name, a, b in TL.SCENES:
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(pick[name] * fps))
    ok, fr = cap.read()
    th = cv2.resize(fr, (360, 640))
    cv2.rectangle(th, (0, 0), (360, 34), (0, 0, 0), -1)
    cv2.putText(th, f"{name[3:].replace('_', ' ').upper()}  {pick[name]:.1f}s", (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 230, 230), 1, cv2.LINE_AA)
    thumbs.append(th)
rows = [np.hstack(thumbs[i:i + 6]) for i in (0, 6)]
cv2.imwrite(os.path.join(ROOT, 'entregas', 'contato_qc.jpg'), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
# brilho médio por segundo (apagão e fade)
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
for i in range(n):
    ok, fr = cap.read()
    if not ok: break
    if i % 6 == 0: lum.append((i / fps, float(fr.mean())))
blk = [t for t, l in lum if l < 2.0]
# áudio: rms no apagão e no fim
out = subprocess.run(['ffmpeg', '-v', 'error', '-i', F, '-map', '0:a', '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True).stdout
au = np.frombuffer(out, np.int16).astype(float) / 32768
def rms(a, b): s = au[int(a * 8000):int(b * 8000)]; return 20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9)
print(json.dumps({'frames': n, 'fps': fps, 'res': f'{w}x{h}', 'dur_video': n / fps, 'dur_audio': len(au) / 8000,
                  'black_spans_s': [round(min(blk), 2), round(max(blk), 2)] if blk else None,
                  'rms_db_walk_0_10': round(rms(0, 10), 1), 'rms_db_blackout_30.7_31.4': round(rms(30.7, 31.4), 1),
                  'rms_db_city_40_45': round(rms(40, 45), 1), 'rms_db_logo_56_59': round(rms(56, 59), 1),
                  'rms_db_tail_59.6_60': round(rms(59.6, 60), 1)}, indent=1))
