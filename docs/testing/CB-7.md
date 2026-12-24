# CB-7: the home menu

Play `Title` in the editor (`skate-editor`), or export the game and start `Builds/run-game.bat`:

```
skate op project.export . --target WINDOWS --launcher JAR --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene,Scenes/Test_Brawl.scene,Scenes/Test_Steal.scene,Scenes/Test_Jump.scene,Scenes/Test_OnFoot.scene,Scenes/Test_OnFootOther.scene,Scenes/Test_Tutorial.scene,Scenes/Test_Trial.scene,Scenes/Test_Board.scene,Scenes/Test_Standing.scene,Scenes/Test_Volume.scene
```

Do steps 1 to 4 once with the keyboard (arrows, Enter, Esc), once with the mouse, once with a gamepad (d-pad or stick,
A, B).

1. The game opens on **Play, Garage, Leaderboards, Options, Quit**, with your GT turning on the right and Play focused.
   Esc or B does nothing here.
2. **Play** lists Mountain Cup, Time Trial, Doubles, Last One Standing, Tutorial and Back. Back, Esc and B return to
   the first page, on Play. Start one of each: they start as before (Doubles needs two gamepads and says so).
3. **Mountain Cup**: a new profile is asked to play the tutorial, skip it or go back; then the five mountains, the
   locked ones greyed. Esc goes back one page at a time. Start Bluebird Bowl.
4. In the race press Esc, choose **Title screen**: the home menu opens at once.
5. **Options**: Back is focused. Change each row:
   - *Language*: every text switches between English and French.
   - *Frame rate*, *Display* (exported game only: Fullscreen / Windowed).
   - *Volume* with - and +: listen to it in a race.
   - *Controls* lists the keys; touch the gamepad and it lists the gamepad's buttons. Back returns to Options.
   Open and close Options a few times: no row appears twice.
6. **Quit**, start the game again: language, frame rate, display and volume are as you left them. Then change the
   volume with the slider of a race's pause menu, quit and start again: that value is kept.
7. **Garage** and **Leaderboards**: Back, Esc and B return to the first page. In Leaderboards, open the on-screen
   keyboard on *Your name* with the gamepad: B closes the keyboard first, then the page.
8. On an ultrawide screen (or a 21:9 window) the menu stays at the left, the GT in view, nothing cut off.

Automatic checks:

```
skate validate .
skate run . --frames 120
skate test .               # menu-*, title-*, board-title, standing-title are the menu's
skate test . --windowed    # also menu-volume and pause-display (opens windows for a few seconds)
```
