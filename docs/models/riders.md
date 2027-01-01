# Riders (CB-33): plan and hand-over

**State: Alex rides in the game (CB-16). All ten kids are finished in one style: Alex, Mel, Tina, Dave (CB-37), Gab, Fred, Coco (CB-40), Marc, Ben, Phil (CB-41); all wait for the human's look.** Pictures `docs/testing/CB-37.md`, `CB-40.md`, `CB-41.md`, `CB-39.md` (gear), frame time `docs/testing/CB-33.md`.
Test scenes: `Test_Model_Rider` (the model), `Test_Model_Clips` (press Play: the clips follow one another). Everything below was tried in the engine unless it says otherwise.

**Decided by the human**: the bigger head (28 % now) for all; the hat in a race, curls for a bare head; each kid keeps the colours of their suit, the garage colours helmet, hat and gear; Alex's glasses are
red; the garage colours the hat too; boots after classic pac boots. **By the lead**: every clip is made by us in Blender; the engine's running and fall are only to look at. The engine's IK and import gaps are ANI-88.
**Garage**: the *Jacket* row goes; the choice of the kid takes its place (`skate-gamedev` wires it).

**CB-37: Mel, Tina and Dave are finished too** (faces, full-size textures, all clips and steerings, night, a race of six). Scene `Test_Model_Crew`; pictures and frame time `docs/testing/CB-37.md`. Mel, Tina and Dave are not wired in the game.

## Mel, Tina, Dave (CB-37), Gab, Fred, Coco (CB-40), Marc, Ben, Phil (CB-41)

Same skeleton, bone names, clips, controllers, grips, gloves, boots and expressions as Alex: **the game only picks a name** (one exception: who sits behind Phil, below). For a `<kid>` of `alex`, `mel`, `tina`, `dave`, `gab`, `fred`, `coco`, `marc`, `ben`, `phil`:

- Body: `Assets/Models/Riders/<kid>.glb`, material `rider_<kid>`. Place, clips, controller, IK chains and targets as for Alex ("On the sled").
- On the head: one child entity a part, `<kid>_<part>.glb` with material `rider_<kid>_<part>`, hung as Alex's (socket `head`, offset (0, -0.17, -0.02), scale 1). Which parts, and their triangles:

| | Body | In a race | Race total | Bare head | Under a helmet or another hat |
|---|---|---|---|---|---|
| Alex | 14,085 | `hat` 898, `hair_hat` 569, `lenses` 44 | **15,596** | `hair` 2,272, `lenses` | `hair_hat`, `lenses` |
| Mel | 13,184 | `hat` 894, `hair_hat` 850, `goggles` 520 | **15,448** | `hair` 1,500 | `hair_hat` |
| Tina | 13,302 | `hair` 1,417, `band` 330 | **15,049** | `hair` | `hair_hat` 1,098 |
| Dave | 13,350 | `hat` 1,060, `hair_hat` 560, `goggles` 520 | **15,490** | `hair` 1,293 | `hair_hat` |
| Gab | 13,564 | `hat` 854, `hair_hat` 760, `goggles` 520 | **15,698** | `hair` 1,499 | `hair_hat` |
| Fred | 13,568 | `hat` 852, `hair_hat` 1,072 | **15,492** | `hair` 1,894 | `hair_hat` |
| Coco | 13,552 | `hat` 695, `hair_hat` 1,453 | **15,700** | `hair` 2,467 | `hair_hat` |
| Marc | 13,352 | `hair` 1,298, `muffs` 874 | **15,524** | `hair` | `hair_hat` 800 |
| Ben | 13,359 | `hat` 616, `hair_hat` 935, `phones` 800 | **15,710** | `hair` 1,899 | `hair_hat` |
| Phil | 13,845 | `hat` 1,297, `hair_hat` 560 | **15,702** | `hair` 1,499 | `hair_hat` |

  Tina's sunglasses are an extra now: `glasses` 500 (frame) and `lenses` 44, hung like the rest; without them her eyes show.

- **Materials of the glasses**: Alex's glass uses `rider_lenses` (not `rider_alex_lenses`); Tina's uses `rider_tina_lenses` (dark, `BLEND`), her frame `rider_tina_glasses` (a plain colour). No glass may cast a shadow (`RenderComponent.castShadow` false).
- **The garage's colours**: give `<kid>_hat` (Tina: `tina_band`, Marc: `marc_muffs`) the material `rider_<kid>_hat_pale` (Tina: `rider_tina_band_pale`, Marc: `rider_marc_muffs_pale`) and set its `ScriptMaterial.color`, as with Alex's hat; the plain material has
  the kid's own colours. Goggles, hair, sunglasses and suit keep theirs. On black the pattern of Mel's and Dave's hats is only faint.
