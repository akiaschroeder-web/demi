"""Segment an asset sheet into pieces: flood-fill the smooth background from
the borders (outlines stop it), fill holes, label connected components."""
import sys, json
import numpy as np, cv2
from scipy import ndimage as ndi

def segment(path, grad_thr=10, min_area=60):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (3, 3), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    g = np.zeros(img.shape[:2], np.float32)
    for c in range(3):
        gx = cv2.Sobel(lab[..., c], cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(lab[..., c], cv2.CV_32F, 0, 1, ksize=3)
        g += gx * gx + gy * gy
    g = np.sqrt(g) / 4
    edge = g > grad_thr
    edge = cv2.dilate(edge.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    free = ~edge
    lbl, n = ndi.label(free)
    border = set(np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))) - {0}
    bg = np.isin(lbl, list(border))
    fg = ndi.binary_fill_holes(~bg)
    fg = ndi.binary_opening(fg, iterations=1)
    return img, fg, g

if __name__ == "__main__":
    path, out = sys.argv[1], sys.argv[2]
    img, fg, g = segment(path, float(sys.argv[3]) if len(sys.argv) > 3 else 10)
    lbl, n = ndi.label(fg)
    objs = ndi.find_objects(lbl)
    vis = img.copy()
    vis[~fg] = (vis[~fg] * 0.25 + np.array([255, 0, 255]) * 0.75).astype(np.uint8)
    k = 0
    info = []
    for i, sl in enumerate(objs, 1):
        area = int((lbl[sl] == i).sum())
        if area < 60: continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        cv2.rectangle(vis, (x0, y0), (x1, y1), (0, 255, 255), 1)
        cv2.putText(vis, str(k), (x0, y0 + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
        info.append(dict(id=k, label=i, box=[x0, y0, x1, y1], area=area))
        k += 1
    cv2.imwrite(out, vis)
    print(json.dumps(info))
