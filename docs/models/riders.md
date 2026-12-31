# Riders (CB-33): plan and hand-over

**State: Alex is finished with all clips (step 3, parts A and B). Waits for the human's look; nothing is wired in the game.** Pictures and frame time: `docs/testing/CB-33.md`.
Test scenes: `Test_Model_Rider` (the model), `Test_Model_Clips` (press Play: the clips follow one another). Everything below was tried in the engine unless it says otherwise.

**Decided by the human**: the bigger head (22 %) for all; the hat in a race, curls for a bare head; each kid keeps the colours of their suit, the garage colours helmet, hat and gear; Alex's glasses are
red; the garage colours the hat too; boots after classic pac boots. **By the lead**: every clip is made by us in Blender; the engine's running and fall are only to look at. The engine's IK and import gaps are ANI-88.
**Garage**: the *Jacket* row goes; the choice of the kid takes its place (`skate-gamedev` wires it).

**CB-37, step 1: Mel, Tina and Dave are block-outs** (true shape and colours, half-size textures), waiting for the lead's look; do not wire them yet. Scene `Test_Model_Crew`; pictures `docs/testing/CB-37.md`.

## Mel, Tina, Dave (CB-37)

Same skeleton, bone names, clips, controllers, gloves, boots and expressions as Alex. `wear.py` has what they share (suit cut by numbers, collars, long hair, knitted hat, goggles), `mel.py`, `tina.py`, `dave.py` what is their own; `alex.py` builds
all of them (`build`), and Alex's own files stay byte for byte the same. One kid: `bash Tools/models/build.sh rider mel` (`QUICK=1` with `WSLENV=QUICK` while working).

| | Body `<kid>.glb` | On the head in a race | Race total | Bare head |
|---|---|---|---|---|
| Mel | 10,568 | `mel_hat` 900, `mel_hair_hat` 1,000, `mel_goggles` 700 | 13,168 | `mel_hair` 1,500 |
| Tina | 11,002 | `tina_hair` 1,500, `tina_band` 330, `tina_lenses` 36 | 12,868 | without the band |
| Dave | 10,732 | `dave_hat` 1,300, `dave_hair_hat` 400, `dave_goggles` 700 | 13,132 | `dave_hair` 1,300 |

**Alex has 12,738: each must still lose 130 to 430 triangles** (step 2). Each head part hangs as Alex's do (socket `head`, offset (0, -0.17, -0.02)), material `rider_<kid>_<part>`. The pale textures for the garage's colours exist
(`mel_hat_pale`, `dave_hat_pale`, `tina_band_pale`), their materials not yet.

