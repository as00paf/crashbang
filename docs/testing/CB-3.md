# CB-3: what to try by hand (milestones 1 and 2)

Headless checks cannot judge feel, looks, sound or two real gamepads. Open `CrashBang.skateproject` in the editor
(`skate-editor`) and press Play on `Title`, or play the exported build (end of this file). Use the engine install
`dist/skate` (the rebuilt one), not `dist/qa`.

Controls are those of `docs/testing/CB-2.md`, plus **Kick** (K / pad B) and **Tackle** (L / pad Y). Pause: Esc / pad
Start. Menus: arrows / d-pad / left stick move, Enter / A confirms.

To see a new player's first steps (the tutorial offer), delete the save slot `profile` (`%APPDATA%\CrashBang\Saves`)
before you start.

> Since CB-7 the modes are one page further: Title > **Play** > Mountain Cup, Time Trial... (docs/testing/CB-7.md).

## 1. Title, the tutorial offer and the mountain list (milestone 2)

1. The game opens on CrashBang! with **Mountain Cup** highlighted. The main menu is Mountain Cup, Time Trial, Doubles,
   Tutorial, Garage, Quit. Top right: *Stars 0* on a new profile.
2. New profile: **Mountain Cup** shows *New to CrashBang? Learn every move on Bunny Hill* with **Play the tutorial**
   (highlighted) and **Skip it**. Skip it: the mountain list opens with *1. Bluebird Bowl* open and 2 to 5 locked
   (greyed); the line under them says to finish in the top 3 of Bluebird Bowl to unlock Greyrock Gulch.
3. **Back** returns to the main menu. **Tell us**: are the menus readable at your screen size?

## 1b. Tutorial: Bunny Hill (milestone 2)

1. Title > **Tutorial** (or *Play the tutorial*). A wide gentle slope with a blue dummy GT ahead. After the countdown a
   prompt at the top says what to do, with *Lesson n of 8* above it:
   steer through the yellow gate on the right, hold tuck, hold brake, hop, throw a snowball at the dummy (it rides
   ahead of you for this), kick it (it comes beside you), tackle it (you land in its place: *GT stolen!*), finish.
   Each done lesson says *Nice!*.
2. At the finish the results panel says *Bluebird Bowl unlocked!* (no medal: the tutorial gives none).
3. **Tell us**: is each prompt clear? Is the dummy easy to hit, kick and tackle? Does it take about 2 minutes?

## 1c. Pause menu (milestone 2, every race scene and the tutorial)

1. During a race press **Esc** (pad **Start**): the game freezes under *Paused* with Resume, Restart race, Language,
   Frame rate, **Title screen**, Quit game and a Volume slider. Resume and Esc continue the race; Restart race starts
   it again.
2. *Title screen* opens the home menu at once (CB-7: fixed by the engine of 2026-12-22).
3. Volume and frame rate changes are kept for the next run.

## 1d. Kick, tackle, steal (milestone 2, every race)

1. Ride beside a racer and press **K / B**: *Kick!*, it wobbles and slows. Kick it again within about 1.5 s (or after a
   snowball hit): it is knocked off. The AI racers kick you too when you ride beside them.
2. **L / Y** next to a racer (ahead of you or beside, within a GT length or two): you take its place and speed (*GT
   stolen!*) and it spins out where you were. A little farther (up to about 7 m): you both fall. Nobody near: you fall.
3. Hop (**Space / A**) next to a racer who is wobbling or spinning: also a steal.
4. **Tell us**: is the steal fun? (It swaps places; nobody changes sled yet.) Are the AI kicks too often?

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
   the pilot. Pad 1 steers, tucks, brakes, hops and resets; pad 2 throws (X / RB), kicks (B) and tackles (Y). The keyboard does nothing.
3. Unplug pad 2 during the race: *Gamepad 2 disconnected* until it is back.
4. Milestone 2: pad 2 also kicks (B) and tackles (Y). **Tell us**: is being the gunner fun?

## 6. Mountains 3 to 5 (milestone 2)

Each opens after a top-3 finish on the one before (Mountain Cup or Doubles, not Time Trial).

1. **Yellowpine Pass**: a wide forest run; twice a row of pines splits it in two lanes (no gate inside: pick a lane;
   the left lane of the second split has a kicker). Medals 38 / 44 / 52 s.
2. **Frostbite Falls**: foggy, steep pale-blue ice (you slide wide and turn slower on it), then a full-width yellow
   kicker over a gap: keep your speed. Falling in puts you back at the last gate. Ice lake before the finish.
   Medals 32 / 38 / 46 s.
3. **Mount CrashBang**: a night race under floodlights; 5 s after GO, *AVALANCHE!*: a white wall comes down behind
   the pack, faster and faster. Crash and it catches you (*Caught by the avalanche!*: knocked off). Medals
   40 / 46 / 54 s.
4. **Tell us**: is each mountain fair and readable (the night especially)? Are the medal times right?

## 7. Time Trial (milestone 2)

1. Title > **Time Trial** > a mountain: you race alone (no AI racers, no position on the HUD). The first time the HUD
   says *No ghost yet*.
2. Finish: the results panel says *New best: your ghost is saved*. **Race again**: *Race your ghost: best 0:xx.xx*,
   and a pale GT rides your best run beside you. Beat it to replace it.
3. A Time Trial never unlocks a mountain. Quit and restart the game: the ghost is still there.

## Last One Standing (milestone 3, new)

1. Title > **Last One Standing**: a long slope, you and five AI racers, the countdown, GO.
2. The HUD shows your time, *Lives 3* and *In play n/6*. About 8 s after GO the avalanche is released at the top.
3. Ride straight down (tuck W). A knock-off costs a life; the avalanche catching you (or a third knock-off) puts you out.
4. Out: *You are out!* with how long you lasted and your place; the pack plays on. Last racer in play wins.
5. Beat the avalanche to the bottom (it tops out at 22 m/s): *Made it down!* / *Last one standing!*.

## Not in this milestone

Online Time Trial and online Last One Standing (the online service, no second install to test with), duos in Last
One Standing, rider customization, real GT swapping on a steal, on-foot running after a knock-off.

## Automated checks

```
skate validate .
skate test .        # 18 scenarios (+ pause-display, --windowed): bluebird-smoke, bluebird-finish, greyrock-smoke, yellowpine-smoke,
                    # frostbite-gap, crashbang-avalanche, snowball-hit, brawl, doubles, progress-unlock,
                    # garage-cycle, title-start, title-skip, tutorial, trial-ghost, standing-run, standing-title
skate op project.play . --seconds 16 --input Scenarios/pause-title.jsonl --shotEvery 1   # pause menu, by eye
```

## Exported build

```
skate op project.export . --target WINDOWS --launcher JAR --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene,Scenes/Test_Brawl.scene,Scenes/Test_Tutorial.scene,Scenes/Test_Trial.scene,Scenes/Test_Standing.scene
skate op project.play . --build Builds --seconds 30
```
