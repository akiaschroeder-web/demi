# Demi — 2D puppet rig

Demi, the mobile assistant avatar, assembled following the *Demi — 2D Character
Assembly and Animation Guide*. She is a modular 2D puppet: separate sprites in a
parent/child skeleton, driven by normalized parameters, with an idle/behavior layer on top.

The body, head, hair, hat, face, eyes, brows, arms, gloves, legs and boots are cut
directly from her A-pose reference (`source/demi_apose.png`), so the rest pose is the
drawing itself. Pieces the drawing doesn't contain (open mouths, extra hand poses,
clasped hands) come from the two generated asset sheets.

Open `index.html` through any static web server. ES modules don't load from
`file://`. The page has five tabs:

- **Talk**: connect to her brain (`server/`, runs on the PC) and chat; shows her mood.
- **States**: the 19 behavioral states.
- **Speak**: lip sync from text, using the device's text-to-speech when available.
- **Parameters**: a slider for every control in guide §20.
- **Checklist**: the guide's 29-item checklist, saved per browser.

## Layout

| Path | What |
| --- | --- |
| `source/` | The A-pose reference, the character reference and the two sheets (input) |
| `tools/cut_apose.py` | Cuts the figure out of the A-pose image → `build/apose_full.png` |
| `tools/build_ref_layers.py` | Splits the A-pose into puppet layers → `assets/ref/*.png` + `layers.json` |
| `tools/recompose.py` | Re-stacks the layers in draw order to check the cut |
| `tools/segment.py` | Background/piece segmentation (flood-fill from the border; outlines block it) |
| `tools/extract_raw.py` | Stage 1: every piece → `build/raw/*.png` (halo peel + anti-aliased edge) |
| `tools/build_assets.py` | Stage 2: naming, cleanup, splits, reconstruction → `assets/*.png` + `manifest.json` |
| `assets/ref/` | 30 layers from the A-pose, each with its frame position in `layers.json` |
| `assets/` | Sheet pieces (mouth shapes, hand poses, …) |
| `js/rig-runtime.js` | Generic skeletal sprite renderer (Canvas 2D, warped meshes on WebGL; no dependencies) |
| `js/demi-rig.js` | Demi's hierarchy, parameters, drivers, eyes, mouth, hand library |
| `js/demi-behavior.js` | Idle life, behavioral states, gestures, lip sync |
| `tools/shoot.cjs`, `tools/film.cjs`, `tools/strip.py` | Headless screenshots and filmstrips of the playground |
| `tools/test_speech.cjs` | Lip-sync and state smoke test |
| `js/demi-mood.js` | Her mood: attributes that drift back to baseline, transient expressions, effect on face, breathing, blinking and gaze |
| `js/brain-link.js` | WebSocket client for the brain: queues reply sentences, plays their emotion/gesture cues, speaks them |
| `js/face-follow.js` | Camera look-at (see Behavior) |
| `shared/mood.json` | The mood model, shared by the avatar and the brain: attributes, events, emotions, gestures, sounds |
| `server/` | Her brain: conversation, mood, memory, content settings, permissions. See `server/README.md` |
| `docs/design/` | The owner's design documents (content and safety, personality, memory, functionality) |

Rebuild the layers with `python3 tools/cut_apose.py && python3 tools/build_ref_layers.py`, and the sheet pieces with `python3 tools/extract_raw.py && python3 tools/build_assets.py`. This needs `opencv-python-headless`, `scipy` and `numpy`.

## Layers cut from the A-pose (`build_ref_layers.py`)

Every layer keeps the coordinates it had in the 1024 × 1536 drawing, so the rig's pivots are the joints' real positions.

