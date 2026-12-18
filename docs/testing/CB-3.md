# CB-3 milestone 1: what to try by hand

Headless checks cannot judge feel, looks, sound or two real gamepads. Open `CrashBang.skateproject` in the editor
(`skate-editor`) and press Play on `Title`, or play the exported build (end of this file). Use the engine install
`dist/skate` (the rebuilt one), not `dist/qa`.

Controls are those of `docs/testing/CB-2.md`. Menus: arrows / d-pad / left stick move, Enter / A confirms.

## 1. Title and the mountain list

1. The game opens on CrashBang! with **Mountain Cup** already highlighted: Enter / A works at once (no arrow first).
   Top right: *Stars 0* on a fresh profile.
2. **Mountain Cup** opens the list: *1. Bluebird Bowl* is focused; *2. Greyrock Gulch (locked)* is greyed and cannot
   be chosen; the line under it says to finish in the top 3 of Bluebird Bowl. **Back** returns to the main menu.

## 2. Bluebird Bowl, the new snowballs and knock-offs

1. Race as in CB-2. Throw (J / X): a white ball flies from your GT and disappears when it hits something. A racer hit
   three times in 4 s spins out.
2. Hit a pine or a rock at speed: knocked off. Bump into another GT, a fence or a crate: no knock-off.
3. The GTs ride on sled runners now (PHY-72). **Tell us**: does it still carve and slide like CB-2, too fast or too
   slow? Does braking (S / LT) slow you enough? (Runners ignore the vehicle brake; braking is air drag.)
4. The AI racers now steer round rocks and trees ahead of them.
5. After the finish the **results panel** opens in the race (no separate screen) with **Race again** highlighted:
   Enter / A restarts the race. A top-3 finish shows *Greyrock Gulch unlocked!*; otherwise *New best time* when it is
   your best.

## 3. Greyrock Gulch

1. Back on Title > Mountain Cup: Greyrock Gulch is open and Bluebird Bowl shows your best time and medal.
2. Greyrock is a narrow grey gully between rock walls: 9 gates, boulders and log piles in the line, two steep drops.
   **Tell us**: is it fair? Are the gates readable? Medal times are gold 36 s, silver 42 s, bronze 50 s.

## 4. Garage (GT looks)

1. Title > **Garage**: your GT turns on a stand. Each press of **Paint**, **Runners**, **Jacket** shows the next of
   7 colours at once. **Body** cycles Classic, Rocket, Shark, Retro: the ones you cannot afford show their price in
   stars (medals: bronze 1, silver 2, gold 3 per mountain) and are not kept when you leave.
2. **Back** saves. Start a race: your GT has the new looks; the AI GTs do not change.
3. Quit the game and start it again: unlocks, medals and looks are still there (save slot `profile`).

## 5. Doubles (two gamepads)

1. With one pad or none, Title > **Doubles** shows *Doubles needs two gamepads (n connected)*.
2. With two pads: Doubles > a mountain. The HUD says *Player 1: pilot - Player 2: gunner*; a second rider sits behind
   the pilot. Pad 1 steers, tucks, brakes, hops and resets; pad 2 throws (X / RB). The keyboard does nothing.
3. Unplug pad 2 during the race: *Gamepad 2 disconnected* until it is back.
4. **Tell us**: is being the gunner fun with only snowballs? (Kicks, tackles and steals come later in CB-3.)

## Not in this milestone

Pause menu (GUI-44, next round), online modes and the leaderboard, kicks / tackles / steals, tutorial, Last One
Standing, rider customization.

## Automated checks

```
skate validate .
skate test .        # 8 scenarios: bluebird-smoke, bluebird-finish, greyrock-smoke, snowball-hit, doubles,
                    # progress-unlock, garage-cycle, title-start
```

## Exported build

```
skate op project.export . --target WINDOWS --launcher JAR --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene
skate op project.play . --build Builds --seconds 30
```
