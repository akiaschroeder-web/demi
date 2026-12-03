import sys, cv2, numpy as np
# gridview.py in.png out.png x0 y0 x1 y1 scale [step]
f, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7]); s = int(sys.argv[7]); step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
x1 = min(x1, im.shape[1]); y1 = min(y1, im.shape[0])
im = im[y0:y1, x0:x1]
a = im[..., 3:4] / 255.0
c = (im[..., :3] * a + 210 * (1 - a)).astype(np.uint8)
c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
pad = 30
C = np.full((c.shape[0] + pad, c.shape[1] + pad, 3), 255, np.uint8); C[pad:, pad:] = c
for x in range((x0 // step + 1) * step, x1, step):
    X = pad + (x - x0) * s; col = (0, 0, 255) if x % (step * 5) == 0 else (255, 120, 120)
    C[pad:, X] = col
    if x % (step * 2) == 0: cv2.putText(C, str(x), (X - 8, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 0, 0), 1)
for y in range((y0 // step + 1) * step, y1, step):
    Y = pad + (y - y0) * s; col = (0, 0, 255) if y % (step * 5) == 0 else (255, 120, 120)
    C[Y, pad:] = col
    if y % (step * 2) == 0: cv2.putText(C, str(y), (0, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 0, 0), 1)
cv2.imwrite(out, C)
