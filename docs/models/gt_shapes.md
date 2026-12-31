# Rocket, Shark, Retro (CB-32) and Comet (CB-34): hand-over

**State: the human approved all five sleds (2026-12-30); they are in the game (CB-15, `GAME.md`).** Every part fits every sled (CB-35's slots).
Pictures: `docs/testing/CB-32/`, `docs/testing/CB-34/`. Test scene: `Test_Model_Shapes` (from the front, left to right: Classic, Rocket, Shark, Retro, Comet).

## Slots

`SLOTS` in `Tools/models/shapes_scene.py` is this table in a form a script can read. Mesh (material, triangles); meshes are in `Assets/Models/GT/`, materials in `Assets/Materials/`.

| Slot | Classic | Rocket | Shark | Retro |
|---|---|---|---|---|
| **Steering** | `Steer`: `steer` (`gt_wheel`, 1,624) | `Steer`: `rocket_steer` (`gt_ski`, 1,788) | `Steer`: `shark_steer` (`gt_detail`, 2,428) | `Steer`: `retro_steer` (`gt_detail`, 2,536) and `Retro_Bar`: `retro_bar` (`gt_metal`, 1,394) |
| **Seat** | `Body`: `seat` (3,894) | `Body`: `rocket_seat` (3,278) | `Body`: `shark_seat` (2,450) | `Body`: `retro_seat` (1,496) and `Retro_Pads`: `retro_pads` (`gt_grip`, 1,788) |
| **Nose** | none | `Rocket_Nose`: `rocket_nose` (`gt_shell`, 1,276) and `Rocket_Trim`: `rocket_trim` (`gt_detail`, 1,672) | `Shark_Nose`: `shark_nose` (`gt_detail`, 1,648) and `Shark_Fin`: `shark_fin` (`gt_shell`, 552) | none |
| **Skis** (one set) | `RunnerL/R`: `runner` (`gt_ski`, 2,836 each), `Ski`: `ski` (`gt_ski`, 2,822) | as Classic | as Classic | `RunnerL/R`: `retro_runner` (`gt_ski_gloss`, 2,602 each), `Ski`: `retro_ski` (`gt_ski_gloss`, 2,500) |
| **Frame** (colour only) | `Frame`: `frame` (`gt_dark`, 2,444) | `gt_tubes`, orange | as Classic | as Classic |

`Body` uses the rider's `seat_*` material. On every sled, whatever is chosen: `Strut`: `strut` (1,048) and `Brake`: `brake` (1,550), both `gt_metal`.

- **Places**, as `sled_parts` in `Tools/course.py`: `Ski`, `Strut`, `Steer` and `Retro_Bar` at `TURN`, turning together about the steering axis; `RunnerL/R` at x -0.5 / 0.5; all
  others at (0, `SNOW_Y`, `SLED_Z`). Scale 1, no rotation at rest. Metres, +Y up, +Z forward. One material a mesh, no rig, no clips.
- **Paint** colours `Body`, `Rocket_Nose` and `Shark_Fin` (the fin, the flashes on the nose and the inside of the gills).
- **Runners** colours `RunnerL/R`, `Ski`, and `Steer` only when its mesh is `rocket_steer`.
- `gt_detail` is white and the mesh's vertices carry the colours: never tint it.

Triangles of a sled: Classic 19,054, Rocket 21,550, Shark 20,614, Retro 19,960, Comet 21,632. Mixed, without the Comet's parts: 16,820 to 24,308 (Retro steering, Classic seat, Rocket nose, Classic skis). That is over the
20,000 we aim for; the skis and the tubes are the places to save if it matters.

## Comet (CB-34)

No nose. It adds to the slots above:

| Slot | Entity: mesh (material, triangles) |
|---|---|
| **Steering** | `Steer`: `comet_steer` (`gt_ski`, 2,274) and `Comet_Grips`: `comet_grips` (`gt_soft`, 1,452: grips, cap, column) |
| **Seat** | `Body`: `comet_seat` (the smooth `gt_shell`, not `seat_*`; 3,060) and `Comet_Pads`: `comet_pads` (`gt_leaf`, 2,666) |
| **Skis** | `RunnerL`: `comet_runner_r`, `RunnerR`: `comet_runner` (`gt_ski`, 2,360 each; mirrored, do not swap), `Ski`: `comet_ski` (`gt_ski`, 2,418) |
| **Frame** | `Frame`: `frame` (`gt_tubes_white`) |

- `Comet_Grips` stands at `TURN` and turns with `Steer`; `Comet_Pads` at (0, `SNOW_Y`, `SLED_Z`).
- **Paint** colours `Body` and `Comet_Pads`. **Runners** colours the skis, and `Steer` also when its mesh is `comet_steer`.
- `drawSteering` in `Brawl.kts` must turn `Comet_Grips` too, and a steal must move the `Comet_` parts.
- New materials: `gt_leaf` (light and dark grains in `gt_stipple.png`), `gt_soft`, `gt_tubes_white`.
- Whole sled 21,632 triangles. Top of the seat 0.446 / 0.497, runner's floor z -1.09 to 0.13, length 2.474, steering to the pilot 0.177.
- The runners' tips reach 0.10 m further forward than the Classic's and lower, so they show under the Rocket's and the Shark's wings.
- With all five, a mixed sled has 16,254 to 26,140 triangles (most: Retro steering, Comet seat, Rocket nose, Classic skis).
- Changed with CB-34: `frame.glb` (3,636 to 2,444 triangles) and `retro_bar.glb` (1,942 to 1,394) held their tubes twice; the hidden second copy is gone. Same shape, place and name;
  ten pictures before and after are the same in every pixel. Reimport both. `shapes_check.py` now names any mesh with doubled triangles.

## Do they fit each other

`Tools/models/fit_check.py` takes every pair of choices from different slots, and each choice with the strut and brake, at nine angles from lock to lock (31.5 degrees each way), and looks for
meshes that cut into each other. **111 pairs, none cuts or hits**, which covers all 675 sleds (5 steerings, 5 seats, 3 noses, 3 ski sets, 3 frame colours). A nose over the runners is a joint: there the script only checks that no tip comes through the top of a wing; the rest was looked at in pictures. Joints that are meant to
touch are listed in the script. The closest ones:

| Pair | Nearest |
|---|---|
| Classic wheel, Shark nose | 5 mm |
| Rocket seat, frame and brake | 11 mm |
| Classic wheel, Rocket nose | 12 mm |
| Rocket nose, either ski set | 12 mm |
| Rocket seat, either nose | 19 mm |

**The rule for new parts**: the border is a plane across the steering axis, 0.25 m up it from the pivot (`TURN`). Noses stay below it, steerings above it; only a round column of at
most 45 mm radius goes through, in a well in the nose (the Classic wheel's hub has a radius of 0.10 m, and both wells have room for it). Add the part to `SLOTS` and run the check.

## The same on all four (measured, metres)

| | Classic | Rocket | Shark | Retro |
|---|---|---|---|---|
| Top of the seat, pilot / gunner | 0.454 / 0.498 | 0.442 / 0.499 | 0.448 / 0.491 | 0.448 / 0.495 |
| Runner's floor, from z to z | -1.13 to 0.13 | -1.13 to 0.13 | -1.13 to 0.13 | -1.10 to 0.12 |
| Whole length | 2.471 | 2.455 | 2.472 | 2.474 |
| Steering, fully turned, to the pilot | 0.100 | 0.143 | 0.158 | 0.164 |

The Rocket's 0.442 is measured in a pressed line of the seat. The steering axis is the same point and lean on all.

## Changed since step 1

- `retro_strut` is gone: the strut is the shared one, and the handlebar's tube is `Retro_Bar`, in Steering.
- New: `rocket_trim`, `retro_bar`; materials `gt_detail`, `gt_grip` (rough rubber, with `gt_grit.png`), `gt_ski_gloss`.
- **`frame.glb`, which the game already uses, changed**: the tubes' shine broke up because their normals leaned. Same shape, place and name; 2,444 triangles. The other six
  shared parts are byte for byte the same.

## Wired (CB-15)

This list was the plan; how it is done is in `GAME.md`, CB-15, step 3 (every option is an entity of its own: a script cannot change a mesh).

- Run `skate op asset.reimport . --path Assets/Models/GT/<part>.glb` for the changed files.
- `GtLooks.kts`: choose by slot. `Body`, `Steer`, `RunnerL/R` and `Ski` change mesh and material, `Frame` its material; the added parts are shown or hidden. The old boxes
  (`Rocket_Cone`, `Rocket_Fin*`, `Shark_Jaw`, `Retro_Tail*`, `Retro_Bumper`) go; `Shark_Fin` keeps its name with a new mesh.
- `drawSteering` in `Brawl.kts` must turn `Retro_Bar` with `Steer`.
- The added parts already move in a steal (`Rocket_`, `Shark_`, `Retro_`).
- In operations, `unlink` a linked material before `material.edit`, or the edit changes nothing.

## Build and check

Sources: `Tools/models/gt_classic.sculta`, then `gt_shapes.sculta`, and `gt_comet.sculta`; `art.py` makes `gt_grit.png` and `gt_stipple.png`.

    bash Tools/models/build.sh                      # every part
    python3 Tools/models/shapes_check.py            # seat, runners, length, triangles
    blender --background --factory-startup --python Tools/models/fit_check.py -- fit.md
    python3 Tools/models/shapes_scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run
