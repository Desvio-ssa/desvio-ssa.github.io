"""Driver de render. Uso:
  python3 render.py SHOT                 -> build/shot_SHOT.mp4 (intermediário alta qualidade)
  python3 render.py SHOT --preview 15    -> JPEGs a cada 15 quadros em build/preview/
  python3 render.py SHOT --frames 10,200 -> JPEGs só desses quadros
"""
import argparse, os, subprocess, sys, time
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FPS, H, W, to_u8, ROOT
import timeline as TL
from scenes import SHOT_CLASSES

ap = argparse.ArgumentParser()
ap.add_argument('shot')
ap.add_argument('--preview', type=int, default=0)
ap.add_argument('--frames', type=str, default='')
ap.add_argument('--out', type=str, default=os.path.join(ROOT, 'build'))
a = ap.parse_args()
f0, f1 = TL.SHOTS[a.shot]
os.makedirs(a.out, exist_ok=True)
shot = SHOT_CLASSES[a.shot]()
want = None
if a.frames:
    want = set(int(x) for x in a.frames.split(','))
elif a.preview:
    want = set(range(f0, f1 + 1, a.preview))
proc = None
if want is None:
    path = os.path.join(a.out, f'shot_{a.shot}.mp4')
    proc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                             '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                             '-crf', '11', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
pdir = os.path.join(a.out, 'preview'); os.makedirs(pdir, exist_ok=True)
t0 = time.time()
for fi in range(f0, f1 + 1):
    t = fi / FPS
    if hasattr(shot, 'advance'):
        shot.advance(t)
    if want is not None and fi not in want:
        continue
    img = shot.post(shot.render(t), fi, t)
    u8 = to_u8(img)
    if proc:
        proc.stdin.write(u8.tobytes())
    else:
        cv2.imwrite(os.path.join(pdir, f'{a.shot}_{fi:04d}.jpg'), cv2.resize(u8, (W // 2, H // 2))[:, :, ::-1],
                    [cv2.IMWRITE_JPEG_QUALITY, 88])
    if (fi - f0) % 60 == 0:
        print(f'[{a.shot}] frame {fi} t={t:.2f}s  {time.time() - t0:.0f}s', flush=True)
if proc:
    proc.stdin.close(); proc.wait()
print(f'[{a.shot}] done in {time.time() - t0:.0f}s', flush=True)
