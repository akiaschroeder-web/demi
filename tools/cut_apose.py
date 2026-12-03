"""Cut the A-pose reference off its background -> build/apose_full.png (RGBA, same frame)."""
import os, sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from segment import segment
from extract_raw import background_estimate, peel
ROOT = os.path.join(os.path.dirname(__file__), "..")
img, fg, _ = segment(os.path.join(ROOT, "source/demi_apose.png"))
lbl, n = ndi.label(fg)
big = 1 + np.argmax(ndi.sum(fg, lbl, range(1, n + 1)))
m = lbl == big
# union with the source's own cut-out alpha, then close the gaps inside the gloves
src_a = cv2.imread(os.path.join(ROOT, "source/demi_apose.png"), cv2.IMREAD_UNCHANGED)[..., 3] > 128
m = m | src_a
for x0, y0, x1, y1 in ((130, 590, 330, 800), (700, 590, 900, 800)):
    sub = src_a[y0:y1, x0:x1]
    sub = cv2.morphologyEx(sub.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
    m[y0:y1, x0:x1] = ndi.binary_fill_holes(sub)
m = ndi.binary_fill_holes(m)
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
hands = np.zeros_like(m); hands[590:800, 130:330] = True; hands[590:800, 700:900] = True
pm = peel(m, gray, dark_thr=95, iters=4)
m = np.where(hands, m, pm)
bg = cv2.cvtColor(background_estimate(img, m), cv2.COLOR_BGR2GRAY).astype(np.float32)
alpha = m.astype(np.float32)
ring = (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~m
alpha[ring] = (np.clip((bg - gray) / np.maximum(bg - 40, 1), 0, 1) * 0.85)[ring]
cv2.imwrite(os.path.join(ROOT, "build/apose_full.png"), np.dstack([img, (alpha * 255).astype(np.uint8)]))
print("ok", m.sum())