- **Edges**: `cut_apose.py` uses the source image's own soft alpha, which keeps the hair's fine strands and the gaps beside the neck. Semi-transparent edge pixels are un-mixed against the local background colour, so no glow fringe shows on a dark stage. Only the white gloves, which the source matting confused with white glow, are hole-filled.
- **Line art** (lashes, brow, closed smile): cut as soft ink, with alpha from how much darker than the skin each pixel is, so no skin-coloured fringe comes along.
- **Hair over the eyes** stays in the hair layer, so a strand crossing an eye is still there when she blinks.
- **Head**: `face_base` has the eyes, brows and mouth removed. The skin under the bangs is a smooth fill of the face's own skin, shaded slightly toward the hairline and fading out at its edges, not an inpaint: a turn slides the hair across it, and blotches or the bangs' leftover tips would show. The jaw line is repainted as one clean stroke that runs on up toward the ears under the hair. The front hair's edge against the face is redrawn as a smooth anti-aliased contour with a slightly darker rim, in hair colour, so no stair-step or pale fringe shows once it moves. Neither layer keeps pieces of the other. The dark corners of the eyes, where the side locks meet them, belong to the hair (left to nobody, they had shown as a box of bare skin beside each eye). Above the bottom of the eyes the face is plain skin (the eyes, brows and hair are drawn over it), the outer cheeks keep only the blush, and the strand edges, tips and cast shadows of the hair are gone. The hair layer drops the skin seen between strands and the eye-corner and lash bits, keeping only the left ear (the right one is under the hair). `hair_front` holds the bangs, side hair, bun and ribbon tail, extended under the hat. `hair_back` is a generated silhouette that fills gaps when the hair sways.
- **Eyes**: each eye is split into `eye_white` (sclera and clip mask), `iris` (her own pupil and highlights), `upper_lash` and a generated `eye_closed`.
- **Arms**: cut at the shoulder seam into `upper_arm`, `forearm` (sleeve and cuff) and `hand` (her glove, extended up under the cuff). The jacket's shoulder sockets are filled so the shoulder never shows a hole when the arm moves.
- **Torso**: the bell and tie are lifted into `ribbon` so they can sway.
- **Neck**: its own layer, drawn behind the collar, painted as a plain shaded column (the art's neck held the chin's cast shadow, a dark V that was left behind on the neck once the head moved). It holds everything above the collar line plus a strip continuing down behind the collar, and it continues up behind the chin. Only the part above the chin line moves: its top follows the chin up and down and a quarter of the way sideways (`NECK_FOLLOW`; the head turns on the neck, so the chin swings across it). Everything from the chin line down stays pinned in the collar; before, that rode up with the chin and the neck slid out of the collar on strong turns and nods.
- **Arm joints**: the wrist point is the centre of the cuff's opening, measured from the sleeve's width at the cuff, not the middle of the slanted cut line (which sits toward one corner).
- **Legs**: `pelvis`, `thigh`, `shin` and `boot` for each side; the trousers are continued under the jacket hem.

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
             └─ torso ─┬─ ribbon
                       ├─ shoulder_R ─┬─ upper_arm_R
                       │              └─ forearm_R ─ wrist_R ─ hand_R
                       ├─ shoulder_L … (mirrored)
                       ├─ hands_pair   (clasped sprite, fitted to both wrists)
                       └─ head ─┬─ hair_back, face_base
                                ├─ face ─ blush, eye_R/L, brow_R/L, mouth
                                └─ hair_front, hat
