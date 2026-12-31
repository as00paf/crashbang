# CrashBang! — game design note and vertical slice plan (CB-1)

Status: **approved** by the lead and the owner (2026-12-17); owner answers in §5. Engine: Skate v0.46.0.1.19 (AI kit of the same
version). Everything marked *assumption* is a call the developer made to keep moving; the owner can overrule it
(see *Questions for the owner* at the end).

## 1. The pitch

Kids on souped-up snow racers ("GTs") bomb down mountains, pelting each other with snowballs, kicking and tackling
rivals off their sleds and leaping onto a rival's GT to steal it. A loving nod to the 90s *NOMA GT Snow Racer*:
short, loud, slapstick races where the clock is king but chaos is how you win. Characters look like kids; the game
is for everyone (think *Snowboard Kids*, *Mario Kart*, *Fall Guys*: readable, funny, competitive, never babyish).

Pillars:

1. **Speed you feel**: gravity does the work; the player steers, carves, brakes and lines up jumps.
2. **Chaos you cause**: snowballs, kicks, tackles and GT steals turn a time trial into a brawl.
3. **One more run**: runs last 1 to 3 minutes, restart is instant, the leaderboard is always one line away.

## 2. Game design

### 2.1 Modes

| Mode | Players | Rules |
|---|---|---|
| **Tutorial: Bunny Hill** | 1 | A 2-minute guided run: steer, brake, jump, throw, kick, tackle, steal, each a prompt and a gate. Finishing it unlocks Mountain 1. Skippable. |
| **Mountain Cup** (single player) | 1 + 5 AI | Each mountain is one downhill race against 5 AI racers. Finish in the top 3 to unlock the next mountain. Medals (gold/silver/bronze) by finishing time. |
| **Time Trial** (single player) | 1 + ghost | Any unlocked mountain, no rivals, the best run as a ghost. Feeds the mountain's leaderboard. |
| **Doubles** (single player, local) | 2 on one GT | One player pilots (steer, brake, jump), the other is the gunner (snowballs, kicks, tackles, steals). Same races as the Mountain Cup, shared screen. Needs two gamepads (one per player); the keyboard is for single player only. |
| **Online Time Trial** | 2 to 8 | Everybody races the same mountain at once; collisions and attacks on; ranked by time; the times go to the leaderboard. |
| **Last One Standing** | 2 to 16, singles or duos | An endless slope that keeps generating. Knocked off your GT and not back on one (yours or a stolen one) within 5 s: out. A slow avalanche chases the pack, faster and faster, so the last racer is the one who stays on and ahead; a good player lasts 2 to 4 minutes (CB-12). Duos share a GT (pilot + gunner) as in Doubles. |

### 2.2 Controls (input actions)

Every control is an input action in `Assets/Data/input.actions.json` (kit rule 5), with keyboard and gamepad defaults;
players can rebind.

| Action id | Kind | Keyboard | Gamepad | Does |
|---|---|---|---|---|
| `cb.steer` | axis | A / D, Left / Right | left stick X | Carve left / right; harder carve at full tilt. |
| `cb.run` | axis | W / S, Up / Down | left stick Y | On foot: run down or back up the run (the triggers too). |
| `cb.tuck` | button | W, Up | right trigger | Tuck: less drag, wider turns (faster). |
| `cb.brake` | button | S, Down | left trigger | Drag feet: slow down, tighter turns. |
| `cb.jump` | button | Space | A | Hop; hold before a ramp lip and release for a bigger jump. |
| `cb.throw` | button | J, left mouse | X / right bumper | Throw a snowball at the auto-aimed racer ahead (or straight ahead). |
| `cb.kick` | button | K | B | Kick the racer beside you (left or right, whichever is nearer). |
| `cb.tackle` | button | L | Y | Lunge at a racer beside or just ahead: knocks both off unless you land on their GT (a steal). |
| `cb.look_back` | button | Q | right stick click | Look behind. |
| `cb.reset` | button | R | Back / View | Back on the track at the last gate (+3 s). |
| `ui.pause` | button | Esc | Start | Engine pause menu. |

