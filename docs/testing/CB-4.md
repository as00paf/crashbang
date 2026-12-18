# CB-4: online leaderboards, what to try by hand

The game tests use a fake board and never reach the live service, so the real service needs a person. Use the engine
install `dist/skate` (not `dist/qa`).

## 0. Once: declare the boards on the service (you, with the admin token)

In your own shell (Git Bash or WSL), never in an agent session:

```bash
export SKATE_ONLINE_ADMIN_TOKEN='<your token>'
skate online sync-boards /mnt/c/workspace/kotlin/crashbang
```

It prints `{"serviceUrl":"https://skate-online.onrender.com","gameId":"crashbang","synced":["bluebird.time",
"greyrock.time","yellowpine.time","frostbite.time","crashbang.time"]}`. Check in a browser:
<https://skate-online.onrender.com/v1/games/crashbang/boards> lists the five boards (ascending, 15000 to 600000).

Before each test session open <https://skate-online.onrender.com/healthz> first: the free service sleeps and takes up
to a minute to wake (a request during that minute falls back to *Local*).

## 1. One machine

1. Play the game (editor Play on `Title`, or the exported build). Title: **Leaderboards** (between Tutorial and
   Garage). The panel shows *Top 10 times*, *Bluebird Bowl*, then *Online* and *No times yet: be the first!* (or the
   times already there). `<` and `>` cycle the five mountains.
2. *Your name*: click the field (gamepad: A opens the on-screen keyboard), type a name of 3 to 16 letters, press
   Enter. *Name saved*. A refused name (too short, a bad word) says *Name refused* and the old name comes back.
3. Race Bluebird Bowl (Mountain Cup or Time Trial) to the finish. The results show a *Top 10 times* board on the
   right: *New best! Online rank n*, and your row in yellow with your time and name.
4. Race again slower: *Online rank n* (no "New best"), your row keeps the better time.
5. Unplug the network (or before the service woke) and finish a race: *Saved on this computer: sent when the
   service answers*, board labelled *Local*. Plug back in, finish another race or open Title > Leaderboards: the
   saved time is on the online board.

## 2. Two machines (the acceptance check)

Each computer (or Windows user) is a separate install with its own name; two runs on one computer share one.

1. Machine A: set the name `Alpha`, finish Bluebird Bowl. Note the time and the rank.
2. Machine B: set the name `Bravo`, finish Bluebird Bowl, slower or faster than A.
3. On both: Title > Leaderboards > Bluebird Bowl. **Both show the same list**, in the same order: `Alpha` and
   `Bravo` with their times, each machine's own row in yellow.
4. Machine A finishes again faster than B's time: B's Title > Leaderboards (open it again, or `>` round to Bluebird)
   shows A above B.
5. Repeat one race on another mountain (e.g. Greyrock Gulch): its board is separate.

**Tell us**: are the rows readable (the time is not in a column of its own)? Did a board ever say *Local* while the
service was awake? Did the two machines ever disagree?

## 3. Checks without the live service (developers)

```bash
python3 Tools/fake_online.py 8765 fake.log seed     # a fake service, in memory, three rivals on each board
bash Tools/board_check.sh title                     # the exported game's Title board, against the fake
bash Tools/board_check.sh race                      # Bluebird, tuck to the finish, submit, the results board
skate test . Scenarios/board-title.scenario.json Scenarios/bluebird-finish.scenario.json
```

`board_check.sh` switches the project's service URL to the fake for one run and puts it back. Shots and the game's
log go to `Captures/board-check-<title|race>/`.