**Assumed, to be confirmed**: Tina has no hat on the sheet, so she wears a knitted headband over her whole hair in a race (it takes the garage's colour; `tina_hair_hat` is there for helmets and other hats). Goggles are a part of their own
and keep their colours. All three wear Alex's pac boots in their own colours, not the sneakers of the sheet.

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
- **Alex's face is younger since part B**: larger eyes, softer brows, smaller lips, a shorter chin. **To get the first face back**: `FACE = "first"` in `alex.py`, then `bash Tools/models/build.sh riders`; nothing else changes.

## Triangles

| | Block-out | Finished Alex |
|---|---|---|
| Suit, hood, collar | 7,074 | 4,370 |
| Gloves, boots with their rings | 4,160 | 3,680 |
| Head with mouth and teeth, eyes, glasses with glass | 3,730 | 3,208 |
| Hat with the curls under it, or the bare head's curls | 2,999 or 2,599 | 1,480 or 2,300 |
| **Rider with hat** (body `alex` 11,222 + hat, curls, glass) | **17,963** | **12,738** |

Tested in step 2 with twelve block-out riders of 18,000 triangles, each on a Classic sled and with IK on both hands, 1920 x 1080 in the played game on this PC: 120 frames a second on average (the game's limit), 88 in
the slowest 1 % against 94 without riders. An empty snow floor, not a race; a weaker PC is not tested. The finished riders in a real race: `docs/testing/CB-33.md` (six of them, against today's boxes).
Four materials a rider in a race: body, hat, curls, glass. Far riders may animate less often (`animation.setLod`).

## Tools

- **Blender** (headless, `Tools/models/riders/`): the whole rider. `shape.py`: soft shapes blended from simple bodies, and their relief (folds, seams, knit); `alex.py`: Alex's shapes, colours and weights;
  `bake.py`: textures; `clips.py`: the clips; `pose.py`: how a clip is played from its poses, the limbs solved exactly for each frame; `rig.py`: the skeleton. Weights come from rules along each limb, not painted.
- **Fine detail is in the textures**: each part is described in full detail (folds, stitches, zip teeth, laces, curls); a light mesh is made of it and the detail goes into colour, relief (normal map) and shine
  (green rough, blue metal) maps. Body 2048 px (shine 1024), hat and curls 1024 each. A kid with another suit needs a colour map of their own, and a relief of their own where the cut differs.
- **Sculta**: hard, still things later: goggles, helmet, horns, crown, backpack.
- One command: `bash Tools/models/build.sh riders` (`QUICK=1` with `WSLENV=QUICK`: a small body texture while working). Builds give the same files, byte for byte (once in four, `alex.glb` alone differed; why is not known). A build takes about 5 minutes.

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
| `stand`, `grin`, `shout` | held | yes | pictures, faces | |

- **They stay in place**: the engine plays no sideways or forward move of the hips, only up and down. The script moves the rider, as `Brawl.kts` does now, **without** its own tumble, bob and lean
  (`rotateX`, `- 0.25 * down`, the stride): these are in the clips. The arc of a fall and a leap stays the script's.
- **Loops**: first and last frame are the same pose (0.00 degrees apart) and the speed goes on through the seam.
- **Letting go**: each clip says itself when a hand leaves the steering (`ikCurves`, for chains named `Left` and `Right`): `throw_*` one hand, `tackle`, `fall`, `run`, `idle` both. No script needed.
- **Controllers, ready to use**: `rider_pilot.controller.json` and `rider_copilot.controller.json`. Numbers `steer` (1 left to -1 right, the drawn turn of the wheel) and `crouch` (as `gt.crouch`) blend the riding;
  `pace` (metres a second) goes from `idle` to `run`. Triggers `throw_left`, `throw_right`, `kick_left`, `kick_right`, `hit_left`, `hit_right`, `tackle` (then `land`), `land`, `fall` (then on foot), `ride` (back on a seat).
  Tried with a script on a copy of the project (`ScriptAnimator.setFloat`, `setTrigger`): each state starts and goes on as named, also a throw and a kick in a full turn (the body straightens for that time, the hand keeps
  the wheel). The pilot's controller starts from the Classic's `ride`; for another sled put its own `ride_*` in its place.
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
- A helmet or crown hides the kid's hat and shows the hair for under a hat. Backpack, cape and scarf hang on the chest in the same way (socket to find).
- Alex wears **no backpack straps**: a pack is garage gear and will bring its own.
- **Colours**: a script can only multiply a whole material by one colour, which would spoil a painted suit: so suits keep their colours, and the garage's *Jacket* row goes: **the choice of the kid takes its place** (decided).
- **The hat in the garage's colours**: give the hat entity the material `rider_alex_hat_pale` and set its `ScriptMaterial.color`. Band and zigzag stay readable in all seven colours of `GtLooks.kts`. On black
  nothing darker can show, so the zigzag's yarn shines faintly by itself (`alex_hat_glow`). For Alex's own colours use `rider_alex_hat`.

## Files

`Assets/Models/Riders/`: `alex` (skinned body), `alex_hat`, `alex_hair_hat` (curls under the hat), `alex_hair` (bare head), `alex_lenses`. Clips and controllers: `Assets/Animations/Riders/` (the held `rider_*.glb` clips of part A are gone; `show_*.controller.json` belong to `Test_Model_Clips`).
Materials `rider_alex`, `rider_alex_hat`, `_hat_pale`, `_hair`, `_hair_hat`, `rider_lenses`; textures `Assets/Textures/Riders/`: `<name>` (colour), `<name>_relief`, `<name>_shine`: the last two are imported with `texture.srgb` false.
`rider_stand_in*` is the green copilot of the pictures only, nobody of the ten.

    bash Tools/models/build.sh riders
    python3 Tools/models/riders/scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py strips .work/p.jsonl kick_left && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py steerings .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py crew .work/s.jsonl && skate batch . .work/s.jsonl            # Test_Model_Crew; crew_photos [kid...] its pictures

    python3 Tools/models/riders/scene.py race .work/p.jsonl CrashBang && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/race_time.py <empty folder under /mnt/c>        # frame time, on copies of the project

## Order after Alex

Groups by what is new: Mel, Tina, Dave (slim, long hair, helmet cap); Gab, Fred, Coco (belts, patches); Marc, Ben (ear muffs, headphones); Phil last (the broad body, a jacket over jeans).
