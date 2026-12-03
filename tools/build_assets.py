"""Stage 2: turn the raw cut-outs (build/raw) into Demi's named, rig-ready assets.

Covers the cleanup the guide calls out:
  * descriptive filenames, Demi's anatomical left/right (_L = her left = viewer's right)
  * head: baked-in ears cut away (separate ears go behind), nose highlight removed
  * hat: dark underside/shadow strokes removed
  * eyes: sclera / upper lash split, iris with baked pupil + reflections painted out
  * jacket: sleeves removed and the cut edges re-outlined
  * arms: straight arm split into upper arm / forearm / cuff; paired hand sprites split
  * trousers: split into pelvis + thigh/shin per leg
  * generated pieces the sheets lack: blush, frown, filled pupil, mirrored counterparts
Writes assets/*.png and assets/manifest.json (size + notes per asset).
"""
import os, json
import numpy as np, cv2

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "build/raw")
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)
manifest = {}


def raw(name):
    return cv2.imread(os.path.join(RAW, name + ".png"), cv2.IMREAD_UNCHANGED)


def trim(im, pad=2):
    a = im[..., 3] > 8
    ys, xs = np.where(a)
    if len(xs) == 0:
        return im
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, im.shape[0])
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, im.shape[1])
    return im[y0:y1, x0:x1]


def save(name, im, note="", keep=False):
    if not keep:
        im = trim(im)
    cv2.imwrite(os.path.join(OUT, name + ".png"), im)
    manifest[name] = dict(w=int(im.shape[1]), h=int(im.shape[0]), note=note)
    return im


def poly_mask(shape, pts):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m > 0


def cut(im, pts, outline=(30, 34, 32), width=2):
    """Remove the polygon from the sprite and draw a fresh outline along the cut."""
    im = im.copy()
    region = poly_mask(im.shape, pts)
    solid = im[..., 3] > 128
    removed = solid & region
    im[region] = 0
    keep = im[..., 3] > 128
    near = cv2.dilate(removed.astype(np.uint8), np.ones((2 * width + 1, 2 * width + 1), np.uint8)) > 0
    seam = keep & near
    im[seam, :3] = outline
    im[seam, 3] = 255
    return im


def inpaint(im, mask, radius=5):
    out = im.copy()
    out[..., :3] = cv2.inpaint(im[..., :3], mask.astype(np.uint8) * 255, radius, cv2.INPAINT_TELEA)
    return out


def flip(im):
    return im[:, ::-1].copy()


def col_split(im, x):
    a, b = im.copy(), im.copy()
    a[:, x:] = 0
    b[:, :x] = 0
    return a, b


# ---------------------------------------------------------------- Sheet 1: head
head = raw("s1_01")                                     # 240 x 262
left_cut = [(0, 112), (16, 112), (19, 125), (25, 145), (34, 168), (45, 196), (50, 214), (0, 214)]
right_cut = [(240, 112), (224, 112), (221, 125), (215, 145), (206, 168), (195, 196), (190, 214), (240, 214)]
for pts in (left_cut, right_cut):
    band = poly_mask(head.shape, [(x + (12 if x < 120 else -12), y) for x, y in pts]) & ~poly_mask(head.shape, pts)
    band &= head[..., 3] > 128
    head = inpaint(head, band & (np.arange(262)[:, None] > 125) & (np.arange(262)[:, None] < 210), 6)
    head = cut(head, pts, outline=(28, 22, 24))
