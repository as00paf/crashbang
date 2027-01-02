# CrashBang! — game notes

The design and the vertical slice plan are in [`docs/design.md`](docs/design.md) (CB-1, approved 2026-12-17).
CB-2 builds the vertical slice (design §3). CB-3 grows it into the full game; milestone 1 (below) is done.

## Decisions

- Missed gate: +5 s per gate, not a disqualification (owner).
- Clean big jump: -0.5 s time bonus (assumption).
- GT customization is cosmetic only (owner).
- **No local leaderboard in the slice** (owner, CB-2): no initials entry, no leaderboard storage. The results panel
  shows the time, the position, the gate penalties and the medal. The leaderboard comes with online play (CB-4).
- CB-4: **online leaderboard**, one board per mountain: every finish of the player (Mountain Cup, Time Trial,
  Doubles) submits its total time (penalties and bonuses included); the service keeps each install's best
  (assumption: one board for all modes, details `[missed gates, mode 0 cup / 1 trial / 2 doubles]`). Not the tutorial.
- ~~Snowballs are a pool of pre-placed dynamic spheres~~ (CB-2); CB-3: each throw spawns a ball (SCR-43).
- Medal times: `MEDALS` in `Tools/course.py` (CB-13).

## Project setup (CB-2 step 1)

- Input actions (`Assets/Data/input.actions.json`, slice subset of design §2.2): `cb.steer` (axis), `cb.tuck`,
  `cb.brake`, `cb.jump`, `cb.throw`, `cb.reset`. Pause is the engine's `ui.pause`. Gamepad triggers are bound as
  axes 5 (RT, tuck) and 4 (LT, brake).
- Collision layers: `Terrain, GT, Rider, Snowball, Obstacle, Pickup`, every pair colliding for now (bodies stay on
  the default layer until a pair needs filtering).
- Pause menu: Save/Load row hidden (the slice has no saves). CB-3: since GUI-44 each race scene has its own
  `PauseMenu` entity (below).
- Strings: `menu.*` (Title), `hud.*` (race HUD), `results.*` (results panel) in `Assets/strings.properties`.

## CB-3 milestone 3: Last One Standing (2026-12-18)

**Replaced by CB-12** (below): the slope is endless, there are no lives and no bottom. Kept for the history.

- **Offline, against AI** (answer to the old question 1: the recommended option; no reply came). Title > Last One
  Standing opens `LastStanding` (built by `Tools/rebuild.sh standing LastStanding`; course key `standing` in
  `Tools/course.py`: 36 segments, about 1.9 km down, seeded obstacles, kickers and powder piles, 6 racers = player +
  `Racer_1..5`). Not a generated-forever slope: it is long enough that the avalanche decides the race.
- `Survival.kts` (entity `RaceManager`, so `GtController` waits for its `race.state`): countdown, a checkpoint event
  every 40 m (a knock-off puts the racer back up to 40 m up the slope), **eliminations**, the player's result
  (`race.finished` with `outcome` winner / survived / out, the position = racers still in play when you went out).
  An eliminated racer is sent `race.racer_finished`: it stops and leaves the brawl.
- Rules (**assumption**: the design's "5 s off a GT" needs rider models and on-foot running, which the game lacks; a
  knock-off always puts the racer back on its own GT after 2 s): the avalanche catching you = out; every other
  knock-off (obstacle, snowball, kick, tackle, a fall) costs one of 3 lives (`lives`), the third puts you out.
  Reaching the finish line at the bottom = made it down (counts as in play for ever). Avalanche: released 8 s
  after GO, 12 m/s rising 0.3 m/s per second to 22 m/s.
- Headless run (idle player): racers go out one by one, the last at 1:23; the idle player is out at about 0:44.
  Whether a person can win (beat 22 m/s for 90 s) is **not checked**: play it and tune `maxSpeed` / `accel` in
  `Tools/course.py` (`AVALANCHE`).
- `Hud.kts` shows *Lives n* and *In play n/6* and *Lasted m:ss.cc* in this mode (mode `standing`, also set by
  `Survival.kts`). No leaderboard, medal or unlock for it.
- Tests: `Test_Standing` (copy of `LastStanding` + `StandingTest`: scenario `standing-run`, the idle player is put out,
  the results panel shows) and `standing-title` (Title button opens the scene). 18 scenarios pass (`pause-display`
  needs `--windowed`).
- **Not done**: duos in Last One Standing (Doubles needs two gamepads and there is no way to test it here), Online
  Time Trial and online Last One Standing (`ctx.net` hosts and joins, but one computer cannot check a session with
  two installs, and the live service is not up), rider customization beyond the GT garage.

## CB-29: the left stick in every menu (2026-12-30)

- **Rule of the engine** (GUI-73): the left stick moves the highlight only on a **modal** canvas, the D-pad on every one. So: every menu is on a modal canvas,
  the race HUD never is (there the stick steers).
- **Title and Garage**: their `Canvas` is modal. The pause menu (also as the Options page) already was.
- **Results and online standings** stood on the HUD's canvas. `ResultsPanel` and `OnlineResults` now stand on `ResultsCanvas` (modal, above the HUD, hidden until
  `Hud.kts` or `NetRace.kts` shows it), in every race scene. The board beside the results has no buttons and stays on the HUD's canvas.
- `Tools/ui.py` builds menus this way; `ui.py modal <out> <Scene>` changes a scene made before. A new menu: call `modal(u)` on its canvas.
- **Tests**: `NavTest.kts` logs every move of the highlight. `Tools/nav_scenarios.py` writes ten scenarios `nav-<title|garage|race|lobby|standings>-<stick|dpad>`:
  the same walk with either device. With modal off all five stick ones fail and the D-pad ones pass. New scenes `Test_Garage` and `Test_Menus` (Bluebird; the race is
  over after 5 s): `bash Tools/test_scenes.sh nav`. A scenario **can** open the pause menu now, with the raw code `pad.start`.
- `bluebird-finish` failed on this install before any change: a rival now stole the idle player's GT. `Test_Race` has no steals any more (`steal` and `brawl` test them).
- **Copies of scenes** are made with `scene.duplicateAsTest` and a rename now (`Tools/test_scenes.sh`), no longer replayed as operations: see the first gap.
- Human steps: `docs/testing/CB-29.md`.

### Engine gaps (reported to the lead)

- `component.set` refuses the GTs' runner grip (`lateralFriction` 10.8 and 7.2: "must be from 0 to 5"). Scenes that hold it load and ride, but **no scene with GTs can be
  built anew**: `Tools/course.py`, `Tools/rebuild.sh`, `Tools/replay_scene.py`.
- ~~Headless runs and captures show the pause menu's Save / Load row, which this game hides~~: fixed in the engine; `nav-race` goes down past it now (CB-31).
- The pause menu has a new **Camera** page (distance, height, field of view, invert) in every race. Hidden since CB-31.

### CB-43, CB-44, CB-38: quality, loading ahead, and the sleds stay as they are (2027-01-01)

- **MSAA** is not set in the project any more: it follows the graphics quality (2 samples at High, 4 at Ultra).
- **The Title loads ahead** every kid (`Riders.kts`) and every sled part (`sledFiles` in `GtLooks.kts`): a new part goes into that list, a new kid comes by itself. Whoever leaves the Title asks `ahead.ask` and waits for
  both `ahead.loaded` (at most `loadTime`), because a scene change stops what is still loading. Online the host does not wait: joining takes longer than loading.
- **The countdown** takes at most 0.1 s a frame, or the opening of the scene is taken off it.
- **Measured** with `Tools/start_time.py` (the exported game against an older commit). What still stands still at the start is the engine's scene change, about 2 s.
- **Swapping models instead of hidden parts (CB-38) was built, measured and taken out**: `ScriptRenderer.setModel` shows the new model a frame later at the earliest, also when it is loaded. The first picture of a race stands
  about 0.2 s, and it showed the Classic in place of the player's sled; in the Garage the parts changed in different frames. Try again when a loaded model shows at once. Numbers: `docs/testing/CB-38.md`.

## Questions for the human

See section 5 of `docs/design.md` (all answered 2026-12-17); new ones at the end of this file (CB-3 milestone 2).

## Bluebird Bowl course (CB-2 step 2)

- The course is generated by `Tools/course.py` (one table of segments: slope length, pitch). It writes skate batch
  files; run `python3 Tools/course.py <section> out.jsonl` then `skate batch . out.jsonl`.
- **Workaround**: the design wanted a sculpted `TerrainComponent`. From the CLI, `terrain.stroke` reports changed
  chunks but neither `scene.run` raycasts nor `scene.capture` show any height change (even a 100 m raise), and the
  recipe step types and stamp fields are not documented. So the run is a chain of 11 static snow slabs
  (`Course/Seg_00..10`, 50 m wide, about 600 m long, 128 m drop, going down -Z from z = 300 to z = -303), with blue
  fences on both sides and a snow block under each slab for looks. A flat snow terrain (`Valley`) is the ground.
- Two natural lips where the pitch jumps (Seg_02 -> 03: 15 -> 24 degrees, Seg_05 -> 06: 14 -> 23 degrees).
- Each slab runs 1 m past its downhill end under the next slab, so there is no gap and no step facing uphill.

## The GT (CB-2 step 3)

- `Player` (and later `Racer_1..3`): a Dynamic chassis (box 1.1 x 0.44 x 2.22 m since CB-15, 120 kg) with a `VehicleComponent`
  whose 4 small wheels (radius 0.18 m, lower grip than a car) act as runners. The vehicle's forward is local +Z, so
  GTs start with yaw 180 to face down the course (-Z). Steering +1 turns toward +X (screen right).
- Gravity drives it (throttle always 0). `GtController.kts` adds air drag (`drag`, lower when tucking, higher when
  braking) so the top speed stays near 20 to 28 m/s, hops (`hopSpeed`), resets to the last gate, wobbles on a
  snowball hit and spins out for 2 s when knocked off (3 hits in 4 s, or losing more than `knockDecel` m/s in one
  physics step above 10 m/s: an obstacle at speed). Scripts get no collision callbacks, so a speed loss with another
  GT within 3.5 m counts as a bump between racers, not a knock-off (the pack bumped the player off in the first
  windowed plays).
- The same script drives the AI racers (`ai = true`): steer toward the next gate with a random line offset, random
  tuck, a snowball every 6 to 10 s.
- Look: placeholder boxes (yellow body, blue runners), a cylinder rider and a helmet; no colliders on the parts.
- Not done then: snow trails (`TrailWriterComponent` writes only on terrain, and the run is not terrain), powder spray. Both: CB-14.
- Camera: the scene `Camera` has a `FollowCameraComponent` on `Player` (7 m, pitch 14, fov 60).

## Course content (CB-2 step 4)

- `Gates/Start` (z 296), `Gates/Gate_1..8` (12 m wide, alternating left and right of the centre line, yellow and
  blue), `Gates/Finish` (z -250, full width). Markers sit on the snow; poles and banners have no collider.
- `Course/Seg_xx/Kicker_1..3`: yellow boxes tilted 16 to 18 degrees, sunk in the slab (lips about 1.9 m, 1.9 m and
  3 m for the big finale kicker before the finish).
- `Pickups/Powder_1..2`: white mounds without collider at z 80 (left) and z -115 (right).
- `Obstacles`: 18 pines (`Trunk` cylinder collider + `Crown` pine model), 8 rocks (`rock.skmat`), 4 crates and
  3 barrels (built-in prefabs, stand-ins for snowmen and log piles). Fences line both sides.
- A GT left alone reaches the bottom in about 45 s.

## Race logic (CB-2 step 5)

- `RaceManager` entity (`RaceManager.kts`): countdown 3-2-1-GO, then gates checked when a racer goes below a gate's
  line (|x - gate x| > 6.5 m is a miss: +5 s), finish below `Gates/Finish`. Manual reset +3 s, big jump (0.8 s of
  air, clean landing) -0.5 s. Positions: finished racers by total time, then the others by distance down the run.
- Medals (properties, to tune after playtests): gold <= 50 s, silver <= 56 s, bronze <= 64 s. A GT held in tuck
  straight down the middle (no steering) takes about 46 s and misses 4 gates.
- Scripts talk through events only (list at the top of each script); the HUD listens to `race.*`.

## Snowballs (CB-2 step 6)

- `Snowballs` entity (`Snowballs.kts`) owns a pool of 12 dynamic balls (`Snowball_01..12`, 0.3 kg, CCD, gravity
  x0.6). Unused balls rest on `Snowballs/Shelf`, a static box hidden 40 m under the valley at x 300 (scripts cannot
  spawn or hide entities, so balls are teleported there).
- A throw (`snowball.throw` from `GtController`) aims at the nearest racer ahead within 45 m (player) or 25 m (AI,
  which prefers the player and does not throw without a target), leading the target by its relative speed; no
  target: straight ahead. Hits are checked every physics step with `overlapBox` (0.7 m) around each live ball;
  a ball lives 2.5 s.
- Ammo: 3 per racer; riding within 4.5 m of a powder pile refills it.

## AI racers and handling (CB-2 step 7)

- `Racer_1..3` (blue, grey, near-black GTs) use `GtController.kts` with `ai = true`. They steer at the next gate
  (with a random line offset), start turning toward the following gate once lined up and close, brake for sharp
  turns, tuck at random on straights and throw a snowball every 6 to 10 s when a racer (the player first) is
  within 25 m ahead.
- Handling (all GTs): an arcade turn assist (`turnRate`, the yaw rate follows the steering on the snow), runner grip
  (`runnerGrip`, sideways slide turns into speed along the heading), the yaw rate capped and damped in the air (a
  lip no longer spins a GT round), and a push-off at GO (`startPush` 7 m/s).
- Headless race with the player holding tuck only (seed of the project): AI totals 30 to 37 s with 0 or 1 missed
  gate; the player rides 30 s but misses 7 gates. Medal times set to gold 33 s, silver 38 s, bronze 45 s:
  to tune once a person plays it.
- `debug = true` on a GT logs its position, heading, steering and speed 4 times a second.

## HUD and results (CB-2 step 8)

- Race HUD (`Bluebird` `Canvas`, `Hud.kts`): time and gate top-left, position top-right, snowballs bottom-right,
  countdown / GO / Finish! in the centre, short messages (missed gate, knocked off, back on track, refill, big air).
- **Workaround**: a script can show or hide only UI text (`ScriptUiText.visible`), not a panel or a button, so the
  results are a separate `Results` scene (panel, time, position, missed gates with their penalty, medal, and the
  buttons Race again / Title screen). `Hud.kts` keeps the result in `ctx.saves.data["result"]` (shared across scene
  loads) and opens `Results` 3 s after `race.finished`.
- `RaceManager` publishes the result once the other racers finished, or 10 s after the player: positions compare
  total times (penalties and bonuses in); a racer still on the course gets an estimated total.