- **Resting faces**: a hint of Mel's lopsided smile, Tina's calm smile and heavier lids, and Dave's open grin are built into the mesh (`rest` in `face.py`); the clips' faces add to them, so a clip shows them all in character.
- **Gab, Fred, Coco**: no glass and no glasses. Gab's goggles are a part of their own (`gab_goggles`, `rider_gab_goggles`). The belts, Fred's and Gab's tool bags, the patches and Coco's hoops are part of the body. Resting faces:
  Gab's and Coco's open grins, Fred's small smile.
- **In their hands on the character select only** (never in a race): `gab_wrench` 420 triangles (`rider_gab_wrench`), `kid_wheel` 1,100 with `rider_fred_wheel` or `rider_coco_wheel`. They go with the held poses `select_gab`, `select_fred`,
  `select_coco`. Place them beside the rider, not on a bone (the pose is still): from the rider's feet, place and turn in the engine's axes: `gab_wrench` (0.325, 1.199, 0.292), turn (-14.4, 1.0, -3.8); `kid_wheel` for Fred (0.240, 1.021, 0.290), for Coco (0.496, 1.431, 0.280), no turn. `held` in `scene.py` computes them from the hand of the pose;
  `Test_Model_Faces` shows them. If the pose is to move there, they must hang on the hand bone instead (not tried).
- **The copilot behind Phil (the exception)**: Phil is broader, so the hands that hold his sides are further apart. **When the pilot is `phil`, give the copilot, whoever it is, the controller `rider_copilot_broad`** in place of
  `rider_copilot`, and apply its clips: `copilot_broad`, `copilot_left_broad`, `copilot_right_broad`, `copilot_crouch_broad`, `copilot_throw_left_broad`, `copilot_throw_right_broad` with `tackle`, `land`, `fall`, `idle`, `run`. Same numbers, triggers,
  lengths and moments. When the pilot of a GT changes (a steal, a swap), the copilot's controller must change with him. With the plain one the hands sink into his jacket; nothing else breaks. Phil as a copilot uses the one his pilot asks for.
- **Marc, Ben, Phil**: no glass and no glasses. `marc_muffs` is his ear muffs with their knitted band, in place of a hat, over his own `hair`; `ben_phones` are his headphones, over the hat or over the bare `hair`, and go off under a helmet. Ben has bare
  hands. Phil's scarf is part of the body: the garage's scarf goes over it, and the end of his own still hangs out below (see "Gear"). The knitted hat, the tie-dye and the leather keep their pattern in the garage's colours.