### 2.3 Rules

- **Run**: start gate, countdown 3-2-1, then a gravity-driven descent through numbered **gates** (checkpoints) to the
  finish. Missing a gate: the HUD warns; finishing with a missed gate adds +5 s per gate (*assumption*: penalty, not
  disqualification, keeps it friendly).
- **Snowballs**: carry up to 3; ride through a **powder pile** (on the track) to refill. A hit makes the target wobble
  and lose speed for 1 s; **3 hits within 4 s** knock the racer off the GT.
- **Kick**: short range, side only, 1.5 s cooldown; the target wobbles hard and loses speed.
  A kick on a racer already wobbling knocks them off.
- **Tackle**: you leave your own GT and lunge. A GT within 4.5 m: you land on it (**steal**). Farther, up to 7 m: both
  fall. Nobody in reach: you fall. Big risk, big reward.
- **Steal** (CB-8, owner 2026-12-22): the riders really change GTs. You leap onto the target's GT and ride on with it, at
  its speed; the thrown rider falls in the snow and is off their GT (below); the GT you left slides on, empty. The GT keeps its paint, runners and body; jacket, helmet, hat and gear go with the rider, and so do
  input, camera, gates, time and snowballs. In Last One Standing the thrown rider has 5 s to get on a GT. Both riders of
  a duo go together. AI racers steal too, now and then, from each other and from the player.
  Also by landing (CB-11): come down from a jump or a ramp on the GT of a racer who wobbles (a steal), or on an empty one
  (taken, and you keep your speed). Only the landing counts, not taking off near someone.
- **Off your GT** (CB-10): you stand up and run on foot (slow, snowy; `cb.run`, `cb.steer`) to any free GT nearby and jump on, or
  press `cb.reset` (+3 s, back at the last gate on your own GT; not in Last One Standing). A GT is free while its rider is off it; taking another
  racer's changes your two GTs. An empty GT keeps sliding downhill for a few seconds, then stops. AI racers do the same.
- **Obstacles**: pine trees, rocks, snowmen, fences, log piles, a frozen pond (ice: low grip). Hitting one at speed
  knocks you off.
- **Jumps**: kickers and natural lips; airtime is fast and gives a small time bonus on a clean landing
  (*assumption*: −0.5 s per clean big jump, so jumps are worth taking). CB-9: hold `cb.jump`, let go to jump, further the
  longer you held (0.6 s = full); the bonus only counts off a kicker or a lip, never for hopping on an even slope.
- **Leaderboard**: per mountain and mode, top 10 times with 3-letter initials (arcade style), plus medals.

### 2.4 Progression

| # | Mountain | Teaches | Signature |
|---|---|---|---|
| 0 | Bunny Hill (tutorial) | every control | gentle, wide, signs |
| 1 | **Bluebird Bowl** | carving, first jumps, snowballs | open bowl, pine slalom, big kicker finale |
| 2 | Greyrock Gulch | obstacles, braking | narrow rocky gully, log piles |
| 3 | Yellowpine Pass | kicks and tackles, shortcuts | forest switchbacks, split paths |
| 4 | Frostbite Falls | ice, jumps over gaps | frozen waterfalls, ice lake |
| 5 | Mount CrashBang | everything | night race, avalanche chase finale |

Unlocks: the next mountain on a top-3 finish; cosmetic parts with medals (bronze 1, silver 2, gold 3 **stars**).
Progress and leaderboards are saved locally.

### 2.5 Customization

- **Rider**: 6 base kids (different heights and faces), hat/helmet, goggles, jacket, scarf, mittens, colour of each.
- **GT**: five sleds (Classic, Rocket, Shark, Retro, Comet), each of five parts that fit every other sled: steering, seat, nose,
  skis, frame; the colour of the paint and of the runners (cosmetic only: no stat differences, keeps races fair). A sled needs
  0, 2, 4, 6 or 8 stars (Classic to Comet). The garage picks a whole sled, or mixes them part by
  part (steering of one, seat of another, no nose); a part needs the stars of its sled. Everyone sees the mix, online too.
