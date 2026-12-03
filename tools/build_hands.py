"""Cut the hand library cleanly from the body sheet -> assets/hands/*.png + hands.json.

Why this exists: the first cut of the sheet's hands (assets/hand_*.png) was cropped
tight, so paired hands were sliced off on one side, background fragments were left
in, and most hands end at the knuckles with no wrist at all. Fitted into a sleeve,
the hand then either floated off the cuff or showed its own cut edge.

For every hand this tool:
  1. re-cuts it from source/sheet2_body.png. The inside is everything enclosed by
     the hand's own dark outline (the sheet's soft matte only picks the region), and
     the outer edge is anti-aliased by un-mixing the outline from the local
     background, so it sits cleanly on any colour;
  2. for the paired drawings (open hands, palms together) keeps one hand only, cut
     along the outline the two share, above the point where the wrists cross;
  3. gives it a glove wrist: from a base line across the hand where the wrist
     leaves it, a tapered glove tube (white, with the sheet's outline on both sides)
     runs back toward the arm. The first few pixels show between the cuff and the
     hand; the rest stays hidden inside the sleeve, so the hand can turn at the
     wrist without its end ever showing;
  4. writes the fitting data the rig needs: the point on the wrist axis that sits at
     the cuff mouth, the wrist axis angle, and the scale that makes the wrist the
     same width as her own glove wrist (36 px in the reference frame).

Every hand is also written mirrored (`_m`), with mirrored fitting data.
"""
import os, json, math
import numpy as np, cv2
from scipy import ndimage as ndi

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "assets/hands")
os.makedirs(OUT, exist_ok=True)
S = cv2.imread(os.path.join(ROOT, "source/sheet2_body.png"), cv2.IMREAD_UNCHANGED)
BGR = S[..., :3].astype(np.float32)
A = S[..., 3].astype(np.float32) / 255
L = BGR.mean(axis=2)
WRIST_W = 36.0          # her own glove wrist, reference-frame px (measured just past the cuff)
OUTLINE = np.array([34, 28, 30], np.float32)      # BGR of the sheet's line work

# background estimate (the sheet's backdrop where the matte is empty), smooth
_bgm = (A < 0.03).astype(np.float32)
_k = 41
BG = cv2.blur(BGR * _bgm[..., None], (_k, _k)) / np.maximum(cv2.blur(_bgm, (_k, _k)), 1e-3)[..., None]
for _ in range(3):   # fill where no backdrop was near
    hole = cv2.blur(_bgm, (_k, _k)) < 0.02
    BG[hole] = cv2.blur(BG, (_k * 2 + 1, _k * 2 + 1))[hole]
BGL = BG.mean(axis=2)


def poly(pts, shape):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m > 0