- **In their hands on the character select only**, as above: `phil_mug` 560 triangles (`rider_phil_mug`) at (0.336, 1.121, 0.333), no turn; `kid_wheel` for Ben (`rider_ben_wheel`) at (-0.376, 0.631, 0.029), no turn; `ben_book` 986 (`rider_ben_book`) at (0.100, 1.105, 0.225), turn (0.000,0.000,16.000). Marc holds nothing. They go with `select_marc`, `select_ben`, `select_phil`; Marc and Phil lean on a sled that stands on end (`UPRIGHT_AT`, `UPRIGHT_TURN`; Phil's 6 cm further off).
- **`wink`**: a new held face clip (right eye), made for Mel, works on all. Like `grin` and `shout` it is a whole pose: over a riding clip it needs a layer with a mask of the face bones (not tried).
- Tina's hoop shows on her right side only; the hair covers the left ear.

**Confirmed by the lead**: Tina's knitted headband (the sheet has no hat for her), Alex's pac boots in each kid's colours, goggles as a part of their own with their own colours.

**How they are built**: `wear.py` has what they share (suit cut by numbers, collars, long hair, knitted hat, goggles), a script named for each kid what is their own (face numbers, resting face, colours, hair); `alex.py` builds all of them
(`build`). One kid: `bash Tools/models/build.sh rider mel` (`QUICK=1` with `WSLENV=QUICK` while working).

## The head (CB-37, step 3: on all four kids)

**In place of the old head, in the same files**: `<kid>.glb`, `rider_<kid>`, the parts on the head, bones and clips keep their names and places (socket `head`, offset (0, -0.17, -0.02), scale 1). Nothing to wire again for Alex.

- **What changed for the game**:
  - The head is 28 % bigger than first modelled (it was 22 %) and sits 18 mm lower (`BIG`, `SINK` in `rig.py`). The parts of `Assets/Models/Riders` are made to it. The garage's gear is made to this head now: "Gear of the garage" (CB-39).
  - New clip **`cheer`** (1 s, loops): the right fist pumps, the left hand stays on the wheel; `ikCurves` free the right arm. It is in no controller yet: for the finish line or the podium it needs a state of its own in `kid_pilot`. There is no cheer for a copilot.
  - New held poses `select_tina`, `select_dave` beside `select_alex`, `select_mel`, for a character select; where the sleds stand: `UPRIGHT_AT`, `UPRIGHT_TURN` in `scene.py`.
  - **Faces and blinks of all clips are made again**: both lids close now, the brows and the mouth corners move less. Bodies, hands, lengths and names are the same.
- **Source:** MakeHuman's base mesh and shapes, <https://github.com/makehumancommunity/makehuman>, commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`, files `makehuman/data/3dobjs/base.obj` and `makehuman/data/targets/**`.
  **Licence CC0 1.0 Universal**, read in `LICENSE.md` section C, `LICENSE.ASSETS.md` and the header of `base.obj` ("explicitly released as CC0 in september 2020"; Data Collection AB, Joel Palmius, Jonas Hauquier).
  No code of theirs is used. `head_base.py` cuts out the head into `head_base.npz`, which is committed; the download is not needed to build.
- **The look to reach** is the human's character select (`character-select.jpg`), not the model sheet.
- **`face.py`: a kid is a row of numbers** (`KID`, `KIDS`) and colours (`LOOKS`). The base gives the topology and the expressions, not the shape: its skin is laid onto a soft form of a few balls (`form`: skull, face, cheeks, chin,
  nose), its lids onto a round opening just outside the eyeball with nine hand-laid loops round it, its lips onto a drawn smile line; the rest follows smoothly. The next kid = new numbers for form, eye, mouth, teeth, ear, neck, iris, lash,
  brow, resting face and glasses. Lash line, brows, lips, blush and the iris are painted, not modelled.
- **`heads.py`**: `make` thins the head but keeps lids, lips and the chin's outline whole and learns the weights of the face bones from the base's own expressions; `paint` draws it into the body's texture; `finish` puts it at rest;
  `glasses` fits a frame to the face. `alex.build` joins it with the body: one mesh, one texture of 2048 px, one draw call as before.
- **`rig.expression`** is the one way to make a face: degrees the jaw opens, the upper lip, and for each side the mouth's corner, the brow and how shut each lid is (both 1: the eye is shut).
- **Gone**: the files of the first step (`head_alex`, `head_mel`, `head_alex_glasses`, `head_alex_lenses`, `body_alex`, `body_mel` with their textures and materials), `bodies.py`, and the old head in `alex.py`.

## One skeleton, one set of clips, ten kids

- **Skeleton**: 40 bones: 30 for the body, 10 for the face, `Tools/models/riders/rig.py`. Names and axes are those of the engine's own clips (Hips, Spine to Spine2, Neck, Head, and per side Shoulder, Arm, ForeArm,
  Hand, two for the thumb, two for the four fingers, UpLeg, Leg, Foot, ToeBase). It rests in a T-pose, about 1.78 m to the top of the bare head: the size that fits our sleds, whose seat is at 0.45 m.
- **The same bone lengths for all ten**, so every hand and foot meets every sled and every clip fits. A kid looks small or tall through head, hair, hat and girth, not through longer legs.
- **What a kid changes**: numbers and pieces in a script like `alex.py`.

| | Shared | Each kid's own |
|---|---|---|
| Body | skeleton, weights, clips, gloves, boots' shape | girth of belly, chest, arms and legs (Phil broad, Mel and Tina slim) |
| Head | way of building, eyes | face shape, skin, brows, nose, glasses or sunglasses |
| On the head | the place they hang | hair (one for bare, one for under a hat), hat, headphones, ear muffs |
| Clothes | suit | colours and pattern (painted), hood or collar, Phil's jacket and jeans with his scarf, tool belt (Fred, Gab) |