```

- **Draw order**: each node has a `z` following the guide's order. `Arm_Front_*` = `front` / `face` / `back` changes it per pose (the thinking pose puts the hand in front of the face).
- **Eyes**: each eye renders into an offscreen canvas.
  - The iris is drawn `source-atop` the sclera, which acts as the clip mask, so gaze never leaves the eye.
  - The eyelid erases from the top along the *actual* lash curve as it descends, and the lash moves with it.
  - Below 12% openness the closed-eye art is used, flipped for happy `^ ^` eyes.
  - Each eye has its own openness, so winks and squints work.
- **Mouth**: her own closed smile is used for smiling; the other shapes are the sheet's 19 premade mouths, scaled to her face. `Mouth_Mode` = `modular` switches to cavity, teeth and tongue clipped to a parametric lip shape.
- **Hands**: `resting` is her own glove. The other poses come from a hand library cut from the reference sheet by `tools/build_hands.py`, written to `assets/hands/` with a mirrored copy of each.
  - Each hand gets a short glove wrist that tapers into the cuff. `hands.json` stores the point where it meets the cuff (`mouth`), the wrist direction and a scale, so every hand is placed at the centre of the cuff opening and lined up with the sleeve.
  - `Wrist_Rotation_*` bends the hand at its own wrist joint, a few px past the cuff, through a small skinned warp. The glove's wrist stays in line with the sleeve instead of the whole glove pivoting at the cuff and swinging out of it.
  - When the forearm points toward the viewer (`Arm_Reach_*` > 0.2) the hand is drawn in front of the cuff, clipped at the cuff mouth, and the cuff's lining shows as an opening around the wrist.
  - When both hands are `clasped`, the paired sprite is fitted between the two wrists.
- **Turns (warp deformers)**: head and body turns use the Live2D approach of warping each layer over a curved surface, not sliding flat cut-outs. `rig-runtime.js` `drawWarped` cuts a sprite into a grid of triangles and maps each with its own affine transform, so any node can take a `warp(x, y)` function. The mesh is drawn with WebGL in one call per layer and pasted onto the 2D canvas; the old way (one clipped draw per triangle, about 4500 canvas calls a frame) ran at about 10 fps and is kept as the fallback when WebGL is missing (`?cpu` forces it, `?fps` shows the frame rate in the state badge).
  - **Head (`Head_X/Y`)**: the head is turned as a solid. Every head layer has a depth map: how far each pixel sits in front of, or behind, the neck's vertical axis. Each point is turned about that axis by up to about ±22° (Head_X ±30), and nodding works the same way about a horizontal axis by up to ±15°. Front-view art holds up to about there; past it, the near cheek stretches too far. The shoulders follow a head turn by a quarter of a body turn, so the turn isn't done by the neck alone.
    - Face and front hair share ONE smooth depth field: a round dome across the head that is the same on every row and reaches 0 only at the hair's outline, a slight forward chin, and the nose. The hair sits a few px proud of it. An earlier version gave the face a depth that followed its measured outline row by row, and the hair a depth of its own; on a turn that bent straight lines into waves and slid the face and hair against each other. At a full turn the far eye keeps about 65% of its width and the near eye grows about 25%.
    - The head turns as a solid; only a thin rim near the outline (`TURN_RIM`) eases off so the outline stays put. An earlier version eased the turn off across the whole head, which made the side turning toward the viewer stretch about 1.4x and the near eye grow about 28% (a real head: about 8%), so the face looked puffed up. Now at a full turn the near eye grows about 9% and the far eye keeps about 74% of its width, close to a real head.
    - Left and right turns differ because the art does: her left side has about 30 px more puffed-out hair than her right. That extra hair sits behind the outline (`SIDE_X`, `SIDE_K`), so turning away from it tucks it in behind the head instead of leaving a wide lump. The back-hair layer is a flat dark fill, so it follows the front hair's outline; when it turned like the back of the skull it slid out past the hair as a bare slab on left turns (on right turns the bun hid it).
    - Left turns are mirrored right turns (`MIRROR_LEFT`). The art is not straight on (it is already turned about 8 deg toward the viewer's right: her image-left eye is 46 px wide, the other 38) and her hair is one-sided (bun, ear, ribbon), so warping it the other way only undid the built-in turn and the face slid sideways like cardboard. Now the whole head (face, hair, bun, hat) is warped for +|Head_X| and flipped about the face's centre line, so -30 is exactly +30 seen in a mirror. The catch: her bun, ribbon and visible ear swap sides when she looks left. There is a mid zone (`MIRROR_ZONE`, Head_X ±16): the head only flips once a turn passes it, and inside it keeps the side it was last on (bangs and bun stay where they went) while still turning for the actual small angle, so looking mostly forward never flips her back and forth.
    - Mirroring the face only is an option, off by default (the playground's "Left turns: mirror hair too" checkbox, `?mirror=face`, `setMirrorHair(false)`): the face is mirrored and the hair, bun and hat are flipped back and warped for the real left turn, so her hair keeps its side. For that the lash tails at the eye corners are their own layer (`eye_corner`) riding the face instead of part of the hair, and a hair-strand speck that sat in the right upper-lash layer is dropped.
    - The bun sits at the back of the head: straight on it is hidden directly behind it, and it swings out to the side away from the turn (picture left on a right turn, reaching 15% past the art's position (`BUN_L_OUT`) at `BUN_FULL`; mirrored to picture right on a left turn, `BUN_R_OFF` from the axis since that side of her head is slimmer). It follows the real turn, not the mirror mid zone, so it changes sides while hidden behind the head.
    - The bun is its own layer (`hair_bun`, split from the front hair along a line just behind the ear) drawn behind the face. It sits at the back of the head, so it turns as a solid about the neck instead of staying pinned to the outline: turning toward the viewer's right it swings out and shows more, turning left it slides in behind the head and nearly disappears, as in drawn 3/4 views. Next to the split line it follows the front hair's warp so the two stay joined.
    - The head turns about the neck, which is behind the middle of the skull, so the whole head (hair, outline, hat) also travels about 10 px toward the turn. With the axis on the outline the hair stood still and only the face moved inside it.
    - The back hair and the bun are behind the axis, so they move the opposite way to the face. The bangs sit just in front of the face and move a little further (parallax). The side locks fall to depth 0 at the hair's outline, so they hang in place.
    - Perspective: after the turn, each point is scaled by how far it came toward or went away from the viewer (eye distance about 620 px), so the near half of the face, the near eye and brow grow a little and the far half shrinks. Live2D riggers do the same by hand: "narrow on the back side, wide on the front".
    - The nose sticks out further than the cheeks, so on a turn it leaves the line above the mouth and leads the face round.
    - On diagonals (turned and nodding at once) the head also rolls a few degrees, as a real head does when it looks up-and-across.
    - The hat is a band seated on the hairline: it takes the hair's depth at the brim, and the hair tucked under the brim takes the same depth.
    - Eyes and brows are drawn through the face warp itself, so the far eye narrows toward its outer corner and never pokes past the cheek. The mouth and blush take the warp's local stretch.
    - **Neck**: when the chin swings toward the far side, it uncovers the side of the neck, which is drawn wider behind the jaw for this. The neck twists part of the way with the head, its top following the chin, and the strands of hair behind the neck are their own layer drawn under it. The head is never slid sideways off the neck.
    - `Head_Z` is a rotation with the warp nested inside it, like a rotation deformer holding an XY warp.
  - **Body (`Body_X`)**: the torso and pelvis are warped over vertical cylinders a little wider than the jacket. The front panel, buttons and lapels travel with the turn, and the far side's trim keeps its width instead of piling up against the outline. The shoulders, neck and hips follow the surface.
- **Arms (skinned)**: each arm is one mesh bent at the elbow, not two rigid cut-outs.
  - Points blend from the upper-arm transform to the forearm transform across a band around the elbow, so the sleeve bends round with no notch.
  - `Arm_Reach_*` foreshortens the forearm toward the viewer and widens it a little toward the hand, which also grows slightly.
  - `Arm_Forward_*` swings the upper arm toward the viewer (elbow raised forward): it foreshortens, so the elbow and everything below it rise toward the shoulder. Without it a hand could not reach the chin (the thinking pose's finger sat on the collar); thinking now uses 0.42.
  - A raised upper arm gets thicker, as in Live2D's arm-thickness keyforms.
  - Pose angles are worked out from the joint geometry (see the comment in `demi-behavior.js`). The open palm and presenting gesture keep the elbow low with the forearm raised and the palm up at chest or shoulder height, as in the reference sheet. Thumbs-up and the wave raise the forearm beside the body.
- **Secondary motion**: hair sways on a damped spring. The sway is a shear (crown fixed, tips moving most) nested inside the head warp, like a physics warp inside the XY warp. The bell ribbon swings on its own spring.

## Parameters (guide §20)

All guide parameters are implemented: `Head_X/Y/Z`, `Eye_X/Y`, `Eye_Open_L/R`, `Pupil_Size`, `Brow_L/R`, `Mouth_Open/Form/Width`, `Tongue_Position`, `Blush`, `Body_X/Y/Z`, `Breathing`, `Hair_Sway`, `Ribbon_Sway`, `Arm_Rotation_L/R`, `Elbow_Bend_L/R`, `Wrist_Rotation_L/R`, `Hand_Pose_L/R`, `Hip_Rotation_L/R`, `Knee_Bend_L/R` and `Ankle_Rotation_L/R`.

There are also some extras:

- `Eye_Smile` (happy squint)
- `Brow_Form` (angry ↔ worried)
- `Mouth_Round` (O/U shapes)
- `Teeth_Show`
- `Mouth_Mode`
- `Arm_Front_*`
- `Arm_Reach_*` (forearm toward the viewer)
- `Arm_Forward_*` (upper arm toward the viewer, elbow raised forward)

A negative `Elbow_Bend` swings the forearm outward and up, which is used for waving and presenting.

## Behavior (guide §21–22)

`DemiBehavior` smooths every parameter toward the current state's target, so states blend instead of snapping.

- **Idle**: breathing, blinking (including occasional double blinks), saccades toward the user, posture drift and weight shifts, and hair sway.
- **States**: all 19 from the guide, from Idle through Farewell. Timed states (activated, confirming, success, surprised, waking, farewell) return to idle on their own.
- **Look at me (camera)**: `js/face-follow.js` reads the front camera on the device (nothing leaves it) and turns the nearest face into the same look-at target the pointer gives: eyes and head follow you, and after 1.5 s without a face she goes back to her own idle gaze. Faces are found with MediaPipe's BlazeFace detector (script and WebAssembly from jsDelivr, pinned to 0.10.21; the 230 KB model is in `assets/models/`). If that can't load (offline), it follows motion instead: the centre of the pixels that changed on a 64×48 copy of the picture. Browsers only give the camera to pages on https or localhost; a phone opening the PC's page over plain `http://192.168…` gets no camera. The page says so.
- **Mood**: `js/demi-mood.js` keeps nine attributes (valence, energy, focus, engagement, amusement, frustration, confidence, curiosity, alertness). Each drifts back to its baseline over its own half-life, so a fun exchange leaves her playful for a while. Mood shifts her resting face and posture, how fast she breathes and blinks and how much her gaze wanders. Emotions (22 in `shared/mood.json`) show as an eased expression for a few seconds and nudge the attributes. When the brain is connected, its mood is authoritative and the avatar follows it.
- **Lip sync**: `speak(text)` builds a viseme track (A E I O U M F TH plus consonants and pauses). It drives `Mouth_Open/Width/Round` on top of the current expression, so she can talk while smiling or frowning. With the device voice on, word-boundary events keep the track in sync. During plain speaking she alternates open-palm gestures.