# ------------------------------------------------------------------ specs
# box: sheet region (x0, y0, x1, y1); keep: optional polygon (sheet coords) the hand must lie in;
# base: two sheet points across the hand where the wrist leaves it (order doesn't matter);
# toward: a sheet point on the arm side of the base line (where the wrist goes);
# taper: wrist width at the cuff / base width;  show: visible wrist length (ref px) between cuff and base
# own_wrist: the drawing already has a glove wrist up to the base line (wave/palm/thumbs-up...)
SPECS = {
    # ---- open hands, palm toward the viewer, fingers up (left hand of each paired drawing)
    "wave":       dict(box=(1398, 474, 1468, 580), keep=[(1396, 468), (1466, 468), (1466, 546), (1462, 576), (1396, 576)],
                       base=[(1424, 568), (1464, 568)], toward=(1440, 600), cut=True, scale=1.15),
    "palm":       dict(box=(1132, 462, 1181, 580), keep=[(1128, 458), (1179, 458), (1179, 576), (1128, 576)],
                       base=[(1140, 566), (1181, 566)], toward=(1160, 600), cut=True, scale=1.15),
    # ---- palm up, cupped, fingers pointing outward (wrist at the inner edge)
    "present_l":  dict(box=(1243, 520, 1313, 584), base=[(1301, 540), (1301, 580)], toward=(1330, 560), cut=True, scale=1.2),
    "present_r":  dict(box=(1319, 520, 1391, 584), base=[(1331, 540), (1331, 580)], toward=(1300, 560), cut=True, scale=1.2),
    # ---- fists / thumbs
    "thumbsup":   dict(box=(566, 492, 618, 592), base=[(572, 580), (604, 580)], toward=(588, 620), scale=1.25),
    "idea":       dict(box=(629, 498, 691, 612), base=[(638, 592), (674, 592)], toward=(655, 625), cut=True, scale=1.08),
    "fist_raised": dict(box=(711, 505, 777, 613), base=[(724, 596), (770, 596)], toward=(748, 625), cut=True, scale=0.92),
    "peace":      dict(box=(796, 491, 863, 616), base=[(804, 600), (846, 600)], toward=(825, 630), cut=True, scale=1.0),
    "ok":         dict(box=(879, 490, 970, 614), base=[(894, 600), (944, 600)], toward=(918, 630), cut=True, scale=0.85),
    # hanging fists, wrist up
    "back_r":     dict(box=(982, 501, 1046, 591), base=[(985, 522), (1043, 522)], toward=(1012, 490), cut=True, scale=0.9),
    "back_l":     dict(box=(1055, 501, 1117, 590), base=[(1056, 522), (1114, 522)], toward=(1085, 490), cut=True, scale=0.9),
    "fist_r":     dict(box=(1267, 388, 1337, 457), base=[(1272, 404), (1334, 404)], toward=(1300, 370), cut=True, scale=0.8),
    "fist_l":     dict(box=(1339, 388, 1411, 454), base=[(1342, 404), (1406, 404)], toward=(1372, 370), cut=True, scale=0.8),
    # ---- open hands hanging, wrist up
    "relaxed_r":  dict(box=(1412, 376, 1519, 474), base=[(1445, 391), (1500, 391)], toward=(1472, 350), cut=True, scale=0.92),
    "relaxed_l":  dict(box=(558, 377, 664, 470), base=[(603, 390), (648, 390)], toward=(628, 350), cut=True, scale=0.92),
    "loose":      dict(box=(687, 377, 773, 471), base=[(694, 389), (744, 389)], toward=(718, 350), cut=True, scale=0.95),
    "resting_r":  dict(box=(787, 375, 849, 474), base=[(800, 390), (846, 390)], toward=(823, 350), cut=True, scale=0.9),
    "resting_alt": dict(box=(864, 375, 927, 472), base=[(860, 390), (909, 390)], toward=(885, 350), cut=True, scale=0.9),
    "resting_l":  dict(box=(1021, 374, 1086, 474), base=[(1024, 393), (1066, 393)], toward=(1040, 355), cut=True, scale=0.9),
    "point":      dict(box=(945, 366, 1015, 478), base=[(974, 390), (1011, 404)], toward=(1012, 362), cut=True, scale=0.9),
}
json.dump({}, open(os.path.join(OUT, "_placeholder.json"), "w"))


