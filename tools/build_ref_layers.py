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
# (edge glow is already un-mixed by cut_apose.py, which uses the source's own soft alpha)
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


def ink(region, ref_bgr, dark=45.0):
    """line art as a soft layer: alpha from how much darker than `ref_bgr` (the skin) a pixel is,
    colour un-mixed against that skin so no skin-coloured fringe comes along"""
    ref = np.asarray(ref_bgr, np.float32)
    vref = float(ref.max())
    a = np.clip((vref - Vc.astype(np.float32)) / (vref - dark), 0, 1) * region
    a = np.where(a > 0.06, a, 0)
    f = BGR.astype(np.float32)
    col = np.clip((f - (1 - a)[..., None] * ref) / np.maximum(a, 0.35)[..., None], 0, 255).astype(np.uint8)
    return col, (a * 255).astype(np.uint8)


# =========================================================== head
head_poly = poly([(350, 0), (690, 0), (690, 245), (640, 262), (626, 304), (552, 304), (550, 262),
                  (515, 265), (481, 262), (479, 304), (398, 304), (350, 262)])     # hugs the collar
HEAD = FIG & head_poly
_hairish = ((Hc < 25) | (Hc > 160)) & (Sc > 25) & (Vc > 30) & (Vc < 205) & ~((Sc > 110) & (Vc > 140))
HEAD &= ~((YY > 284) & ((XX < 481) | (XX > 549)) & ~_hairish)      # shoulder tops stay with the jacket
_l, _n = ndi.label(HEAD)
_keep = np.unique(_l[HEAD & (YY < 280)])
HEAD = np.isin(_l, _keep[_keep > 0])                                 # no loose specks below the hair
HAIR_LOW = FIG & head_poly & ~HEAD & (YY > 270)                       # handed back to the torso
skin_c = FIG & (Vc > 195) & (Sc >= 16) & (Sc < 115) & ((Hc < 25) | (Hc > 165))
SKIN_REF = np.median(BGR[skin_c & poly([(470, 150), (580, 150), (580, 240), (470, 240)])], axis=0)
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
eye_feat = np.zeros_like(FIG)
eye_info = {}
for side, (x0, y0, x1, y1) in EYE_BOX.items():
    box = np.zeros_like(FIG); box[y0:y1, x0:x1] = True
    white = box & (Vc > 165) & ((Sc < 28) | ((Hc > 110) & (Hc < 178)))
    irisc = box & (Hc > 22) & (Hc < 95) & (Sc > 45)
    em = cv2.morphologyEx((white | irisc).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    em = ndi.binary_fill_holes(em)
    lbl, n = ndi.label(em); em = lbl == (1 + np.argmax(ndi.sum(em, lbl, range(1, n + 1))))
    # hair strands that cross the eye stay with the hair: brown pixels connected to hair outside the eye
    hairlike = ((Hc < 25) | (Hc > 160)) & (Sc > 45) & (Vc > 45) & (Vc < 150) & ~irisc
    hl = hairlike & dil(em, 3)
    lbl, n = ndi.label(hl)
    out_ids = np.unique(lbl[hl & ~dil(em, 1)])
    strand = np.isin(lbl, out_ids[out_ids > 0]) & em
    strand = dil(strand, 1) & em & ~irisc
    em &= ~strand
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
    lash_core = lash & (Vc < 95)
    lash_reg = dil(lash_core, 2) & ~em & (YY <= top[None, :] + 2)
    if os.environ.get("DBG_EYE"):
        dbg = BGR.copy(); dbg[lash_core] = (0, 0, 255); dbg[em & ~iris] = (255, 255, 0); dbg[strand] = (0, 255, 0)
        cv2.imwrite(os.environ["DBG_EYE"] + f"_{side}.png", cv2.resize(dbg[y0 - 15:y1 + 10, x0 - 15:x1 + 15], None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST))
        cv2.imwrite(os.environ["DBG_EYE"] + f"_{side}_src.png", cv2.resize(BGR[y0 - 15:y1 + 10, x0 - 15:x1 + 15], None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST))
    features |= em | lash_core
    eye_feat |= em | lash_core
    lash_img, lash_a = ink(lash_reg, SKIN_REF)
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
    # drop specks detached from the lash (a hair-strand tip by the inner corner got picked up: hidden under
    # the hair at rest, but a stray dark blob once the face is mirrored on a left turn)
    _ll, _ln = ndi.label(lash_a > 0, structure=np.ones((3, 3)))
    if _ln > 1:
        _sz = ndi.sum(lash_a > 0, _ll, range(1, _ln + 1))
        lash_a = np.where(np.isin(_ll, 1 + np.where(_sz >= 0.2 * _sz.max())[0]), lash_a, 0).astype(lash_a.dtype)
    save(f"upper_lash_{side}", lash_img, lash_a > 0, alpha_src=lash_a, note="upper lash (soft ink), same frame as eye_white")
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
features |= brow
b_img, b_a = ink(dil(brow, 2) & (face_vis | dil(face_vis, 2)), SKIN_REF)
save("brow_L", b_img, b_a > 0, alpha_src=b_a)
bR = cv2.imread(os.path.join(OUT, "brow_L.png"), cv2.IMREAD_UNCHANGED)[:, ::-1]
cv2.imwrite(os.path.join(OUT, "brow_R.png"), bR)
bl = layers["brow_L"]
layers["brow_R"] = dict(x=int(2 * FACE_CX - bl["x"] - bl["w"]), y=bl["y"], w=bl["w"], h=bl["h"], note="mirrored brow_L")

mx0, my0, mx1, my1 = MOUTH_BOX
box = np.zeros_like(FIG); box[my0:my1, mx0:mx1] = True
mouth = box & face_vis & (Vc < 200) & ~skin_c
mouth = dil(mouth, 1) & ~skin_c | mouth
features |= mouth
m_img, m_a = ink(dil(mouth, 2) & face_vis, SKIN_REF, dark=110)
save("mouth_smile", m_img, m_a > 0, alpha_src=m_a, note="her own closed smile (soft ink)")

# face base: features painted out, skin continued up under the bangs
face_full = face_vis | (poly([(452, 112), (500, 88), (560, 86), (600, 112), (604, 175), (592, 225), (560, 252),
                              (515, 264), (470, 250), (446, 220), (440, 165)]) & HEAD)
# jaw line: the lowest dark outline pixel per column. Nothing of the face may hang below
# it (the skin painted on under the hair would show past the jaw when the head turns).
_jd = face_vis & (Vc < 90) & (YY > 205) & (YY < 278)
jaw_y = np.full(Ww, -1)
for _x in range(Ww):
    _ys = np.where(_jd[:, _x])[0]
    if len(_ys): jaw_y[_x] = _ys.max()
_cols = np.where(jaw_y >= 0)[0]
_xl, _xr = _cols.min(), _cols.max()
jaw_y = np.round(ndi.median_filter(jaw_y.astype(float), 5)).astype(int)
# beyond the drawn ends the jaw continues up toward the ears (under the hair), so a turn that uncovers
# it shows a jaw line running on, not a flat shelf
_sl, _sr = (jaw_y[_xl + 6] - jaw_y[_xl]) / 6.0, (jaw_y[_xr] - jaw_y[_xr - 6]) / 6.0
for _x in range(0, _xl): jaw_y[_x] = max(200, int(round(jaw_y[_xl] - _sl * 1.4 * (_xl - _x))))
for _x in range(_xr + 1, Ww): jaw_y[_x] = max(200, int(round(jaw_y[_xr] + _sr * 1.4 * (_x - _xr))))
_xl = int(np.where(jaw_y > 202)[0].min()); _xr = int(np.where(jaw_y > 202)[0].max())
below_jaw = YY > jaw_y[None, :].repeat(Hh, 0)
face_full &= ~(below_jaw & ~dil(~below_jaw, 1))
face_alpha = (np.clip(cv2.GaussianBlur((~below_jaw).astype(np.float32), (0, 0), 0.7) * 2 - 0.5, 0, 1) * 255).astype(np.uint8)
# what goes: the features, plus stray dark bits of lash flicks / eye corners around the eyes
zone = dil(features, 2) | (dil(eye_feat, 5) & (Vc < 150) & face_vis)
skin_known = face_vis & ~zone & skin_c
skin_col = np.median(BGR[skin_known], axis=0)
known = face_vis & ~dil(zone, 1) & (Vc > 150)                 # skin incl. blush and hair shadow, no line art
base = BGR.copy()
base[~face_vis] = skin_col
base = fill_from(base, known, (face_full & ~known) & ~(face_vis & ~zone & ~skin_c), 5)
base[face_vis & ~zone & ~skin_c] = BGR[face_vis & ~zone & ~skin_c]   # keep outlines/nose/blush/crease
# closed lids: lift the eye-socket shadow the fill picked up toward clean skin
_w = (known & ~dil(eye_feat, 4)).astype(np.float32)
local = cv2.GaussianBlur(base.astype(np.float32) * _w[..., None], (0, 0), 7) / np.maximum(cv2.GaussianBlur(_w, (0, 0), 7), 1e-3)[..., None]
lid = cv2.GaussianBlur(dil(eye_feat, 2).astype(np.float32), (0, 0), 2)[..., None] * 0.7
base = np.clip(base * (1 - lid) + local * lid, 0, 255).astype(np.uint8)
# skin under the hair: the fill above smears the bangs' cast shadows and stray line bits into blotches,
# which show as soon as a head turn slides the hair across. Replace it with a smooth field of the clean,
# lit skin (a wide normalised blur), shaded only a touch toward the hairline. Its outer edge fades out
# instead of ending on the straight sides of the polygon.
_under = face_full & ~face_vis
# above the eyes there is no line work on the face: strand edges and tips of the bangs that the face
# mask caught go too (they belong to the hair and would be left behind when it moves)
_eye_top = min(e["iris_c"][1] - 2.2 * e["iris_r"][1] for e in eye_info.values())
_under |= face_vis & ~zone & ~skin_c & (YY < _eye_top)
_under |= dil(face_vis & (Vc < 165) & ~dil(eye_feat, 3) & (YY < 192), 1) & face_vis & ~zone   # bang tips over the face
# the tips of the side locks also cross the cheeks below the eyes as dark '<' strokes. In the front view the
# hair layer covers them, but a turn uncovers the near cheek and they read as a dirty patch: the only line
# work the face itself keeps is the nose (the jaw is repainted below, the mouth is its own layer)
_nose_box = (XX >= 515) & (XX <= 531) & (YY >= 196) & (YY <= 220)
_under |= dil(face_vis & ~zone & ~skin_c & (Vc < 190) & ~_nose_box & (YY < 236), 1) & face_vis & ~zone & ~_nose_box
_lit = known & skin_c & ~dil(eye_feat, 6)        # lit skin only: hair shadow and lash-corner greys read as dirt once revealed
_wl = _lit.astype(np.float32)
_smooth = cv2.GaussianBlur(BGR.astype(np.float32) * _wl[..., None], (0, 0), 14) / np.maximum(cv2.GaussianBlur(_wl, (0, 0), 14), 1e-3)[..., None]
_ksm = np.clip(cv2.GaussianBlur(_wl, (0, 0), 14) / 0.08, 0, 1)[..., None]   # far from any lit skin: fade to the median skin (no hard edge)
_smooth = _smooth * _ksm + skin_col * (1 - _ksm)
_dvis = ndi.distance_transform_edt(~(face_vis & ~_under))
_shade = 1 - 0.05 * np.clip(_dvis / 10, 0, 1)
_fill = np.clip(_smooth * _shade[..., None], 0, 255)
_bw = np.clip(_dvis / 3, 0, 1)[..., None]                  # blend from the real skin over 3 px
base = np.where(_under[..., None], base * (1 - _bw) + _fill * _bw, base).astype(np.uint8)
# the pale tips of the side locks also cross the outer cheeks as thin light strokes; they belong to the
# hair and are left on the skin when it moves (looking up uncovers them most). Smooth thin detail away
# on the outer cheeks: anything that stands out from a wide local average, away from the nose and mouth
_bf = base.astype(np.float32)
# what is left of the hair on the skin: strand edges and tips, the bangs' cast shadows, a lighter patch
# where the bangs used to sit. The face layer keeps no line work above the bottom of the eyes (the eyes,
# brows and hair are drawn over it), and none on the outer cheeks (the jaw line is repainted below):
# both become smooth skin. The forehead takes the wide lit-skin field, shaded a touch toward the
# hairline; the cheeks a tighter average of lit skin, so the blush stays.
_wk = (face_vis & ~zone & (Vc > 200) & ~dil(face_vis & (Vc < 150), 2)).astype(np.float32)
_sup = cv2.GaussianBlur(_wk, (0, 0), 5)
_loc = cv2.GaussianBlur(_bf * _wk[..., None], (0, 0), 5) / np.maximum(_sup, 1e-3)[..., None]
_wk = _wk * (np.abs(_bf - _loc).sum(-1) < 22)          # second pass without the strokes that stand out
_sup = cv2.GaussianBlur(_wk, (0, 0), 5)
_loc = cv2.GaussianBlur(_bf * _wk[..., None], (0, 0), 5) / np.maximum(_sup, 1e-3)[..., None]
_ks = np.clip((_sup - 0.1) / 0.3, 0, 1)[..., None]
_loc = _loc * _ks + _smooth * (1 - _ks)
_EYE_BOT = 195
_band_y = face_vis & (YY >= _EYE_BOT) & (YY < _EYE_BOT + 10) & (np.abs(XX - 523) < 40) & (Vc > 200) & ~zone
_fcol = np.median(BGR[_band_y], axis=0)                      # the clean skin just under the eyes
_fh = np.broadcast_to(_fcol, _bf.shape) * (1 - 0.05 * np.clip((_EYE_BOT - YY) / 60, 0, 1))[..., None]
_tf = np.clip((_EYE_BOT + 4 - YY) / 10, 0, 1)[..., None]
_tc = (np.clip((np.abs(XX - 523) - 22) / 8, 0, 1) * (YY >= _EYE_BOT - 4) * ~below_jaw)[..., None]
_bf = _bf * (1 - _tc) + _loc * _tc
_bf = _bf * (1 - _tf) + _fh * _tf
base = np.where(face_full[..., None], _bf, base).clip(0, 255).astype(np.uint8)
_din = ndi.distance_transform_edt(face_full)
_edge_a = np.where(face_vis, 255, np.clip(_din / 6, 0, 1) * 255).astype(np.uint8)
base[below_jaw] = np.median(BGR[_jd], axis=0)          # the soft edge under the jaw fades in line colour, not skin
# a clean jaw line: the drawn one is ragged where hair strands cross it, which a head turn stretches.
# Repaint a smooth anti-aliased stroke along a smoothed jaw curve (skin above it continued down first)
_line_col = np.median(BGR[_jd], axis=0)
_jf = ndi.gaussian_filter1d(jaw_y.astype(float), 2.5)
_slope = np.gradient(_jf)
_jx0, _jx1 = _xl, _xr
for _x in range(_jx0, _xr + 1):
    _y0 = int(_jf[_x] - 6)
    if _y0 < 0: continue
    src = base[_y0, _x].astype(np.float32)
    for _y in range(_y0 + 1, int(_jf[_x] + 4)):
        dp = (_y - (_jf[_x] - 1.0)) / np.sqrt(1 + _slope[_x] ** 2)      # perpendicular distance to the stroke centre
        La = np.clip(1.6 - abs(dp) / 0.9, 0, 1)
        skin_px = src if _y < _jf[_x] - 0.5 else base[_y, _x].astype(np.float32)
        base[_y, _x] = np.clip(skin_px * (1 - La) + _line_col * La, 0, 255).astype(np.uint8)
_jaw_a = np.clip(_jf[None, :] + 0.6 - YY, 0, 1)
face_alpha = np.minimum(face_alpha, np.where((XX >= _jx0) & (XX <= _jx1), _jaw_a * 255, 255)).astype(np.uint8)
face_full |= (YY <= _jf[None, :] + 1) & (XX >= _jx0) & (XX <= _jx1) & dil(face_full, 2)
save("face_base", base, face_full, alpha_src=np.minimum(np.minimum(np.where(face_vis, F[..., 3], 255), face_alpha), _edge_a).astype(np.uint8),
     note="face with eyes/brows/mouth removed; skin continued under hair")

# hair: front = everything in the head that is not face or hat; back = generated silhouette
hair_front = HEAD & ~face_vis & ~hat_m & ~dil(features, 1)
NECK_X = (487, 543)
neck_zone = below_jaw & (XX >= NECK_X[0]) & (XX <= NECK_X[1]) & (YY < 300)
hair_front &= ~neck_zone                       # the shadowed neck under the chin belongs to the body
# the dark corners of the eyes where the side locks meet them (lash tails, the shadow of the hair) are
# taken off the face with the eyes but are not eye either: left to nobody, they showed as a box of bare
# skin beside each eye. They join the hair they touch.
_corner = zone & ~features & (Vc < 150) & ~skin_c & ~hat_m
_cl, _cn = ndi.label(_corner | hair_front)
hair_front |= _corner & np.isin(_cl, np.unique(_cl[hair_front]))
# 1-2px slivers of jaw outline / skin left along the face edge would show as a dotted line once the face turns
_op = cv2.morphologyEx(hair_front.astype(np.uint8), cv2.MORPH_OPEN, np.ones((4, 4), np.uint8)) > 0
hair_front &= ~(dil(face_vis, 3) & ~_op)
# what is left of the face on the hair: skin seen between strands and bits of the eye corners. Inside the
# face they go (the face layer is under them); outside it they take the hair's colour. The ears stay.
_ears = (XX >= 430) & (XX <= 450) & (YY >= 186) & (YY <= 220)        # the left ear (the right one is under the hair)
_skinish = (Vc > 185) & (Sc >= 15) & (Sc < 130) & ((Hc < 22) | (Hc > 168))
_frag = hair_front & ~_ears & ((_skinish & dil(face_full, 10)) | (dil(eye_feat, 5) & (Vc > 170)))
_frag = dil(_frag, 1) & hair_front & ~_ears & ((Vc > 150) | (Vc < 50) | _frag)
_frag_in = _frag & face_full
hair_front &= ~_frag_in
hair_img = BGR.copy()
# the hair's edge pixels against the face are part skin colour; once a turn slides the hair over something
# else they show as a pale fringe, so the edge band takes its colour from the hair just inside it
_band = hair_front & dil(face_vis, 2)
hair_img = fill_from(hair_img, hair_front & ~_band & ~_frag, _band | (_frag & hair_front), 3)
under_hat = hat_m & ~ero(hat_m | ~hat_zone, 0) | (hat_m & dil(hair_front, 14))
hair_dark = np.array([42, 46, 70])                 # BGR dark brown
hair_img[under_hat] = hair_dark
hf_mask = hair_front | under_hat
# the dark strands seen between the side locks and the neck hang BEHIND the neck: their own layer, drawn
# under it, so a head turn that uncovers the side of the neck doesn't drag them across it
# (only the strands hugging the neck: within ~14 px of its sides, below the jaw; a soft split so no
# straight cut shows in the locks)
_nd = np.minimum(np.abs(XX - NECK_X[0]), np.abs(XX - NECK_X[1]))
_uw = np.clip((16 - _nd) / 8, 0, 1) * np.clip((YY - 238) / 6, 0, 1) * np.clip((292 - YY) / 8, 0, 1)
_uw = _uw * (hair_front & below_jaw)
# the split itself is steep (about 2 px): a wide soft split left both halves see-through, and once the
# chin swings the front half's faded strands read as smoke over the neck. The back half starts a little
# earlier so nothing opens up between them in the front view.
_wu = np.clip((_uw - 0.3) / 0.2, 0, 1)
_wf = 1 - np.clip((_uw - 0.5) / 0.2, 0, 1)
hair_under = _wu > 0.02
# where the hair was cut away from the face the edge is a 1-px stair-step that a turn drags across bare skin
# (it reads as a smudge). Redraw it as a smooth anti-aliased contour (a blurred, re-thresholded mask) and
# give it a slightly darker rim, like the line work along a drawn lock of hair
_near = dil(face_vis, 4) & ~hat_m
_bl = cv2.GaussianBlur(hair_front.astype(np.float32), (0, 0), 1.6)
_soft = np.clip((_bl - 0.5) * 2.4 + 0.5, 0, 1)
_grow = _near & (_soft > 0.02) & ~hair_front
hair_img = fill_from(hair_img, hair_front & ~_band, _grow, 3)
_din = ndi.distance_transform_edt(_soft > 0.5)
_rim = (_near & (_din > 0) & (_din < 2.2))[..., None]
hair_img = np.where(_rim, hair_img * 0.72, hair_img).astype(np.uint8)
_hf_alpha = np.where(hair_front, F[..., 3], 255).astype(np.float32)
_hf_alpha = np.where(_near, np.minimum(_hf_alpha, _soft * 255), _hf_alpha)
hair_front = hair_front & ~(_near & (_soft <= 0.02)) | _grow
# pale specks left along that edge (skin or eye-corner bits caught in the anti-aliasing) and any
# crumbs cut off from the hair
_pale = _near & ~_ears & (cv2.cvtColor(hair_img, cv2.COLOR_BGR2HSV)[..., 2] > 165)
hair_front &= ~_pale
_thin = hair_front & ~(cv2.morphologyEx(hair_front.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0)
hair_front &= ~(_thin & dil(eye_feat, 9) & ~_corner)                 # lash flicks by the eye corners: thin, not hair
_hl, _hn = ndi.label(hair_front)
_hs = ndi.sum(np.ones_like(_hl), _hl, range(1, _hn + 1))
hair_front &= np.isin(_hl, 1 + np.where(_hs >= 20)[0])
hf_mask = hair_front | under_hat
save("hair_under", hair_img, hair_under, alpha_src=(F[..., 3] * _wu).astype(np.uint8), note="strands behind the neck")
_hf_alpha = _hf_alpha * _wf
# the bun is at the back of the head: on a turn it swings round with the skull (out on one side, in and
# behind the head on the other), so it is its own layer, drawn behind the face. It is everything left of
# a line from the hat's left end down past the side lock (the same line the rig uses), split over ~2 px.
BUN_LINE = ((445, 100), (392, 215))
(_bx1, _by1), (_bx2, _by2) = BUN_LINE
_bdx, _bdy = _bx2 - _bx1, _by2 - _by1
_bleft = -((XX - _bx1) * _bdy - (YY - _by1) * _bdx) / np.hypot(_bdx, _bdy)     # px left of the line
_wb = np.clip((_bleft + 1) / 2, 0, 1) * np.clip((252 - YY) / 4, 0, 1) * ~under_hat
_bun_a = _hf_alpha * _wb
save("hair_bun", hair_img, hf_mask & (_bun_a > 2), alpha_src=_bun_a.astype(np.uint8), note="the bun (back of the head)")
_hf_alpha = _hf_alpha * (1 - _wb)
# the lash tails at the eyes' outer corners: dark line art the hair mask picked up. They belong to the eyes,
# so they get a layer of their own that rides the face (it then mirrors with the face on a left turn)
_ec = hf_mask & (_hf_alpha > 2) & dil(eye_feat, 9) & (YY < 210) & (((XX > 560) & (Vc < 110)) | ((XX < 470) & (Vc < 70)))
_ec = dil(_ec, 2) & hf_mask & (_hf_alpha > 2) & dil(eye_feat, 11) & (YY < 212)   # with its light fringe, or that is left behind as a pale outline
_ec = dil(_ec, 1) & hf_mask & (_hf_alpha > 2)   # one px wider than the hole it leaves, so the two overlap (no seam)
_ec_a = np.where(_ec, _hf_alpha, 0)
save("eye_corner", hair_img, _ec, alpha_src=_ec_a.astype(np.uint8), note="lash tails at the eye corners")
_hf_alpha = np.where(ero(_ec, 2), 0, _hf_alpha)
save("hair_front", hair_img, hf_mask & (_hf_alpha > 2), alpha_src=_hf_alpha.astype(np.uint8),
     note="bangs, side hair, ribbon tail; extended under the hat")
# the generated back hair leaves out the bun, which turns away from it
sil = ndi.binary_fill_holes(dil((hair_front & (_wb < 0.5)) | face_full | under_hat, 2)) & ~ero(hat_m, 6)
back = np.zeros_like(BGR); back[:] = hair_dark
back = (back * (0.85 + 0.15 * np.clip((YY - 60) / 240.0, 0, 1))[..., None]).astype(np.uint8)
save("hair_back", back, ero(sil, 10), alpha_src=np.full((Hh, Ww), 255, np.uint8), note="generated back-hair silhouette")

# =========================================================== arms
ARM = dict(P=(399, 328), E=(324, 528), A=(176, 660), B=(258, 690), sh0=(403, 296), sh1=(420, 442))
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
# the wrist point is the centre of the cuff's opening: on the cut line A-B, halfway across the
# cuff's width (A-B's own midpoint sits toward one corner, the line being slanted)
for s, m in arms.items():
    E = np.array(m["E"], float); r = np.radians(m["dir"]); u = np.array([np.cos(r), np.sin(r)]); n_ = np.array([-u[1], u[0]])
    ys, xs = np.nonzero(m["fore"])
    t = (xs - E[0]) * u[0] + (ys - E[1]) * u[1]; p = (xs - E[0]) * n_[0] + (ys - E[1]) * n_[1]
    sel = t > t.max() - 20
    pc = (p[sel].min() + p[sel].max()) / 2
    A_, B_ = (ARM["A"], ARM["B"]) if s == "R" else ((MX - ARM["A"][0], ARM["A"][1]), (MX - ARM["B"][0], ARM["B"][1]))
    A_, B_ = np.array(A_, float), np.array(B_, float)
    pa, pb = (A_ - E) @ n_, (B_ - E) @ n_
    k = (pc - pa) / (pb - pa)
    m["W"] = tuple(A_ + (B_ - A_) * k)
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
    # feather the thigh's lower edge over the shin so a bent knee shows no hard cut
    feather = np.clip((KNEE + 10 - YY) / 18.0, 0, 1)
    save(f"thigh_{s}", low_img, thigh, alpha_src=(a_src * feather).astype(np.uint8))
    save(f"shin_{s}", low_img, shin, alpha_src=a_src)
    save(f"boot_{s}", BGR, boot)
pelvis = (LOWER | under_jacket) & (YY < CROTCH + 30)
save("pelvis", low_img, pelvis, alpha_src=np.where(LOWER, F[..., 3], 255).astype(np.uint8))

# =========================================================== torso (jacket, collar, neck, bell ribbon)
TORSO = FIG & ~HEAD & ~ARMS_ALL & ~LOWER
# jacket continues under hair tips that hang over the shoulders (row-wise span of the jacket)
_under = np.zeros_like(FIG)
for _y in range(284, 330):
    _xs = np.where(TORSO[_y])[0]
    if len(_xs): _under[_y, _xs.min():_xs.max() + 1] = True
_under &= HEAD & ((XX < 481) | (XX > 549))
torso_img = BGR.copy()
# shoulder sockets: jacket continues under the top of each arm
sockets = np.zeros_like(FIG)
for s, m in arms.items():
    P = m["P"]
    (x0_, y0_), (x1_, y1_) = m["s0"], m["s1"]
    dist = np.abs((x1_ - x0_) * (YY - y0_) - (y1_ - y0_) * (XX - x0_)) / np.hypot(x1_ - x0_, y1_ - y0_)
    sockets |= m["arm"] & (dist < 16) & (YY < 445)
torso_img = fill_from(torso_img, TORSO & ~dil(~TORSO, 2) & (YY > 300), sockets, 6)
torso_img = fill_from(torso_img, TORSO & ~_under, _under, 4)
# neck continues up behind the chin
# a tapered neck column from under the chin down into the collar, shaded darker toward
# the chin (its cast shadow), with soft sides and a thin darker rim like the art's line work
neck_px = TORSO & poly([(484, 252), (546, 252), (546, 276), (484, 276)]) & (Hc < 25) & (Vc > 150) & (Sc > 40)
neck_col = np.median(BGR[neck_px], axis=0) if neck_px.sum() > 10 else skin_col * 0.8
_cx = (NECK_X[0] + NECK_X[1]) / 2
# half width: 28 at the collar, widening up behind the jaw (hidden from the front) so the side of the
# neck is there when a head turn swings the chin away
_hw = 28 + 20 * (1 - np.clip((YY - 205) / 40, 0, 1))
_edge = _hw - np.abs(XX - _cx)                          # px inside the side edge
neck_m = (_edge > -1) & (YY > 196) & (YY < 300)
_shade = 0.62 + 0.3 * np.clip((YY - 236) / 30, 0, 1)
_rim = 1 - 0.35 * np.clip(1 - _edge / 2.5, 0, 1)
neck_img = np.clip(neck_col[None, None, :] * (_shade * _rim)[..., None], 0, 255).astype(np.uint8)
neck_a = (np.clip(_edge + 0.5, 0, 1) * np.clip((YY - 196) / 8, 0, 1) * 255).astype(np.uint8)
neck_ext = neck_m & ~TORSO
torso_img[neck_ext] = neck_img[neck_ext]
# bell + tie lifted off so it can sway
RIB = [(496, 284), (531, 284), (549, 322), (553, 370), (499, 370), (493, 322)]
rib = TORSO & poly(RIB)
save("ribbon", BGR, rib, note="bell + tie")
torso_img = fill_from(torso_img, TORSO & ~rib, rib & (YY > 300), 5)
# the neck is its own layer (drawn behind the jacket) so it can twist with the head: everything
# above the collar line inside the neck column, plus a strip continuing down behind the collar so
# nothing opens up when it shifts
_skin = (Hc < 25) & (Sc > 40) & (Vc > 90)
_collar_top = np.full(Ww, 10 ** 6)
NECK = np.zeros_like(FIG)
NECK_BEHIND = np.zeros_like(FIG)
for _x in range(int(_cx - 50), int(_cx + 51)):
    # the collar starts at the first non-skin pixel (its dark outline counts, except for the chin's
    # cast shadow in the middle)
    ys = [y for y in range(240, 300) if TORSO[y, _x] and not _skin[y, _x]
          and not (BGR[y, _x].max() < 70 and abs(_x - _cx) < 13 and y < 274)]
    _collar_top[_x] = ys[0] if ys else 300
_xr = np.arange(int(_cx - 50), int(_cx + 51))
_ct = _collar_top[_xr].copy()
for _i, _x in enumerate(_xr):                           # median over neighbours: no 1-px spikes
    _collar_top[_x] = int(np.median(_ct[max(0, _i - 4):_i + 5]))
    col = (TORSO | neck_ext)[:, _x]
    NECK[:_collar_top[_x], _x] = col[:_collar_top[_x]]
    NECK_BEHIND[_collar_top[_x]:_collar_top[_x] + 18, _x] = True
NECK &= YY > 196
NECK_BEHIND &= (_edge > -1) & ~NECK
neck_layer = torso_img.copy()
neck_layer[NECK_BEHIND] = neck_img[NECK_BEHIND]
# the art's neck holds the chin's cast shadow (a dark V right under the chin, with the jaw's light edge
# above it). That is part of the chin, not the neck: once the head turns or nods it was left behind on the
# neck as a stray V. So the whole column gets the plain shaded neck instead
_ncol = NECK & (_edge > -1)
neck_layer[_ncol] = neck_img[_ncol]
_neck_alpha = np.where(TORSO, F[..., 3], np.where(neck_ext, neck_a, 255)).astype(np.uint8)
_neck_alpha = np.where(NECK_BEHIND, (np.clip(_edge + 0.5, 0, 1) * 255).astype(np.uint8), _neck_alpha)
save("neck", neck_layer, NECK | NECK_BEHIND, alpha_src=_neck_alpha, note="neck (twists with the head)")
save("torso", torso_img, (TORSO | sockets | neck_ext | _under) & ~NECK,
     alpha_src=np.where(TORSO, F[..., 3], np.where(neck_ext, neck_a, 255)).astype(np.uint8), note="jacket, collar; sockets filled")

meta = dict(frame=[Ww, Hh], face_cx=FACE_CX, eyes=eye_info,
            arms={s: dict(P=list(map(float, m["P"])), E=list(map(float, m["E"])), W=list(map(float, m["W"])), dir=m["dir"]) for s, m in arms.items()},
            legs=dict(crotch=CROTCH, knee=KNEE, ankle=ANKLE, hipR=[456, CROTCH - 20], hipL=[568, CROTCH - 20]))
json.dump(dict(layers=layers, meta=meta), open(os.path.join(OUT, "layers.json"), "w"), indent=1)
print(len(layers), "layers")
