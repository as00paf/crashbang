# CB-5: CrashBang! starts fullscreen

Export the game (needs the rebuilt engine install, `SKATE_DIST=.../dist/skate`):

```
skate op project.export . --target WINDOWS --launcher JAR --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene,Scenes/Test_Brawl.scene,Scenes/Test_Tutorial.scene,Scenes/Test_Trial.scene
```

Then start `Builds/run-game.bat`. The game remembers your last Display choice, so on a machine where you already
switched to Windowed it opens windowed (delete the game's saved settings to see the first-run fullscreen again).

1. The game opens **fullscreen**: no title bar, no taskbar, the Title screen fills the monitor.
2. Press **F11**: the game switches to a window. Press F11 again: fullscreen again.
3. Press **Alt+Enter**: same as F11.
4. Start a race (Mountain Cup > Bluebird Bowl), press **Esc** (gamepad Start): the pause menu shows
   *Display: Fullscreen*. Pick it: the game goes windowed and the row reads *Display: Windowed*. Pick it again:
   fullscreen.
5. The pause menu panel holds every row, Volume slider included (nothing sticks out at the bottom).
6. Quit and start again: the game opens in the mode you left it in.

Known engine bug (reported): in Windowed the window keeps the full screen size, has no title bar and sits at
100,100, so part of it is off the screen. Expected: a framed 1920x1080 window (the project's resolution).
