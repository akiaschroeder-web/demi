"""Stage 1: cut every component off both sheets as a raw transparent sprite.

- background = smooth region reachable from the sheet border (outlines block it)
- halo peel: light boundary pixels are stripped until the dark outline is reached
- 1px anti-aliased edge: outer ring alpha from darkness vs. local background
Writes build/raw/<sheet>_<id>.png and build/raw/<sheet>_index.json
"""
import sys, json, os
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__))
from segment import segment

ROOT = os.path.join(os.path.dirname(__file__), "..")
SHEETS = {"s1": "source/sheet1_head.png", "s2": "source/sheet2_body.png"}
OUT = os.path.join(ROOT, "build/raw")
os.makedirs(OUT, exist_ok=True)

def background_estimate(img, fg):
    small = cv2.resize(img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    m = cv2.resize(fg.astype(np.uint8) * 255, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_NEAREST)
    m = cv2.dilate(m, np.ones((7, 7), np.uint8))
    bg = cv2.inpaint(small, m, 9, cv2.INPAINT_TELEA)
    bg = cv2.GaussianBlur(bg, (0, 0), 3)
    return cv2.resize(bg, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)

def peel(mask, gray, dark_thr=95, iters=4):
    k = np.ones((3, 3), np.uint8)
    for _ in range(iters):
        inner = cv2.erode(mask.astype(np.uint8), k) > 0
        band = mask & ~inner
        drop = band & (gray > dark_thr)
        if not drop.any(): break
        mask = mask & ~drop
    mask = ndi.binary_fill_holes(ndi.binary_opening(mask, iterations=1))
    return mask

def main():
  for key, rel in SHEETS.items():
      img, fg, _ = segment(os.path.join(ROOT, rel))
      gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
      bg = background_estimate(img, fg)
      bgray = cv2.cvtColor(bg, cv2.COLOR_BGR2GRAY).astype(np.float32)
      lbl, n = ndi.label(fg)
      index = []
      k = 0
      for i, sl in enumerate(ndi.find_objects(lbl), 1):
          comp = lbl[sl] == i
          if comp.sum() < 60: continue
          pad = 3
          y0, x0 = max(sl[0].start - pad, 0), max(sl[1].start - pad, 0)
          y1, x1 = min(sl[0].stop + pad, img.shape[0]), min(sl[1].stop + pad, img.shape[1])
          m = lbl[y0:y1, x0:x1] == i
          g = gray[y0:y1, x0:x1]
          has_outline = (g[m] < 95).mean() > 0.02
          pm = peel(m, g) if has_outline else m
          if pm.sum() < 0.5 * m.sum(): pm = m          # peel ate the piece: keep original
          alpha = pm.astype(np.float32)
          ring = (cv2.dilate(pm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~pm
          b = bgray[y0:y1, x0:x1]
          a_ring = np.clip((b - g) / np.maximum(b - 40, 1), 0, 1) * 0.85
          alpha[ring] = a_ring[ring]
          rgba = np.dstack([img[y0:y1, x0:x1], (alpha * 255).astype(np.uint8)])
          name = f"{key}_{k:02d}"
          cv2.imwrite(os.path.join(OUT, name + ".png"), rgba)
          index.append(dict(id=k, name=name, origin=[int(x0), int(y0)], size=[int(x1 - x0), int(y1 - y0)], peeled=bool(has_outline)))
          k += 1
      json.dump(index, open(os.path.join(OUT, f"{key}_index.json"), "w"), indent=1)
      print(key, k, "pieces")

if __name__ == "__main__":
    main()