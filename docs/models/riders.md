# Riders (CB-33): plan and hand-over

**State: step 3, part A: the finished model of Alex waits for the human's look. Part B (the clips) comes after it. Wire nothing yet.** Pictures: `docs/testing/CB-33/`. Test scene: `Test_Model_Rider`.
"Tested" below means tried in the engine; "to do" means not tried.

**Decided by the human**: the bigger head (22 %) for all; the hat in a race, curls for a bare head; each kid keeps the colours of their suit, the garage colours helmet, hat and gear; Alex's glasses are
red; boots after classic pac boots. **By the lead**: every clip is made by us in Blender; the engine's running and fall are only to look at. The engine's IK and import gaps are ANI-88.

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
  finer mouth and eyes); no extra material or draw call. To do in part B: a face that changes over a riding clip, through a layer with a mask of the face bones; if that fails, each clip carries its own face.

## Triangles

| | Block-out | Finished Alex |
|---|---|---|
| Suit, hood, collar | 7,074 | 4,370 |
| Gloves, boots with their rings | 4,160 | 3,680 |
| Head with mouth and teeth, eyes, glasses with glass | 3,730 | 3,208 |
| Hat with the curls under it, or the bare head's curls | 2,999 or 2,599 | 1,480 or 2,300 |
| **Rider with hat** (body `alex` 11,222 + hat, curls, glass) | **17,963** | **12,738** |

Tested in step 2 with twelve block-out riders of 18,000 triangles, each on a Classic sled and with IK on both hands, 1920 x 1080 in the played game on this PC: 120 frames a second on average (the game's limit), 88 in
the slowest 1 % against 94 without riders. An empty snow floor, not a race; a weaker PC is not tested. The finished rider has a third less, but two more maps a material and the glass: **not measured again**.
Four materials a rider in a race: body, hat, curls, glass. Far riders may animate less often (`animation.setLod`).

## Tools

- **Blender** (headless, `Tools/models/riders/`): the whole rider. `shape.py`: soft shapes blended from simple bodies, and their relief (folds, seams, knit); `alex.py`: Alex's shapes, colours, weights and
  poses; `bake.py`: textures; `pose.py`: held poses, the limbs solved exactly; `rig.py`: the skeleton. Weights come from rules along each limb, not painted.
- **Fine detail is in the textures**: each part is described in full detail (folds, stitches, zip teeth, laces, curls); a light mesh is made of it and the detail goes into colour, relief (normal map) and shine
  (green rough, blue metal) maps. Body 2048 px (shine 1024), hat and curls 1024 each. A kid with another suit needs a colour map of their own, and a relief of their own where the cut differs.
- **Sculta**: hard, still things later: goggles, helmet, horns, crown, backpack.
- One command: `bash Tools/models/build.sh riders` (`QUICK=1` with `WSLENV=QUICK`: a small body texture while working). Two builds gave the same files, byte for byte. A build takes about 5 minutes.

## Clips

- Made in Blender by script as poses and keys; the limbs are solved exactly from where hands and feet must be. **One `.glb` a clip**: the engine names every animation in a file after the file.
- **The engine plays no sideways or forward movement of the hips** (tested), only up and down. So clips stay in place and the script moves the rider, as `Brawl.kts` does now.
- Part B: `ride`, steer left and right (lean), throw and kicks to each side, tackle, fall, run; the copilot's `copilot` and throw. To do: throw over ride with an upper body mask, and changing clips from a script (`ScriptAnimator` has triggers).

## On the sled

Rider entities stand at the sled models' place, (0, `SNOW_Y`, `SLED_Z`), moved back by `SEATS` in `scene.py`: pilot 0.375, copilot 0.955. No turn, scale 1.

- **Hands** (tested on all five steerings, straight and 30 degrees each way): two empty entities under `Steer`, and an `IkSetup` chain an arm (Arm, ForeArm, Hand) that reaches for them, with `alignRotation`: the hand turns with the wheel too.
  The places are `GRIPS` in `scene.py` (the same as in `pose.py`). The hands follow the wheel with no script. **One riding clip a steering**: `rider_ride` (Classic) and `rider_ride_rocket`, `_shark`, `_retro`, `_comet`, with the fingers closed on that bar.
- **An IK target is found by its name in the whole scene** (tested: a second rider reached for the first one's). Every rider needs names of their own (`Player_GripLeft`), and
  on a steal the targets must go with the rider to the other GT's `Steer`.
- **Pilot's feet** on the shared brake pedals, from the clip; the same for all sleds, as the brake and frame are shared. Not checked: knees against each steering at full lock (part B).
- **Copilot**: sits 0.58 m behind, feet in the runners, hands on the pilot's sides. When the pilot leans, the hands need targets on the pilot: to do.

## Garage: hat, helmet, gear, colours

- Things on the head hang on the head bone (tested): a child entity with `BoneAttachment`, socket `head`, offset (0, -0.17, -0.02), which cancels the socket's own place. They need a rider that plays a clip.
  Each has its own mesh and material, so the garage can hide and colour it. They are drawn at the head's size: scale 1.
- **The glass** of the glasses hangs there too (`alex_lenses`, material `rider_lenses`, `BLEND` with `transmission`). It must not cast a shadow (`RenderComponent.castShadow` false), or the face behind it goes dark. The red frame is part of the body.
- A helmet or crown hides the kid's hat and shows the hair for under a hat. Backpack, cape and scarf hang on the chest in the same way (socket to find).
- Alex wears **no backpack straps**: a pack is garage gear and will bring its own.
- **Colours**: a script can only multiply a whole material by one colour, which would spoil a painted suit: so suits keep their colours. The garage's *Jacket* row then goes, or becomes the choice of the kid (the lead's call).
  Alex's hat is painted (band and zigzag) as well: for the garage's colours it needs a pale version of its colour map (to do).

## Files

`Assets/Models/Riders/`: `alex` (skinned body), `alex_hat`, `alex_hair_hat` (curls under the hat), `alex_hair` (bare head), `alex_lenses`; clips (held poses) `rider_ride`, `rider_ride_rocket`, `_shark`, `_retro`, `_comet`,
`rider_copilot`, `rider_stand`, `rider_grin`, `rider_shout`.
Materials `rider_alex`, `rider_alex_hat`, `_hair`, `_hair_hat`, `rider_lenses`; textures `Assets/Textures/Riders/`: `<name>` (colour), `<name>_relief`, `<name>_shine`: the last two are imported with `texture.srgb` false.
`rider_stand_in*` is the green copilot of the pictures only, nobody of the ten.

    bash Tools/models/build.sh riders
    python3 Tools/models/riders/scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py steerings .work/p.jsonl && skate batch . .work/p.jsonl --dry-run

    python3 Tools/models/riders/scene.py race .work/p.jsonl CrashBang && skate batch . .work/p.jsonl --dry-run

## Order after Alex

Groups by what is new: Mel, Tina, Dave (slim, long hair, helmet cap); Gab, Fred, Coco (belts, patches); Marc, Ben (ear muffs, headphones); Phil last (the broad body, a jacket over jeans).
