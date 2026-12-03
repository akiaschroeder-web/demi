"""Cut the A-pose reference off its background -> build/apose_full.png (RGBA, same frame).

The source PNG carries its own soft cut-out alpha, which follows the hair's fine
strands and the gaps between hair and neck far better than a re-segmentation.
It is used as is, except:
  * the white gloves: the matting treated white glove as white glow and left holes,
    so inside the glove boxes the alpha is closed and hole-filled;
  * edge colour: semi-transparent edge pixels still hold the background glow mixed
    in. They are un-mixed against the local background colour, so the figure keeps
    clean edges on any stage colour.
"""
import os
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = os.path.join(os.path.dirname(__file__), "..")
S = cv2.imread(os.path.join(ROOT, "source/demi_apose.png"), cv2.IMREAD_UNCHANGED)
img = S[..., :3].astype(np.float32)
a = S[..., 3].astype(np.float32) / 255

# gloves
for x0, y0, x1, y1 in ((130, 590, 330, 800), (700, 590, 900, 800)):
    sub = a[y0:y1, x0:x1] > 0.5
    sub = cv2.morphologyEx(sub.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
    sub = ndi.binary_fill_holes(sub)
    a[y0:y1, x0:x1] = np.where(sub, 1.0, a[y0:y1, x0:x1])

# drop specks that aren't attached to the figure
lbl, n = ndi.label(a > 0.05)
big = 1 + np.argmax(ndi.sum(a > 0.05, lbl, range(1, n + 1)))
a[lbl != big] = 0

# local background colour from fully transparent neighbours (growing window)
bgm = (a < 0.02).astype(np.float32)
bg = np.zeros_like(img); have = np.zeros(a.shape, bool)
for k in (7, 15, 31, 63):
    cnt = cv2.boxFilter(bgm, -1, (k, k), normalize=False)
    sm = cv2.boxFilter(img * bgm[..., None], -1, (k, k), normalize=False)
    ok = (cnt > 3) & ~have
    bg[ok] = sm[ok] / cnt[ok][:, None]
    have |= ok
# un-mix: C = a*F + (1-a)*B  ->  F = (C - (1-a)*B) / a
edge = (a > 0.02) & (a < 0.98) & have
af = np.maximum(a, 0.25)[..., None]
fg = np.clip((img - (1 - a)[..., None] * bg) / af, 0, 255)
out = img.copy()
out[edge] = fg[edge]
# fully transparent pixels keep the original colour (later tools read the glow there)
alpha = (np.clip(a, 0, 1) * 255).astype(np.uint8)
cv2.imwrite(os.path.join(ROOT, "build/apose_full.png"), np.dstack([out.astype(np.uint8), alpha]))
print("ok", int((a > 0.5).sum()))