- No leaderboard, initials or leaderboard storage in the slice (owner decision): CB-4, online.

## Title scene and pause menu (CB-2 step 10)

- `MainScene` renamed `Title` (the default scene): title, Bluebird Bowl subtitle, Start race and Quit buttons, a
  controls hint (`Title.kts`). Start race opens `Bluebird`; Quit calls `ctx.game.quit()`.
- No button has the focus when a screen opens (no field or script call sets it): keyboard and gamepad players press
  a direction first (`ui.down` / `ui.up`), then confirm. Mouse clicks work at once.
- Pause menu: the engine's built-in one (Resume, Restart, Language, Volume, Quit); Save/Load hidden.

## Tests (CB-2 step 11)

- Test scenes, never shipped (CB-26): `Test_Race` (a copy of the straight `Bluebird` from before CB-27, made with
  `scene.saveAs`, plus `RaceFinishTest`; the HUD waits 30 s before Results there) and `Test_Snowball` (a floor, a
  `Thrower` marker, a parked `Target` box, the snowball pool and `SnowballHitTest`). Since CB-27 it stays straight: it
  tests the race's rules, and the straight run is what Bunny Hill and Last One Standing still use.
- Scenarios: `bluebird-smoke`, `bluebird-finish`, `snowball-hit`, `title-start`, `results-smoke`. Both PASS tests
  were broken on purpose once (short timeouts) and failed as expected.
- Manual play steps: `docs/testing/CB-2.md`.

## Export (CB-2)

- `skate op project.export . --target WINDOWS --launcher JAR`
  writes `Builds/` (`run-game.bat`, `skate-game.jar`, `game.bin`); `skate op project.play . --build Builds` plays it.
- The default EXE launcher also exports (`Builds/CrashBang.exe`), but on the developer machine Windows Application
  Control blocks the unsigned exe; a relative `--outputDir` makes the EXE export fail (doubled icon path).
- The exported game shows the engine's default splash (a skateboard picture): CrashBang! needs its own splash
  (`project.setSplash`) once there is art.

## Engine gaps met in CB-2 (reported to the lead)

- Kit `script-api.md` still lacks `ScriptUiText`, `ScriptAudioSource`, `ScriptMaterial` after `skate ai update`
  (G3); `docs/scripting-api.md` has them, so the scripts follow the user doc.
- `skate batch --dry-run` writes files (`scene.create` leaves the `.scene`, `terrain.stroke` a `.skterrain`,
  `material.saveFile` the `.skmat`); `scene.saveAs` does not add the scene to the project list.
- Terrain sculpting from the CLI has no visible effect in runs and captures; recipe steps, stamps and layer
  surfaces are undocumented. Hence the slab course (no snow trails: trails need terrain).
- Game UI: scripts can hide only text, not panels or buttons (results moved to a scene); no initial focus; the
  focus actions (`ui.up`, `ui.down`) are not in the kit.
- `project.play` warns that the timeline's `cb.*` actions are undefined although the game reads them.

## CB-3 milestone 1 (2026-12-17)

Scope given by the lead: replace the CB-2 workarounds with the new engine features, a second mountain unlocked after
the first, local doubles, GT looks. Not yet: online modes, the leaderboard (wait for `ctx.net` / `ctx.leaderboards`),
the pause menu (GUI-44 lands next round: then add the Pause Menu to Bluebird and Greyrock with
`entity.createUi --kind PAUSE_MENU`), kicks, tackles, steals, tutorial, Last One Standing.

**Engine install**: the herd's `SKATE_DIST` pointed at `dist/qa` (built at 15:05, none of the new features). The
rebuilt install is `dist/skate` (`dist.json` head 26bb8d6e7, not the 8c173e7bd the lead quoted); every command of
this milestone ran with `SKATE_DIST=/mnt/c/Users/as00p/AppData/Local/skate-builder/dist/skate`.

### Workarounds replaced

| CB-2 workaround | CB-3 |
|---|---|
| 12 pre-placed snowballs parked on a hidden shelf, hits by `overlapBox` | `Snowballs.kts` spawns a sphere per throw (`ctx.scene.spawnPrimitive`), sets size, mass and colour, gives it its speed on the spawn frame (PHY-74), takes the hit from `physics.collision` (SCR-45) and destroys it on first contact or after 2.5 s. Gravity x0.6 is done by the script (no `gravityScale` / `useCCD` from scripts). |
| Knock-off guessed from a speed loss, unless another GT was within 3.5 m | `onCollisionEnter` on the GT: an entity under `Obstacles` hit with an impulse over `knockImpulse` (900; a pine at speed is ~3000, a crate ~400). Bumps with GTs, fences, snow and kickers never knock off. |
| 4 small car wheels as runners | PHY-72 runner wheels (`runner: true`, radius 0.1, suspension 0.05-0.2). They slide with the ground's friction, so the slabs and kickers went from friction 0.15 to 0.03 (`SLAB_FRICTION`), and the runners' lateral curve is x12 (`LAT`) to keep the sideways grip. AI times on Bluebird: 29 to 39 s, as in CB-2. Brake no longer acts on runners: braking is the script's drag only. |
| Results in a separate `Results` scene | A hidden `ResultsPanel` in each race canvas, shown by `Hud.kts` (GUI-43 `ScriptUiElement.visible`) with Race again focused; Race again = `ctx.scene.restart()`. The Results scene is deleted. |
| No focus on menus (press a direction first) | `initialFocus` on the first button of every menu and panel; `focus()` when a panel opens. |
| `scene.saveAs` did not list the scene | It does now (CLI-32): `Test_Race` was remade with it. |

Not replaced: vehicle presets (PHY-75 / CLI-38: no `physics.applyVehiclePreset` in this install).

### Mountains and progression

- `Tools/course.py` now builds any course from its `COURSES` table (`bluebird`, `greyrock`):
  `python3 Tools/course.py scene g.jsonl greyrock` + `python3 Tools/ui.py hud h.jsonl Greyrock`, then `skate batch`.
- **Greyrock Gulch** (`Greyrock`, mountain 2: obstacles and braking): 30 m wide gully between 3 m rock walls, 575 m of
  slope with two steep drops (16 -> 27 and 17 -> 28 degrees), 9 gates, 2 kickers, 12 boulders, 4 log piles across the
  line, cloudy afternoon. Medals (RaceManager properties) gold 36 s, silver 42 s, bronze 50 s: AI totals about 41 s
  (ride 27 to 37 s); to tune after a person plays it.
- AI racers ride round an obstacle ahead: an `overlapBox` probe 24 m along the heading; the dodge keeps its side
  while the obstacle is ahead (it flipped and crashed otherwise).
- `Progress.kts` (entity `Progress` in each race scene, properties `mountain`, `next`): on `race.finished` it keeps
  the best time and best medal per mountain (`ctx.saves.data["progress"]`), unlocks `next` on a top-3 finish
  (`ctx.saves.data["unlocked"]`) and saves the slot `profile`. Title loads `profile` when the game starts.
- Stars = best medal per mountain (bronze 1, silver 2, gold 3); shown on Title and in the Garage.

### Title, doubles

- Title: Mountain Cup / Doubles / Garage / Quit, then the mountain list (locked ones greyed with the reason; best time
  and medal on each). `ctx.saves.data["mode"]` = `solo` or `doubles` for the race.
- **Doubles** (owner: pilot + gunner): needs two gamepads (`ctx.input.playerCount >= 2`, else a message). In the race
  the player GT reads pad 1 (`ctx.input.player(0)`) for steer, tuck, brake, jump and reset, pad 2
  (`ctx.input.player(1)`) for throw; the keyboard does nothing. A second rider (`Gunner`) sits behind the pilot. The
  HUD shows the roles and warns while a pad is unplugged. Same races, medals and unlocks as the Mountain Cup.
  *Assumption*: the gunner only throws until kicks/tackles/steals exist; the pair shares one ammo count.

### GT looks (cosmetic only, owner)

- `Garage` scene: the player's GT on a turntable; buttons cycle Paint, Runners, Jacket (the kid since CB-16) and Body (Classic,
  Rocket 2 stars, Shark 4, Retro 6, Comet 8). A locked body is shown with its price but not kept. Back saves `profile`.
- `GtLooks.kts` (on `Player/Looks` in Bluebird, Greyrock and Garage) applies `ctx.saves.data["looks"]` with
  `ScriptMaterial.color` (per entity) and turns the sleds' parts (CB-15, step 3; `Rocket_*`, `Shark_*`, `Retro_*`, `Comet_*`, off in the scene)
  on with `entity.active`; the gunner shows in doubles. It publishes the catalogue for the Garage
  (`ctx.saves.data["looks.catalog"]`). Rider customization (kids, hats) waits for real models.
- Button labels cannot take arguments, so buttons whose label changes (mountains, garage rows) are blank buttons with
  a UI text on top (`<Name>Label`, `Tools/ui.py label_button`).

### Tests (CB-3)

- New test scenes (never shipped): `Test_Doubles` (GT on a slope, `DoublesTest`: pad timeline with `"player": n`,
  looks and gunner), `Test_Progress` (`ProgressTest`: 4th place unlocks nothing, 2nd unlocks Greyrock, the slot brings
  it back). `Test_Race` remade from Bluebird; `RaceFinishTest` also checks the results panel and its focus.
- Scenarios: `bluebird-smoke`, `bluebird-finish`, `greyrock-smoke`, `snowball-hit`, `doubles`, `progress-unlock`,
  `garage-cycle`, `title-start`. `doubles` was run with keyboard-only input and failed as expected.
- The exported build plays Title -> Bluebird (`project.play`). Manual steps: `docs/testing/CB-3.md`.

### Engine gaps met in CB-3 (reported to the lead)

- Install: the herd's `SKATE_DIST` is `dist/qa`, not the rebuilt `dist/skate`; `project.export` warns that
  `skate-game.jar` is older than the editor build (the exported game still ran the new APIs).
- No operation creates a project prefab (`scene.saveAs` to `Assets/Prefabs/x.prefab` writes `x.prefab.scene`), so
  `ctx.scene.spawn("Prefabs/...")` cannot be used for snowballs; `ScriptRigidBody` has no `gravityScale` / `useCCD`.
- No `physics.applyVehiclePreset` (PHY-75 / CLI-38) in this install.
- Button labels take no `args` and scripts cannot change them; UI text `args` are raw text (not string keys), so
  colour, shape and mountain names shown through args are English only.
- Runner wheels: a slab's body friction is the runners' ground friction (0.15 stops a sled on a 4 degree slope) and
  lateral grip is `lateralFriction` x that friction: undocumented for non-terrain ground in skate-physics.
- `project.export` (this install) writes a `.meta` beside every file of the project, also outside `Assets/`
  (`docs/*.md`, `Scenarios/*`, `game.settings.json`). The asset metas are committed; the others are git-ignored.
- A scenario cannot track an entity of a scene loaded during the run (`track` fails at once when the start scene
  lacks it), so the Title -> race flow is checked by `noErrors` only.

## CB-3 milestone 2 (2026-12-18)

Scope given by the lead: the game's own Pause Menu in every playable scene (GUI-44), the tutorial, the next
mountains unlocked in order, and the remaining local modes that need no online code. Not yet: online modes and the
leaderboard (SCR-46/SCR-47 and the online service).

**Engine install**: `SKATE_DIST=/mnt/c/Users/as00p/AppData/Local/skate-builder/dist/skate`; its `dist.json` says head
`a627fca20` (installed 2026-12-18 10:46), not the `f5922c74a` the lead quoted; it has `PAUSE_MENU` (GUI-44).

### Pause menu (GUI-44)

- `entity.createUi --kind PAUSE_MENU` in every race scene (Bluebird, Greyrock, BunnyHill, Yellowpine, Frostbite,
  CrashBang; `Tools/ui.py pause`, part of `hud`). Rows: Resume, Restart race, Language, Frame rate (the engine adds
  it), **Title screen** (ours, `PauseTitleButton`, handled by `Hud.kts`), Quit game, Volume. Save/Load stays hidden
  (`game.settings.json`).
- The menu's labels are string keys the game must define: `pause.title|resume|restart|language|save|load|quit|volume`
  and `frameRate.project|30|60|120|144|unlimited` (in `strings.properties`); without them the menu shows `!!key!!`.
- **Known problem** (gone with the engine of CB-7: it opens at once): scripts are paused with the game, so a click on *Title screen* reaches `Hud.kts` only when the
  menu closes (Resume or Esc). Kept because it still works (pick it, then resume); reported as an engine gap.
- Title and Garage have no pause menu (they are menus themselves: Quit and Back).

### Brawl: kick, tackle, steal (`Brawl.kts`, entity `Brawl` in each race scene)

- New input actions `cb.kick` (K, pad B) and `cb.tackle` (L, pad Y); in Doubles they are the gunner's (pad 2).
- Kick: the nearest racer beside you (3.2 m sideways, 2.8 m along); it wobbles 1.6 s and slows; a kick on a wobbling
  racer (a second kick within 1.6 s, or after a snowball) knocks it off. Cooldown 1.5 s. AIs kick a racer beside them
  now and then (35 % per try, every 4 s at most).
- Tackle: the nearest racer ahead or beside (up to 2.5 m behind) within 7 m. Within 4.5 m: a **steal**; farther: both
  fall; nobody: you fall. Cooldown 3 s. Landing on a wobbling racer or an empty GT takes it too (CB-11).
- ~~Assumption: a steal swaps the places, every racer keeps its own GT~~: the riders change GTs since CB-8 (below).
- Knock-offs shake the player's camera (`ScriptFollowCamera.shake`).

### Tutorial: Bunny Hill (`BunnyHill`, `Tutorial.kts`)

- A gentle, wide 650 m run (6 to 9 degrees), 2 gates, one slow blue dummy GT (`Racer_1`, AI, no throws or kicks).
  Eight lessons, each a prompt (top centre) and a check: steer through gate 1, tuck 1 s, brake 1 s, hop, hit the dummy
  with a snowball, kick it, tackle it (steal), finish. During the throw, kick and tackle lessons the dummy rides ahead
  of or beside the player (`gt.pace` in `GtController.kts`). About 80 s.
- Finishing it unlocks Bluebird Bowl (`Progress`: bunny -> bluebird) and marks `ctx.saves.data["tutorial"] = "done"`.
  It gives no medal (medal times 0: no free stars).
- **Skippable**: on a new profile (Bluebird Bowl not open), Mountain Cup, Time Trial and Doubles first offer *Play the
  tutorial* / *Skip it*; Skip unlocks Bluebird Bowl. Title > Tutorial replays it any time.

### Mountains 3 to 5 (unlocked in order: top 3 in a race on the one before)

