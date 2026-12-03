import sys, json, os, glob
import numpy as np, cv2
ROOT = os.path.join(os.path.dirname(__file__), "..")
key, out = sys.argv[1], sys.argv[2]
idx = json.load(open(os.path.join(ROOT, f"build/raw/{key}_index.json")))
H = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
W = 1600
canvas = np.zeros((H, W, 3), np.uint8)
yy, xx = np.mgrid[0:H, 0:W]
canvas[((yy // 12 + xx // 12) % 2) == 0] = (90, 200, 90)
canvas[((yy // 12 + xx // 12) % 2) == 1] = (60, 140, 230)
x = y = 4; rowh = 0
scale = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
for d in idx:
    im = cv2.imread(os.path.join(ROOT, f"build/raw/{d['name']}.png"), cv2.IMREAD_UNCHANGED)
    s = scale if max(im.shape[:2]) * scale > 40 else 40 / max(im.shape[:2])
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = im.shape[:2]
    if x + w > W: x = 4; y += rowh + 16; rowh = 0
    if y + h > H: break
    a = im[..., 3:4] / 255.0
    canvas[y:y+h, x:x+w] = (im[..., :3] * a + canvas[y:y+h, x:x+w] * (1 - a)).astype(np.uint8)
    cv2.putText(canvas, str(d['id']), (x, y + h + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2)
    cv2.putText(canvas, str(d['id']), (x, y + h + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    x += w + 10; rowh = max(rowh, h + 4)
cv2.imwrite(out, canvas)
