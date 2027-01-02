# The game's sounds: where each comes from

One line a file. **Ours** means made by a script in `Tools/`, from sine waves, square waves and noise: no recording, so no licence to follow.

## Effects and shouts

All made by `Tools/sounds.py` on 2026-12-31 (CB-17). Author: the CrashBang! project. Licence: the game's own. **Nothing was downloaded.**

| File | When you hear it |
|---|---|
| `Assets/Sounds/Effects/avalanche.wav` | loop: louder as it comes closer |
| `Assets/Sounds/Effects/burst_1.wav` | a snowball hits the snow or a tree |
| `Assets/Sounds/Effects/burst_2.wav` | a snowball hits the snow or a tree |
| `Assets/Sounds/Effects/burst_3.wav` | a snowball hits the snow or a tree |
| `Assets/Sounds/Effects/carve.wav` | loop: hard steering and braking |
| `Assets/Sounds/Effects/count.wav` | 3, 2, 1 |
| `Assets/Sounds/Effects/crash_1.wav` | into a tree, rock or crate |
| `Assets/Sounds/Effects/crash_2.wav` | into a tree, rock or crate |
| `Assets/Sounds/Effects/finish.wav` | over the line |
| `Assets/Sounds/Effects/gate.wav` | a gate passed; a tutorial step done |
| `Assets/Sounds/Effects/gate_missed.wav` | a gate missed |
| `Assets/Sounds/Effects/glide.wav` | loop: the player's runners |
| `Assets/Sounds/Effects/go.wav` | GO |
| `Assets/Sounds/Effects/hit_1.wav` | a snowball hits a racer |
| `Assets/Sounds/Effects/hit_2.wav` | a snowball hits a racer |
| `Assets/Sounds/Effects/ice.wav` | loop: the runners on ice |
| `Assets/Sounds/Effects/kick_1.wav` | a kick lands |
| `Assets/Sounds/Effects/kick_2.wav` | a kick lands |
| `Assets/Sounds/Effects/land_1.wav` | landing from a jump |
| `Assets/Sounds/Effects/land_2.wav` | landing from a jump |
| `Assets/Sounds/Effects/land_big_1.wav` | landing after 0.8 s in the air or more |
| `Assets/Sounds/Effects/land_big_2.wav` | landing after 0.8 s in the air or more |
| `Assets/Sounds/Effects/medal_bronze.wav` | results: bronze |
| `Assets/Sounds/Effects/medal_gold.wav` | results: gold; the last one standing |
| `Assets/Sounds/Effects/medal_none.wav` | results: no medal; out |
| `Assets/Sounds/Effects/medal_silver.wav` | results: silver |
| `Assets/Sounds/Effects/menu_back.wav` | back |
| `Assets/Sounds/Effects/menu_choose.wav` | a button pressed |
| `Assets/Sounds/Effects/menu_locked.wav` | a Garage part not earned yet; Doubles without two gamepads |
| `Assets/Sounds/Effects/menu_move.wav` | the next button |
| `Assets/Sounds/Effects/place_down.wav` | a place lost |
| `Assets/Sounds/Effects/place_up.wav` | a place won |
| `Assets/Sounds/Effects/refill.wav` | snowballs full again |
| `Assets/Sounds/Effects/ride.wav` | loop: a rival's runners |
| `Assets/Sounds/Effects/rush.wav` | loop: the same, bright, with speed |
| `Assets/Sounds/Effects/tackle_1.wav` | a tackle or a steal lands |
| `Assets/Sounds/Effects/tackle_2.wav` | a tackle or a steal lands |
| `Assets/Sounds/Effects/throw_1.wav` | a snowball leaves the hand |
| `Assets/Sounds/Effects/throw_2.wav` | a snowball leaves the hand |
| `Assets/Sounds/Effects/warning.wav` | the avalanche is let loose |
| `Assets/Sounds/Effects/wind.wav` | loop: with speed |
| `Assets/Sounds/Voices/banzai_1.wav` | "Banzai!", a long jump (the player, and some rivals) |
| `Assets/Sounds/Voices/banzai_2.wav` | "Banzai!", a long jump (the other rivals) |
| `Assets/Sounds/Voices/laugh_1.wav` | a laugh, after a snowball that hit (the player, and some rivals) |
| `Assets/Sounds/Voices/laugh_2.wav` | a laugh, after a snowball that hit (the other rivals) |
| `Assets/Sounds/Voices/ouch_1.wav` | "Ouch!", kicked or hit (the player, and some rivals) |
| `Assets/Sounds/Voices/ouch_2.wav` | "Ouch!", kicked or hit (the other rivals) |
| `Assets/Sounds/Voices/whoa_1.wav` | "Whoa!", knocked off (the player, and some rivals) |
| `Assets/Sounds/Voices/whoa_2.wav` | "Whoa!", knocked off (the other rivals) |
| `Assets/Sounds/Voices/yahoo_1.wav` | "Yahoo!", a GT stolen (the player, and some rivals) |
| `Assets/Sounds/Voices/yahoo_2.wav` | "Yahoo!", a GT stolen (the other rivals) |