def extract(name, sp):
    x0, y0, x1, y1 = sp["box"]
    pad = 6
    X0, Y0, X1, Y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    sub = (slice(Y0, Y1), slice(X0, X1))
    c = BGR[sub]; l = L[sub]; a = A[sub]; bgl = BGL[sub]; bg = BG[sub]
    H, W = l.shape
    roi = cv2.dilate((a > 0.35).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if "keep" in sp:
        roi &= poly([(px - X0, py - Y0) for px, py in sp["keep"]], (H, W))
    dark = (l < np.minimum(110, bgl - 45)) & roi
    light = (l > bgl + 18) & roi & (a > 0.6)
    body = cv2.morphologyEx((dark | light).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    inside = ndi.binary_fill_holes(body) & roi
    # holes that are really backdrop (OK ring, gaps between touching fingers)
    lbl, n = ndi.label(inside & ~body)
    for i in range(1, n + 1):
        m = lbl == i
        # the sheet's matte says whether a hole is backdrop (the OK ring) or glove in shadow
        if m.sum() > 12 and a[m].mean() < 0.4:
            inside &= ~m
    # largest piece only
    lbl, n = ndi.label(inside)
    if n > 1:
        inside = lbl == (1 + np.argmax(ndi.sum(inside, lbl, range(1, n + 1))))
    # anti-aliased rim: pixels just outside, partly covered by the outline
    ring = (cv2.dilate(inside.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~inside & roi
    rim_a = np.clip((bgl - l) / np.maximum(bgl - OUTLINE.mean(), 1), 0, 1)
    alpha = np.where(inside, 1.0, np.where(ring, rim_a, 0.0))
    rgb = np.where(inside[..., None], c, OUTLINE)
    # interior edge pixels of the outline still carry a little backdrop: darken toward the line colour
    edge_in = inside & ~ndi.binary_erosion(inside)
    rgb[edge_in] = np.minimum(rgb[edge_in], (c[edge_in] * 0.5 + OUTLINE * 0.5))
    if "keep" in sp:
        # the cut along the shared outline needs a line of its own
        kp = poly([(px - X0, py - Y0) for px, py in sp["keep"]], (H, W))
        cut = inside & ~ndi.binary_erosion(kp, iterations=2)
        rgb[cut] = OUTLINE
    return rgb, alpha, (X0, Y0)


def add_wrist(rgb, alpha, org, sp):
    """put a tapered glove wrist on the hand; returns new image + fit data"""
    (b1, b2), tw = sp["base"], sp["toward"]
    b1 = np.array(b1, float) - org; b2 = np.array(b2, float) - org; tw = np.array(tw, float) - org
    mid = (b1 + b2) / 2
    along = b2 - b1; along /= np.linalg.norm(along)
    nrm = np.array([-along[1], along[0]])
    if np.dot(tw - mid, nrm) < 0: nrm = -nrm            # nrm points toward the arm
    scale = sp["scale"]                                  # sprite px -> reference px
    H, W = alpha.shape
    def a_at(p):
        x, y = int(round(p[0])), int(round(p[1]))
        return alpha[y, x] if 0 <= x < W and 0 <= y < H else 0.0
    # where the hand's own outline is along the base line (its true width there)
    e1 = e2 = 0.0
    while a_at(mid - along * (e1 + 0.5)) > 0.5 and e1 < 200: e1 += 0.5
    while a_at(mid + along * (e2 + 0.5)) > 0.5 and e2 < 200: e2 += 0.5
    if e1 + e2 < 6: e1 = e2 = np.linalg.norm(np.array(sp["base"][1]) - np.array(sp["base"][0])) / 2
    mid = mid + along * (e2 - e1) / 2                    # centre the base on the hand
    wb = e1 + e2
    cut = sp.get("cut", False)
    if cut:
        YY, XX = np.mgrid[0:H, 0:W]
        t0 = (XX - mid[0]) * nrm[0] + (YY - mid[1]) * nrm[1]
        alpha = np.where(t0 > 0.5, 0.0, alpha)
        edge_hand = 0.0
    else:
        edge_hand = 0.0                                  # how far the hand reaches past the base line
        while a_at(mid + nrm * (edge_hand + 0.5)) > 0.5 and edge_hand < 200: edge_hand += 0.5
    wt = WRIST_W / scale                                 # wrist width at the cuff, sprite px
    show = 6 / scale                                     # visible wrist between hand and cuff
    mouth_t = edge_hand + show
    stub = 50 / scale                                    # hidden part, inside the sleeve
    Lw = mouth_t + stub
    taper_len = max(mouth_t + 8 / scale, 1)
    # grow the canvas so the wrist fits
    tip = [mid + nrm * Lw + along * wt * 0.6, mid + nrm * Lw - along * wt * 0.6,
           mid + along * wb * 0.6, mid - along * wb * 0.6]
    allx = [0, W] + [p[0] for p in tip]; ally = [0, H] + [p[1] for p in tip]
    ox = int(math.ceil(max(0, -min(allx)))) + 3; oy = int(math.ceil(max(0, -min(ally)))) + 3
    NW = int(math.ceil(max(allx))) + ox + 3; NH = int(math.ceil(max(ally))) + oy + 3
    hand = np.zeros((NH, NW, 3), np.float32); hand[:] = OUTLINE; ha = np.zeros((NH, NW), np.float32)
    hand[oy:oy + H, ox:ox + W] = rgb; ha[oy:oy + H, ox:ox + W] = alpha
    mid = mid + np.array([ox, oy], float)
    YY, XX = np.mgrid[0:NH, 0:NW]
    t = (XX - mid[0]) * nrm[0] + (YY - mid[1]) * nrm[1]       # >0 toward the arm
    s = (XX - mid[0]) * along[0] + (YY - mid[1]) * along[1]   # across the wrist
    # glove colour near the base
    lum = hand.mean(axis=2)
    near = (t > -16) & (t < -2) & (np.abs(s) < wb / 2 - 3) & (ha > 0.95)
    pick = near & (lum > np.percentile(lum[near], 50)) if near.sum() > 10 else near
    glove = np.median(hand[pick], axis=0) if pick.sum() > 5 else np.array([236, 232, 236], np.float32)
    shade = np.array([205, 196, 200], np.float32)                 # the sheet's lavender glove shadow (BGR)
    # tube half-width: from the hand's base width down to the wrist width, then constant
    f = np.clip(t / taper_len, 0, 1); f = f * f * (3 - 2 * f)
    hw = wb / 2 + (wt / 2 - wb / 2) * f
    lw = max(1.2, 1.7 / scale)                                    # line weight, sprite px
    span = (t > -2) & (t <= Lw)
    inside = span & (np.abs(s) <= hw)
    k = np.clip(np.abs(s) / np.maximum(hw, 1), 0, 1)
    sideshade = np.clip(0.5 + 0.5 * s / np.maximum(hw, 1), 0, 1)       # one side in shadow
    col = glove[None, None, :] * (1 - 0.35 * sideshade[..., None] * k[..., None]) + shade[None, None, :] * 0.35 * sideshade[..., None] * k[..., None]
    # anti-aliased line along both sides: blend toward the line colour by coverage
    line = np.clip(np.abs(s) - (hw - lw) + 0.5, 0, 1)
    col = col * (1 - line[..., None]) + OUTLINE[None, None, :] * line[..., None]
    ta = np.where(span, np.clip(hw + 0.5 - np.abs(s), 0, 1), 0.0)
    # composite: hand over tube (the tube is behind the hand)
    R = hand * ha[..., None] + col * (ta * (1 - ha))[..., None]
    Al = ha + ta * (1 - ha)
    R = R / np.maximum(Al, 1e-3)[..., None]
    if cut:
        # the cut edge of the hand is the wrist itself: no line across it
        seam = (np.abs(t) < 2.0) & (np.abs(s) < hw - lw) & inside
        R[seam] = col[seam]
    mouth = mid + nrm * mouth_t
    ang = math.degrees(math.atan2(-nrm[1], -nrm[0]))
    return R, np.clip(Al, 0, 1), dict(mouth=[round(float(mouth[0]), 2), round(float(mouth[1]), 2)], dir=round(ang, 2),
                                      scale=round(float(scale), 4))


def save(name, R, Al, fit, meta):
    img = np.dstack([np.clip(R, 0, 255), np.clip(Al * 255, 0, 255)]).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, f"{name}.png"), img)
    meta[name] = dict(fit, w=int(img.shape[1]), h=int(img.shape[0]))
    m = img[:, ::-1]
    cv2.imwrite(os.path.join(OUT, f"{name}_m.png"), m)
    meta[name + "_m"] = dict(mouth=[round(img.shape[1] - fit["mouth"][0], 2), fit["mouth"][1]],
                             dir=round(180 - fit["dir"], 2), scale=fit["scale"], w=meta[name]["w"], h=meta[name]["h"])


if __name__ == "__main__":
    import sys
    meta = {}
    only = sys.argv[1:]
    for name, sp in SPECS.items():
        if only and name not in only: continue
        rgb, al, org = extract(name, sp)
        R, Al, fit = add_wrist(rgb, al, org, sp)
        save(name, R, Al, fit, meta)
        print(name, fit)
    os.remove(os.path.join(OUT, "_placeholder.json"))
    json.dump(meta, open(os.path.join(OUT, "hands.json"), "w"), indent=1)
