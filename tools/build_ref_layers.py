"""Cut Demi's A-pose reference (build/apose_full.png, from cut_apose.py) into puppet layers.

Every layer keeps the reference frame's coordinates: assets/ref/layers.json stores each
sprite's crop origin, so the rig places pieces exactly where the artist drew them and
pivots are written in frame pixels. Hidden areas (skin under the bangs and eyes, hair
under the hat, shoulder sockets under the arms, trousers under the jacket hem) are filled
so moving parts never reveal holes.

_R = Demi's right = viewer's left.
"""
import os, json
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets/ref")
os.makedirs(OUT, exist_ok=True)
F = cv2.imread(os.path.join(ROOT, "build/apose_full.png"), cv2.IMREAD_UNCHANGED)
Hh, Ww = F.shape[:2]
BGR = F[..., :3]
FIG = F[..., 3] > 128
HSV = cv2.cvtColor(BGR, cv2.COLOR_BGR2HSV).astype(int)
Hc, Sc, Vc = HSV[..., 0], HSV[..., 1], HSV[..., 2]
YY, XX = np.mgrid[0:Hh, 0:Ww]
# outer silhouette: the cut keeps a few px of background glow outside the line art.
# The RGB under transparent pixels is still that glow, so peel edge pixels that match
# their transparent neighbours' colour; the dark outline stops the peel.
_f = BGR.astype(np.float32)
for _ in range(4):
    _bg = (~FIG).astype(np.float32)
    _cnt = cv2.boxFilter(_bg, -1, (3, 3), normalize=False)
    _sum = cv2.boxFilter(_f * _bg[..., None], -1, (3, 3), normalize=False)
    _edge = FIG & (_cnt > 0)
    _bgc = _sum / np.maximum(_cnt, 1)[..., None]
    _rm = _edge & (np.linalg.norm(_f - _bgc, axis=2) < 30) & (_f.max(2) >= 52)      # never eat the dark line art
    if not _rm.any(): break
    FIG = FIG & ~_rm
F[..., 3] = np.where(FIG, F[..., 3], 0)
HSV = cv2.cvtColor(BGR, cv2.COLOR_BGR2HSV).astype(int)
Hc, Sc, Vc = HSV[..., 0], HSV[..., 1], HSV[..., 2]
MX = 1023                                         # mirror: x_L = MX - x_R
layers = {}