- **Expressions** (tested: calm, grin, shout, as held clips): 10 bones in the face: jaw, upper lip, two mouth corners, two brows, four lids. **Cost**: the 10 bones and about 400 triangles (mouth, teeth, tongue, a
  finer mouth and eyes); no extra material or draw call. Each clip carries its own face (a shout in a throw, a wince in a kick taken, blinking in the loops). Another face over a clip needs a layer
  with a mask of the face bones: not tried; `grin` and `shout` are there for it.

## Triangles

| | Block-out | Finished Alex |
|---|---|---|
| Suit, hood, collar | 7,074 | 4,370 |
| Gloves, boots with their rings | 4,160 | 3,680 |
| Head with mouth and teeth, eyes, glasses with glass | 3,730 | 3,208 |
| Hat with the curls under it, or the bare head's curls | 2,999 or 2,599 | 1,480 or 2,300 |
| **Rider with hat**, with the head of that time (today's numbers: the table above) | **17,963** | **12,738** |

Tested in step 2 with twelve block-out riders of 18,000 triangles, each on a Classic sled and with IK on both hands, 1920 x 1080 in the played game on this PC: 120 frames a second on average (the game's limit), 88 in
the slowest 1 % against 94 without riders. An empty snow floor, not a race; a weaker PC is not tested. The finished riders in a real race: `docs/testing/CB-33.md` (six of them, against today's boxes).
Four materials a rider in a race: body, hat, curls, glass. Far riders may animate less often (`animation.setLod`).

## Tools

- **Blender** (headless, `Tools/models/riders/`): the whole rider. `shape.py`: soft shapes blended from simple bodies, and their relief (folds, seams, knit); `alex.py`: Alex's shapes, colours and weights;
  `bake.py`: textures; `clips.py`: the clips; `pose.py`: how a clip is played from its poses, the limbs solved exactly for each frame; `rig.py`: the skeleton. Weights come from rules along each limb, not painted.
- **Fine detail is in the textures**: each part is described in full detail (folds, stitches, zip teeth, laces, curls); a light mesh is made of it and the detail goes into colour, relief (normal map) and shine
  (green rough, blue metal) maps. Body 2048 px (shine 1024), hat and curls 1024 each. A kid with another suit needs a colour map of their own, and a relief of their own where the cut differs.
- `gear.py` with `worn.py`: the gear, made on the finished kids (`worn.py` loads them, poses them and measures how far their clothes reach).
- One command: `bash Tools/models/build.sh riders` (`QUICK=1` with `WSLENV=QUICK`: a small body texture while working). Builds give the same files, byte for byte: in CB-39 an order that changed by chance was found in `shape.unfold` and taken out (probably why `alex.glb` once differed); the gear was built twice and is the same. A build takes about 5 minutes.

## Clips

`Assets/Animations/Riders/<name>.skanim`, 30 frames a second, one set for all kids. Made by script (`clips.py`: poses and the time between them). `bash Tools/models/build.sh clips` makes them again in 20 s.

| Clip | Seconds | Loops | For | To know |
|---|---|---|---|---|
| `ride` | 2.0 | yes | riding straight | on the Classic; `ride_rocket`, `_shark`, `_retro`, `_comet` for the others |
| `steer_left`, `steer_right` | 2.0 | yes | the wheel at full lock (31.5 degrees) | blend with `ride` by the turn of the wheel |
| `crouch`, `brake` | 2.0 | yes | `gt.crouch` at 1 (low) and at -1 (up and back) | blend the same way |
| `throw_left`, `throw_right` | 0.87 | no | a snowball by the pilot, with that hand | **the ball leaves the hand at 0.23 s**; the other hand steers |
| `kick_left`, `kick_right` | 0.8 | no | a kick to that side | **hits at 0.23 s**, foot out to 0.30 s; both hands hold on |
| `hit_left`, `hit_right` | 1.4 | no | kicked **from** that side | rocks for 1.4 s; a wobble lasts 1.6 s in the game |
| `tackle` | 0.47 | no | the leap at another GT, or back onto one | fits `leapSeconds` 0.45; the last pose is over a seat |
| `land` | 0.8 | no | after `tackle`, on the seat | hands and feet are in place after 0.13 s |
| `fall` | 1.5 | no | knocked off | as `drawWalker`: on the back at 0.43 s, sits up from 0.9 s, stands at 1.5 s |
| `run`, `idle` | 0.53, 3.0 | yes | on foot | **`run` fits 4.2 m/s**: the foot on the snow then does not slide (0.0 mm measured on the skeleton) |
| `copilot` | 2.0 | yes | sitting behind, hands on the pilot's sides | with `ride` |
| `copilot_left`, `copilot_right`, `copilot_crouch` | 2.0 | yes | leaning with the pilot | same length as the pilot's, so the hands stay on the pilot when both blend by the same numbers |
| `copilot_throw_left`, `copilot_throw_right` | 0.87 | no | a snowball by the copilot | leaves at 0.23 s, beside the pilot's head; the other hand holds the pilot |
| `copilot_kick_left`, `copilot_kick_right` | 0.8 | no | a kick by the copilot to that side | **hits at 0.23 s**, as the pilot's; the hands stay on the pilot, who rides straight (`ride`) |
| `copilot_hit_left`, `copilot_hit_right` | 1.4 | no | the GT is kicked **from** that side | made to be played **in the same frame as the pilot's `hit_<side>`**: both rock together and the hands stay on him |
| `steer_left_<s>`, `steer_right_<s>`, `crouch_<s>`, `brake_<s>` | 2.0 | yes | the same four with the fingers on the other steerings; `<s>` = `rocket`, `shark`, `retro`, `comet` | as the plain ones (Classic); on the Rocket the body leans further to its bar |
| `stand`, `grin`, `shout`, `wink` | held | yes | pictures, faces | |

- **They stay in place**: the engine plays no sideways or forward move of the hips, only up and down. The script moves the rider, as `Brawl.kts` does now, **without** its own tumble, bob and lean
  (`rotateX`, `- 0.25 * down`, the stride): these are in the clips. The arc of a fall and a leap stays the script's.
- **Loops**: first and last frame are the same pose (0.00 degrees apart) and the speed goes on through the seam.
- **Letting go**: each clip says itself when a hand leaves the steering (`ikCurves`, for chains named `Left` and `Right`): `throw_*` one hand, `tackle`, `fall`, `run`, `idle` both. No script needed.
- **Controllers, ready to use**: `rider_pilot.controller.json` and `rider_copilot.controller.json`. Numbers `steer` (1 left to -1 right, the drawn turn of the wheel) and `crouch` (as `gt.crouch`) blend the riding;
  `pace` (metres a second) goes from `idle` to `run`. Triggers `throw_left`, `throw_right`, `kick_left`, `kick_right`, `hit_left`, `hit_right`, `tackle` (then `land`), `land`, `fall` (then on foot), `ride` (back on a seat).
  Tried with a script on a copy of the project (`ScriptAnimator.setFloat`, `setTrigger`): each state starts and goes on as named, also a throw and a kick in a full turn (the body straightens for that time, the hand keeps
  the wheel). **One pilot's controller a steering**: `rider_pilot` (Classic), `rider_pilot_rocket`, `_shark`, `_retro`, `_comet`: the same but for the five riding clips they blend: `ride_<s>`, `steer_left_<s>`, `steer_right_<s>`, `crouch_<s>`, `brake_<s>` (CB-39; before, only `ride` was the sled's own). A rider needs the clips its controller names
  (`animation.apply` for each: those five and all the others), or `animation.setController` refuses it. When the Garage changes the steering, clip and controller change with it. The copilot's is one for all.
- A clip played with no controller begins again at its end, even with `loop` false.
- Between 0 and 4.2 m/s the feet slide (idle and run are mixed). If slow walking matters, ask for a `walk`.
- A copilot's throw follows the pilot's straight riding: in a full turn the holding hand is a few centimetres off for its 0.87 s.

## On the sled

Rider entities stand at the sled models' place, (0, `SNOW_Y`, `SLED_Z`), moved back by `SEATS` in `scene.py`: pilot 0.375, copilot 0.955. No turn, scale 1.

- **Hands** (all five steerings, straight and 30 degrees each way, Classic at 31.5): two empty entities under `Steer`, and an `IkSetup` chain an arm (Arm, ForeArm, Hand) that reaches for them, with `alignRotation`: the hand turns with the wheel too.
  The turn of the targets was wrong in part A for straight grips and is right now (`euler` in `scene.py`): take them from there. The places are `GRIPS` in `scene.py` (the same as in `pose.py`). The hands follow the wheel with no script. **One riding clip a steering**: `rider_ride` (Classic) and `rider_ride_rocket`, `_shark`, `_retro`, `_comet`, with the fingers closed on that bar.
- **An IK target is found by its name in the whole scene** (tested: a second rider reached for the first one's). Every rider needs names of their own (`Player_GripLeft`), and
  on a steal the targets must go with the rider to the other GT's `Steer`.
- **Pilot's feet** on the shared brake pedals, from the clip; the same for all sleds, as the brake and frame are shared. Knees and steering at full lock: clear on all five.
- **Copilot**: sits 0.58 m behind, feet in the runners, hands on the pilot's sides. The hands follow the pilot's lean by the clips alone, without IK.

## Garage: hat, helmet, gear, colours

- Things on the head hang on the head bone (tested): a child entity with `BoneAttachment`, socket `head`, offset (0, -0.17, -0.02), which cancels the socket's own place. They need a rider that plays a clip.
  Each has its own mesh and material, so the garage can hide and colour it. They are drawn at the head's size: scale 1.
- **The glass** of the glasses hangs there too (`alex_lenses`, material `rider_lenses`, `BLEND` with `transmission`). It must not cast a shadow (`RenderComponent.castShadow` false), or the face behind it goes dark. The red frame is part of the body.
- Helmet, horns, crown, scarf, pack, cape: "Gear of the garage" below.
- **Colours**: a script can only multiply a whole material by one colour, which would spoil a painted suit: so suits keep their colours, and the garage's *Jacket* row goes: **the choice of the kid takes its place** (decided).
- **The hat in the garage's colours**: give the hat entity the material `rider_alex_hat_pale` and set its `ScriptMaterial.color`. Band and zigzag stay readable in all seven colours of `GtLooks.kts`. On black
  nothing darker can show, so the zigzag's yarn shines faintly by itself (`alex_hat_glow`). For Alex's own colours use `rider_alex_hat`.

## Gear of the garage (CB-39), to wire

Six pieces in place of the game's primitives, tried on all ten kids. Scene `Test_Model_Gear`; pictures `docs/testing/CB-39.md`. All scale 1, no turn, `BoneAttachment` with the socket and offset of the table; `geared` in `scene.py` does exactly this.

| Row of the Garage | Model (`Assets/Models/Riders/`) | Socket, offset | Material | Colour | Triangles |
|---|---|---|---|---|---|
| Helmet | `gear_helmet` | `head` (0, -0.17, -0.02) | `rider_gear_helmet` | hat's | 1,432 |
| Viking | `gear_helmet` **and** `gear_horns` over it | same | `rider_gear_horns` for the horns | helmet: hat's; horns keep theirs | horns 1,438 |
| Crown | `gear_crown` **and** `gear_crown_cap` in it | same | `rider_gear_crown`, `rider_gear_crown_cap` | cap: hat's; gold keeps its own | 1,120 + 360 |
| Scarf | `<kid>_scarf` | `neck` (0, -0.03, 0) | `rider_gear_scarf` | coat's | 1,026 |
| | `<kid>_scarf_end`, **child of the scarf** at (0.035, 0.065, -0.115) | none | `rider_gear_scarf_end` | coat's | 168 |
| Pack | `<kid>_pack` | `torso` (0, 0, 0) | `rider_gear_pack` | coat's | 1,400 |
| Cape | `<kid>_cape_clasp` (chain and medal) | `torso` (0, 0, 0) | `rider_gear_cape_clasp` | its own gold | 200 |
| | `<kid>_cape`, **child of the clasp** at (0, 0.280, -0.100) | none | `rider_gear_cape` | coat's | 880 |

- **Head pieces are one file for all; body pieces are one file a kid** (`<kid>_`, the same mesh moved to fit that body): when the kid changes in the Garage, the body pieces' models change too. The materials are the same for all ten.
- **Colour**: the textures are pale; set `ScriptMaterial.color` as with the pale hats (the game's numbers in `GtLooks.kts`). Dark trim, straps and marks darken with it. On black the marks shine faintly (emissive texture).
- **The hair under them**, in place of hat, goggles, headphones, muffs, headband:
  - Helmet and Viking: **`<kid>_hair_helmet` for `tina`, `fred`, `coco`, `ben`**, drawn with that kid's `rider_<kid>_hair_hat`; `<kid>_hair_hat` for the six others. With `hair_hat` those four show hair through the shell.
  - Crown: `<kid>_hair_hat` for all ten; the cap fills the crown, so bare curls no longer come into it. The game's rules for high hair and the crown's own places a kid (`highHair`, `FITS`) are not needed any more.
  - Alex keeps his `lenses`.
- **Phil**: his `hair_hat` has a back now (560 triangles, was 299), for the helmet and the crown; same file name. The garage's scarf is wider on him and covers his own but for its hanging end.
- **Swing**: turn the child (`cape`, `scarf_end`) about its own x: 0 hangs, positive lifts it backwards; its origin is on the hinge. Tried at 0, 15 and 30 degrees; `BoneAttachment` is not touched. Advice: 0 standing still, to about 25 at full speed with a small wave. **With a copilot behind, leave the cape at 0**: hanging, it ends just before the copilot; lifted, it goes into them. The pack fits between the two, also crouching.
- **Weight**: everything at once (helmet, horns, scarf, pack) is 5,464 triangles in place of the hat: a rider then has 19,000 to 20,500.
- **Both at once**: a scarf goes with a pack or a cape. Pack and cape share the back: one of them.
- The body pieces follow the lower chest (socket `torso` is the bone Spine1; the engine has no socket for the upper chest). Riding, steering and braking they stay within about 5 mm of the clothes; **in a deep crouch the pack's straps stand a few centimetres off the shoulders**.
- **Copilot's kick and hit**: both copilot controllers have the triggers `kick_left`, `kick_right`, `hit_left`, `hit_right` now. `Riders.kts` still skips these for the one behind (`ask`): let them through, `hit_<side>` in the same frame as the pilot's. The clips must be applied to the copilot (behind Phil the `_broad` ones, with `rider_copilot_broad`).
- **Fingers on the other steerings**: `rider_pilot_<s>` now blends that sled's own five clips, so a pilot needs them applied. In the prefab `kid_pilot` each of the five places of the riding blend (straight, left, right, low, brake) needs the choice of steering that `ride` alone has today.

Made by `bash Tools/models/build.sh gear [piece ...]` (after the kids; `riders` does it too), scene and pictures:

    python3 Tools/models/riders/scene.py gear .work/g.jsonl && skate batch . .work/g.jsonl             # Test_Model_Gear
    python3 Tools/models/riders/scene.py gear_photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run      # [rows rides swing behind night]
    python3 Tools/models/riders/scene.py gear_race .work/p.jsonl Bluebird && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py bars .work/p.jsonl alex && skate batch . .work/p.jsonl --dry-run        # the other four steerings, turned, low, braking

## Files

`Assets/Models/Riders/`: `alex` (skinned body), `alex_hat`, `alex_hair_hat` (curls under the hat), `alex_hair` (bare head), `alex_lenses`. Clips and controllers: `Assets/Animations/Riders/` (the held `rider_*.glb` clips of part A are gone; `show_*.controller.json` belong to `Test_Model_Clips`).
Materials `rider_alex`, `rider_alex_hat`, `_hat_pale`, `_hair`, `_hair_hat`, `rider_lenses`; textures `Assets/Textures/Riders/`: `<name>` (colour), `<name>_relief`, `<name>_shine`: the last two are imported with `texture.srgb` false.
`rider_stand_in*` is the green copilot of the pictures only, nobody of the ten.

    bash Tools/models/build.sh riders
    python3 Tools/models/riders/scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py strips .work/p.jsonl kick_left && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py steerings .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py crew .work/s.jsonl && skate batch . .work/s.jsonl            # Test_Model_Crew; crew_photos [kid...] its pictures; steerings, strips, hats and tries (the game's controllers) take a kid's name too
    python3 Tools/models/riders/scene.py heads .work/s.jsonl && skate batch . .work/s.jsonl           # Test_Model_Faces; heads_photos [line, select, night, kid...] its pictures
    python3 Tools/models/riders/scene.py duos .work/p.jsonl phil+mel && skate batch . .work/p.jsonl --dry-run          # pilot+copilot in every clip of the copilot
    bash Tools/models/build.sh props                                                                # the wrench, the wheels, the mug, the book
    python3 Tools/models/riders/scene.py crew_race .work/p.jsonl Bluebird && skate batch . .work/p.jsonl --dry-run      # six riders on the five sleds

    python3 Tools/models/riders/scene.py race .work/p.jsonl CrashBang && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/race_time.py <empty folder under /mnt/c>        # frame time, on copies of the project