nose_hi = poly_mask(head.shape, [(112, 188), (130, 188), (130, 218), (112, 218)]) & (head[..., :3].min(2) > 225)
nose_hi = cv2.dilate(nose_hi.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
head = inpaint(head, nose_hi, 4)
save("head_base", head, "bald face; baked ears + nose highlight removed")
save("ear_R", raw("s1_03"), "Demi's right ear (screen left)")
save("ear_L", raw("s1_04"), "Demi's left ear (screen right)")
save("nose", raw("s1_05"), "nose highlight / tip")
save("neck", raw("s1_02"))
save("chin_shadow", raw("s1_06"), "lower facial shading")
save("chin_shadow_small", raw("s1_07"))


def blush(w=60, h=26):
    yy, xx = np.mgrid[0:h, 0:w]
    d = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
    a = np.clip(1 - d, 0, 1) ** 1.6
    im = np.zeros((h, w, 4), np.uint8)
    im[..., :3] = (140, 130, 235)                      # BGR soft pink
    im[..., 3] = (a * 200).astype(np.uint8)
    hatch = ((xx + yy) % 7 == 0) & (d < 0.45)          # anime blush hatching
    im[hatch, :3] = (110, 95, 215)
    im[hatch, 3] = np.maximum(im[hatch, 3], 170)
    return im


save("blush_R", blush(), "generated (sheet blush is a soft glow, not extractable)", keep=True)
save("blush_L", flip(blush()), "generated", keep=True)

# hat: drop the dark underside strokes below the gold band
hat = raw("s1_00")
hb = hat[..., :3].astype(int)
gold = (hb[..., 2] > 150) & (hb[..., 2] - hb[..., 0] > 60) & (hat[..., 3] > 128)   # BGR: red high, blue low
yy = np.arange(hat.shape[0])
for x in range(70, hat.shape[1]):
    ys = np.where(gold[:, x])[0]
    if len(ys):
        hat[yy > ys.max() + 5, x] = 0
    elif x > 280:
        hat[yy > 100, x] = 0
n, lab, st, _ = cv2.connectedComponentsWithStats((hat[..., 3] > 40).astype(np.uint8))
big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
hat[(lab != big)] = 0
save("hat", hat, "underside shadow removed")

# hair
save("hair_rear_gathered", raw("s1_09"), "gathered rear hair + green ribbon")
save("hair_back", raw("s1_13"), "large rounded rear mass")
save("hair_bangs_main", raw("s1_08"), "large swept fringe")
save("hair_side_R", raw("s1_10"), "framing lock, screen left")
save("hair_side_L", raw("s1_12"), "framing lock, screen right")
save("hair_strand_01", raw("s1_11"))
for i, rid in enumerate(["s1_15", "s1_16", "s1_14", "s1_17"], 2):
    save(f"hair_strand_{i:02d}", raw(rid))

# eyes: R = screen-left set, L = screen-right set
EYES = dict(R=dict(white="s1_22", iris="s1_21", hl="s1_25", hs="s1_34", lid="s1_19", lash="s1_31", closed="s1_38"),
            L=dict(white="s1_23", iris="s1_20", hl="s1_24", hs="s1_33", lid="s1_18", lash="s1_32", closed="s1_39"))
for side, e in EYES.items():
    w = raw(e["white"])
    g = w[..., :3].astype(int).mean(2)
    solid = w[..., 3] > 60
    xs = np.where(solid.any(0))[0]
    corner_y = max(np.where(solid[:, xs[2]])[0].mean(), np.where(solid[:, xs[-3]])[0].mean())
    upper = np.arange(w.shape[0])[:, None] <= corner_y + 3
    dark = (g < 110) & solid & upper                 # only the upper lash line; lower outline stays
    above = np.zeros_like(dark)                      # lash + everything above it, per column
    for x in range(w.shape[1]):
        ys = np.where(dark[:, x])[0]
        if len(ys):
            above[:ys.max() + 1, x] = True
    lash = w.copy(); lash[~above] = 0
    sclera = w.copy(); sclera[above] = 0             # sclera doubles as the eye clipping mask
    save(f"eye_white_{side}", sclera, "sclera + clipping mask", keep=True)
    save(f"upper_lash_{side}", lash, "lash layer, same frame as eye_white", keep=True)
    iris = raw(e["iris"])
    ig = iris[..., :3].astype(int)
    lum = ig.mean(2)
    h, wd = lum.shape
    yy, xx = np.mgrid[0:h, 0:wd]
    centre = ((xx - wd / 2) / (wd * 0.36)) ** 2 + ((yy - h / 2) / (h * 0.40)) ** 2 < 1
    pupil = (lum < 55) & centre
    hilite = (lum > 175) & (iris[..., 3] > 200) & centre
    pm = cv2.dilate((pupil | hilite).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    clean = inpaint(iris, pm, 7)
    save(f"iris_{side}", clean, "baked pupil + reflections painted out")
    save(f"iris_baked_{side}", iris, "original iris with baked pupil")
    ys, xs = np.where(pupil)
    pw, ph = xs.max() - xs.min() + 3, ys.max() - ys.min() + 3
    p = np.zeros((ph + 4, pw + 4, 4), np.uint8)
    cv2.ellipse(p, (int(pw + 4) // 2, int(ph + 4) // 2), (int(pw) // 2, int(ph) // 2), 0, 0, 360, (18, 26, 14, 255), -1, cv2.LINE_AA)
    save(f"pupil_{side}", p, "generated filled pupil sized from baked one", keep=True)
    save(f"pupil_ring_{side}", raw("s1_27" if side == "R" else "s1_28"), "sheet's open pupil ring")
    save(f"eye_highlight_main_{side}", raw(e["hl"]))
    save(f"eye_highlight_small_{side}", raw(e["hs"]))
    save(f"upper_eyelid_{side}", raw(e["lid"]))
    save(f"eye_crease_{side}", raw(e["lash"]), "thin lash/crease line")
    save(f"eye_closed_{side}", raw(e["closed"]))

# eyebrows: three sheet pairs; screen-left of each pair = R
for nm, (r, l) in dict(neutral=("s1_44", "s1_45"), raised=("s1_47", "s1_46"), lowered=("s1_42", "s1_43")).items():
    save(f"eyebrow_{nm}_R", raw(r)); save(f"eyebrow_{nm}_L", raw(l))

# mouth parts
save("mouth_cavity", raw("s1_53")); save("teeth_upper", raw("s1_57")); save("teeth_lower", raw("s1_64"))
save("tongue", raw("s1_59"))
MOUTHS = dict(neutral="s1_60", closed_smile="s1_70", smile_line="s1_58", small_open="s1_56",
              wide_small="s1_69", wide_medium="s1_68", wide_large="s1_52", round_small="s1_51",
              round_medium="s1_49", round_large="s1_50", pursed="s1_54", smile_open="s1_55",
              grin="s1_61", laugh="s1_66", surprise="s1_48", open_alt_01="s1_67",
              open_alt_02="s1_65", open_alt_03="s1_62", open_alt_04="s1_63")
for k, v in MOUTHS.items():
    save(f"mouth_{k}", raw(v))
save("mouth_frown", raw("s1_60")[::-1].copy(), "generated: neutral mouth flipped")

# ---------------------------------------------------------------- Sheet 2: body
jf = raw("s2_01")                                        # 302 x 364
jf = cut(jf, [(0, 0), (56, 0), (56, 58), (60, 100), (68, 150), (85, 182), (93, 200), (96, 240),
              (85, 258), (66, 274), (53, 300), (48, 336), (0, 364)])
jf = cut(jf, [(302, 0), (248, 0), (248, 58), (244, 100), (238, 150), (228, 185), (222, 205), (222, 240),
              (232, 262), (247, 290), (257, 320), (262, 342), (302, 364)])
# lift the bell + tie ribbon off the jacket so it can sway (Ribbon_Sway)
rib_poly = [(138, 38), (162, 38), (168, 62), (173, 105), (127, 105), (132, 66), (136, 60)]
rm = poly_mask(jf.shape, rib_poly) & (jf[..., 3] > 0)
rib = np.zeros_like(jf); rib[rm] = jf[rm]
save("ribbon_baked", rib[38:106, 128:174], "bell + tie lifted from jacket_front; pivot (22,2)", keep=True)
under = cv2.dilate(rm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
jf = inpaint(jf, under & (np.arange(jf.shape[0])[:, None] > 44), 6)
jf[under & (np.arange(jf.shape[0])[:, None] > 44), :3] = (jf[under & (np.arange(jf.shape[0])[:, None] > 44), :3] * 0.8).astype(np.uint8)
save("jacket_front", jf, "sleeves removed, cut edges re-outlined, ribbon lifted", keep=True)
save("jacket_front_with_sleeves", raw("s2_01"), "original, for reference only")
both = raw("s2_00")
a, b = col_split(both, 292)
save("jacket_back", a); save("jacket_side_01", b); save("jacket_side_02", raw("s2_02"))
save("shirt_base", raw("s2_03")); save("collar_R", raw("s2_07")); save("collar_L", raw("s2_08"))
save("neck_ribbon", raw("s2_05")); save("name_badge", raw("s2_13"))
save("waist_trim_R", raw("s2_18")); save("waist_trim_L", raw("s2_19"))
for i, rid in enumerate(["s2_06", "s2_04", "s2_10", "s2_09", "s2_11", "s2_12"], 1):
    save(f"button_{i:02d}", raw(rid))
save("jacket_flap_R", raw("s2_15")); save("jacket_flap_L", raw("s2_14"))
save("jacket_panel_R", raw("s2_16")); save("jacket_panel_L", raw("s2_17"))

# arms (sheet draws them horizontally, shoulder at x=0)
for side, rid, j1, j2 in (("R", "s2_35", 129, 194), ("L", "s2_36", 116, 202)):
    arm = raw(rid)
    up, rest = col_split(arm, j1 + 4)                    # +4: upper arm keeps its rounded end
    up[:, :] = arm; up[:, j1 + 4:] = 0
    fore, cuff = col_split(rest, j2)
    fore[:, j1 - 2:j1 + 4] = arm[:, j1 - 2:j1 + 4]       # forearm starts under the elbow
    save(f"upper_arm_{side}", up, "horizontal, shoulder at left", keep=True)
    save(f"forearm_{side}", fore, "same frame as upper_arm", keep=True)
    save(f"cuff_{side}", cuff, "same frame as upper_arm", keep=True)
    save(f"arm_straight_{side}", arm, "complete straight arm (sheet)")
sh = raw("s2_20"); s0, s1_ = col_split(sh, 56)
save("shoulder_R", s0, "skin joint foundation (hidden)"); save("shoulder_L", flip(trim(s0)))
save("arm_bent_R", raw("s2_51"), "premade bent arm with cuff"); save("arm_bent_L", flip(raw("s2_51")))
save("upper_arm_alt_R", s1_, "sheet's separate upper arm segment"); save("forearm_alt_R", raw("s2_31"))

# hands: (raw id, name, has natural mirror?)
HANDS = dict(hand_point="s2_22", hand_grip_R="s2_23", hand_grip_L="s2_24", hand_resting_R="s2_25",
             hand_resting_L="s2_26", hand_resting_alt="s2_27", hand_relaxed_R="s2_28", hand_relaxed_L="s2_29",
             hand_loose="s2_30", hand_fist_R="s2_32", hand_fist_L="s2_33", hand_ok="s2_38",
             hand_thumbsup="s2_39", hand_peace="s2_40", hand_idea="s2_41", hand_back_R="s2_42",
             hand_back_L="s2_43", hand_fist_raised="s2_44", hand_present_R="s2_45", hand_present_L="s2_46",
             hands_clasped="s2_52", hand_bent_wrist="s2_54")
for k, v in HANDS.items():
    save(k, raw(v))
for k in ("hand_point", "hand_loose", "hand_ok", "hand_thumbsup", "hand_peace", "hand_idea", "hand_fist_raised",
          "hand_resting_alt"):
    im = cv2.imread(os.path.join(OUT, k + ".png"), cv2.IMREAD_UNCHANGED)
    save(k + "_mirror", flip(im), "mirrored counterpart (generated)")
p37 = raw("s2_37"); a, b = col_split(p37, 61)
save("hand_wave_R", a, "split from paired open hands"); save("hand_wave_L", b)
save("hands_open_pair", p37)
p34 = raw("s2_34"); a, b = col_split(p34, 48)
save("hand_palm_R", a, "split from palms-together pair"); save("hand_palm_L", b)
save("hands_palms_pair", p34)

# trousers: pelvis + per-leg thigh/shin from the front view
tf = raw("s2_49")
al = tf[..., 3] > 128
H, W = al.shape
runs = []
for y in range(H):
    xs = np.where(al[y])[0]
    gaps = np.where(np.diff(xs) > 2)[0] if len(xs) else []
    runs.append(len(gaps))
crotch = next(y for y in range(H) if runs[y] >= 1 and all(r >= 1 for r in runs[y:y + 20]))
row = np.where(al[crotch + 10])[0]
gap = np.where(np.diff(row) > 2)[0][0]
midx = int((row[gap] + row[gap + 1]) / 2)
knee = int(crotch + (H - crotch) * 0.47)
save("trousers_front", tf, keep=True)
pel = tf.copy(); pel[crotch + 14:] = 0
save("pelvis", pel, f"trousers top; crotch y={crotch}", keep=True)
for side, xs in (("R", slice(0, midx)), ("L", slice(midx, W))):
    leg = np.zeros_like(tf); leg[:, xs] = tf[:, xs]
    th = leg.copy(); th[:crotch - 20] = 0; th[knee + 6:] = 0
    shn = leg.copy(); shn[:knee - 8] = 0
    save(f"thigh_{side}", th, "same frame as trousers_front", keep=True)
    save(f"shin_{side}", shn, "same frame as trousers_front", keep=True)
manifest["_trousers"] = dict(crotch=crotch, knee=knee, midx=midx)
save("trousers_back", raw("s2_50")); save("trousers_side_01", raw("s2_47")); save("trousers_side_02", raw("s2_48"))
for nm, rid in dict(thigh_alt_R="s2_55", thigh_alt_L="s2_57", knee_overlap_R="s2_59", knee_overlap_L="s2_60",
                    leg_bent_R="s2_53", leg_bent_L="s2_56", leg_bent_large_R="s2_61", leg_bent_large_L="s2_63",
                    shin_alt_R="s2_62", knee_alt="s2_58").items():
    save(nm, raw(rid))

# boots: sheet row = front, side, back pair, angled...
for nm, rid in dict(boot_front_R="s2_64", boot_front_L="s2_69", boot_side_R="s2_70", boot_side_L="s2_65",
                    boot_back_R="s2_67", boot_angle_R="s2_68", boot_angle_L="s2_66", boot_angle_alt="s2_71").items():
    save(nm, raw(rid))
save("boot_back_L", flip(raw("s2_67")), "mirrored")

json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
print(len(manifest), "assets")