## Using it in the app

```js
import { Rig, Mat, loadImages } from './js/rig-runtime.js';
import { buildNodes, spriteList, loadLayout, DemiDriver, defaultParams } from './js/demi-rig.js';
import { DemiBehavior } from './js/demi-behavior.js';

const layout = await loadLayout('./assets');
const rig = new Rig(buildNodes(layout), await loadImages(spriteList(layout), './assets'));
const driver = new DemiDriver(rig), P = defaultParams(), demi = new DemiBehavior(P);
// per frame:
demi.update(dt); driver.apply(P, dt); rig.render(ctx, new Mat(s, 0, 0, s, cx, cy));
// from the assistant:
demi.setState('listening'); demi.setState('thinking'); demi.speak(replyText); demi.setState('success');
```

It runs anywhere a canvas does: a mobile WebView, PWA, React Native WebView or Capacitor.
The node and parameter structure maps directly onto Spine or Live2D if you move to a native engine later.

## Known limitations

- The art is front-facing. The back and side views on the sheets are extracted and named but not wired into a turnaround rig.
- Extra hand poses and open mouths are sheet art, so their drawing style is slightly different from the A-pose.
- When the head tilts far, the skin painted in under the bangs can show as a slightly flat patch.
- Turns are limited to about ±30° of head yaw. Past that, a real turnaround needs side-view art.
- A raised arm shows the filled shoulder socket's straight edge; the default poses keep it covered.

## References for the turn tricks

- Live2D, [Adding XY Facial Movement](https://docs.live2d.com/en/cubism-editor-tutorials/xy/) and [Adding Body Movement](https://docs.live2d.com/en/cubism-editor-tutorials/deformer/)
- Live2D manual, [Warp Deformer](https://docs.live2d.com/en/cubism-editor-manual/making-and-placement-of-warp-deformer/) and [Keyforms in X/Y](https://docs.live2d.com/en/cubism-editor-manual/keyform-xydirection/)
- [Deformer Hierarchy](https://r3dhummingbird.gitbook.io/live2d-cubism-cookbook/modeling-and-rigging/deformer-hierarchy) (Live2D Cubism cookbook)
- Head-turn guides by Live2D riggers: [asanonegoto](https://note.com/asanonegoto/n/na305015e84ac?hl=en), [majohope](https://note.com/majohope/n/ne439fa0dd96e?hl=en), [natsunokiraka](https://note.com/natsunokiraka/n/nc564869f4c36?hl=en), [hoshinotomoshibi](https://note.com/hoshinotomoshibi/n/n9e013165fe16?hl=en)