- Bought with stars; shown in a garage screen with a turntable.

### 2.6 Look and feel

- **Palette**: blue (`#2E6FD8` sky, team colour, UI frames), grey (`#8C96A0` rocks, metal, UI panels), yellow
  (`#FFC72C` GTs, highlights, focus, medals) on white/pale-blue snow. Everything else is desaturated so the three
  colours read instantly; UI uses only these plus white and near-black.
- **Characters**: kid proportions (big heads, chunky gloves), expressive faces, slapstick reactions (cartoon spins,
  snow puffs, stars) with no gore and no cuteness overload: the humour is cheeky and competitive.
- **World**: crisp stylised snow, sparkly powder spray, deep trails behind the runners, flags, fences and sponsor
  banners in the palette.
- **Camera**: low chase camera with speed widening the view (if a field-of-view change is possible; otherwise
  distance), shake on hits and landings.
- **Audio**: punchy surf-rock / ska-punk music, runner hiss on snow, crunchy snowball hits, kid shouts ("Banzai!").

## 3. Vertical slice (CB-2)

**Goal**: prove the core is fun: one mountain (Bluebird Bowl), one GT, one rider, a timed run with obstacles and
jumps, snowballs against 3 simple AI racers, and a local leaderboard. No kicks, tackles, steals, customization,
doubles or online in the slice.

### 3.1 Content

- Scenes: `Title` (press start, leaderboard), `Bluebird` (the race), results and leaderboard as a canvas in
  `Bluebird`. `Title` is the default scene; `MainScene` is removed or renamed.
- Course: about 600 m long, 40 to 60 m wide, about 120 m drop; 8 gates; 3 kickers and 2 natural lips; 2 powder
  piles; obstacles: pine trees (foliage), rocks, crates/barrels as stand-ins for snowmen and log piles, fences.
- GT: placeholder chassis (box) with 4 short low-grip "wheels" as runners, a seat, the rider placeholder
  (`Assets/Models/james.glb` or a capsule) and a yellow material.
- AI racers: 3 GTs driving the gate line with a little noise, throwing a snowball at the player now and then.

### 3.2 Build steps

Each step is one commit `CB-2: ...`, checked with `skate validate .`, `skate run .` on the changed scene and a
scenario in `Scenarios/`.

1. **Project setup** (skate-project): input actions of §2.2 (slice subset: steer, tuck, brake, jump, throw, reset)
   with `input.editProjectActions`; strings in `Assets/strings.properties` (`hud.*`, `menu.*`, `results.*`);
   collision layers `Terrain, GT, Rider, Snowball, Obstacle, Pickup` with `project.setCollisionLayers`;
   `GAME.md` notes.
2. **Mountain** (skate-scenes): `scene.create Bluebird`; an entity with `TerrainComponent` (`terrain.applyPreset`
   `MOUNTAINS` as a base, then `terrain.stroke` `flatten`/`ramp`/`smooth` along the course centre line to carve a
   continuous downhill corridor, `terrain.setStamps` for the start and finish areas); snow layer on every biome;
   `environment.applyPreset CLEAR_DAY`, `environment.set` time of day and sun; post-processing defaults.
3. **GT** (skate-physics): chassis with `BoxCollider3D`, `RigidBody3D` (about 120 kg with rider), `VehicleComponent`
   with 4 wheels as runners (engine torque near zero: gravity drives; low tyre grip; `maxPitchRollAngle` about 0.7),
   `TrailWriterComponent` (wheel lines in snow), a `ParticleEmitter` for the powder spray, a follow camera
   (`FollowCameraComponent` `targetName` = the GT). Script `GtController.kts`: steering, tuck (less drag), brake
   (`brake`, more drag), hop (`linearVelocity.y`), reset to last gate (`teleport`). **Fallback** if the vehicle
   model does not slide well on snow: a Dynamic body with a capsule collider and a script that applies carving forces
   from the ground normal (raycastHit).
