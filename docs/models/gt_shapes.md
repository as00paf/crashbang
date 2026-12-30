# Rocket, Shark and Retro (CB-32): hand-over

**State: step 1, block-outs.** Silhouette, proportions, main parts and colours. **Not to be wired yet**: meshes and triangle counts change with the detail; the part
list below is the plan. Pictures: `docs/testing/CB-32/`. Test scene: `Test_Model_Shapes` (from the front, left to right: Classic, Rocket, Shark, Retro).

Sources: `Tools/models/gt_shapes.sculta`, read after `gt_classic.sculta`. `bash Tools/models/build.sh` builds every part into `Assets/Models/GT/`; the shared sled's seven
files come out byte for byte as they were. `python3 Tools/models/shapes_check.py` measures what must stay the same. `Tools/models/shapes_scene.py` makes the test scene and
the pictures, and its table `SHAPES` is the list below in a form a script can read.

## Parts

Places as `sled_parts` in `Tools/course.py`: `Ski`, `Strut`, `Steer` at `TURN` (they turn about the steering axis), `RunnerL/R` at x -0.5 / 0.5, all others at
(0, `SNOW_Y`, `SLED_Z`). Metres, +Y up, +Z forward. One material a mesh, no rig, no clips. **new** = a mesh of the shape's own; the others are the shared sled's.

| Entity | Classic | Rocket | Shark | Retro |
|---|---|---|---|---|
| `Body` | `seat` | **`rocket_seat`** (two parts) | **`shark_seat`** (tail raised, notched) | **`retro_seat`** (long oval) |
| `RunnerL/R` | `runner` | `runner` | `runner` | **`retro_runner`** (both ends up) |
| `Ski` | `ski` | `ski` | `ski` | **`retro_ski`** (both ends up, round) |
| `Steer` | `steer` | **`rocket_steer`** (yoke, two closed grips) | **`shark_steer`** (black yoke, ribbed block) | **`retro_steer`** (grips, round pad, clamp) |
| `Strut` | `strut` | `strut` | `strut` | **`retro_strut`** (the same strut and the handlebar's tube) |
| `Frame` | `frame` | `frame`, in `gt_tubes` | `frame` | `frame` |
| `Brake` | `brake` | `brake` | `brake` | `brake` |
| added | | **`Rocket_Nose`**: `rocket_nose` | **`Shark_Nose`**: `shark_nose`, **`Shark_Fin`**: `shark_fin` | **`Retro_Pads`**: `retro_pads` |
| Triangles | 19,728 | 19,286 | 19,268 | 18,672 |

## Materials, Paint and Runners

| | Classic | Rocket | Shark | Retro |
|---|---|---|---|---|
| **Paint** | seat | seat, nose with its wings | seat, fin, the flash on each side of the nose | seat |
| **Runners** | runners, ski | runners, ski, **yoke** | runners, ski | runners, ski |
| Always the same | dark tubes, black wheel | orange tubes, bare metal | black nose and yoke, dark tubes | black pads and grips, bare metal handlebar, dark tubes |

New materials: `gt_shell` (moulded shell, a little glossier than the skis: Rocket's nose, Shark's fin and flashes; takes the paint) and `gt_tubes` (painted steel, orange, with
`gt_shiny.glsl`). The rest are the shared sled's: `seat_*`, `gt_ski`, `gt_wheel`, `gt_dark`, `gt_metal`.

## The same on all four (measured, metres)

| | Classic | Rocket | Shark | Retro |
|---|---|---|---|---|
| Top of the seat, pilot / gunner | 0.454 / 0.498 | 0.447 / 0.500 | 0.448 / 0.491 | 0.448 / 0.495 |
| Runner's floor, from z to z | -1.13 to 0.13 | -1.13 to 0.13 | -1.13 to 0.13 | -1.11 to 0.12 |
| Whole length | 2.471 | 2.455 | 2.472 | 2.471 |
| Steering, fully turned, to the pilot | 0.100 | 0.145 | 0.159 | 0.172 |

The steering axis is the same point and lean. Fully turned (31.5 degrees), the yokes and the ski stay 8 cm or more clear of the noses. Retro's runners rise behind the
snow contact, not instead of it, and end under the end of the seat, 9 cm behind the shared ones.

## To wire later (skate-gamedev, once the detail is accepted)

- `GtLooks.kts`: four entities change their mesh with the shape (`Body`, `Steer`, and for Retro also `RunnerL/R`, `Ski`, `Strut`), `Frame` its material, and the added parts are shown.
  The old boxes (`Rocket_Cone`, `Rocket_Fin*`, `Shark_Jaw`, `Retro_Tail*`, `Retro_Bumper`) go; `Shark_Fin` keeps its name with a new mesh.
- Paint also goes to `Rocket_Nose`; Runners also to `Steer`, on the Rocket only.
- If the shapes become entities of their own instead, `drawSteering` in `Brawl.kts` must find their `Ski`, `Strut` and `Steer` too. The added parts already move in a steal
  (`Rocket_`, `Shark_`, `Retro_`).