All built by `Tools/rebuild.sh <course> <Scene>` from `Tools/course.py` (new course keys: `ICE`, `GAPS`, `ISLANDS`,
`NIGHT`, `AVALANCHE`, `RACERS`, `AI_PROPS`, `GRID`, `TUTORIAL`).

| # | Scene | Signature | Medals (gold/silver/bronze) | Headless AI totals |
|---|---|---|---|---|
| 3 | `Yellowpine` Yellowpine Pass | forest switchbacks: a bowl, three hairpins, a gully, a tree island with a kicker on its left (since CB-19; straight before) | 41 / 46 / 56 s | 40 to 70 s |
| 4 | `Frostbite` Frostbite Falls | foggy; two frozen waterfalls (28-30 degrees), one long curl between them, a 14 m gap cleared off a full-width kicker, a frozen lake that bends (since CB-27) | 36.5 / 40 / 50 s | 32 to 53 s |
| 5 | `CrashBang` Mount CrashBang | night (dark sky, floodlight over each gate, clock frozen), steep, two hairpins, a bowl of ice, a tree island, logs, and the avalanche (bends since CB-27) | 40 / 46 / 57 s | 38 to 64 s |

- **Ice**: slabs named `Ice` (friction 0.015, `ice.skmat`); `GtController` raycasts down every 0.1 s and on ice uses
  `iceGrip` (x0.25 runner grip) and `iceTurn` (x0.6 turn rate): GTs slide wide.
- **Gaps**: a segment with no slab. A racer airborne longer than `fallAir` (2.5 s) is put back at its last gate as a
  knock-off (also covers flying over a wall).
- **Avalanche** (`Avalanche.kts`): released 5 s after GO above the start, 12 m/s rising by 1 m/s each second to
  22 m/s, following the run's profile; a racer inside it is knocked off (then 4 s to get clear); it stops at the
  finish. It catches racers who crash, not a clean run (AI riding 31 s escape it).
- Medal times are first guesses from AI runs: to tune once a person plays.

### Time Trial (`Ghost.kts`, entity `Ghost` in each mountain)

- Title > Time Trial > a mountain (`mode = "timetrial"`): the AI racers are switched off (`RaceManager`), no position
  on the HUD; the ghost (a pale GT, no physics) replays your best run on that mountain; the run is recorded every
  0.1 s; a faster finish replaces the ghost (`ctx.saves.data["ghost.<mountain>"] = {ms, frames}`, slot `profile`).
- A Time Trial never unlocks a mountain (no rivals); it keeps the best time and medal. No leaderboard (online, later).
- **Not done: Last One Standing** (design: 2 to 16 players, singles or duos): treated as an online mode, so it waits
  with Online Time Trial. A local version against AI racers is possible with the avalanche and runtime spawning: see
  *Questions for the human*.

### Title

- Main menu: Mountain Cup, Time Trial, Doubles, Tutorial, Garage, Quit. Mountain list: the five mountains (locked
  ones greyed, the first locked one says why; best time and medal on the open ones).
- Stars count only the five mountains' medals (the tutorial gives none).

### Tests (CB-3 milestone 2)

- New test scenes (never shipped): `Test_Brawl` (two GTs on a slab, `BrawlTest`), `Test_Tutorial` (copy of BunnyHill +
  `TutorialTest`), `Test_Trial` (copy of Bluebird + `TrialTest`: switches to Time Trial and restarts the scene, races
  alone, saves the ghost, restarts, checks the ghost replays). `Test_Race` remade from Bluebird (now with pause menu,
  brawl and ghost).
- New scenarios: `brawl`, `tutorial`, `trial-ghost`, `title-skip`, `yellowpine-smoke`, `frostbite-gap` (the AI racers
  clear the gap and reach the valley), `crashbang-avalanche` (the avalanche comes down the run). 15 scenarios in all.
  `brawl` and `tutorial` failed as expected before their timelines were right and with the kick left out.
- The pause menu is checked with `project.play` (`Scenarios/pause-title.jsonl`, by hand): a scenario rejects `ui.pause`
  (engine gap).
- `.skate/` (the `project.play` build) is git-ignored now; milestone 1 had committed it.

### Engine gaps met in milestone 2 (reported to the lead)

- `PAUSE_MENU` creates rows whose string keys (`pause.*`, `frameRate.*`) the project lacks and no doc lists; it adds
  a Frame rate row nobody mentions; a game button in its panel gets `ui.clicked` only after the menu closes; the kit's
  `skate-game-ui` still describes the built-in pause menu every game had before GUI-44; `entity.createUi --dry-run`
  prints `null`.
- Scenarios reject `ui.pause` ("unknown input actions"), and `project.play` lists it under `unknownActions`, although
  the game handles it and the menu opens: pausing cannot be tested by a scenario.
