"""Recompose assets/ref layers in draw order (sanity check): recompose.py out.png [skip,names]"""
import sys, json, os, numpy as np, cv2
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
J = json.load(open(os.path.join(ROOT, "assets/ref/layers.json")))
W, H = J["meta"]["frame"]
ORDER = ["hair_back", "thigh_R", "thigh_L", "shin_R", "shin_L", "boot_R", "boot_L", "pelvis", "torso", "ribbon",
         "upper_arm_R", "upper_arm_L", "hand_R", "hand_L", "forearm_R", "forearm_L", "face_base",
         "eye_white_R", "iris_R", "upper_lash_R", "eye_white_L", "iris_L", "upper_lash_L",
         "brow_R", "brow_L", "mouth_smile", "hair_front", "hat"]
skip = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else set()
can = np.full((H, W, 3), 200, np.float32)
for n in ORDER:
    if n in skip: continue
    L = J["layers"][n]; im = cv2.imread(os.path.join(ROOT, "assets/ref", n + ".png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    a = im[..., 3:] / 255; y, x = L["y"], L["x"]; h, w = im.shape[:2]
    can[y:y + h, x:x + w] = can[y:y + h, x:x + w] * (1 - a) + im[..., :3] * a
cv2.imwrite(sys.argv[1], can.astype(np.uint8))
