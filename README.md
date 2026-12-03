# Demi — 2D puppet rig

Demi, the mobile assistant avatar, assembled from the two generated asset sheets
following the *Demi — 2D Character Assembly and Animation Guide*. She is a modular
2D puppet: separate sprites in a parent/child skeleton, driven by normalized
parameters, with an idle/behavior layer on top.

Open `index.html` through any static web server. ES modules don't load from
`file://`. The page has four tabs:

- **States**: the 19 behavioral states.
- **Speak**: lip sync from text, using the device's text-to-speech when available.
- **Parameters**: a slider for every control in guide §20.
- **Checklist**: the guide's 29-item checklist, saved per browser.

## Layout

| Path | What |
| --- | --- |
| `source/` | The original reference and two sheets (input) |
| `tools/segment.py` | Background/piece segmentation (flood-fill from the border; outlines block it) |
| `tools/extract_raw.py` | Stage 1: every piece → `build/raw/*.png` (halo peel + anti-aliased edge) |
| `tools/build_assets.py` | Stage 2: naming, cleanup, splits, reconstruction → `assets/*.png` + `manifest.json` |
| `assets/` | 173 rig-ready transparent PNGs |
| `js/rig-runtime.js` | Generic skeletal sprite renderer (Canvas 2D, no dependencies) |
| `js/demi-rig.js` | Demi's hierarchy, parameters, drivers, eyes, mouth, hand library |
| `js/demi-behavior.js` | Idle life, behavioral states, gestures, lip sync |
| `tools/shoot.cjs`, `tools/test_speech.cjs` | Headless Playwright screenshot / smoke test |

Rebuild the assets with `python3 tools/extract_raw.py && python3 tools/build_assets.py`. This needs `opencv-python-headless`, `scipy` and `numpy`.

## Naming

`_R` / `_L` are **Demi's anatomical sides**, so `_R` appears on the viewer's left.
Asset names follow the guide (`head_base`, `hair_bangs_main`, `eye_white_L`,
`iris_R`, `upper_arm_L`, `hand_thumbsup`, `boot_front_R`, …). `manifest.json`
records each asset's size and a note on any processing.

## What was done to the source art (guide §1 "Important")

The sheets are source artwork, not atlases. These fixes are in `build_assets.py`:

- **Background and glow**: removed by segmentation. Light halo pixels are peeled back to the dark outline, and a 1 px edge is re-anti-aliased against the estimated local background.
- **Head**: the bald head had ears baked in. They are cut away, the cheek contour is re-outlined, and the ear shading is in-painted. The separate ear sprites sit behind the face. The baked nose highlight is removed so it doesn't duplicate `nose.png`.
- **Hat**: the dark underside/shadow strokes are removed below the gold band.
- **Eyes**:
  - `eye_white` is split into a sclera, which doubles as the clipping mask, and an `upper_lash` layer.
  - The iris's baked pupil and reflections are painted out. `iris_baked_*` keeps the original.
  - A filled `pupil_*` is generated, because the sheet's pupil is an open ring. This allows genuine dilation (`Pupil_Size`).
- **Jacket**:
  - Both sleeves are cut off the front jacket and the cut edges re-outlined (guide §10: no animated arms over baked arms).
  - The bell and tie ribbon are lifted into `ribbon_baked` so they can sway.
  - The back jacket and one side view were fused on the sheet and are split apart.
- **Arms**: the straight arm is split into `upper_arm`, `forearm` and `cuff`, all in the same frame. The cuff overlaps the hand.
- **Hands**:
  - The paired open hands and the palms-together pair are split into single hands.
  - Single-sided poses get `_mirror` counterparts.
  - The guide's eight-button jacket is kept as drawn.
- **Trousers**: the front view is split into `pelvis` plus `thigh_*`/`shin_*`. The knee is cut halfway between crotch and ankle, with overlap so the gold stripe stays continuous.
- **Generated pieces** the sheets don't contain cleanly:
  - `blush_*`: the sheet's blush is only a soft glow.
  - `mouth_frown`: every mouth on the sheet is neutral or smiling.

## Rig (guide §18–19)

```
root ─ body ─┬─ pelvis ─┬─ thigh_R ─ shin_R ─ boot_R
             │          └─ thigh_L ─ shin_L ─ boot_L
             └─ torso ─┬─ jacket, ribbon, neck
                       ├─ shoulder_R ─ upper_arm_R ─ forearm_R ─┬─ cuff_R
                       │                                       └─ wrist_R ─ hand_R
                       ├─ shoulder_L … (mirrored)
                       ├─ hands_pair   (clasped sprite, fitted to both wrists)
                       └─ head ─┬─ hair_rear_gathered, hair_back, ears, head_base
                                ├─ face ─ blush, nose, eye_R/L, brow_R/L, mouth
                                └─ hair_side_R/L, hair_bangs_main, hat
```

