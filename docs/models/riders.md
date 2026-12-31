# Riders (CB-33): plan and hand-over

**State: step 2, block-out of Alex, waits for the look of the lead and the human. Wire nothing yet.** Pictures: `docs/testing/CB-33/`. Test scene: `Test_Model_Rider`.
"Tested" below means tried in the engine for this plan; "to do" means not tried.

## One skeleton, one set of clips, ten kids

- **Skeleton**: 30 bones, `Tools/models/riders/rig.py`. Names and axes are those of the engine's own clips (Hips, Spine to Spine2, Neck, Head, and per side Shoulder, Arm, ForeArm,
  Hand, two for the thumb, two for the four fingers, UpLeg, Leg, Foot, ToeBase). It rests in a T-pose, 1.70 m high without hat and curls: the size that fits our sleds, whose seat is at 0.45 m.
- **The same bone lengths for all ten**, so every hand and foot meets every sled and every clip fits. A kid looks small or tall through head, hair, hat and girth, not through longer legs.
- **What a kid changes**: numbers and pieces in a script like `alex.py`.

| | Shared | Each kid's own |
|---|---|---|
| Body | skeleton, weights, clips, gloves, boots' shape | girth of belly, chest, arms and legs (Phil broad, Mel and Tina slim) |
| Head | way of building, eyes | face shape, skin, brows, nose, glasses or sunglasses |
| On the head | the place they hang | hair (one for bare, one for under a hat), hat, headphones, ear muffs |
| Clothes | suit | colours and pattern (painted), hood or collar, Phil's jacket and jeans with his scarf, tool belt (Fred, Gab) |

- **Expressions** (to do): a few bones in the face (jaw, mouth corners, brows, lids). The kit names nothing for shape keys.

## Triangles

| | Block-out | Goal for the finished Alex |
|---|---|---|
| Suit, hood, collar | 7,074 | 5,000 |
| Gloves, boots | 4,160 | 2,800 |
| Head, eyes, glasses | 3,730 | 2,700 |
| Hat with the curls under it, or the bare head's curls | 2,999 or 2,599 | 1,500 |
| **Rider** | **17,963** (14,964 + hat) | **12,000** |

Tested: twelve block-out riders, each on a Classic sled and with IK on both hands (about 440,000 triangles), against the same twelve sleds without riders, 1920 x 1080 in the played game
on this PC: 120 and 120 frames a second on average (the game's limit), 88 and 94 in the slowest 1 %. An empty snow floor, not a race; a weaker PC is not tested. Three materials a rider; far riders may animate less often (`animation.setLod`).

## Tools

- **Sculta**: hard, still things: glasses now; goggles, helmet, horns, crown, backpack, buttons later.
- **Blender** (headless, `alex.py`, `shape.py`): everything soft, the skeleton, weights, texture and poses. Shapes are blended from simple bodies and thinned out. Weights come from
  rules along each limb, not painted. One 1024 px texture a kid is painted by rules (chevron, bands, face) with soft shade in the hollows.
- One command: `bash Tools/models/build.sh riders`. Two builds gave the same files, byte for byte.

## Clips

- Made in Blender by script as poses and keys; the limbs are solved exactly from where hands and feet must be. **One `.glb` a clip**: the engine names every animation in a file after the file.
- **The engine's own clips can be used** (tested: running, skate riding). As they are they are refused, because they move finger bones we do not have. Way: `animation.createClip --source <fbx>`, remove
  the tracks of bones we lack, `animation.apply`. Same movement as on the engine's own figure. Plan: `running`, and `falling to roll` as a start for the fall. All else is ours.
- **The engine plays no sideways or forward movement of the hips** (tested), only up and down. So clips stay in place and the script moves the rider, as `Brawl.kts` does now.
- Step 3: `ride`, steer left and right (lean), throw and kicks to each side, tackle, fall, run; the copilot's `copilot` and throw. To do: throw over ride with an upper body mask, and changing clips from a script (`ScriptAnimator` has triggers).

## On the sled

Rider entities stand at the sled models' place, (0, `SNOW_Y`, `SLED_Z`), moved back by `SEATS` in `scene.py`: pilot 0.375, copilot 0.955. No turn, scale 1.

- **Hands** (tested on all five steerings, straight and 30 degrees each way): two empty entities under `Steer`, and an `IkSetup` chain an arm (Arm, ForeArm, Hand) that reaches for them. The places are `GRIPS` in
  `scene.py`. The hands follow the wheel with no script. To do: the hand's turn and the fingers for each steering (Retro and Shark most).
- **An IK target is found by its name in the whole scene** (tested: a second rider reached for the first one's). Every rider needs names of their own (`Player_GripLeft`), and
  on a steal the targets must go with the rider to the other GT's `Steer`.
- **Pilot's feet** on the shared brake pedals, from the clip; the same for all sleds, as the brake and frame are shared. Not checked: knees against each steering at full lock (step 3, with the script `fit_check.py`).
- **Copilot**: sits 0.58 m behind, feet in the runners, hands on the pilot's sides. When the pilot leans, the hands need targets on the pilot: to do.

## Garage: hat, helmet, gear, colours

- Things on the head hang on the head bone (tested): a child entity with `BoneAttachment`, socket `head`, offset (0, -0.17, -0.02), which cancels the socket's own place. They need a rider that plays a clip.
  Each has its own mesh and material, so the garage can hide and colour it.
- A helmet or crown hides the kid's hat and shows the hair for under a hat. Backpack, cape and scarf hang on the chest in the same way (socket to find).
- **Colours**: a script can only multiply a whole material by one colour, which spoils a painted suit. Proposal: a kid's suit keeps its own colours; the garage colours helmet, hat and gear.
  The garage's *Jacket* row then goes, or becomes the choice of the kid. **This is a decision for the human.**

## Files

`Assets/Models/Riders/`: `alex` (skinned body), `alex_big` (the bigger head, to choose from), `alex_hat`, `alex_hair_hat` (curls under the hat), `alex_hair` (bare head), `rider_ride`, `rider_copilot`, `rider_stand` (clips, held poses).
Materials `rider_alex*`, textures `Assets/Textures/Riders/`. `rider_stand_in*` is the green copilot of the pictures only.

    bash Tools/models/build.sh riders
    python3 Tools/models/riders/scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
    python3 Tools/models/riders/scene.py steerings .work/p.jsonl && skate batch . .work/p.jsonl --dry-run

## Order after Alex

Groups by what is new: Mel, Tina, Dave (slim, long hair, helmet cap); Gab, Fred, Coco (belts, patches); Marc, Ben (ear muffs, headphones); Phil last (the broad body, a jacket over jeans).