4. **Course** (skate-level-designer): gates as empty markers `Gate_1..8` with a visible arch; start and finish
   markers; kickers (`prefab.spawn KICKER`, scaled and re-materialed); obstacles (foliage, `CRATE`, `BARREL`,
   primitives as rocks and fences); powder piles as markers with a mound mesh.
5. **Race logic**: `RaceManager.kts` (state machine: countdown, racing, finished), gate passing by distance or
   `overlapBox`, timer (`ctx.time`), missed-gate penalty, events `race.gate`, `race.finished`.
6. **Snowballs**: a pool of 12 dynamic spheres (`entity.createPrimitive SPHERE --body DYNAMIC`, `useCCD`) parked out of
   sight; `Snowballs.kts` throws one (teleport to the hand, set `linearVelocity` toward the auto-aim target), detects
   hits each step with `overlapBox` around each live ball, sends `snowball.hit`, parks the ball again; the target's
   controller wobbles and slows; 3 hits in 4 s knock off (slice: knock-off = 2 s spin-out and reset to the last gate).
   Powder piles refill to 3.
7. **AI racers**: 3 more GTs with `AiRacer.kts`: steer toward the next gate (`ScriptVehicle.steering` from the
   heading error), random tuck and brake, a throw every 6 to 10 s when the player is within 25 m ahead.
8. **HUD and results** (skate-game-ui): canvas with `TimeText`, `GateText`, `SnowballText`, `PositionText`,
   countdown; results panel with the time, position, gate penalties, medal; initials entry (3 letters with buttons and
   the gamepad: up/down cycles the letter); leaderboard list (top 10).
9. **Leaderboard storage**: `ctx.saves.data["lb.bluebird"]` (list of maps `{initials, timeMs}`), saved to the slot
   `profile` after each run and loaded at the start of `Title`.
10. **Title scene**: press start, leaderboard view, quit; built-in pause menu in the race (Restart, Volume,
    Language, Quit; Save/Load row hidden).
11. **Tests**: scenarios `Scenarios/bluebird-smoke` (loads and steps 600 frames, no ERROR), `bluebird-finish` (an
    input timeline that holds tuck and steers along the line; expects the GT inside the finish box and a
    `PASS race finished` line), `snowball-hit` (a throw at a parked target; PASS on hit), `leaderboard-persist`
    (writes then reads a time). `docs/testing/CB-2.md` with manual play steps.

**Done when**: a player can start from Title, race down Bluebird Bowl against 3 AI racers, throw and take
snowballs, hit obstacles and jumps, finish, enter initials and see the time in the top 10, and the leaderboard is
still there after a restart.

### 3.3 Slice risks

- **Sled physics** is the make-or-break: a ray-wheel vehicle may grip too much or feel like a car. Step 3 time-boxes
  it (fallback above) and is checked in the editor's Play by a person, not only headless.
- **Terrain corridor**: carving a 600 m run with strokes from the CLI is blind work; check with `scene.capture` and
  `scene.record`, then in the editor.
- **No runtime spawning** (gap G1): the snowball pool must be large enough; balls are parked, never destroyed.

## 4. Engine features the slice (and the game) needs

*exists* = checked in the AI kit (skill or operation named), and for the slice's core components also by a
`skate batch --dry-run` probe on this project (2026-12-17: `TerrainComponent` + `terrain.applyPreset MOUNTAINS`,
`VehicleComponent`, `TrailWriterComponent`, `ParticleEmitter`, `ScriptComponent`, `MountRiderComponent`,
`RagdollComponent`, `FollowCameraComponent` all added without error). *gap* = not found in the kit, the CLI or the
user docs; reported to the lead as a `NEEDS` line.

### 4.1 Slice