- **Draw order**: each node has a `z` following the guide's 18-step order. Some poses change it: `Arm_Front_*` = `front` / `face` / `back` (the thinking pose puts the hand in front of the face), and an ear moves behind the head when she turns away.
- **Eyes**: each eye renders into an offscreen canvas.
  - The iris, pupil and highlights are drawn `source-atop` the sclera, which acts as the clip mask.
  - The eyelid erases from the top along the *actual* lash curve as it descends, and the lash layer moves with it.
  - Below 12% openness the dedicated closed-eye art is used, flipped for happy `^ ^` eyes.
  - Each eye has its own openness, so winks and squints work.
- **Mouth**: there are two systems, switched with `Mouth_Mode`.
  - `sprite` (default) picks one of the 19 premade shapes from openness, form, width and roundness.
  - `modular` clips the cavity, teeth and tongue to a parametric lip shape.
- **Hands**: hands are swapped sprites with a shared wrist anchor and a per-sprite finger direction, so the wrist never jumps when the pose changes. When both hands are `clasped`, the individual hands and cuffs hide and the paired sprite is fitted between the two wrists.
- **Head turn**: a 2.5D effect. Face layers shift by depth, the far eye and brow narrow, and the ears move.
- **Secondary motion**: hair and the ribbon use damped springs that lag behind head and body motion.

## Parameters (guide §20)

All guide parameters are implemented: `Head_X/Y/Z`, `Eye_X/Y`, `Eye_Open_L/R`, `Pupil_Size`, `Brow_L/R`, `Mouth_Open/Form/Width`, `Tongue_Position`, `Blush`, `Body_X/Y/Z`, `Breathing`, `Hair_Sway`, `Ribbon_Sway`, `Arm_Rotation_L/R`, `Elbow_Bend_L/R`, `Wrist_Rotation_L/R`, `Hand_Pose_L/R`, `Hip_Rotation_L/R`, `Knee_Bend_L/R` and `Ankle_Rotation_L/R`.

There are also some extras:

- `Eye_Smile` (happy squint)
- `Brow_Form` (angry ↔ worried)
- `Mouth_Round` (O/U shapes)
- `Teeth_Show`
- `Mouth_Mode`
- `Arm_Front_*`

A negative `Elbow_Bend` swings the forearm outward and up, which is used for waving and presenting.

## Behavior (guide §21–22)

`DemiBehavior` smooths every parameter toward the current state's target, so states blend instead of snapping.

- **Idle**: breathing, blinking (including occasional double blinks), saccades toward the user, posture drift and weight shifts, and hair sway.
- **States**: all 19 from the guide, from Idle through Farewell. Timed states (activated, confirming, success, surprised, waking, farewell) return to idle on their own.
- **Lip sync**: `speak(text)` builds a viseme track (A E I O U M F TH plus consonants and pauses). It drives `Mouth_Open/Width/Round` on top of the current expression, so she can talk while smiling or frowning. With the device voice on, word-boundary events keep the track in sync. During plain speaking she alternates open-palm gestures.

## Using it in the app

```js
import { Rig, Mat, loadImages } from './js/rig-runtime.js';
import { buildNodes, spriteList, DemiDriver, defaultParams } from './js/demi-rig.js';
import { DemiBehavior } from './js/demi-behavior.js';

const rig = new Rig(buildNodes(), await loadImages(spriteList(), './assets'));
const driver = new DemiDriver(rig), P = defaultParams(), demi = new DemiBehavior(P);
// per frame:
demi.update(dt); driver.apply(P, dt); rig.render(ctx, new Mat(s, 0, 0, s, cx, cy));
// from the assistant:
demi.setState('listening'); demi.setState('thinking'); demi.speak(replyText); demi.setState('success');
```

It runs anywhere a canvas does: a mobile WebView, PWA, React Native WebView or Capacitor.
The node and parameter structure maps directly onto Spine or Live2D if you move to a native engine later.

## Known limitations

- The art is front-facing. The back and side jacket, trousers and boot views are extracted and named but not yet wired into an alternate turnaround rig.
- The arm and forearm sleeves are stretched lengthwise (the sheet's segments are stubbier than the reference). The cuff and hands are not stretched.
- Faint ear shading remains at the temples of `head_base`; the side hair covers it in the default pose.
- Some generated hand poses have no true opposite-hand drawing, so they use mirrored art (guide §14).