- Which script's `onCreate` runs first is not documented: an event emitted in one `onCreate` is missed by scripts
  created after it (the ghost's start message had to wait for the first update).
- `project.play` writes `.skate/play/build` inside the project and the template's `.gitignore` does not ignore it.

## CB-5: fullscreen (2026-12-18)

- **Engine install**: `dist/skate` (rebuilt; `dist.json` head `2a8beb6a6`, version string still `v0.46.0.1.19`). The
  herd's PATH wrapper still points `SKATE_DIST` at `dist/qa`, which has no `project.setDisplay`: export
  `SKATE_DIST=/mnt/c/Users/as00p/AppData/Local/skate-builder/dist/skate` first. `skate ai update .` refreshed the kit.
- `skate op project.setDisplay . --fullscreen true` (vsync stays on): `CrashBang.skateproject` has `"fullscreen": true`.
  The exported game opens as a borderless window over the whole monitor (checked with the Win32 window rect while
  `project.play` ran: 0,0-1920,1200 on a 1920x1200 screen).
- The pause menu's **Display** row (Fullscreen / Windowed) and **Frame rate** row are added by the engine at run time:
  they are not entities of `PauseMenu/Panel`, so the menus made under GUI-44 got them with no scene edit. With the
  two extra rows the stock 760 px panel cut off the Volume slider: `PauseMenu/Panel` height is 860 in every scene with
  a pause menu (`Tools/ui.py pause` sets it too). Its text comes from the engine (`display.*`).
- Display row, F11 and Alt+Enter share the saved `engine.fullscreen` choice. **Known engine bug**: switching to
  Windowed (Display row or F11) only moves the window to 100,100; it stays borderless and 1920x1200, half off the
  screen, instead of a framed 1920x1080 window. Switching back to Fullscreen puts it back. Reported to the lead.
- `ui.pause` now works in scenario timelines and `project.play` (no `unknownActions`): `Scenarios/pause-display`
  (windowed; `skate test . Scenarios/pause-display.scenario.json --windowed`) pauses and flips Display twice.
- `project.play` warns that every `pause.*` / `frameRate.*` key of ours is "defined in several tables" (the engine now
  ships them in `hud.properties`); ours win, as the kit says. Kept: `pause.restart=Restart race` is ours on purpose.
- Manual steps: `docs/testing/CB-5.md`.

## CB-4: online leaderboards (2026-12-18)

- **Engine install**: `dist/skate` (`dist.json` head `2a8beb6a6`, not the `8915ef1e4` the lead quoted); the PATH
  wrapper still points at `dist/qa`, which has no `project.setOnlineSettings`: export
  `SKATE_DIST=/mnt/c/Users/as00p/AppData/Local/skate-builder/dist/skate` first.
- **Online settings** (`project.setOnlineSettings`): service `https://skate-online.onrender.com`, game id `crashbang`,
  boards `bluebird.time`, `greyrock.time`, `yellowpine.time`, `frostbite.time`, `crashbang.time`: ascending, `timeMs`,
  15 000 to 600 000 ms (no course is near 15 s even with jump bonuses; 10 min covers a slow run with every gate
  missed). The human sends them with `skate online sync-boards` (he holds the admin token; agents never do).
- `Leaderboard.kts` on a `BoardPanel` (Title, and beside the results panel in the five mountains; the results panel
  moved 280 px left). Race scenes: on `race.finished` it submits (`ctx.leaderboards.submit`), shows *New best! Online
  rank n* / *Online rank n* / *Saved on this computer* (the engine keeps the time and sends it later) and loads the top
  10; the panel shows with the results (`results.shown`, new event from `Hud.kts`). Title: main menu **Leaderboards**
  (between Tutorial and Garage), `<` / `>` cycle the mountains, *Your name* field (Enter: `ctx.leaderboards.setName`;
  the engine gives a new install a name like `Player-7SG5`). Rows: `rank. name time`, the player's own in yellow;
  *Online* or *Local* (the engine's local board answers when the service does not).
- `source = fake` (script property) answers from an in-script board seeded with 11 rivals: the game tests use it, so
  they never reach the live service. `Test_Race` (bluebird-finish: `TEST BoardSubmit`, `TEST BoardPanel`) and
  `Test_Board` (a copy of Title, `BoardTest`, scenario `board-title`) use it.
- **Headless runs never answer `ctx.leaderboards`**: in `scene.run` (and so `skate test`) no request leaves and the
  callback never runs, not even from the local board (checked against a fake service for 9 s of wall time). So the
  real client is only checked in the exported game: `Tools/fake_online.py` (a fake of the service's `/v1` routes,
  in memory) and `Tools/board_check.sh title|race` (switches the service URL to `http://localhost:8765` for one
  `project.play`, then back). Both passed: install, boards, top, submit (rank 4 behind three seeded rivals), the
  results board (screenshot `Captures/board-check-race/shot-66s.png`). Windows reaches a server in WSL on localhost.
- Each `project.play` export on this computer reuses the same install (same name across runs): two installs need two
  computers (or two Windows users), hence the manual check in `docs/testing/CB-4.md`.
- Not done: the live service was not contacted (asleep / client address being fixed; and no admin token).

## CB-7: home menu (2026-12-22)

### Engine install, and the project made again

- **Engine install**: `dist/skate`, `dist.json` head `99545be52` (version string still `v0.46.0.1.19`; the herd's PATH
  wrapper points at it now). It refuses files of the older format ("format 1, current 2 ... Recreate it"; scenes "format
  3, current 4") and has no migration, so **no command opened the game**, `skate ai update` included.
- Recreated: a new project from `skate create`, the project settings through `project.*`, and the 18 scenes replayed as
  operations by `Tools/replay_scene.py` (it only reads the old `.scene`). Compared field by field afterwards: no
  difference but the new format's (GUIDs for paths, two new fields). The scenarios then passed (18) before the menu was
  touched. Keep the tool for the next format change; it also copies a scene (`--as`) or some objects (`--only`).
- The project file names scenes by GUID now: `Tools/rebuild.sh` looks for the scene file instead.
- `ghost.skmat` had an unknown parameter (`emissive`, now `emissiveFactor`): the ghost's glow never worked before.
- ~~Test scenes are not flagged with `project.setSceneTest`~~: they are since CB-26 (it wrote absolute paths then).

### The menu (`Title` scene, `Title.kts`, `Tools/ui.py title`)

```
Main: Play, Garage, Leaderboards, Options, Quit
  Play: Mountain Cup, Time Trial, Doubles, Last One Standing, Tutorial, Back
    Mountains (of the mode chosen), or the tutorial offer on a new profile (now with Back)
  Leaderboards     Options > Controls
```

- One panel per page; each focuses its first button. Back, Esc and pad B go one step up, to the button that opened the
  page (also in the Garage, where they save). On Main they do nothing: quitting is a button only.
- **Options is the engine's pause menu** (`PauseMenu` in Title, shown by the script): Back (its Resume row), Language,
  Frame rate, Display. Restart, Save/Load and Quit are deleted there. Ours: the volume row and Controls.
- **Workarounds** (all reported): the entity is off while another page shows, or Esc would open it anywhere; the engine
  adds its Frame rate and Display rows again each time it goes on, so `Title.kts` destroys them on close; a menu opened
  by a script does not refresh Language and Volume, so the script writes the first and has -/+ buttons for the second.
- **Kept between runs**: language, frame rate, display (engine, `game.settings.json`), volume (ours: the engine does not
  keep a volume set by a script). `volume` and `volume.base` in the profile; the race pause menu's slider wins when it
  was used later (`restoreVolume`).
- **Controls** changes the bindings since CB-18 (below).
- **French** added (assumption: a Language option needs a second language): `strings_fr.properties` holds every key.
  Names passed as text arguments are `@key` now (mountains, medals, colours, bodies). The mountains keep their names.
- The player's GT turns beside the menu, with the Garage looks (a stage copied from `Garage`; the camera too).
- Not done (assumption: later polish): menu sounds, a logo. (Music and the separate volumes: CB-17.)

### Tests

- `Test_Board` is a copy of Title made again after each change to it (fake leaderboard, slot `menu_test`) with
  `MenuTest.kts`: whenever a page opens it checks that only that page shows and that the right button has the focus.
  Scenarios `menu-home|play|mountains|tutorial|options|controls`, `board-title`; `menu-garage`; from the real Title,
  `title-start` (tutorial), `title-skip` (Bluebird race), `standing-title`. `menu-volume` (windowed) checks the restored
  volume. `menu-play` was broken on purpose once and failed.
- One `skate test` run keeps the save slots of the scenarios before (reported): `MenuTest` deletes its own.
- Seen in the exported game, by keyboard actions: every page in English and French, 21:9 and 4:3 captures of the first
  page. **Not checked**: a real mouse and a real gamepad, and how it feels.

## CB-6: online (2026-12-22)

### Design

- **Way in**: Play > **Online** (host, or join with a code or an address) > **Lobby** (code, mode, mountain, players;
  the host chooses and starts) > the race > standings > back to the lobby. `Online.kts` (Title) runs the pages,
  `NetRace.kts` (every race scene) the race. A failed join, a full or started game and a lost host end on the Online
  page with a message (`net.notice` carries it out of a race scene).
- **One session, scenes change under it**: `ctx.net.shared["match"]` = {mode, mountain, crews}; crew *i* rides `Net_<i+1>`,
  a GT of the pool each race scene keeps parked under the map. The offline GTs are parked during an online race.
- **Who decides**: each player's game rides and judges its own GT (gates, obstacles, avalanche, finish). An attack is
  judged by the attacker's screen, checked by the host (own GT, reach, rate) and then told to everyone. The host checks
  a finish against its own clock and writes the results. Good for games between friends, no protection from a cheater.
- **Poses go as the game's messages** (20 a second, through the host, shown a little behind and interpolated), not by the
  engine's replication (`NetworkIdentity`): in the exported game it never starts in a scene loaded with
  `ctx.net.loadScene` ("setOwner refused: ... is not replicated"), though a `--clients` run does it. Reported.
- The start is a shared match time (`go`), so 3-2-1 is the same everywhere; it waits for the slowest to load (20 s most).
- Pausing does not stop an online race (the engine would freeze the host's clock for everyone).
- **Assumptions**: 8 GTs at most in Time Trial; the host may choose the mountains they unlocked (Bluebird Bowl always);
  an online race unlocks nothing and saves no ghost, but its time counts on the leaderboard; attacks are on.

- **Last One Standing** online (`Survival.kts`): the host decides outs and places from what every game reports and
  publishes the rows (`shared["standing"]`); every game shows only that. Up to 16 GTs, no AI racers. Out: the camera
  follows a rider in play until the round is over. A player who leaves is out.

- **Duos**: a crew of two, pilot and gunner, in Last One Standing. Online each plays from their own game: the pilot's
  rides the GT, the gunner's sends the attacks from where it sees the GT. Seats are each player's own choice (`seat` in
  their player data). When one leaves, the other does both jobs. Offline it is the Doubles input (a gamepad each) on
  the slope: Play > Last One Standing now asks *Ride alone* or *Duo*. The AI racers stay single.
- The host allows an attack up to 30 to 35 m away in its own view: with 0.3 s of delay each way, GTs that touch on one
  screen are that far apart on another.
- A player whose connection drops is only missed after 5 s: until then their GT stands still. A gunner taking over then
  may already have the avalanche on them.

- **Rider looks** (Garage): helmet colour (or *Like the GT*), hat and gear, beside the GT's paint, runners and body and the
  jacket. Looks only. Locks by stars as the bodies have. The looks go to the others in the player data; a player who
  never opened the Garage gets a paint of their own, so the pack can be told apart. The parts are primitives like the
  rider (`Tools/course.py rider`), to be replaced with the rider's model. **Assumption**: these four hats and gear are
  a first set; names above the GTs are not possible yet (reported).

### Tests

- `Tools/net_test.py` plays the lobby and a race with a host and clients (`scene.run` with `clients`, 60 ms, 3 % loss) and
  reads `NetLobbyTest` and `NetRaceTest` on every game: `skate test` cannot, a scenario has no `clients`. It failed as
  it should with the poses switched off. `Tools/test_scenes.sh` makes the test scenes again.
- Two and three copies of the exported game on this computer (each with its own `APPDATA`, so its own install): joined by
  address and by a real code, raced, same results, back to the lobby; started game, unreachable host, host left, host
  killed: the right message each time.
- The engine's text draws no line break (`\n` shows as `?`): messages are one line.

## CB-8: steals move the riders (2026-12-22)

- **Decided by the human** (2026-12-22): on a steal the riders really change GTs (it used to swap the places).
- What happens is in `docs/design.md` section 2.3. Same rules in the Cup, Doubles, Last One Standing and online.
- **How it is built**: a racer entity (`Player`, `Racer_n`, `Net_n`) is *a rider and the body under them*. Input, camera,
  crew, lives, gates and time hang on that entity and so follow the rider with no change. The GT itself is its look: the
  parts `sledParts` and `Rocket_*`, `Shark_*`, `Retro_*`, `Comet_*`, shown or not. A steal (`gt.steal`) moves the two bodies to each
  other's place (`GtController.kts`) and hangs each GT's parts under its new rider (`Brawl.kts`, `setParent`). It works
  because every GT rides the same; **if GTs ever get their own speed or grip, those values must move with the parts**.
  So `Racer_1` may sit on the player's GT: look for a GT's parts by parent, not by the racer's name.
- The leap (0.45 s) and the fall (2 s) are drawn by `Brawl.kts` on the rider's parts: every child that is not a GT part.
  A rider model hung under the racer will do the same.
- ~~The thrown rider gets on by themselves after 2 s~~ (they run to it since CB-10). They got on the GT left behind where it is by then; at the last gate if it is in the air or an obstacle is
  within 8 m ahead (**assumption**: the design's run to a free GT, without steering on foot). Nobody can attack them for 3 s.
- **AI steals** (`Brawl.kts` properties; **assumption**, to tune): once a second an AI with a GT in reach takes it with a
  12 % chance, at most every 12 s, not in the first 8 s. About one or two per race among four racers. Never in the tutorial.
- A duo changes GTs together (**assumption**; no solo gunner on a rival's GT).
- **Online**: the attacker's screen decides, the host passes it on (`gt.steal` with both places) and refuses a second
  steal of the same GT within 1 s. A pose now names the GT its rider sits on, so poses sent before the steal are dropped
  and nobody jumps back.
- *GT stolen!* shows when the steal counted (online: once the host allowed it). *Your GT was stolen!* is no longer
  overwritten by *Knocked off!* (nor are the tackle messages).
- **Tests**: `brawl` (the player steals: the parts, the seats, where both ride on), `steal` (new scene `Test_Steal`: a duo
  steals, then an AI by itself steals back), `standing-run` (`TEST StandingSteal`: lives, camera), `net_test.py trial`
  (`TEST NetSteal`: every game agrees who sits where) and `duos` (`TEST NetDuoSteal`: the gunner steals from their own game).
- Manual steps: `docs/testing/CB-8.md`.

## CB-9: every mode against the design, and the riding feel (2026-12-23)

### Gaps against docs/design.md section 2 (gameplay only)

How it was checked: every script read against the design, every mode played by the scenarios, `Tools/net_test.py` and
`Tools/ride_test.py`. "Fixed" = in CB-9. Looks and sounds are left out (CB-14 to CB-17).

| # | Design | The game today | Proposal |
|---|---|---|---|
| 1 | 2.2 hold the jump before a lip | a press gave one fixed hop | **Fixed** |
| 2 | 2.3 bonus for a clean *big jump* | any hop with 0.8 s of air earned it: hopping all the way down gave 19 to 28 bonuses, -10 to -14 s, better than gold on Yellowpine | **Fixed**: only off a kicker or a lip, landed straight |
| 3 | 2.2 tuck turns wider, brake turns tighter | they only changed the drag | **Fixed** |
| 4 | 2.6 the view widens with speed, shakes on hits and landings | fixed view, shakes only on a kick or a fall | **Fixed**: first with the camera's distance, since CB-20 with the field of view |
| 5 | 2.3 off the run: back at the last gate | over a wall the GT flew on beside the mountain until 2.5 s in the air, or rode on down there | **Fixed**: 1.2 s off the run, or touching ground beside it |
| 6 | 2.3 Off your GT: on foot to any free GT, `cb.reset` for +3 s, an empty GT slides on | back on alone after 2 s; reset does nothing while you are off | **Fixed** in CB-10 |
| 7 | 2.3 steal by jumping onto a GT | partly there: *taking off* within 3.5 m of a wobbling or fallen racer steals at once, without landing on anything; you can take a GT by accident with a jump meant for a lip | **Fixed** in CB-11 |
| 8 | 2.1 Last One Standing: endless, out after 5 s, last racer stays ahead | 1.9 km, 3 lives, the bottom counts as made it down | done, CB-12 |
| 9 | 2.1 Mountain Cup against 5 AI, top 3 unlocks | ~~3 AI: the top 3 *of 4* unlocks, too easy~~ | built in CB-13 |
| 10 | 2.3 jumps are worth taking | ~~AI racers never jump~~, and tackle only to steal | jumps built in CB-13 |
| 11 | 2.2 `cb.look_back` (Q, right stick click) | ~~missing~~ | built in CB-20 |
| 12 | 2.2 players can rebind | ~~the Controls page only shows the bindings~~ | built in CB-18 |
| 13 | 2.4 bowl, gully, *switchbacks* | every run is straight down -Z; only the gates, islands and obstacles make you turn | new task after CB-13: bends. Gates, positions, the avalanche and the AI all count along z, so they must follow the course line instead. Question 7. **Fixed** in CB-19 (Yellowpine Pass) and CB-27 (the other four) |
| 14 | 2.3 obstacles: snowmen, fences | no snowmen (crates and barrels stand in); fences and rock walls never knock you off | snowmen with the models (CB-15). Keep the walls safe: they are the edge of a run, not on it (design to be changed) |
| 15 | 2.3 leaderboard per mountain *and mode* | one board per mountain for Cup, Time Trial, Doubles and online | question 8: stays so (human, 2026-12-29) |
| 16 | 2.6 riders you can read | online, the others do not see a rider crouch before a jump | with the rider animations (CB-16) |

No gap found in: the tutorial, Time Trial and its ghost, Doubles, online Time Trial, snowballs, kicks, tackles, powder,
missed gates, ice, unlocks, stars.

**The filed tasks**: CB-10 and CB-12 are right. CB-11: its Do should say that the rule in gap 7 goes. CB-13: add gaps 9
and 10; its tuning starts from the figures below. Not covered by a task: gap 13.

### Riding, as built

- **Jump** (`GtController.kts`): hold `cb.jump` (the rider crouches), let go to jump. A tap gives 3.5 m/s up (about 0.65 s in
  the air, over nothing), 0.6 s or more give 7 m/s (about 1.4 s, 2.5 m up: over rocks and logs), further off a lip. It counts up
  to 0.12 s after the edge. Jumps add to the GT's own speed; the old hop cancelled the fall of the slope (2 s of air per tap).
- **Tuck**: turns x0.7. **Brake**: turns x1.35. Coasting has more drag than before (0.0042 -> 0.0052).
- **Camera** (`ChaseCamera.kts`, on every race scene's Camera): see CB-20. It goes by the GT the camera follows, so a gunner
  and a player who watches get it too. Shakes grow with the landing.
- The rider sits low and forward in a tuck, back when braking (`Brawl.kts`, `gt.crouch`), on the player's own screen.
- `python3 Tools/ride_test.py` rides the five mountains with the GT steering itself and one style held (nothing is saved;
  `--clear` takes the obstacles and rivals away). Seconds from GO to the finish, `--clear`, penalties not counted:

| | Coast | Tuck | Brake | Tuck + hop every second |
|---|---|---|---|---|
| Bluebird | 29.7 | 25.1 | 46.3 | 32.5 |
| Greyrock | 26.8 | 22.6 | 39.4 | 29.4 |
| Yellowpine | 29.7 | 26.9 | 44.3 | 32.8 |
| Frostbite | 28.3 | 24.0 | 38.8 | 29.2 |
| CrashBang | 26.9 | 23.4 | 43.9 | 29.0 |

- With obstacles and rivals every one of them still finishes, also while braking all the way and with a held jump every 1.5 s
  (30 to 77 s). Tuck all the way then costs 2 to 4 falls: it is not a free win.
- **Not checked**: how it feels to a person. Steps: `docs/testing/CB-9.md`. The medal times are still first guesses (CB-13).

### Tests

- `jump` (new scene `Test_Jump`): tap, hold and lip, and who gets the bonus. `FeelTest` in the test copies of the modes: a full
  held jump and the view opening, in the Cup (`bluebird-finish`), Doubles (`doubles`: pad 2 and the keyboard do not jump), Last
  One Standing (`standing-run`), and online on every game (`net_test.py`: the others see the host's GT up in the air).
- `brawl` puts the rival beside the player itself now: its input counted on the old speeds.
- Scenes saved with today's engine no longer hold a copy of each linked material, so they shrank by 100 000 lines; compared
  field by field with the old ones, nothing else changed. `Tools/replay_scene.py` reads both.

### Engine gaps (reported to the lead)

- ~~No field of view, and no way to turn the view round, for scripts~~: both in the engine now (SCR-79), used in CB-20.
- A run unpacks native libraries into `.lwjgl/` in the project folder; the template's `.gitignore` does not know it.
- Two `skate` runs at once on one project: "JobSystem error ... index.json ... being used by another process", an ERROR in the log.

## CB-10: off your GT (2026-12-23)

- **Rule**: knocked off (or robbed), you lie in the snow for 1.5 s, then run: `cb.run` (W / S, left stick up and down; new
  action) down and back up the run, `cb.steer` sideways. The triggers run too, as tuck and brake do on the GT. Within 1.9 m
  of a free GT you jump on. Free = its rider is off it: your own, or another racer's; then the two of you change GTs and
  nobody falls or pays a life. `cb.reset` works at any time while off: last gate, your own GT, +3 s (no time to pay in
  Last One Standing). Nothing brings you back by itself.
- AI racers run to the nearest free GT (their own counts as 3 m nearer) and reset after 9 s, or when it is over 45 m away.
- The empty GT slides on, about 10 m from full speed. The rider is thrown less far, or bounces back up the run off an obstacle: the
  GT is always ahead, in view. Most falls cost 1.5 to 3 s plus the lost speed (before: 2 s plus the way from the last gate).
- **How it is built**: the racer entity and its body stay the GT (CB-8), the rider is a place of their own, `feet` in
  `GtController.kts`, told every step as `gt.on_foot` and ended by `gt.seated`. Whoever needs to know where a *racer* is
  (gates, finish, avalanche, positions, camera) takes the rider's place, not the GT's. `Brawl.kts` draws the run, `ChaseCamera.kts`
  follows a marker, `NetRace.kts` sends the place with the pose. Taking a free GT is a `gt.steal` with `take`; online the
  host allows it, only while both riders are off.
- Getting back on: facing down the run at 5 m/s, moved to the side when an obstacle is within 7 m ahead. Off the run (rider or
  GT): back at the last gate, no +3 s.
- **Wedged** (new, needed since you ride on from beside the obstacle): a GT that gets nowhere for 2 s without braking (6 s with, CB-13) is hauled
  clear to the nearest side. AI racers steer round empty GTs.
- **Assumptions**: a rider who runs over the finish has finished, their empty GT has not. No snowballs, kicks or tackles on foot, and nobody
  can hit a rider on foot, but the avalanche can. The GT of a racer who is out is free too, if they went out on foot. A hop beside an *empty* GT no
  longer takes it (it hardly moves; you lost all your speed by accident): landing on one does (CB-11). A tackle still does,
  when no ridden GT is in reach.
- **Tests**: `on-foot-own` and `on-foot-other` (new scenes `Test_OnFoot`, `Test_OnFootOther`; `Tools/course.py test_on_foot[_other]`),
  `steal` (Doubles: only pad 1 runs), `standing-run` (`TEST StandingFoot`: AI riders get back on, the avalanche catches a
  rider on foot), `net_test.py trial` (`TEST NetFoot`: every game sees both riders on foot, one takes the other's GT, all agree).
  `Tools/ride_test.py`: all 25 rides finish.
- `cb.run` shares W / S with tuck and brake; rebinding changes them together (CB-18).
- **Not checked**: how it feels to a person, and real pads. Medal times still to tune (CB-13): falls cost less now.
- Manual steps: `docs/testing/CB-10.md`.

## CB-11: take a GT by landing on it (2026-12-23)

- **Rule** (`land` in `Brawl.kts`): come down from a jump, or off a ramp, on a GT and it is yours, if its rider wobbled at any
  time during your flight (a steal, as with a tackle: they fall) or is off it (taken: nobody falls). Taking off beside someone
  does nothing any more, nor does landing on a racer who rides steadily.
- *On a GT* = falling, more than 0.2 s in the air, 0.25 to 1.2 m above it, within 1.6 m sideways (`landSide`) and 2.4 m along
  (`landAlong`), measured along the snow. About half a metre of help on each side. The 3 s and 1.5 s of peace after a fall
  or getting on again hold here too.
- **Speed** (**assumption**): from a wobbling racer you get theirs, as with a tackle; on an empty GT you keep your own (a tackle
  or running to it gives 5 m/s): landing is the hard way, so it pays. When something stands within 7 m ahead of the empty
  GT you ride on beside it.
- The GT you leave drops in behind, where you came from: two GTs do not fit in one place. No time bonus for that flight.
- **AI racers do not take GTs this way** (decided in CB-13, by a measurement). In a duo the pilot's jump takes both along.
- **Online**: as CB-8: the game of the player who jumps decides, the host passes on or refuses. `gt.steal` has `leap` for a landing.
- `ctx.properties` holds the `@param` defaults: to try another value change the `@param` line, not the fallback in the code.
- **Tests**: `landing` (new scene `Test_Landing`, `Tools/course.py test_landing`): beside a wobbling racer and right beside a
  steady one nothing happens; a wobbling racer's GT; an empty GT in front of a rock. It fails with the old rule back, and
  without the way round the rock. `net_test.py trial` (`TEST NetLand`: a wobbling racer's GT).
- **Not checked**: how easy it is to a person, on the real mountains; an empty GT online (the same path as offline, no test).
  Steps: `docs/testing/CB-11.md`.

## CB-21: the Cup opens all five mountains (2026-12-24)

- `next` was empty on Greyrock Gulch, in the scene and in `Tools/course.py`: winning it opened nothing. Now `yellowpine` in both.
- `TEST Progress` reads `mountain` and `next` in the six real race scenes (as files) and fails when the order breaks: a new
  mountain goes in its list `cup`. Checked once more by playing: a 3rd place on each real scene opened the next one.
- A player who already won Greyrock with an older build must finish it in the top 3 again: the profile keeps no position.
- Manual steps: `docs/testing/CB-21.md`.

## CB-22: the same position, look and time everywhere (2026-12-24)

- **Position**: one rule for the HUD and the result (`estimate` in `RaceManager.kts`): the total time, penalties and bonuses in; who
  still rides counts with the rest of the run at `pace` (18 m/s, the same for everyone: before, it was each one's speed of the
  moment). So the HUD drops you when you miss a gate, though you are in front. It goes on after your finish, until the result.
- **Time**: one rule: whole milliseconds, cut to hundredths. From your finish on, the HUD shows the total.
- **Title look**: `Title.kts` sends `looks.changed` once the profile is loaded; `GtLooks.kts` may have run before it.
- **HUD texts** (`HUD_TEXTS` in `Tools/ui.py`): countdown and messages sit above the rider. The outline is the
  engine's own (CB-25). A new HUD text goes in `HUD_TEXTS`. `Tools/ui.py readable` brings an older scene up to date.
- **One lit button**: a button under the pointer no longer changes colour (`hoverColor` = `normalColor`); the yellow frame is the only
  highlight. **Not done**: the selection does not move with the pointer, scripts get no pointer or hover (reported). The
  Frame rate and Display rows, which the engine adds itself, still light up under the pointer.
- **Tests**: `bluebird-finish` (`TEST SameResult`: HUD before and with the result, the panel, the saved best time) and
  `title-looks` (new scene `Test_Looks`, `Tools/test_scenes.sh looks`). Both fail with the old scripts.
- Manual steps: `docs/testing/CB-22.md`.

## CB-25: the engine's own outline (2026-12-24)

- Every HUD text (and Bunny Hill's two tutorial texts) has `outlineColor` / `outlineWidth` in place of the four dark copies: 28
  entities fewer in a race scene, 36 fewer on Bunny Hill, and `Hud.kts` copies nothing any more. The width is `OUTLINE` in `Tools/ui.py`
  (0.08 of the font size; the engine stops at about 0.1). `Tools/ui.py readable` converts an older scene.
- Read in captures at 1920x1080 and 1280x720, on snow and on rock (Greyrock Gulch) and on Bunny Hill: better than before, the big
  *3* no longer has gaps. `bluebird-finish` checks that each text has its outline (`TEST HudOutline`), not how it looks.
- Last One Standing's pause menu, rebuilt in CB-12, had the second lit button of CB-22 again: put right. After `Tools/rebuild.sh`,
  run `readable` on the scene.
- Manual steps: `docs/testing/CB-25.md`.

## CB-23: the leaderboard's long lines (2026-12-24)

- *Local (this computer)...* and *Saved on this computer...* take two lines (`\n` in the strings: long text never wraps, and the
  engine draws line breaks now). The boards beside the results and on the title have room for them (`board_texts` in `Tools/ui.py`; `Tools/ui.py
  board_fit` moves them on a scene that exists). On the title the message about your name no longer covers the tenth row.
- Read in captures of Bluebird Bowl and the title, 1920x1080 and 1280x720, English and French, with 16-letter names. No
  automatic check: a script cannot measure a text. Steps: `docs/testing/CB-23.md`.

## CB-18: change the keys (2026-12-24)

- **Options > Controls** (`Controls.kts` on `ControlsPanel`): a button per binding, two columns of keys and two of gamepad buttons,
  as many as `input.actions.json` gives an action (a script cannot add or remove one). Press it, then the new key or
  button; Escape, Start or 8 s keep the old one. The engine applies it at once and saves it (`bindings` in the game's
  `game.settings.json`), also for the next run. *Reset to defaults* puts all of the game's own back. Pause stays Esc / Start.
- **An input already taken**: refused, both actions keep theirs, and a line names the one that has it (*W is already Tuck*). **Decided
  by the human** (2026-12-24, CB-24; CB-18 made the two change places). To exchange two keys, give one action a free key first;
  the line says so. Reset still restores the defaults. Also refused, with the reason: F11 (fullscreen); a gamepad stick that steers or runs.
- **Tuck and brake are also run down and up on foot**: `cb.run` has no row, its keys always change with theirs. Its gamepad stick
  stays. Steering takes a whole stick, left or right: one button for both directions.
- **For the next change**: an action never holds one input twice; the engine drops the second and the slots move up.
  `ctx.controls.conflicts` also names engine actions the game never reads: not used.
- **Tutorial**: the prompts name the player's own keys, for the device in use (before: always the default ones). They stand on two lines: the
  French one for the kick was cut at both ends.
- **Tests**: `menu-controls` (headless, `TEST Controls`): the page, 17 presses by a test script, every message but `cancelled` (rebind_test) and `refused` (the engine says no: never seen), a taken
  key and gamepad button (both actions keep theirs), W and T exchanged through a free key, reset; it fails on the CB-18 swap. `bash Tools/rebind_test.sh` (`TEST Rebind`, needs a desktop): the real game with **real keys**
  (`Tools/keys.ps1` posts them to the game's own window): Escape cancels and does not leave the page, W is refused, Jump becomes T, T jumps and
  Space does not; the game starts again, Jump is still T and the GT jumps. It is not in `Scenarios/`: an input timeline presses
  actions, never keys (reported).
- **Not checked**: a real gamepad, a real mouse. Not built: changing keys from the pause menu in a race.
- Manual steps: `docs/testing/CB-18.md`.

## CB-12: the endless slope (2026-12-24)

Last One Standing as the design has it. This replaces the 1.9 km run, the 3 lives and the bottom that counted as made it down (CB-3).

- **The slope** (`Slope.kts`, entity `Slope` in `LastStanding`): 60 m chunks, made ahead and removed behind. Chunk n (pitch, the way
  through, trees, rocks, logs, kickers, powder) comes from the seed and n only, by the script's own number generator: `ctx.random` is
  one stream for the whole game, which every game draws from differently. Online the seed travels in `shared["match"]`; offline
  every round has a new one (`seed` 0). Nothing that throws you off stands within 4.5 m of the way through, and the AI rides along it.
- **Pieces are used again**: a spawn costs up to 10 ms, so 140 are made at the start, and one nobody needs is switched off, moved, and
  switched on again **a frame or more later**. Off and on within one frame leaves its body at the old place: a hole in the snow.
- **How much is there**: 330 m before to 80 m behind the player and the camera, 130 / 50 m around each rival. At most about 280 pieces.
- **For exports**: `Slope.kts` names the six prefabs in full, and an export packs what a script names (checked with the install v0.46.0.1.19,
  CB-25: a prefab named only in a script is packed, one named nowhere is not). The `Slope` entity's properties `prefab...` are gone.
- **Out** (`Survival.kts`): 5.0 s off a GT, or the avalanche. The hint counts down. The last racer in play wins at once.
  Online the rider's own game says when the 5 s are over, so the delay costs nobody a second; the host decides 1.5 s later if it says nothing.
- **The avalanche** waits 10 s, starts at 12 m/s and gains 0.1 m/s every second, without a limit that matters. Someone who averages 17 m/s is
  caught at about 2:25, 20 m/s at 3:10, 23 m/s (nearly the top pace of the slope) at 4:10. Six rounds of a player that steers by
  itself and tucks two thirds of the time ended at 2:49 to 3:52. It lies up to 600 m behind in the middle of a round: the corner says how far.
- **Assumptions**: `cb.reset` does nothing on foot here (it would undo the 5 s rule); AI racers who fell run for a GT until they
  are out; a fall over the fence puts you back at your last 40 m mark, and the 5 s run on.
- The day's clock is switched off in this scene, not set to `timeScale` 0: the clock runs on with 0, and a round ended at night (reported).

**Measured** (4.5 km among five AI racers, seed 1, no avalanche; `TEST Slope`):

| Where | Time | Frame, first / second half | Memory after a collection | Pieces at most |
|---|---|---|---|---|
| Real game, window | 4:16 | 33.33 / 33.32 ms, 1 in 100 at 47 ms or more, slowest 55 ms | 30 / 30 MB | 172 |
| Headless (the game's own work, no drawing) | 4:10 | 2.6 / 3.8 ms, on a busy computer | 48 / 48 MB | 200 |
| Headless, on to 6 km | 4:54 | 1.6 to 2.9 ms per 500 m, no trend | 49 / 50 MB | 170 at the end |

33.3 ms is this desktop's own limit (30 frames a second, the title screen has it too, with vsync off as well): the real game is steady, but
how much time is left in a frame could not be measured here.

**Tests**: `standing-run` (out after 5 s, steal, AI back on foot), `standing-duo` (two pads; the last ones win), `standing-online` and
`standing-online-duo` (three and four games: the same slope, out after 5 s on every screen; the test lobby
fixes the seed, `seed` of `Online.kts`: on a random slope the host's test jumps sometimes met a tree),
`standing-slope` (4.5 km headless), `standing-slope-window` (the same in the real game, `--windowed`). `Tools/slope_test.py` rides any
seed with any value changed and saves nothing. Each was seen to fail: a 7.5 s limit, pieces reused in the same frame (a hole at 2.6 km), nothing removed
(574 pieces).

Manual steps: `docs/testing/CB-12.md`.

## CB-20: look back, and a view that widens with speed (2026-12-24)

- **Look back**: hold `cb.look_back` (Q, right stick click) and the camera stands before your GT, looking up the run, at once; let
  go and it is back. On foot too. Online everyone turns their own view, pilot or gunner. It has a row in Options > Controls.
- **Assumption**: two riders on one computer share one view, so either gamepad turns it for both (the keyboard does not ride there).
- **Speed** (`ChaseCamera.kts`): the camera no longer falls back with speed. It stays 6.5 m behind, trails 1.5 m at most
  (`maxTrail`), and the view widens by up to 18 degrees at 32 m/s (`speedFov`); it turns a little into a corner (`lookAhead` 0.4 s,
  8 m at most). Judged in captures of Bluebird Bowl at rest, at 36 m/s and looking back: before, the camera was 14.7 m behind at top speed
  and the GT was tiny; now it is about 8.5 m, the GT keeps its size and more of the slope shows.
- **To know**: `speedFov` goes by the speed of the body the camera follows. A target without a body, moved by position, widens nothing.
  An online rival's GT is moved by position too, but `NetRace.kts` gives its body the speed, so the gunner gets it.
- **Tests**: `LookBackTest.kts` measures how far round the camera went 0.4 s after a press and after letting go: scenarios `look-back` (Cup),
  `doubles` (each gamepad; the keyboard ignored), `on-foot-own`, `standing-online`, `standing-online-duo` (the pilots and the
  gunners; who does not press keeps their view) and `net_test.py`. A timeline presses on the host only, so the clients press by event
  (`camera.look_back`): the key itself is not tested on a client. `FeelTest` works out the widening from the speed, because a script
  cannot read the widened view. `menu-controls` covers the new row, a refused key both ways.
- `Tools/ride_test.py` no longer leaves out errors about the import index, and has `--jobs` (1 on a computer short of memory).
- **The new engine** (2026-12-24): scenes no longer hold `"layer": 0`, which broke `Tools/replay_scene.py` (fixed). Nothing else: 41 scenarios
  pass (3 of them in a window), `net_test.py` and all 25 rides of `ride_test.py` too.
- **Unsteady**: `Tools/rebind_test.sh` passed in full once in four tries; the others lost some of the real key presses, each time different ones.
  Cause not found.
- **Not checked**: a real gamepad, and how it feels to a person. Steps: `docs/testing/CB-20.md`.

## CB-13: race balance (2026-12-24)

### Five rivals, and their jumps

- **Five AI racers** on every mountain (design 2.1), so the top 3 *of 6* opens the next one: `Racer_4` (white) and `Racer_5` (navy).
  Greyrock is too narrow for one row: they start 4.5 m behind. `Tools/course.py more_racers` adds them to a scene that
  exists. Bunny Hill keeps its one dummy, which never jumps.
- **AI racers jump** (`aiJump` in `GtController.kts`): riding straight at a kicker's edge or a lip, they hold the jump with a chance of
  40 % (`aiJumpChance`) and let go at the edge; they crouch 0.35 to 0.8 s before it, so some jump further than others. The player's rules: same
  strength, same bonus. In Last One Standing too.
- **AI racers do not take GTs by a jump. Decided** by a measurement (`aiLand`, off): when allowed, 17 landings in 45 races among five racers,
  all by luck, against about 3 steals by tackle a race. It would add little and look like an accident; landing stays the player's trick.
- **Fixed on the way** (a GT could stand still for good, the player's too): on top of a log pile, or at the foot or on the edge
  of a kicker, the wedge rescue found the spot it stood on clear and did nothing. It now hauls to another spot, with no
  kicker ahead, and nobody gets back on a GT that lies on an obstacle.
- **Tests**: `ai-jump` (new scene `Test_AiJump`: a lip, a kicker, and a racer with chance 0).

### Pace, attacks, medals

- **Pace** (`GtController.kts`): each rival has a skill (`aiSkill`): how well it holds the line, how often it tucks, from what speed it brakes. One behind
  the player tucks more, one in front less and rides more carefully. Same GT, same drag, no hidden pull. They cut the inside of a
  gate and brake for one they would miss (before: up to 2.7 missed a race on CrashBang). Not in Last One Standing, whose rounds still take 3:30.
- **Per mountain** (`RIVALS` in `Tools/course.py`): skill, throws, kicks and steals rise from Bluebird to CrashBang. Medals and avalanche are there too;
  `bash Tools/balance.sh` puts them on the scenes. The defaults in `Brawl.kts` (Last One Standing) are lower too: kick 25 %, steal 6 %.
- AIs aim at the player first only every other throw: five of them would hit nobody else.
- **Avalanche**: waits 6 s, 10 m/s, up to 17 (was 5 s, 12, 22). It caught everybody, clean rides too; now those who fall.
- **Medals**: gold is about a clean ride in a tuck, silver an ordinary good one, bronze a slow one with a missed gate or a fall.
  Snowball and kick strength are as they were: no measurement asked for a change.
- **Another race every time**: `ctx.random` is one stream per script, the same at every start, so rivals did the same in every race. `RaceManager`
  counts the races in the profile (`races`) and each AI script rolls its own dice from it. Tests start without a profile: repeatable.
- **Trap removed**: a rider put back at Frostbite's gate 5 (15 m before the gap) could never get up the speed to clear it, and fell for ever. With a
  gap within 40 m you now start at 18 m/s (`gapSpeed`).
- **Braking and stuck**: a GT that gets nowhere for 6 s *with* the brake held is hauled clear too (2 s without, as before). A rider who
  braked all the way stood at CrashBang's last kicker for good. Assumption: nobody stands on the brake for 6 s in a race on purpose.
- **Online test**: in `TEST NetFoot` the riders are now moved well apart before they get off, and the host presses more jumps for `TEST FeelJump`,
  since some of them fall while its rider is on foot.
- **Measure again**: `python3 Tools/balance_test.py` (about 18 s a race, one mountain after the other); it fails when a race does not end. The
  figures and the test steps: `docs/testing/CB-13.md`. All runs are on slabs, not on terrain.
- **Not checked**: people. The stand-ins steer better than a beginner and never jump, steal or look back. With `Yellowpine` they still hit
  a tree about once a ride.

## CB-26: exports leave the test scenes out (2026-12-24)

- Every `Test_*` scene is flagged as a test scene (`project.setSceneTest`), so a plain `skate op project.export . --target WINDOWS --launcher JAR`
  leaves them out. No list to keep any more.
- `Tools/course.py` and `Tools/replay_scene.py` (so `Tools/test_scenes.sh`) flag every scene they make whose name starts with `Test_`. For one
  made by hand: `bash Tools/test_scenes.sh flags`, or `--test true` with `scene.saveAs` / `project.addScene`.

## CB-19: courses with bends, Yellowpine Pass first (2026-12-25)

- **Yellowpine Pass** first; the lead accepted it, and the other mountains followed in CB-27.
- **Course line** (`Course.kts`, entity `Course`): the middle of the run every 3 m. A place on the run is "metres down it, metres right of its
  middle, which way is down". `Course` hands the line out as the event `course.line`; a script that starts later asks with `course.ask`. Gates,
  positions, finish, avalanche, attacks, riders on foot, the way back to a gate, the chase camera and the AI all use it. **A scene without a
  `Course` is a straight run down -Z**, with the same arithmetic as before: the other four mountains gave the same races to the digit
  (`balance_test.py`, one seed, three levels).
- **The run** (`BENDS` and the Yellowpine table in `Tools/course.py`; the shapes in `Tools/bends.py`): 923 m, finish at 882 m, 11 gates. A bowl
  to the right, three hairpins (left, right, left) with a snow bank outside and arrows, a tree island before the third, a bowl, a gully, straight
  on to the finish. The snow and the nets are generated models (`Assets/Models/Courses/yellowpine/*.obj`) with mesh colliders. The net rises with
  the bank: whoever never brakes flew over the lower one.
- **Change it**: edit the table, then `bash Tools/rebuild.sh yellowpine Yellowpine`, `python3 Tools/ui.py readable r.jsonl Yellowpine` + `skate batch . r.jsonl`,
  `bash Tools/test_scenes.sh bends`. `course.py` stops when two parts of the run come too close to each other.
- **AI**: steers into a bend before it feels it, tucks only where the run is nearly straight, brakes for a tight bend or a gate it would miss.
- **Records**: `Progress` and `Ghost` have a `course` version (Yellowpine: 2). A best time or ghost of the straight run is not used any more; the
  medal stays. Online, `yellowpine.time` holds times of the straight run until the human clears the boards (question 10).
- **Medals** 41 / 46 / 56 s, from 18 races: a careful beginner 54.1, an ordinary rider 47.8, a good one 40.3; best AI 44.9, last 55.0.
- **The line is in pieces** (`line1`, `line2`, ... at most 40 points each): export and `project.play` die with a `StackOverflowError` on one long
  property (2500 characters pass, 3000 fail). `skate validate` and `skate run` do not notice it. Reported to the lead.
- **Tests**: `bends` (Cup and Doubles with the player's test rider and five AI, Time Trial alone, the avalanche, old records),
  `python3 Tools/net_test.py bends` (three games online), `yellowpine-smoke`. In the exported game (`project.play`) the five AI finish.
- **Not checked**: how it feels to a person, real gamepads, two computers online. Steps and questions: `docs/testing/CB-19.md`.

## CB-27: bends on the other four mountains (2026-12-29)

- Same way as Yellowpine Pass (its scene and models did not change). Each has its own character:

| Mountain | Run | Finish | Gates | What the bends ask |
|---|---|---|---|---|
| Bluebird Bowl | 708 m | 660 m | 8 | a slalom of four wide open bowls with steep lips between: no brake needed |
| Greyrock Gulch | 641 m | 605 m | 10 | a crooked canyon, 30 m wide: short gullies and three sharp elbows, the last right after a steep drop: brake |
| Frostbite Falls | 647 m | 605 m | 9 | one long curl round the foot of the first frozen fall, the gap, a second fall, a lake of ice that bends |
| Mount CrashBang | 878 m | 831 m | 11 | a drop into two hairpins, a bowl of ice, the tree island, a gully, and the avalanche behind you |

- **New in the tools**: a gap in a bent run (`GAPS`: no snow, walls or bank there, a 16 m gorge with two ice faces; keep it straight), ice in a
  bend (`ICE`), rock walls that rise less with a bank than the nets do, `BESIDE` (pines and boulders beside the run). `course.py` also stops when a
  run leaves the valley's terrain.
- **What the measurements taught** (CrashBang, where riders at worst missed more than one gate a ride; now about one in seven rides misses one): leave 30 m of snow to straighten
  up between a hairpin and a lip, or everybody flies off it sideways; no ice right after a hairpin (they swing from wall to wall); no gate on the
  inside of a bend on ice.
- **Pace**: rivals on Bluebird and Greyrock ride a little better than before (`RIVALS`: -0.45 and -0.3); an ordinary rider won nearly every race there.
  On Bluebird they still do: it is the first mountain, and the stand-ins steer better than a beginner.
- **Medals** (gold = a clean ride in a tuck, silver = an ordinary one, bronze = a careful one with a mistake): Bluebird 32 / 35 / 46, Greyrock 29.5 / 33 / 43,
  Frostbite 36.5 / 40 / 50, CrashBang 40 / 46 / 57 s. Tables: `docs/testing/CB-13.md`.
- **Avalanche**: up to 21 m/s (was 17), as the run is half as long again. It catches 1.4 of the five AI racers a race, the player once in six.
- **Records**: `course` is 2 on all five, so a best time or a ghost of a straight run is not used; medals stay. Online the boards keep their names and are cleared at the release (question 10).
- **Tests that need a straight run** (`Test_Race`, `Test_Trial`, `Test_NetRace`) stay straight: course key `straight`, the old Bluebird, never shipped.
- **Tests**: `python3 Tools/bends_test.py` puts `BendsTest` on each real scene for one run (nothing saved): Cup, Doubles, Time Trial, avalanche, records.
  `python3 Tools/net_test.py bends-<Scene>` rides them online. Scenarios `bluebird-smoke`, `greyrock-smoke`, `frostbite-gap`, `crashbang-avalanche`: the five
  AI reach the valley. In the exported game (`project.play`) they do too, on all four.
- **The install of 2026-12-29**: `entity.reparent` now keeps an object where it is in the scene. The tools pass `keepLocal`; without it every GT
  rebuilt came out facing backwards.
- **To know**: with `--dry-run` a capture survives only in `Captures/`; any other `out` folder inside the project is gone afterwards, though the result names it.
- **Not checked**: how it feels to a person, real gamepads, two computers online. Steps and questions: `docs/testing/CB-27.md`.

## CB-28: the engine with SCR-86 (2026-12-29)

- **The fixed step runs before each physics step now**, no longer after the frame's steps. Pace, medals, rivals and avalanche were measured again on all five
  mountains: no difference beyond chance found, no figure changed. Before and after: `docs/testing/CB-28.md`.
- **Presses belong in `onUpdate`**: `GtController.kts` read throw, kick, tackle and reset in the fixed step, so on this install half of them were lost at 120
  frames a second and at 30 each counted twice. `onUpdate` now collects them (`taps`), one physics step answers them (`pressed`). No script reads
  `wasActionPressed` in `onFixedUpdate` any more. Scenarios `presses-120` and `presses-30` (new scene `Test_Presses`).
- **To know about the measurements**: six races a stand-in say little on Yellowpine, where one missed gate (+5 s) decides the middle one. Take
  16 before changing a medal; `--levels new`, `fair` and `good` can run side by side.
- **Two tests changed, no rule did** (they fail alike with the script of CB-27, so the new install moved them, not the press fix). `landing`: the wobbling racer drifts sideways
  and ended 1.7 m from the player, `landSide` allows 1.6; the test now lets it come nearer. `ai-jump`: Racer_2, off the kicker, may come down
  so close to the lip that it only taps the jump (4 of 17 dice), now and then again on even snow; the test hung on dice where it did not try. Only the
  first jump of each is judged now. The taps are left as they are.
- `DayNightCycleComponent` has no `shadowIntensity` any more; the scenes hold its default (1), and `Tools/replay_scene.py` leaves it out of copies.

## CB-14: snow you feel (2026-12-30)

- **What there is** (`Snow.kts`, entity `Snow` in all seven race scenes): powder and grains behind the runners (more with speed, most in a hard turn or on
  the brake), two grooves behind every racer, a puff on a landing (0.3 s of air or more) and under a fall, a burst where a snowball hits, stars that fly
  off a rider who is knocked off and then go round their head. Looks only: 2400 frames of Bluebird Bowl end with all six racers on the same spot, to the
  digit, with and without it.
- **Trails are strips, not pressed snow** (until CB-31, which replaced them): `TrailWriterComponent` writes on terrain only and the runs are meshes. 220 strips (`Snow_Track.prefab`) are
  shared by all racers and used in turn, the oldest first; a new one starts only where the way or the slope bends. None on ice and kickers.
- **Everything is spawned at the start** (0.15 to 0.3 s of loading), nothing during a race. Beyond 90 m from the camera nothing is made.
- **It goes by where the racers are**, not by their bodies, so other players' GTs online do it too. New event `snowball.burst` (`Snowballs.kts`).
- **Night**: Mount CrashBang had powder prefabs of its own until CB-30; now one set, lit by the scene.
- **To know**: a ray that starts 0.2 m above a GT's middle now and then hits the GT itself in `onUpdate`. Start it from the middle.
- **Change it**: pictures in `Tools/snow_art.py`; emitters in `snow_prefabs` of `Tools/course.py`, then
  `python3 Tools/course.py snow_prefabs s.jsonl` + `skate batch . s.jsonl`. A scene made by `Tools/rebuild.sh` gets the entity by itself.
- **Frame time** (real game, 1920x1200, vsync off, 32 s of racing on Bluebird Bowl, player steering itself, 5 rides each, in turns): the median frame went from
  2.6 to 2.9 ms; the slowest 1 in 100 did not get slower. Table: `docs/testing/CB-14.md`.
- **Assumptions**: riders on foot leave no footprints, the Time Trial ghost no trail; the avalanche looks as before.
- **Tests**: scenario `snow` (`SnowTest.kts`, scene `Test_Snow`: `bash Tools/test_scenes.sh snow`). It failed while landings gave no puff (the ray above).
- **Not checked**: how it feels to a person; a slow computer; the effects on another player's GT by eye (the online race runs without an error, `net_test.py bends-Bluebird`).

## CB-15: GT models, what the stores have (2026-12-30)

No free model is a GT (steering wheel, front skis, low frame, rear runner or track), so we make our own: question 11.
The `skate` CLI can import a store asset but not search one, so Sketchfab, Poly Pizza, Poly Haven, OpenGameArt and two GLB sites were searched directly,
not through the editor's asset store window. Licences are as each model's own page (or Sketchfab's record of it) states them, unless noted.

| Candidate | Licence | Why not |
|---|---|---|
| [Lowpoly Snowmobile](https://sketchfab.com/3d-models/lowpoly-snowmobile-735538ac372d4f788508212437cbfd52), Autumn Flowers, 1.7k faces | CC-BY 4.0 | the nearest: two front skis, but a closed motor body with a windshield |
| [Cartoon Snow Scooter](https://sketchfab.com/3d-models/cartoon-snow-scooter-760026831b2b405685aed33818321972), mamun181, 2.8k | CC-BY 4.0 | a tub with an armchair; paint baked in its texture |
| [Snowmobile](https://sketchfab.com/3d-models/snowmobile-dec9388e95d240bba163f672d6d737a3), Kadda, 1.0k | CC-BY 4.0 | a blocky motor snowmobile |
| Sleds on [Poly Pizza](https://poly.pizza/m/bydgit--BYd) (five), Sketchfab and [OpenGameArt](https://opengameart.org/content/toboggan) | CC-BY 3.0 / 4.0, CC0 | plain sleds and toboggans: no wheel, no front skis (OpenGameArt's judged by its title) |
| [Steering wheel](https://poly.pizza/m/bIYbhKwE4L0), Poly Pizza | CC-BY 3.0 | usable, but only one part |
| Avengers, HCR2, Antarctica 88 snowmobiles, "shred sled" (Sketchfab) | CC-BY 4.0 on the page | copies from other games: the uploader's licence cannot be trusted |
| [1:10 GT snow racer](https://www.myminifactory.com/object/3d-print-1-10-gt-snow-racer-109459), MyMiniFactory | BY-NC-SA by a search result (page not readable) | the right object, not a licence we can use |
| [Stiga Snow Racer](https://free3d.com/3d-model/stiga-snow-racer-sled-5825.html), Free3D | paid, royalty free (search result) | the right object, but its files may not go in a public repo |

### Step 1: the shared sled, a snowracer, as the classic shape (2026-12-30)

- **Accepted** (step 2). The first model (dd4ab5f) was rejected: it looked like a snowmobile. Shots: `docs/testing/CB-15/`.
- **Source**: `Tools/models/gt_classic.sculta` (language: `sculta spec`). `bash Tools/models/build.sh` writes `Assets/Models/GT/*.glb`, `build.sh preview` a picture;
  then `skate op asset.reimport` for each file. About 17,700 triangles a GT (the first model had 8,200).
- **One mesh per colour**, since a look is one colour per entity: `Body` (the seat) takes the paint; `RunnerL/R` and `Ski` the garage's Runners; `Frame` (tubes, head,
  brakes) and `Steer` (wheel, column) are dark, `Strut` is metal.
- **The front ski, strut and wheel turn** with the steering (`drawSteering` in `Brawl.kts`): the player's and the rivals' with what they steer, another player's GT online
  with how it turns. They are modelled about the steering axis, which leans 40 degrees back; their entities stand on it. Looks only.
- **In** at step 1: the Garage and Bluebird Bowl; every scene since step 2. `python3 Tools/course.py sleds s.jsonl <course> <Scene>` + `skate batch . s.jsonl` changes the entities in place (no rebuild: `component.set`
  refuses the sleds' lateralFriction until PHY-107 is fixed). It may be run again after a change to a place in `sled_parts`.
- **The rider** sits 12 cm lower and 24 cm farther back, on the seat, the wheel before their chest; hats, gear and the gunner moved along. No arms yet: CB-16.
- **Grooves**: three now (`Tools/snow_art.py`), the front ski's in the middle; the GTs that are still boxes leave them too. Some powder flies at the front ski. A GT rides with its middle 0.527 m
  above the snow (measured); the model stands 3 cm above it, on the grooves' floor, or the strips hide the runners. Real trails: CB-31.
- **To know**: sculta's `deform("curve")` lays a loft's +y downward and centres it on the line; `.glb` is Y up with -Y forward becoming +Z.
- **Unchanged**: colliders, weight, riding. **Not measured yet**: frame time (when all shapes are in).

### Step 2: the human's changes to the shared sled (2026-12-30)

- **Accepted.** The human liked step 1 and asked for grooves, no pull rope, room for two, and parts that differ as plastic and metal do.
  Shots: `docs/testing/CB-15/`. Rocket, Shark and Retro: step 3.
- **Skis**: floors pressed as real ones are, a rib on top is a groove below: three grooves under each runner, five under the front ski; a rolled lip on the runners, a
  raised edge on the ski, solid moulded tips, a bolt on a washer where the tubes meet the runners. The rope, its handle and the two lugs are gone.
- **Hollows are darker by themselves** (`Tools/models/uv.py`, vertex colours): the engine's fill light is the same in a groove as beside it, so from below, and from the
  race camera, the grooves were invisible. The same script lays the texture coordinates for the grain (`Tools/gt_art.py`: vinyl on the seat, fine grain on the plastic).
- **22 cm longer** (2.24 to 2.46 m): seat, frame and runners. The model sits 11 cm forward (`SLED_Z`), so the middle of the GT stays its middle. The pilot sits at
  z -0.33 (was -0.44), the gunner at -0.92 (was -0.95): 6 cm between them, 10 cm to the wheel (`TEST Room` in the scenario `doubles`).
  A Pack or a Cape on the pilot still cuts into the gunner: for CB-16, with the real riders.
- **Physics**: only the box collider changed, 2.00 to 2.22 m long, still centred; a GT turns about 18 % heavier for it (its moment, computed). Wheels, mass, grip: untouched.
- **In every scene now**, and the test scenes: the length counts for the riding, so all races must have it. The boxes and `runner_player.skmat` are gone.
- **Materials**: `seat_*` (padded, matt, one a colour), `gt_ski` (moulded plastic), `gt_wheel` (black plastic), `gt_dark` (painted steel, glossy), `gt_metal` (bare metal:
  strut, spring, brakes, every bolt). The brakes and the runners' bolts are a mesh of their own, `Brake`, which moves in a steal like the rest (`sledParts` in `Brawl.kts`).
- **Why the metal does not look grey**: metal shows what it mirrors, and our skies are one flat colour. A sky picture would have changed the look and the light of all mountains,
  so `Assets/Shaders/gt_shiny.glsl`, on `gt_metal` and `gt_dark` only, draws what is mirrored: the snow around, a dark line of trees, the sky. Their light is the scene's own
  sky, sun and floodlights, so one material serves day, night and Garage. It includes the engine's `lighting.glsl`; after an engine update look at the metal once.
  Its one warning, that it does not declare the texture uniforms, is meant: it uses none.
- **Triangles**: 19,700 a GT (step 1: 18,000 counted the same way, not 17,700). **Frame time**: middle ride of five, 2.74 ms before, 2.76 ms after
  (slowest 1 in 100: 5.52 and 5.50): no real difference. Table in `docs/testing/CB-15.md`.
- **Snow**: the runners' spray leaves at z -1.06 (was -0.95), the ski's at 1.82, with the longer sled.
- **An old bug found and fixed** (`GtController.onFoot`): a rider thrown right above their own empty GT never came down (the ground ray hit the GT and was ignored),
  and hung too high to get back on. The scenario `standing-online-duo` found it.
- **Not checked**: how the longer GT feels to steer, by a person; frame time on a slower computer.
- **To know**: `skate batch` saves its edits: for photos that hide the rider use `--dry-run`, which still writes the pictures. After `build.sh`, `asset.reimport` each file.

### Step 3: Rocket, Shark, Retro and Comet in the game (2026-12-30)

- **All five sleds are approved** by the human, and Purple is a new colour (paint, runners, jacket, helmet). Colours are saved by index: a new one goes at the end of the list.
- **Five slots** (`slots` in `GtLooks.kts`): steering, seat, nose, skis, frame, each with a key of its own in `ctx.saves.data["looks"]` whose value is a sled (0 Classic to 4 Comet). A slot
  without a key takes the sled of `shape`, so old saves still work. *Sled* in the Garage sets `shape` and all five. The catalogue has names and stars per slot (`steering`, `steering.stars`...).
- **Every part is an entity**: a script can change an entity's colour, not its mesh or its material. So the player's and the online GTs hold the parts of all five sleds (32) and show 8 to 10 of them.
  Names: the Classic's `Steer`, another sled's `Rocket_Steer`; `Body` is the Classic's seat, `Rocket_Seat` the Rocket's. Hidden parts cost nothing to draw, but move in a steal like the rest.
- **One table**: `SLOTS` in `Tools/models/shapes_scene.py` (the modeler's). `every_part` in `Tools/course.py` reads it; the `slots` of `GtLooks.kts` are the same by hand, and it warns when a part is missing.
- **Rivals** hold only their own sled (`RIVAL_SLED` in `Tools/course.py`): Racer_1 Shark, Racer_2 Retro, Racer_3 Comet, Racer_4 Rocket, Racer_5 Classic, each in their colour (`seat_*`, `shell_*`, `leaf_*`).
  Their parts keep the plain names (`Steer`, `Body`).
- **The Time Trial's ghost** was a box still: now a Classic in the ghost's material.
- **Changing it**: `python3 Tools/course.py sleds s.jsonl bluebird <Scene>` + `skate batch . s.jsonl` puts the parts on every GT of a scene, takes off what does not belong, and may be run again.
- **A new sled**: its parts in `SLOTS`, its prefix in `is_sled` (`course.py`) and `sledShapes` (`Brawl.kts`), its name, stars and parts in `GtLooks.kts`, a string `shape.<name>`.
- **Nothing in the riding changed**: same collider, mass, wheels and grooves.
- **Frame time** (20 rides each, on a busy computer): middle ride 3.48 ms with six Classics, 4.03 ms with the five sleds; about 0.2 ms on a quiet computer. The drawing costs it, not the
  hidden parts (measured apart). That is about the 0.5 ms limit: nothing was cut, the lead decides. Table: `docs/testing/CB-15.md`.
- **Not checked**: how the sleds look to a person in motion; frame time on a slower computer or with 16 GTs online; loading time (scene files are 15 to 30 % bigger); the new ghost by eye (`trial-ghost` passes).
- **Tests**: scenario `sleds` (each sled shows its parts and no other, a mixed one, purple, a locked sled is not kept), `doubles`, `steal`; online `net_test.py trial` (everyone sees everyone's sled).
- **Assumption**: an online player who never opened the Garage rides a Classic, in a colour of their own.

## CB-35: the Garage mixes parts (2026-12-30)

- **The Parts page** (*Mix the parts*, `PartsPanel`) takes the place of the looks, five rows and the same Back. A page, not five more rows: at 1280 x 720 the rows stay 45 px high and more.
- **The part is in view**: the turntable stops, the rider is hidden (`visible`, so hats keep their `active`), and the sled and the camera ease to `views` in `Garage.kts` for the highlighted row.
- **Equal parts are offered once**: `<slot>.as` in the catalogue says which sled first has the same part (the Rocket's skis are the Classic's), and such a part costs that sled's stars.
- **What is saved is `kept`**: the last options that were not locked. Looking at a locked sled or part changes nothing of a saved mix. Looks changed by anything but the Garage while it is open are not saved.
- **Sled** shows *Your mix* when the parts are of no one sled; pressing it then goes to the next whole sled.
- **Online and saves** needed nothing new: the slots are keys of `looks` since CB-15.
- **Changing it**: `python3 Tools/ui.py title s.jsonl` + `skate batch . s.jsonl` makes the canvas anew (CB-17), then `bash Tools/test_scenes.sh menu` and `nav`.
- **Assumption**: one mix is kept, not several to choose from.
- **Tests**: `garage-mix`, `online-mix`, `sleds`, `steal`, `nav-garage-*`. **Not checked**: by a person, with a real gamepad.

## CB-30: powder lit by the scene (2026-12-30)

- **One set for day and night**: the powder and grains of `Snow_Spray`, `Snow_Puff` and `Snow_Burst` have `lit` on. The `*_Night` prefabs and the `night` property of
  `Snow.kts` are gone. The stars are not lit: they shine. Shots before and after: `docs/testing/CB-30/`.
- **By day, lit white powder has the snow's own brightness**, so on sunlit snow only its shade shows it (with the old picture a thin blue rim: bubbles). The picture
  (`Tools/snow_art.py`) now shades the lower half in the blue of shaded snow, the grains are slightly blue, and the powder is denser (0.95, was 0.7 and 0.85). Daytime spray is
  quieter than the unlit white of CB-14, which was brighter than the snow around it: a particle's colour stops at 1, so lit powder could not be made brighter until CB-31 (`litBrightness` 2).
- **Three prefabs stay**: they differ in shape, spread, fall and how many may be alive, which `ctx` cannot set, not only in colours and sizes.
- **To know**: `standing-slope` measures real frame time, so it can fail on a busy computer (once in the full run here; alone 3 of 3 pass, with and without this change).
- **Not checked**: whether a person finds the daytime spray strong enough in motion; frame time with lit particles.

## CB-31: real trails (2026-12-30)

- **The engine presses the grooves** into the run: *Receive Trails* is on for every snow `Floor` (and the endless slope's slab prefab), not for ice, kickers or the mountain under the run.
  The 220 strips, their prefab, model, picture and material, and the code that laid them are gone. Pictures beside each other and the frame time (no real difference): `docs/testing/CB-31.md`.
- **Two writers on every GT** (`GROOVES` in `Tools/course.py`), the online ones too: `Groove` under the back half of the runners, `SkiGroove` under the front ski. One component has one pair of
  lines, hence two entities. Lines 24 and 28 cm wide, strength 0.7: at 0.9 the 5 cm steps of the trail map show as saw teeth, at 0.5 the grooves are faint by day.
- **The writers sit where the runners touch the snow** (`GROOVE_Y` -0.53) and press within 25 cm above or under it (`contactDistance` 0.25). Until CB-36 they sat 13 cm higher,
  because a writer that dipped under the snow wrote nothing (GPL-147).
- **A line across the snow** when a GT is put somewhere else (reset, steal, back on the GT): `Snow.kts` switches the writers off for three frames (`newLine`), which ends the line. The engine
  ends one by itself at a single `teleport`, but not for the online GTs: they are teleported every frame and keep their lines, so a steal must end theirs. Checked in CB-36 with a GT
  teleported every frame, with and without the switch: `docs/testing/CB-36/online-line.png`.
- **`Brawl.kts`** swaps the children named in `sledParts` (and `Rocket_*` ...) at a steal: a new sled part is added there; the rest stays with the body.
- **Changing it**: `python3 Tools/course.py trails s.jsonl bluebird <Scene>` + `skate batch . s.jsonl` (may be run again); a scene made anew gets it by itself.
- **Powder**: `litBrightness` 2 on powder and grains, whiter than sunlit snow, dark at night.
- **Pause menu**: the Camera row is hidden, as Save / Load; `Tools/nav_scenarios.py` goes down to Language.
- **Tests**: scenario `trails` and `trails-steal` (pictures of a race, after a reset, after a steal from above; with *Receive Trails* off `trails` fails), `snow` (the writers work and are switched off at a reset). A script cannot read trails.
- **Left as it is**: the sled stands 3 cm above the snow, which the strips needed; not to be seen from the race camera. Riders on foot leave no footprints, the ghost no trail.
- **Not checked**: online trails by eye (the online races run without an error); a slower computer or a phone.

## CB-16: the kids ride (2026-12-31)

Step 1: Alex. The models, clips and controllers are the modeler's (`docs/models/riders.md`); the block riders are gone from every scene.

- **`Riders.kts`** (one entity `Riders` a scene) draws every rider: it spawns the kid's prefab under each GT, dresses it, plays its moves from the game's events, and carries it through leaps, falls and runs.
  `Brawl.kts` has the rules only, `GtLooks.kts` the sled only.
- **A new kid**: the modeler's files (names in the head of `Tools/riders.py`), the name in `KIDS` there and at the end of `kidNames` (and its prefabs in `kidPrefabs`, paths in full: an export leaves out a file whose path is built by a script) in `Riders.kts`, `kid.<name>` in both strings files, then
  `python3 Tools/riders.py kids .work/k.jsonl && skate batch . .work/k.jsonl`. No scene names a kid. The rivals take the kids in turn.
- **Controllers**: `kid_pilot` and `kid_copilot` are the modeler's with `grip` (whose bar is held: the riding clip with those fingers) and throws and kicks played 1.6 times as fast. `Tools/riders.py kids` makes them.
- **The grips** hang under each GT in `Grips` (`GripL`, `GripR`, and an empty child with the steering's name). They are a sled part: at a steal they change GT with the steering, and the hands follow.
- **The hands** reach the grips by the engine's IK alone (since batch 106 in the same frame; the script kept the grips a frame ahead before): mostly under 1 cm off. In a quick turn of the steering up to 4 cm, both hands the opposite way: the IK still sees the turn a script gives the bar a frame late (reported): `python3 Tools/riders_test.py`.
- **The snowball leaves 0.14 s after the press** (`windUp` in `Snowballs.kts`), when the arm is there. The hand is the one on the side of the throw.
- **Tuck and brake** show almost the whole clip (`lean`): half of it did not read from the race camera.
- **Garage**: *Kid* takes the place of *Jacket*. *Hat colour* colours the hat, helmet or horned helmet; *Hat* is Helmet, Their own (default), Viking, Crown, None. Saved as `kid` in `looks`, sent online with the rest.
  Saves keep the old number of a hat: 0 was the beanie and is now a helmet. An unknown `kid` falls back to Alex, `jacket` in an old save is ignored.
- **Hat colours** tell the riders apart too; no rival has the player's or, in a duo, the copilot's.
- **Helmet, horns, crown, scarf, pack and cape** are simple shapes on the head and chest, until there are models.
- **The ghost** has a rider in one pale light. On the Garage's Parts page the rider steps off, as before.
- **Remaking**: `python3 Tools/riders.py put p.jsonl <Scene>...` for a scene that exists; `Tools/course.py` does it for a new one; `bash Tools/test_scenes.sh riders` makes `Test_Riders`.
- **Assumptions**: the copilot on this computer has no looks of their own (the next kid, the hat in the runners' colour); in a duo it is the pilot who kicks and is seen kicked (there are no such copilot clips).
- **A scene entered again** no longer keeps what a script spawned in it the last time (fixed in the engine, batch 106). Scenario `riders` enters its scene twice and counts one rider a GT.
- **Look at the exported game too**: the first build had no riders at all, though every headless run was right (the prefab's path was built by the script). Scenario `riders-window` (`--windowed`) checks it.
- **Tests**: scenario `riders`, `Tools/riders_test.py` (the hands), `Tools/frame_time.py` (a race against an older commit: figures in `docs/testing/CB-16.md`).
- **Step 2: Alex, Mel, Tina, Dave, Gab, Fred and Coco** (`kidNames`; saves keep the number). The player picks the kid in the **Garage**: the design plans no character select. Rivals are the next kids after the player's (and after the copilot's in a duo), so
  six riders are six kids. Online everyone brings their own; who never chose one is the kid of their player number, the same on every screen. Two players may pick the same kid.
- **On their heads**: *Their own* is the kid's hat with goggles if they have them; for Tina, who has no hat, her headband over her full hair. The headband takes the hat colour. Goggles go with the kid's own hat only.
  **Tina's sunglasses** show where she poses (Title and Garage, `posing`), never in a race.
- **The crown** stands on the full hair; on Alex and Coco, whose hair is too high (`highHair`), on the curls for under a hat, with a wider crown (`FITS` in `Tools/riders.py`). Gab, Fred and Coco have a larger helmet, their locks came through it. CB-39 remodels all of it.
- **What six kids cost**: 0.2 ms a usual frame, but the race stands still 3.2 s at its start instead of 1.2 (their textures are read when they are spawned; nothing can load a prefab ahead), and the engine's hitch every half second grows from 15 to 24 ms. Both reported.
- **CB-42: Marc, Ben and Phil, all ten.** Marc's ear muffs (over his full hair) stand for a hat and take the hat colour; Ben's headphones go with his own hat only, as goggles do. Phil's hair for under a hat leaves his nape bare, so he keeps
  his full hair under a helmet (`bareNape`). Marc has the wide crown on flat hair, all three the larger helmet, Phil a scarf that goes over his own and a pack and cape that stand off his back (`FITS`).
- **A copilot behind Phil** holds him with the hands 5 cm further apart on each side: the number `broad` of `kid_copilot` blends to the modeler's clips of `rider_copilot_broad` (`broadKids`). A number rather than a second controller, since a script cannot change a controller.
- **Rivals** start at another kid on each mountain (`mountains`), or a player would only ever meet the five after their own. **Assumption**; the same mountain and kid always give the same five.
- **Tests**: scenario `kids` (`Test_Kids`: all ten picked with the row *Kid*, every hat and gear, the copilot); `riders` has Marc and Ben do every move.
- **The cheer**: a pilot who crosses the line cheers for 5 s (`cheerSeconds`); with the results the first three by total time (`podium` of `race.finished`) go on until the scene is left. In Last One Standing only the winner cheers. It is a state of
  `kid_pilot` that any other move leaves. **Assumption**: there is no podium scene, so "podium" is this. A copilot has no such clip and sits.
- **Not checked**: by a person, in motion; a weaker PC.

### CB-45: the gear is real models (2027-01-01)

Replaces what is said above of simple shapes, `highHair`, `bareNape`, `FITS`, the pilot's fingers and the copilot's missing kicks.

- **Pieces**: the modeler's table (`PIECES` in `Tools/models/riders/scene.py`) is put into every kid's two prefabs by `Tools/riders.py kids` (`GEAR`: the names there). Head pieces are one file for all, body pieces one a kid; no fitting here any more.
- **Hair**: under the helmet `HairHelmet` for the kids who have that file (Tina, Fred, Coco, Ben), else `HairHat`; under the crown `HairHat` for all. The crown's cap takes the hat colour.
- **Cape and scarf end** are children of the clasp and the scarf; `drawCloth` in `Riders.kts` turns them about their hinge: 25 degrees (`clothLift`) at 25 m/s (`clothSpeed`), a small wave, measured from how far the GT moved, so it works for rivals and online too.
  The pilot's cape stays at 0 with a copilot behind; the copilot's own cape moves.
- **Kicks in a duo** are the copilot's, as the button is; the pilot rides on. A kick at a duo starts both `hit` clips in the same frame. `kid_copilot` blends kicks and hits by `broad` behind Phil, as the throws.
- **Fingers**: all five riding clips of `kid_pilot` (straight, left, right, low, braking) are chosen by `grip`.
- **Assumption**: rivals wear no gear, as before; the player's stands out and is earned with stars.
- **Tests**: `kids` (what shows), `doubles` (`TEST CrewKicks`, the still cape), `riders` (the cape lifts at speed). `Tools/frame_time.py <folder> <commit> <rides> gear` dresses all six.

## CB-17: music and sounds (2026-12-31)

Step 1: the music and the volumes. Step 2: the sound effects. Step 3 (2027-01-01): what the engine now does itself is out of the scripts. Every file with its source: `docs/sounds.md`.

- **Source**: the five songs were made by the game's owner with **Google Flow Music** (free plan, December 2026); he allowed the loops in this public repo on 2026-12-31. Google claims no ownership; nothing was found that
  forbids or clearly allows commercial use on the free plan. Before the game is **sold**: clear it, or make them again on a paid plan. **Steam** wants AI content declared. The songs as he made them are not in the repo.
- **Loops** (`Assets/Sounds/Music`, cut by `Tools/music.py make <folder>`, measured by `Tools/music.py check`): each ends where the song repeats what follows its loop start, on the beat, before the takes that die away do.
  `day_1`, `day_2` and `night_1` play what comes before once (`sound.loopStart` in their `.meta`). All are at -16 LUFS, peaks at -2.7 dBTP or lower.

| Loop | From | Where |
|---|---|---|
| `menu` | crashbang_menu | Title, all its pages and the Garage |
| `day_1`, `day_2` | Gelato Drift, both takes | Bluebird Bowl, Greyrock Gulch, Yellowpine Pass, Frostbite Falls, and (assumption) Bunny Hill and Last One Standing |
| `night_1`, `night_2` | Neon Arcade Nights, both takes | Mount CrashBang, the one night mountain |

- **`Music.kts`** (entity `Music` in each scene, put there by `Tools/music_scenes.py`): the takes in turn, one a visit; in over 1 s, out over 0.4 s (`music.leave`: every script that opens another song's scene sends it and opens it after that), both with `fadeTo`.
  **Keep across scenes** is on for every take: Restart race and Race again go on with the song (its `position` is above 0 in the new scene), and a song left from the pause menu fades out by itself. Without a working sound output `position` stays 0: the next take starts then.
  **Pause**: the engine plays the song at half its volume (*Volume while paused*; 1 on the title). Online nothing pauses, so there `Music.kts` lowers it while the menu is open.
- **The Garage is a page of `Title`** now, on `GarageCanvas`; the scene `Garage` is gone. It opens at once, and the menu song goes on.
  `Test_Garage`, `Test_Sleds` and `Test_GarageMix` are copies of Title with `startPage` `Garage`. `Tools/ui.py title` makes the Garage too. Back lands on the Garage button.
- **Options**: *Volume* (everything), *Music* and *Effects*, ten percent a press; the last two are `ctx.game.musicVolume`, and `effectsVolume` with `uiVolume` (the blips). The engine applies them, its own sounds included, and keeps them for the next run (`game.settings.json`). No script
  multiplies by them. `Title.kts` hands over the two values of a profile from before, once. **Whoever adds a sound adds it to `Sounds.kts`**, on the bus SFX or UI.
- **Measuring what the game plays**: OpenAL can write to a file instead of the speakers: `ALSOFT_DRIVERS=wave` and an `ALSOFT_CONF` file with `[wave]` `file = ...`, both named in `WSLENV`, before `skate op project.play`.
- **Leaving from the pause menu is at once**, without a fade: the game is still frozen behind it and no `onUpdate` would count the 0.4 s down (`pause-title` tests it).
- **Tests**: `menu-mix`, `menu-volume` (windowed), `menu-garage`, `pause-title` (the blips of the pause menu too), `nav-garage-*`; by ear: `docs/testing/CB-17.md`.

**The sound effects (step 2)**

- **All made by our own script**, `Tools/sounds.py make` (the same file every time), shouts included: no licence to follow. The plan was CC0 recordings for the shouts, the sled and the snowball. Freesound gives files only to people who log in and
  keeps robots off its site, BigSoundBank asks that AI tools do not fetch its sounds, OpenGameArt and Kenney refused to be read, and Wikimedia Commons has nothing that fits. What a person could download by hand is listed in `docs/sounds.md`.
- **Shouts are stand-ins**: a computed voice (a buzz and four moving resonances), two kids, five words each. One file a shout, so each is replaced on its own (`docs/sounds.md` says how).
- **Signals and menus** sound like an old console (square and triangle waves, 16 steps of volume) and keep to D, G, A and E: the songs are in D, D minor, G minor and A minor, and those notes fit them all.
- **`Sounds.kts`** (entity `Sounds` in every scene, put there by `Tools/sound_scenes.py`, one child a sound) plays everything. Its table `loud` is the mix: the files are all equally loud, so a number there is how loud the sound is. Its `gap` is the least time between two
  of a kind, the player's and the rivals' apart. What is further than 60 m from the camera is not played. What belongs to a racer goes along with them.
- **Runners**: the hiss gets brighter with speed by fading a second, bright loop in over the first (a source has a `pitch` now: one loop could do it). Four loops serve the nearest four rivals, online too: speed, carving and ground come from `Snow.kts` (`snow.riders`).
- **The engine's own sounds under a sled are silenced** on snow, ice and wood: empty `tyre` and `skid` in `Assets/Data/Surfaces` (`asset.saveSurface`, in `Tools/sound_scenes.py`). The zones `Hush` are gone. A new surface a sled rides on needs the same.
- **While the game is paused** only the menus' blips play, straight from the events, as no `onUpdate` runs. Their sources are kept across scenes, so the press that opens a scene is heard to its end.
- **After `Tools/rebuild.sh`** a scene needs `Tools/music_scenes.py put` and `Tools/sound_scenes.py put` again.
- **Tests**: `sounds` (Test_Sounds) and `menu-sounds`; the levels were measured in what the exported game plays.

## Questions for the human

1. ~~Last One Standing offline, then online~~: both built (CB-3, CB-6).
2. ~~Steals~~: riders really move between GTs (human, 2026-12-22): built in CB-8.
3. **Languages** (still open): keep English and French (recommended; kept until answered), or English only for now? A
   French speaker should read the texts.
4. ~~Online attacks~~: judged on the **attacker's screen** (human, 2026-12-22), as built.
5. ~~Online unlocks~~: an online race **unlocks no mountain** (human, 2026-12-22), as built.
6. ~~Host's mountains~~: the host picks **only mountains they unlocked** (human, 2026-12-22), as built.
7. ~~Bends~~ (gap 13): the courses **need bends** (human, 2026-12-25). Built: Yellowpine Pass in CB-19, the others in CB-27.
8. ~~Leaderboards~~ (gap 15): **one board per mountain for all modes** (human, 2026-12-29), as built.
9. **Last One Standing, on foot** (CB-12): *Back to track* does nothing there (recommended: otherwise nobody would ever be out), or
   allow it once a round? The lead agreed with the recommendation (2026-12-24): it stays off; you may still change it.
10. ~~Leaderboards after the bends~~ (CB-19, CB-27): the five boards **keep their names, and their old times are cleared on the service** (human,
    2026-12-29). No board id changes in the game. The human runs the command for it (NET-43, CLI-89, being built) when the version with the bends
    is released; until then the boards still hold times of the straight runs.
11. ~~GT models~~ (CB-15): **(a), four shapes built by a script** (the lead's decision, 2026-12-30, not the human's; the human judges the look of step 1).
    Asked: no free model is a GT. (a) **Models built by a script in `Tools/`** (recommended: four shapes on one frame, each split into
    painted, runner and dark parts for the garage; ours, no licence), (b) adapt a CC-BY snowmobile (with credit): one shape, a motor snowmobile look, the
    other three still to make, or (c) the human supplies or orders models whose licence allows a public repo.
12. **The snowball's delay** (CB-16): the ball leaves 0.14 s after the press, so that the arm throws it (recommended), or at once, before the arm has moved?
13. **The shouts** (CB-17): (a) record two or three children, whose parents agree to a public repo, or yourself pitched up (recommended: about ten short shouts by the same voices), (b) download the CC0 recordings listed in `docs/sounds.md` with a
    free Freesound account, or (c) keep the computed voices?
14. **The podium** (CB-16): with the results the first three cheer behind the panel, where you hardly see them. (a) Move the camera in front of them before the panel comes (recommended: no new scene), (b) a podium scene after each race, or (c) leave it?
15. **A character select** (CB-16): keep the kid in the Garage (recommended for now, the design plans no other place), or build the screen of your picture, with the standing poses, before a race?