### Replacing a shout

The ten files in `Assets/Sounds/Voices` are stand-ins: a computed voice, not a child. Each can be replaced on its own:

1. Put the recording in the same place under the same name (WAV, mono, no silence at the start, a second or so; about as loud as the one it replaces: `Tools/sounds.py check` prints both).
2. In `Tools/sounds.py`, take its name out of `VOICES`, or `make` would write over it.
3. Change its line here: source, author, licence, date. Recordings of children need their parents' yes to a public repo.

These recordings are CC0 on the maker's own Freesound page (read 2026-12-31) and would fit. **They are not in the game**: Freesound gives the files only to people who are logged in, and keeps robots off its site. Somebody with a free account can download them by hand:

| Recording | Maker | For |
|---|---|---|
| [Voice_Child_WowCelebration](https://freesound.org/people/MrFossy/sounds/521900/) (12 s: wow, yay, yippee) | MrFossy | `banzai`, `yahoo` |
| [Whoa](https://freesound.org/people/Duv22/sounds/368286/) | Duv22 | `whoa` |
| [whooo](https://freesound.org/people/VacekH/sounds/189503/) (three boys) | VacekH | `banzai`, `yahoo` |
| [sled inuit drag across snow](https://freesound.org/people/kyles/sounds/450847/) (11 s) | kyles | `glide` |
| [sfx_snowball_hit-01](https://freesound.org/people/bajko/sounds/378057/) | bajko | `hit`, `burst` |

Also looked at: [BigSoundBank](https://bigsoundbank.com/licenses.html) (free to use, has children shouting and laughing, but asks that AI tools do not fetch its sounds: by hand only), Wikimedia Commons (nothing fitting), OpenGameArt and Kenney (their pages refused to be read).

## Music

| File | Source | Author | Licence | Date |
|---|---|---|---|---|
| `Assets/Sounds/Music/menu.ogg` | crashbang_menu, cut by `Tools/music.py` | the game's owner, with Google Flow Music (free plan) | the owner allowed it in this repo; to be cleared before the game is sold (`GAME.md`, CB-17) | 2026-12-31 |
| `Assets/Sounds/Music/day_1.ogg` | Gelato Drift, first take, cut by `Tools/music.py` | the game's owner, with Google Flow Music (free plan) | the owner allowed it in this repo; to be cleared before the game is sold (`GAME.md`, CB-17) | 2026-12-31 |
| `Assets/Sounds/Music/day_2.ogg` | Gelato Drift, second take, cut by `Tools/music.py` | the game's owner, with Google Flow Music (free plan) | the owner allowed it in this repo; to be cleared before the game is sold (`GAME.md`, CB-17) | 2026-12-31 |
| `Assets/Sounds/Music/night_1.ogg` | Neon Arcade Nights, first take, cut by `Tools/music.py` | the game's owner, with Google Flow Music (free plan) | the owner allowed it in this repo; to be cleared before the game is sold (`GAME.md`, CB-17) | 2026-12-31 |
| `Assets/Sounds/Music/night_2.ogg` | Neon Arcade Nights, second take, cut by `Tools/music.py` | the game's owner, with Google Flow Music (free plan) | the owner allowed it in this repo; to be cleared before the game is sold (`GAME.md`, CB-17) | 2026-12-31 |

## From the engine

`Assets/Sounds/Surfaces`, `Swim` and `Water` are the Skate engine's own sounds, copied into the project when it was made (each `.meta` names its source). `Assets/Data/Surfaces` silences what the engine plays under a sled on snow, ice and wood; `Sounds.kts` plays ours instead.
