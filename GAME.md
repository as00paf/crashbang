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
- Medal times for Bluebird Bowl are set in `RaceManager.kts` properties (tuned after playtests).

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
  needs `--windowed`). Export: exclude `Scenes/Test_Standing.scene` too.
- **Not done**: duos in Last One Standing (Doubles needs two gamepads and there is no way to test it here), Online
  Time Trial and online Last One Standing (`ctx.net` hosts and joins, but one computer cannot check a session with
  two installs, and the live service is not up), rider customization beyond the GT garage.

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

### Tests

- `Tools/net_test.py` plays the lobby and a race with a host and clients (`scene.run` with `clients`, 60 ms, 3 % loss) and
  reads `NetLobbyTest` and `NetRaceTest` on every game: `skate test` cannot, a scenario has no `clients`. It failed as
  it should with the poses switched off. `Tools/test_scenes.sh` makes the test scenes again.
- Two and three copies of the exported game on this computer (each with its own `APPDATA`, so its own install): joined by
  address and by a real code, raced, same results, back to the lobby; started game, unreachable host, host left, host
  killed: the right message each time.
- The engine's text draws no line break (`\\n` shows as `?`): messages are one line.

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

- `Player` (and later `Racer_1..3`): a Dynamic chassis (box 1.1 x 0.44 x 2 m, 120 kg) with a `VehicleComponent`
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
- Not done: snow trails (`TrailWriterComponent` writes only on terrain, and the run is not terrain), powder spray.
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

- Test scenes, never shipped (`--excludedScenes` on export): `Test_Race` (a copy of `Bluebird`, made with
  `scene.saveAs`, plus `RaceFinishTest`; the HUD waits 30 s before Results there) and `Test_Snowball` (a floor, a
  `Thrower` marker, a parked `Target` box, the snowball pool and `SnowballHitTest`). `Test_Race` is a copy: after a
  change to `Bluebird`, make it again (delete it, `scene.saveAs`, `project.addScene`, add the test entity).
- Scenarios: `bluebird-smoke`, `bluebird-finish`, `snowball-hit`, `title-start`, `results-smoke`. Both PASS tests
  were broken on purpose once (short timeouts) and failed as expected.
- Manual play steps: `docs/testing/CB-2.md`.

## Export (CB-2)

- `skate op project.export . --target WINDOWS --launcher JAR --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene`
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

- `Garage` scene: the player's GT on a turntable; buttons cycle Paint, Runners, Jacket (7 colours) and Body (Classic,
  Rocket 2 stars, Shark 4, Retro 6). A locked body is shown with its price but not kept. Back saves `profile`.
- `GtLooks.kts` (on `Player/Looks` in Bluebird, Greyrock and Garage) applies `ctx.saves.data["looks"]` with
  `ScriptMaterial.color` (per entity) and turns the shape parts (`Rocket_*`, `Shark_*`, `Retro_*`, off in the scene)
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
- Export: `--excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene`;
  the exported build plays Title -> Bluebird (`project.play`). Manual steps: `docs/testing/CB-3.md`.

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
  fall; nobody: you fall. Cooldown 3 s. A hop (`cb.jump`) next to a wobbling or knocked-off racer is a steal too.
- **Assumption (steal)**: a steal swaps the places: the thief lands where the target was, with its speed; the target is
  thrown off where the thief was. Every racer keeps its own GT, looks and race record (no rider models to move between
  sleds yet; no on-foot running). Owner may want real GT swapping once there are rider models.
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
| 3 | `Yellowpine` Yellowpine Pass | wide forest run, two tree islands split it in two lanes (no gate inside a split; the left lane of the second has a kicker), a log pile | 38 / 44 / 52 s | 36 to 55 s |
| 4 | `Frostbite` Frostbite Falls | foggy; ice slabs (two frozen waterfalls at 28-30 degrees, an ice lake), a 14 m gap cleared off a full-width kicker | 32 / 38 / 46 s | 32 to 37 s |
| 5 | `CrashBang` Mount CrashBang | night (dark sky, floodlight over each gate, clock frozen), steep, ice, a tree island, logs, and the avalanche | 40 / 46 / 54 s | 45 to 52 s |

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
- Export: `--excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene,Scenes/Test_Brawl.scene,Scenes/Test_Tutorial.scene,Scenes/Test_Trial.scene`.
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
  `Test_Board` (a copy of Title, `BoardTest`, scenario `board-title`) use it. Export: exclude `Scenes/Test_Board.scene`
  too.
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
- Test scenes are **not** flagged with `project.setSceneTest`: it writes absolute paths of this computer in the project
  file. Exports still need `--excludedScenes` (`docs/testing/CB-7.md`).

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
- **Controls** lists the bindings with `{action:<id>}` (keyboard and mouse, or the pad once used). Read only: a game
  has no way to rebind at run time.
- **French** added (assumption: a Language option needs a second language): `strings_fr.properties` holds every key.
  Names passed as text arguments are `@key` now (mountains, medals, colours, bodies). The mountains keep their names.
- The player's GT turns beside the menu, with the Garage looks (a stage copied from `Garage`; the camera too).
- Not done (assumption: later polish): music and menu sounds, a logo, separate music and effects volumes.

### Tests

- `Test_Board` is a copy of Title made again after each change to it (fake leaderboard, slot `menu_test`) with
  `MenuTest.kts`: whenever a page opens it checks that only that page shows and that the right button has the focus.
  Scenarios `menu-home|play|mountains|tutorial|options|controls`, `board-title`; `menu-garage`; from the real Title,
  `title-start` (tutorial), `title-skip` (Bluebird race), `standing-title`. `menu-volume` (windowed) checks the restored
  volume. `menu-play` was broken on purpose once and failed.
- One `skate test` run keeps the save slots of the scenarios before (reported): `MenuTest` deletes its own.
- Seen in the exported game, by keyboard actions: every page in English and French, 21:9 and 4:3 captures of the first
  page. **Not checked**: a real mouse and a real gamepad, and how it feels.

## Questions for the human

1. ~~Last One Standing offline~~ built (milestone 3). Next: keep it AI-only, or add the online mode with Online Time
   Trial (needs two installs to check)?
2. **Steals**: keep the place swap (recommended until there are rider models), or move riders between GTs?
3. **Languages**: keep English and French (recommended), or English only for now? A French speaker should read the texts.
