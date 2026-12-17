# CrashBang! — game notes

The design and the vertical slice plan are in [`docs/design.md`](docs/design.md) (CB-1, approved 2026-12-17).
CB-2 builds the vertical slice (design §3).

## Decisions

- Missed gate: +5 s per gate, not a disqualification (owner).
- Clean big jump: -0.5 s time bonus (assumption).
- GT customization is cosmetic only (owner).
- **No local leaderboard in the slice** (owner, CB-2): no initials entry, no leaderboard storage. The results panel
  shows the time, the position, the gate penalties and the medal. The leaderboard comes with online play (CB-4).
- Snowballs are a pool of pre-placed dynamic spheres (scripts cannot spawn entities at runtime).
- Medal times for Bluebird Bowl are set in `RaceManager.kts` properties (tuned after playtests).

## Project setup (CB-2 step 1)

- Input actions (`Assets/Data/input.actions.json`, slice subset of design §2.2): `cb.steer` (axis), `cb.tuck`,
  `cb.brake`, `cb.jump`, `cb.throw`, `cb.reset`. Pause is the engine's `ui.pause`. Gamepad triggers are bound as
  axes 5 (RT, tuck) and 4 (LT, brake).
- Collision layers: `Terrain, GT, Rider, Snowball, Obstacle, Pickup`, every pair colliding for now (bodies stay on
  the default layer until a pair needs filtering).
- Pause menu: Save/Load row hidden (the slice has no saves).
- Strings: `menu.*` (Title), `hud.*` (race HUD), `results.*` (results panel) in `Assets/strings.properties`.

## Questions for the human

See section 5 of `docs/design.md` (all answered 2026-12-17).
