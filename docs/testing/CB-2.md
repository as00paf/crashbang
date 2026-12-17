# CB-2: play the CrashBang! vertical slice

What to try by hand (headless checks cannot judge feel, looks or sound). Open the project in the editor
(`skate-editor`, open `CrashBang.skateproject`) and press Play, or run the exported build (below).

## Controls

| Action | Keyboard | Gamepad |
|---|---|---|
| Steer | A / D, Left / Right | left stick |
| Tuck (faster) | W, Up | right trigger |
| Brake | S, Down | left trigger |
| Hop | Space | A |
| Throw a snowball | J, left mouse | X or right bumper |
| Back on track (+3 s) | R | Back / View |
| Pause | Esc | Start |

## Steps

1. **Title**: the game opens on CrashBang! / Bluebird Bowl. Click **Start race** (keyboard or gamepad: press down
   or up once to focus a button, then Enter or A). Bluebird Bowl opens.
2. **Countdown**: 3, 2, 1, GO! The four GTs (yours is yellow) hold on the line, then push off.
3. **Ride**: steer through the 8 gates (yellow and blue arches, alternating left and right). Going outside a gate
   shows *Missed gate! +5 s*. The top-left shows the time and the next gate, the top-right your position.
4. **Lips and kickers**: two steep breaks in the slope and three yellow kickers (the last, biggest one is just
   before the finish). A long, clean jump shows *Big air! -0.5 s*.
5. **Snowballs**: throw (J / X) at the racer ahead; bottom-right counts what you carry (3). Ride through a white
   powder mound (left at mid-run, right after the second steep part) to refill. Three hits within 4 s knock a racer
   off: a 2 s spin-out, then back at the last gate. The AI racers throw at you too.
6. **Obstacles**: pines, rocks, crates and barrels. Hitting one at speed knocks you off.
7. **Back on track**: press R (Back) any time: you are put back at the last gate, +3 s.
8. **Pause**: Esc / Start opens the engine pause menu (Resume, Restart, Language, Volume, Quit).
9. **Finish**: *Finish!* shows when you cross the line; the results screen follows (time with penalties and
   bonuses, position of 4, missed gates and their penalty, medal: gold <= 33 s, silver <= 38 s, bronze <= 45 s).
   **Race again** restarts Bluebird Bowl, **Title screen** goes back.

## What to report

- Does the GT feel like a sled (does it slide, carve, turn enough)? Is it too fast or too slow?
- Can you beat the AI? Are the medal times fair?
- Do the lips and kickers feel good, or do GTs flip or get stuck?
- Can you see the gates early enough from the chase camera?

## Exported build

`skate op project.export . --target WINDOWS --outputDir Builds/windows --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene`,
then run `Builds/windows/CrashBang.exe` (or `skate op project.play . --build Builds/windows --seconds 20`).

## Automated checks

`skate validate .` and `skate test .` (5 scenarios in `Scenarios/`: Bluebird smoke, the tuck-down finish in
`Test_Race`, a snowball hit in `Test_Snowball`, Title to race, Results on its own).