def poly(pts):
    m = np.zeros((Hh, Ww), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m > 0


def mirror_pts(pts):
    return [(MX - x, y) for x, y in pts]


def dil(m, r):
    return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0


def ero(m, r):
    return cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0


def side_of(p0, p1, ref):
    """mask of pixels on the same side of line p0-p1 as point ref"""
    (x0, y0), (x1, y1) = p0, p1
    s = (x1 - x0) * (YY - y0) - (y1 - y0) * (XX - x0)
    sr = (x1 - x0) * (ref[1] - y0) - (y1 - y0) * (ref[0] - x0)
    return (s * sr) > 0


def save(name, img_bgr, mask, alpha_src=None, note=""):
    """save pixels under mask (alpha from source edge alpha where available)"""
    a = np.where(mask, F[..., 3] if alpha_src is None else alpha_src, 0).astype(np.uint8)
    ys, xs = np.where(a > 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([img_bgr, a])[y0:y1, x0:x1]
    cv2.imwrite(os.path.join(OUT, name + ".png"), rgba)
    layers[name] = dict(x=int(x0), y=int(y0), w=int(x1 - x0), h=int(y1 - y0), note=note)


def fill_from(img, known, region, r=5):
    """inpaint `region` using only `known` pixels (others are flattened first)"""
    tmp = img.copy()
    if known.any():
        med = np.median(img[known], axis=0)
        tmp[~known & ~region] = med
    res = cv2.inpaint(tmp, region.astype(np.uint8) * 255, r, cv2.INPAINT_TELEA)
    out = img.copy(); out[region] = res[region]
    return out


# =========================================================== head
head_poly = poly([(350, 0), (690, 0), (690, 245), (640, 262), (626, 302), (572, 302), (562, 266), (548, 250),
                  (515, 262), (482, 250), (466, 266), (455, 302), (398, 302), (350, 262)])
HEAD = FIG & head_poly
skin_c = FIG & (Vc > 195) & (Sc >= 16) & (Sc < 115) & ((Hc < 25) | (Hc > 165))
lbl, n = ndi.label(skin_c & HEAD)
sizes = ndi.sum(skin_c & HEAD, lbl, range(1, n + 1))
face_skin = np.isin(lbl, [i + 1 for i, s in enumerate(sizes) if s > 400])
face_vis = ndi.binary_fill_holes(cv2.morphologyEx(face_skin.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0)
# jaw/chin outline belongs to the face, not the hair
face_vis |= dil(face_vis, 3) & HEAD & (Vc < 75) & (YY > 205)
face_vis &= HEAD

HAT_LINE = [(350, 118), (412, 112), (430, 102), (470, 90), (520, 80), (570, 74), (612, 78), (646, 96), (690, 96)]
hat_zone = poly(HAT_LINE + [(690, 0), (350, 0)])
hair_col = (Hc < 25) | (Hc > 160)
hat_m = HEAD & hat_zone & ~(hair_col & (Sc > 60) & (Vc < 170) & (YY > 70))
hat_m = ndi.binary_opening(hat_m, iterations=1)
lbl, n = ndi.label(hat_m); keep = 1 + np.argmax(ndi.sum(hat_m, lbl, range(1, n + 1)))
hat_m = ndi.binary_fill_holes(lbl == keep)
save("hat", BGR, hat_m, note="pillbox hat")

# eyes / brows / mouth boxes (frame px)
EYE_BOX = {"R": (458, 158, 505, 205), "L": (533, 158, 592, 205)}
BROW_L_BOX = (530, 138, 588, 162)
MOUTH_BOX = (484, 214, 540, 238)
FACE_CX = 523                                     # face is drawn ~11px right of body centre

features = np.zeros_like(FIG)
eye_info = {}
for side, (x0, y0, x1, y1) in EYE_BOX.items():
    box = np.zeros_like(FIG); box[y0:y1, x0:x1] = True
    white = box & (Vc > 165) & ((Sc < 28) | ((Hc > 110) & (Hc < 178)))
    irisc = box & (Hc > 22) & (Hc < 95) & (Sc > 45)
    em = cv2.morphologyEx((white | irisc).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    em = ndi.binary_fill_holes(em)
    lbl, n = ndi.label(em); em = lbl == (1 + np.argmax(ndi.sum(em, lbl, range(1, n + 1))))
    green = em & irisc
    gy, gx = np.where(green)
    cnt = np.stack([gx, gy], 1).astype(np.float32)
    (ecx, ecy), (ea, eb), ang = cv2.fitEllipse(cv2.convexHull(cnt))
    iris = np.zeros((Hh, Ww), np.uint8)
    cv2.ellipse(iris, ((ecx, ecy), (ea + 3, eb + 3), ang), 1, -1)
    iris = (iris > 0) & em
    # lash: dark pixels hugging the top of the opening
    cols = np.where(em.any(0))[0]
    top = np.full(Ww, 0)
    for x in range(x0 - 6, x1 + 6):
        xc = min(max(x, cols.min()), cols.max())
        top[x] = np.where(em[:, xc])[0].min()
    lash = (XX >= x0 - 6) & (XX < x1 + 6) & (Vc < 115) & ~em & (YY <= top[None, :] + 1) & (YY >= top[None, :] - 9)
    lash = dil(lash, 1) & (Vc < 170) & ~em | lash
    lbl, n = ndi.label(lash); sizes = ndi.sum(lash, lbl, range(1, n + 1))
    lash = np.isin(lbl, 1 + np.where(sizes >= 12)[0]) & dil(em, 5)
    features |= dil(em | lash, 2)
    lash_l = lash
    sclera_m = em
    sclera_img = BGR.copy()
    open_px = sclera_m & ~iris & (Vc > 150)
    scol = np.median(BGR[open_px], axis=0) if open_px.any() else np.array([235, 230, 238])
    top = np.where(sclera_m.any(1))[0]
    t = np.clip((YY - top.min()) / max(1, top.max() - top.min()), 0, 1)
    shade = (0.78 + 0.22 * t)[..., None]                     # lash casts a shadow on the eye white
    fillc = np.clip(scol[None, None, :] * shade, 0, 255).astype(np.uint8)
    sclera_img[iris] = fillc[iris]
    save(f"eye_white_{side}", sclera_img, sclera_m, note="sclera + clip mask; iris painted out")
    save(f"upper_lash_{side}", BGR, lash_l, note="upper lash, same frame as eye_white")
    save(f"iris_{side}", BGR, iris, note="iris with its own pupil + highlights")
    eye_info[side] = dict(iris_c=[float(ecx), float(ecy)], iris_r=[float(ea / 2), float(eb / 2)])
    # generated closed eye: the upper lash flattened onto the lower lid line
    L = cv2.imread(os.path.join(OUT, f"upper_lash_{side}.png"), cv2.IMREAD_UNCHANGED)
    cl = cv2.resize(L, (L.shape[1], max(4, int(L.shape[0] * 0.32))), interpolation=cv2.INTER_AREA)
    cl[..., 3] = np.clip(cl[..., 3].astype(int) * 1.3, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, f"eye_closed_{side}.png"), cl)
    lx = layers[f"upper_lash_{side}"]
    layers[f"eye_closed_{side}"] = dict(x=lx["x"], y=int(ecy + eb * 0.18), w=cl.shape[1], h=cl.shape[0], note="generated")

bx0, by0, bx1, by1 = BROW_L_BOX
box = np.zeros_like(FIG); box[by0:by1, bx0:bx1] = True
brow = box & HEAD & ~skin_c & (Vc < 150) & ~hair_col | (box & HEAD & (Vc < 90))
brow &= face_vis | dil(face_vis, 2)
lbl, n = ndi.label(brow); brow = lbl == (1 + np.argmax(ndi.sum(brow, lbl, range(1, n + 1))))
features |= dil(brow, 1)
save("brow_L", BGR, brow)
bR = cv2.imread(os.path.join(OUT, "brow_L.png"), cv2.IMREAD_UNCHANGED)[:, ::-1]
cv2.imwrite(os.path.join(OUT, "brow_R.png"), bR)
bl = layers["brow_L"]
layers["brow_R"] = dict(x=int(2 * FACE_CX - bl["x"] - bl["w"]), y=bl["y"], w=bl["w"], h=bl["h"], note="mirrored brow_L")

mx0, my0, mx1, my1 = MOUTH_BOX
box = np.zeros_like(FIG); box[my0:my1, mx0:mx1] = True
mouth = box & face_vis & (Vc < 200) & ~skin_c
mouth = dil(mouth, 1) & ~skin_c | mouth
features |= dil(mouth, 2)
save("mouth_smile", BGR, mouth, note="her own closed smile")

# face base: features painted out, skin continued up under the bangs
face_full = face_vis | (poly([(452, 112), (500, 88), (560, 86), (600, 112), (604, 175), (592, 225), (560, 252),
                              (515, 264), (470, 250), (446, 220), (440, 165)]) & HEAD)
skin_known = face_vis & ~dil(features, 2) & skin_c
base = BGR.copy()
skin_col = np.median(BGR[skin_known], axis=0)
base[~face_vis] = skin_col
base = fill_from(base, skin_known, (face_full & ~skin_known) | dil(features, 2), 4)
base[face_vis & ~dil(features, 2) & ~skin_c] = BGR[face_vis & ~dil(features, 2) & ~skin_c]   # keep outlines/nose/blush
save("face_base", base, face_full, alpha_src=np.where(face_vis, F[..., 3], 255).astype(np.uint8),
     note="face with eyes/brows/mouth removed; skin continued under hair")

# hair: front = everything in the head that is not face or hat; back = generated silhouette
hair_front = HEAD & ~face_vis & ~hat_m & ~dil(features, 1)
hair_img = BGR.copy()
under_hat = hat_m & ~ero(hat_m | ~hat_zone, 0) | (hat_m & dil(hair_front, 14))
hair_dark = np.array([42, 46, 70])                 # BGR dark brown
hair_img[under_hat] = hair_dark
hf_mask = hair_front | under_hat
save("hair_front", hair_img, hf_mask, alpha_src=np.where(hair_front, F[..., 3], 255).astype(np.uint8),
     note="bangs, side hair, bun, ribbon tail; extended under the hat")
sil = ndi.binary_fill_holes(dil(hair_front | face_full | under_hat, 2)) & ~ero(hat_m, 6)
back = np.zeros_like(BGR); back[:] = hair_dark
back = (back * (0.85 + 0.15 * np.clip((YY - 60) / 240.0, 0, 1))[..., None]).astype(np.uint8)
save("hair_back", back, ero(sil, 7), alpha_src=np.full((Hh, Ww), 255, np.uint8), note="generated back-hair silhouette")

# =========================================================== arms
ARM = dict(P=(402, 352), E=(324, 528), A=(176, 660), B=(258, 690), sh0=(403, 296), sh1=(420, 442))
d = np.array([-0.515, 0.857])


def arm_masks(side):
    P, E, A, B, s0, s1 = (ARM[k] for k in ("P", "E", "A", "B", "sh0", "sh1"))
    dd = d.copy()
    if side == "L":
        P, E, A, B, s0, s1 = [(MX - p[0], p[1]) for p in (P, E, A, B, s0, s1)]
        dd = np.array([-d[0], d[1]])
    out_pt = (P[0] - 80, P[1]) if side == "R" else (P[0] + 80, P[1])
    arm = FIG & ~HEAD & side_of(s0, s1, out_pt) & (YY > 285)
    arm &= (XX < 440) if side == "R" else (XX > MX - 440)
    arm &= YY < 820
    lbl, n = ndi.label(arm); arm = lbl == lbl[int(E[1]), int(E[0])]      # the component holding the elbow
    proj = (XX - E[0]) * dd[0] + (YY - E[1]) * dd[1]
    hand_pt = (A[0] + B[0]) / 2 + dd[0] * 60, (A[1] + B[1]) / 2 + dd[1] * 60
    below_hand = side_of(A, B, hand_pt)
    upper = arm & (proj < 0)
    fore = arm & (proj >= -24) & ~below_hand
    hand = arm & below_hand
    cuff_overlap = arm & ~below_hand & dil(hand, 14)
    return dict(s0=s0, s1=s1, arm=arm, upper=upper, fore=fore, hand=hand, cuff_overlap=cuff_overlap, P=P, E=E,
                W=((A[0] + B[0]) / 2, (A[1] + B[1]) / 2), dir=float(np.degrees(np.arctan2(dd[1], dd[0]))))


arms = {s: arm_masks(s) for s in ("R", "L")}
glove = np.array([246, 238, 240])
for s, m in arms.items():
    save(f"upper_arm_{s}", BGR, m["upper"])
    save(f"forearm_{s}", BGR, m["fore"], note="sleeve + cuff, overlaps under the upper arm")
    himg = BGR.copy(); himg[m["cuff_overlap"]] = glove
    save(f"hand_{s}", himg, m["hand"] | m["cuff_overlap"], alpha_src=np.where(m["hand"], F[..., 3], 255).astype(np.uint8),
         note="her own open glove; extends up under the cuff")
ARMS_ALL = arms["R"]["arm"] | arms["L"]["arm"]

# =========================================================== lower body (trousers + boots)
HEM = [(360, 612), (384, 618), (455, 672), (468, 656), (512, 668), (556, 656), (569, 672), (640, 618), (664, 612)]
below_hem = poly(HEM + [(700, 1536), (320, 1536)])
LOWER = FIG & below_hem & ~ARMS_ALL
under_jacket = poly([(400, 585), (624, 585), (640, 622), (569, 676), (512, 672), (455, 676), (383, 622)]) & ~LOWER
low_img = fill_from(BGR, LOWER & ~dil(~LOWER, 2), under_jacket, 7)
CROTCH, KNEE, ANKLE = 706, 1050, 1442
legsplit = 512
LEG = {}
for s, xs in (("R", XX < legsplit), ("L", XX >= legsplit)):
    leg = (LOWER | under_jacket) & xs & (YY >= CROTCH - 40)
    boot = leg & (YY > 1330) & ~((Hc > 35) & (Hc < 100) & (Sc > 40))      # not trouser green
    boot = ndi.binary_fill_holes(ndi.binary_opening(boot, iterations=2)) & (YY > 1330)
    thigh = leg & (YY < KNEE + 10) & ~boot
    shin = leg & (YY >= KNEE - 12) & ~boot
    LEG[s] = dict(thigh=thigh, shin=shin, boot=boot)
    a_src = np.where(LOWER, F[..., 3], 255).astype(np.uint8)
    save(f"thigh_{s}", low_img, thigh, alpha_src=a_src)
    save(f"shin_{s}", low_img, shin, alpha_src=a_src)
    save(f"boot_{s}", BGR, boot)
pelvis = (LOWER | under_jacket) & (YY < CROTCH + 30)
save("pelvis", low_img, pelvis, alpha_src=np.where(LOWER, F[..., 3], 255).astype(np.uint8))

# =========================================================== torso (jacket, collar, neck, bell ribbon)
TORSO = FIG & ~HEAD & ~ARMS_ALL & ~LOWER
torso_img = BGR.copy()
# shoulder sockets: jacket continues under the top of each arm
sockets = np.zeros_like(FIG)
for s, m in arms.items():
    P = m["P"]
    (x0_, y0_), (x1_, y1_) = m["s0"], m["s1"]
    dist = np.abs((x1_ - x0_) * (YY - y0_) - (y1_ - y0_) * (XX - x0_)) / np.hypot(x1_ - x0_, y1_ - y0_)
    sockets |= m["arm"] & (dist < 16) & (YY < 445)
torso_img = fill_from(torso_img, TORSO & ~dil(~TORSO, 2) & (YY > 300), sockets, 6)
# neck continues up behind the chin
neck_ext = poly([(493, 222), (537, 222), (540, 268), (490, 268)]) & ~TORSO
neck_px = TORSO & poly([(484, 252), (546, 252), (546, 276), (484, 276)]) & (Hc < 25) & (Vc > 150) & (Sc > 40)
neck_col = np.median(BGR[neck_px], axis=0) if neck_px.sum() > 10 else skin_col * 0.8
torso_img[neck_ext] = (neck_col * 0.82).astype(np.uint8)
# bell + tie lifted off so it can sway
RIB = [(496, 284), (531, 284), (549, 322), (553, 370), (499, 370), (493, 322)]
rib = TORSO & poly(RIB)
save("ribbon", BGR, rib, note="bell + tie")
torso_img = fill_from(torso_img, TORSO & ~rib, rib & (YY > 300), 5)
save("torso", torso_img, TORSO | sockets | neck_ext,
     alpha_src=np.where(TORSO, F[..., 3], 255).astype(np.uint8), note="jacket, collar, neck; sockets filled")

meta = dict(frame=[Ww, Hh], face_cx=FACE_CX, eyes=eye_info,
            arms={s: dict(P=list(map(float, m["P"])), E=list(map(float, m["E"])), W=list(map(float, m["W"])), dir=m["dir"]) for s, m in arms.items()},
            legs=dict(crotch=CROTCH, knee=KNEE, ankle=ANKLE, hipR=[456, CROTCH - 20], hipL=[568, CROTCH - 20]))
json.dump(dict(layers=layers, meta=meta), open(os.path.join(OUT, "layers.json"), "w"), indent=1)
print(len(layers), "layers")
