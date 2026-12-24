# CB-6: online races

Two computers, each with the exported game. Nobody needs an account; the game's own online service gives the join code.

## 1. Before you start

On your computer, in the project (one command per line):

```
skate validate .
skate op project.export . --target WINDOWS --launcher JAR --excludedScenes Scenes/Test_Race.scene,Scenes/Test_Snowball.scene,Scenes/Test_Doubles.scene,Scenes/Test_Progress.scene,Scenes/Test_Brawl.scene,Scenes/Test_Steal.scene,Scenes/Test_Jump.scene,Scenes/Test_Tutorial.scene,Scenes/Test_Trial.scene,Scenes/Test_Board.scene,Scenes/Test_Standing.scene,Scenes/Test_Volume.scene,Scenes/Test_NetLobby.scene,Scenes/Test_NetRace.scene,Scenes/Test_NetStanding.scene
```

1. Copy the whole output folder to the second computer. Both must run the **same export**. Start `run-game.bat` on each.
2. **Different networks (over the internet)**: on the router of the computer that hosts, forward **UDP port 27015** to
   that computer. On the same network, skip this.
3. The first time you host, Windows asks whether Java may use the network: allow it (private networks; public ones too
   if your network is marked public). If you missed the question: Windows Security > Firewall > Allow an app.
4. In **Leaderboards**, give each computer its own name (*Your name*, Enter): it is the name the others see.
5. *Getting a code... Address ...* after **Host a game** turns into the code once the service answers. *No code.
   Address ...* (after a minute) means it did not. On the same
   network the other one can type that address instead of a code; over the internet the service must answer. (On the
   computer this game was developed on, see *Known* below.)

## 2. Online Time Trial

1. Computer A: **Play > Online > Host a game**. The lobby shows a code. The first time after a quiet hour the service
   needs up to a minute.
2. Computer B: **Play > Online**, type the code (keyboard, or press A on the field with a gamepad), **Join**. Both
   lobbies list both players, with B's ping.
3. A chooses the mode and the mountain (Bluebird Bowl, and the ones A unlocked): B sees each change. **Start** is grey
   on A until someone joined, and always on B.
4. A presses **Start**. Both see the same mountain, both GTs on the grid, the same 3-2-1-GO.
5. Ride side by side. Look for: the other GT moves smoothly (no flicker, no trail of jumps); a snowball, a kick (beside
   it) and a tackle that hit on one screen also hit on the other. The gates, the avalanche and the reset work as alone.
6. Esc opens the pause menu, but the race goes on. It has no Restart.
7. Finish on both. **Standings** shows the same two times on both. A's **Back to the lobby** brings both back; start
   another race.
8. Your time counts on the mountain's leaderboard. An online race does not unlock a mountain and does not save a ghost.

## 3. Online Last One Standing

1. In the lobby, A sets **Mode** to Last One Standing (the slope is always the same; up to 16 players). **Start**.
2. Same start as a race; the avalanche comes 8 s after GO, at the same place on both screens. Three knock-offs or the
   avalanche put a rider out; the last one in play wins. *Lives* and *In play* agree on both.
3. A rider who is out keeps watching the ones in play (the throw key changes rider, with three players or more). When
   the round is over, both see the same places and times. Back to the lobby, play again.
4. B leaves during the round: B is out, A goes on (and wins when alone).

## 4. Duos: two riders on a GT

**On one computer** (two gamepads): **Play > Last One Standing > Duo**. Pad 1 rides, pad 2 throws, kicks and tackles,
against the five AI racers. With fewer than two gamepads the page says so. *Ride alone* is the mode as before.

**Online** (three or four players are best: the two computers, plus a second copy of the game on one of them; two
players can only ride against each other):

1. In the lobby, A sets **Mode** to Last One Standing, duos. The list shows each player's GT and job.
2. Everyone may press **Your seat** to move to the next free seat, also those who joined. With both players on the same
   GT, Start is grey: *At least two GTs must ride*.
3. Start with a pilot and a gunner on one GT. Each sees their job at the top. The pilot steers, tucks, brakes and hops;
   only the gunner throws, kicks and tackles. Both see the same ride, the snowball count and the balls.
4. The pilot leaves (pause menu > Title screen): the gunner rides on, alone, with the lives the GT had left.

## 5. Your rider's looks

1. **Garage**: under *GT* Paint, Runners and Body; under *Rider* Jacket, Helmet, **Hat** (beanie, viking horns, crown) and
   **Gear** (scarf, backpack, cape). Horns need 3 stars, the crown 8, the backpack 2, the cape 5: a locked one shows
   its price and is not kept when you leave.
2. Dress A and B differently, then race online: each sees the other's GT and rider as their owner dressed them. A gunner
   wears their own jacket and helmet.

## 6. When it goes wrong

Each case must end on the **Online** page with a clear message, and the game must still work afterwards:

| Do this | B sees |
|---|---|
| Type a wrong code | *No game has that code...* |
| B joins while A's race runs | *That race already started...* |
| A leaves the lobby, or the race (pause menu > Title screen) | *The host left: the game is over.* |
| Unplug A's network cable, or end A's game in the Task Manager, during a race | *Connection lost...* after some seconds |
| B types the code with the port not forwarded (internet only) | *Could not reach the host...* |

B leaves during a race: A sees *... left the race*, B's GT disappears and A can finish.

## 7. Automatic checks (one computer)

```
skate validate .
skate test .
python3 Tools/net_test.py        # a host and clients in one process, with delay and lost packets
```

`net_test.py` needs the test scenes of the current game: after a change to a scene run `bash Tools/test_scenes.sh menu`
, `race` and `standing` in place of `menu` first.

## Known

- On the development computer the game's saved online identity (`%APPDATA%\CrashBang\online-identity.json`) came from a
  test service, so the real service refuses it (HTTP 401): no join code, and times stay local. Rename that file once;
  the game makes a new identity at the next start.
