"""strip.py dir out.png cols [scale] : tile frames into a contact sheet"""
import sys, os, cv2, numpy as np
d, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1
ims = [cv2.imread(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith('.png')]
ims = [cv2.resize(i, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA) for i in ims]
for k, i in enumerate(ims): cv2.putText(i, str(k), (6, i.shape[0] - 8), 0, 0.5, (0, 255, 255), 1)
h, w = ims[0].shape[:2]
while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(out, np.vstack([np.hstack(ims[r:r + cols]) for r in range(0, len(ims), cols)]))
