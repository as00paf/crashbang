# CrashBang! — game notes

The design and the vertical slice plan are in [`docs/design.md`](docs/design.md) (CB-1, awaiting approval).

## Decisions (assumptions until the owner approves)

- Missed gate: +5 s per gate, not a disqualification.
- Clean big jump: -0.5 s time bonus.
- GT customization is cosmetic only (no stat changes).
- Slice leaderboard: local top 10 per mountain, 3-letter initials, saved in `ctx.saves.data` (slot `profile`).
- Snowballs are a pool of pre-placed dynamic spheres (scripts cannot spawn entities at runtime).
- The GT is a `VehicleComponent` with low-grip "runner" wheels and almost no engine; fallback: a scripted dynamic body.

## Questions for the human

See section 5 of `docs/design.md`.
