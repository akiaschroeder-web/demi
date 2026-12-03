import sys, cv2, numpy as np
# usage: view.py out.png scale file1 file2 ... (draw on light grey, grid every 20px)
out, s = sys.argv[1], float(sys.argv[2])
ims = []
for f in sys.argv[3:]:
    im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    h, w = im.shape[:2]
    bgc = np.full((h, w, 3), 200, np.uint8)
    bgc[::20, :] = (150, 150, 255); bgc[:, ::20] = (150, 150, 255)
    bgc[::100, :] = (0, 0, 255); bgc[:, ::100] = (0, 0, 255)
    a = im[..., 3:4] / 255.0
    c = (im[..., :3] * a + bgc * (1 - a)).astype(np.uint8)
    c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST if s >= 1 else cv2.INTER_AREA)
    ims.append(c)
H = max(i.shape[0] for i in ims)
cv2.imwrite(out, np.hstack([np.pad(i, ((0, H - i.shape[0]), (0, 6), (0, 0)), constant_values=255) for i in ims]))