| Feature | Status | Where checked / workaround |
|---|---|---|
| Mountain terrain, sculpt and stamps | exists | skate-scenes: `TerrainComponent`, `terrain.applyPreset` (`MOUNTAINS`), `terrain.stroke` (`ramp`, `flatten`, `smooth`), `terrain.setStamps`, `terrain.createAsset` |
| Snow ground (surface, trails) | exists, partly undocumented | `TerrainComponent.layers[].surface` (seen in `entity.get`, values not listed in the kit: **G3**); `TrailWriterComponent`; `EnvironmentComponent.trailDecay` |
| Sky, sun, fog | exists | skate-scenes: `environment.applyPreset`, `environment.set`, `postprocess.setScene` |
| GT body and steering | exists (sled feel to prove) | skate-physics: `VehicleComponent`, `VehicleWheelComponent`, `ScriptVehicle` (`steering`, `brake`, `throttle`, `speed`, `wheels[].grounded`); `ScriptRigidBody.linearVelocity`, `teleport` |
| GT grip on snow vs ice | unclear | Per-surface grip for vehicle wheels is not documented in the kit (**G6**); tune wheel friction by script/fields meanwhile |
| Chase camera with shake | exists | skate-scenes: `FollowCameraComponent` (`targetName`, `followSharpness`, impact shake) |
| Powder spray | exists | skate-scenes: `ParticleEmitter` (always on while moving; script cannot start a burst: **G4**) |
| Obstacles and jumps | exists | skate-scenes: `prefab.spawn` (`KICKER`, `CRATE`, `BARREL`, ...), `entity.createPrimitive`, `FoliageComponent` and the project's foliage assets; skate-physics colliders |
| Gates, finish, pickups (overlap checks) | exists | skate-physics: `ctx.physics.overlapBox`, `raycastHit`; markers found by name (`ctx.scene.find`) |
| Snowball throw and hit | exists with workaround | Dynamic spheres + `useCCD`, `linearVelocity`, `overlapBox`. No runtime spawn of entities (**G1**): pool of pre-placed balls |
| Race timer, state machine, events | exists | skate-scripting: `ctx.time`, `ctx.events.emit/on`, top-level state |
| AI racers | exists | skate-scripting / skate-physics: `ScriptVehicle` driven by a script toward gate markers (as the Racing sample's autopilot) |
| Input actions, keyboard and gamepad | exists | skate-project: `input.editProjectActions`, `ctx.input.action`, `wasActionPressed` |
| HUD text, results, leaderboard list | exists, API undocumented in kit | skate-game-ui: `entity.createUi` (`TEXT`, `BUTTON`, `LIST`, `PANEL`), `UITextComponent` keys and args; `ScriptUiText` is used by the skill but missing from the kit's `script-api.md` (**G3**) |
| Initials entry | exists with workaround | No text-input widget in skate-game-ui (**G7**): 3 letter slots cycled with buttons/gamepad |
| Local leaderboard and unlocks saved | exists | skate-scripting / skate-game-ui: `ctx.saves.data`, `ctx.saves.save/load/exists` (slot `profile`) |
| Scene flow Title → race | exists | `ctx.scene.load`, `scene.create`, `project.setDefaultScene` |
| Pause menu | exists | skate-game-ui: built-in pause menu, `project.setPauseMenuEntryShown` |
| Sounds (runners, hits, music) | exists | skate-audio: `audio.addComponent`, `ScriptAudioSource.play()` (missing from the kit's `script-api.md`: **G3**); `Assets/Sounds/Surfaces/snow/*` already in the project |
| Headless checks | exists | skate-testing: `scene.run --track --input`, `skate test` scenarios, `scene.capture`, `scene.record` |

### 4.2 Full game (after the slice)

| Feature | Status | Where checked / workaround |
|---|---|---|
| Knock-off ragdoll | gap | `RagdollComponent` exists ("only gameplay code switches it") but no script facade switches it (**G4**) |
| Get on / off a GT, steal | partly | `MountRiderComponent` (skateboard-style mount by range) exists; no script call to mount, re-target the follow camera or reparent the rider at runtime (**G4**); workaround: rider teleported to the seat each step |
| Kick, tackle | exists with workaround | `AttackComponent` (melee) fires on an input action, not from a script; do it in script with `overlapBox` + velocity |
| Character models, ride animations | content | skate-animation: `animation.apply`, controllers, `ScriptAnimator`; kid rider and GT models are art to make or buy |
| Doubles: 2 local players | **gap** | No per-player (per-device) input: `ctx.input` has no player index, and docs/controls.md says the game reads the keyboard **or** the gamepad, never both (**G2**) |
| Last One Standing: endless slope | **gap** | No runtime spawning of track chunks (**G1**); terrain streaming up to 16 km (`TerrainComponent.sizeMetres`) is a possible "long enough" fallback |
| Online Time Trial / Last One Standing | **gap** | skate-ship documents only the net settings (`project.setNetConfig`, `NetworkIdentity`, `NetState`): no user doc on hosting, joining, lobbies or syncing script state, and no networking in the script API (**G5**; NET-20 is open for join codes) |
| Online leaderboards | **gap** | Steam settings cover achievements only (`project.setSteamSettings`) (**G5**) |
| Customization (swap parts, colours) | exists (to verify) | `material.*` operations; `ScriptMaterial` named in skate-scripting but missing from `script-api.md` (**G3**); swapping meshes at runtime from a script is not in the API (**G4**) |
| Tutorial prompts | exists | skate-game-ui text keys, `ctx.events`, input actions |
| Localization | exists | `strings_<lang>.properties`, `project.setLanguages` |

### 4.3 Gaps

| Id | Owner | Gap | Impact |
|---|---|---|---|
| G1 | SCR | No script call to create entities or spawn a prefab at runtime (`ScriptScene` has `find`, `findAll`, `destroy`, `load`, `restart` only), nor to enable/disable or hide an entity | Snowballs need a pre-placed pool (slice: workaround); endless race blocked |
| G2 | INP | No per-player input: actions are read for one player, and the game reads keyboard or gamepad, never both | Doubles and local duos blocked |
| G3 | CLI | The kit's `script-api.md` (v0.46.0.1.19) lacks `ScriptUiText`, `ScriptAudioSource`, `ScriptMaterial`, which `skate-game-ui`, `skate-audio` and `skate-scripting` use (docs/scripting-api.md has `ScriptUiText`; SCR-42 is done, so the kit generator or the install misses it); `TerrainComponent.layers[].surface` values (snow, ice) are not listed | HUD, sound and paint scripts are written against undocumented members; snow layer set by guesswork |
| G4 | SCR | No script facade for `RagdollComponent` (go limp), `ParticleEmitter` (play, burst), `FollowCameraComponent` (target, shake), `MountRiderComponent` (mount/dismount) or runtime reparenting | Knock-offs, GT steals, hit effects need workarounds |
| G5 | NET | No user doc or script API for online play (host, join, lobby, replicate script state, per-player input over the network) and no online leaderboard | Online Time Trial and Last One Standing blocked |
| G6 | PHY | Whether `VehicleComponent` wheels use terrain surface friction (PHY-46) is undocumented; no runner/ski wheel option for sleds | Sled feel and ice patches: tuning by trial |
| G7 | GUI | No text-input widget in game UI | Leaderboard names: 3-letter arcade entry instead (fine for the slice) |

## 5. Questions for the owner

1. **Leaderboard scope for the slice**: local top 10 with initials (recommended), or wait for online leaderboards?
2. **Doubles roles**: pilot + gunner on one GT (recommended), or both players able to steer (tug-of-war)?
3. **Missed gate**: +5 s per gate (recommended) or disqualification?
4. **Cosmetics only**: GT parts change looks only (recommended) or also stats (speed, grip)?
5. **Last One Standing pressure**: an avalanche chasing the pack (recommended) or a shrinking time limit per segment?

**Owner answers (2026-12-17):** 1. the leaderboard waits for online leaderboards (engine NET-22): the slice shows the
run's time and medal, with no local leaderboard, initials or leaderboard storage (§3.2 steps 8-9 trimmed; CB-4 adds the
online leaderboard later); 2. Doubles: pilot + gunner; 3. missed gate: +5 s; 4. cosmetics only; 5. Last One Standing:
avalanche (recommended, accepted).
