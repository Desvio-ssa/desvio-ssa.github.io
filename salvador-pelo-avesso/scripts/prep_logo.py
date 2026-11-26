"""Extrai a assinatura oficial (última imagem anexada) sem redesenhá-la.
Remove apenas o rótulo de minutagem '00:58 – 01:00' por inpainting,
respeitando a borda da fita cromada que encosta no último '0'."""
import os, cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = cv2.imread(os.path.join(ROOT, 'keyframes', '07_storyboard_logo.png'))
y0 = 1322
crop = src[y0:1672].copy()
h, w = crop.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
edge = 28.0 - (xx - 500) * 0.45            # borda superior da fita (y em função de x)
inbox = (xx >= 414) & (xx <= 524) & (yy >= 4) & (yy <= 26)
above = yy < edge - 1.0
bright = crop.astype(np.float32).mean(axis=2) > 42
m = (inbox & above & bright).astype(np.uint8) * 255
m = cv2.dilate(m, np.ones((3, 3), np.uint8))
m[~(inbox & (yy < edge - 0.5))] = 0
clean = cv2.inpaint(crop, m, 3, cv2.INPAINT_TELEA)
cv2.imwrite(os.path.join(ROOT, 'keyframes', '08_logo_oficial_recorte.png'), clean)
print(clean.shape, int((m > 0).sum()), 'px removidos')
