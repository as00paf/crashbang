"""CB-29: writes Scenarios/nav-<menu>-stick and nav-<menu>-dpad.scenario.json: the same walk through a menu, once with the left
stick (which moves the highlight only in a modal canvas, GUI-73) and once with the D-pad. NavTest.kts logs the moves.

Usage: python3 Tools/nav_scenarios.py        then:  skate test . Scenarios/nav-title-stick.scenario.json ...
A walk: U D L R move, A confirm, B back, S Start, one every 15 frames; a dot waits 30 frames, a space nothing.
"""
import json

BUTTONS = {"A": "pad.a", "B": "pad.b", "S": "pad.start"}
STICK = {"U": "axis.left_y.neg", "D": "axis.left_y.pos", "L": "axis.left_x.neg", "R": "axis.left_x.pos"}
DPAD = {"U": "pad.dpad_up", "D": "pad.dpad_down", "L": "pad.dpad_left", "R": "pad.dpad_right"}


def chain(*names):
    return [f"{a} > {b}" for a, b in zip(names, names[1:])]


# menu -> (what it shows, scene, clients, frames after the walk, [(first frame, walk)], the moves)
WALKS = {
    "title": ("the pages of the Title and the on-screen keyboard", "Test_Board", 0, 60, [(60,
        "DDA.. A.. LRDA. DRRAS. DB.."             # Leaderboards: the next mountain, the name typed on the keyboard
        "DA.. DDDDDDA.. RRLDU B.. B.."              # Options, Controls
        "UUUA.. A.. RLDURA.. DUB.."               # Play, the tutorial's offer, skipped: the mountains
        "DDDA.. DDUB.. DA.. DRLDUUB.. DDUB..")],  # Last One Standing, Online
        chain("PlayButton", "GarageButton", "BoardButton", "NextBoardButton", "PrevBoardButton", "NextBoardButton", "NameInput")
        + ["NameInput > BoardBackButton", "BoardButton > OptionsButton", "Resume > Language", "VolumeDownButton > MusicDownButton", "MusicDownButton > EffectsDownButton", "EffectsDownButton > ControlsButton",
           "Bind_steer_left_1 > Bind_steer_left_2", "Bind_steer_left_2 > Bind_steer_left_3", "Bind_steer_left_3 > Bind_steer_left_2",
           "OptionsButton > BoardButton", "GarageButton > PlayButton",
           "PlayTutorialButton > SkipTutorialButton", "SkipTutorialButton > PlayTutorialButton", "PlayTutorialButton > TutorialBackButton",
           "TutorialBackButton > PlayTutorialButton", "BluebirdButton > BackButton", "BackButton > BluebirdButton"]
        + chain("CupButton", "TrialButton", "DoublesButton", "StandingButton", "StandingSoloButton", "StandingDuoButton", "StandingBackButton",
                "StandingDuoButton", "StandingButton", "OnlineButton", "HostButton", "CodeInput", "JoinButton", "CodeInput", "OnlineBackButton",
                "CodeInput", "HostButton", "OnlineButton", "TutorialButton", "PlayBackButton", "TutorialButton", "PlayButton")
        + [f"page {p}" for p in ("Board", "Options", "Controls", "Play", "Tutorial", "Mountains", "Standing", "Online", "Main")]
        + ["typed PlayerM"]),
    "garage": ("the Garage", "Test_Garage", 0, 60, [(40, "DDDA.. DDDDDUA. B.. DDDDDU")],         # the Parts page and back (CB-35)
        chain("PaintButton", "TrimButton", "ShapeButton", "PartsButton") + chain("SteeringButton", "SeatButton", "NoseButton", "SkisButton", "FrameButton", "GarageBackButton", "FrameButton")
        + chain("PartsButton", "KidButton", "HelmetButton", "HatButton", "GearButton", "GarageBackButton", "GearButton")),
    # The pause menu, then the results. Down past Restart is Language: the Save / Load and Camera rows are hidden.
    "race": ("the pause menu and the results of a race", "Test_Menus", 0, 60, [(60, "S. DDUU B"), (480, "RLR")],
        chain("-", "Resume", "Restart", "Language", "Restart", "Resume", "-", "RetryButton", "MenuButton", "RetryButton")),
    "lobby": ("the online lobby", "Test_Board", 1, 60, [(150, "RLDRLU")],
        chain("LobbyModeButton", "LobbyMountainButton", "LobbyModeButton", "LobbyStartButton", "LobbyLeaveButton", "LobbyStartButton", "LobbyModeButton")),
    "standings": ("the standings of an online race", "Test_Menus", 1, 60, [(700, "RL")],
        chain("OnlineLobbyButton", "OnlineLeaveButton", "OnlineLobbyButton")),
}


def timeline(parts, moves):
    out, frame = [], 0
    for first, walk in parts:
        frame = max(frame, first)
        for c in walk:
            if c == ".":
                frame += 30
            elif c != " ":
                out.append({"frame": frame, "code": {**BUTTONS, **moves}[c], "tap": True})
                frame += 15
    return out, frame


for menu, (what, scene, clients, after, parts, moves) in WALKS.items():
    for device, codes, name in (("stick", STICK, "left stick"), ("dpad", DPAD, "D-pad")):
        events, end = timeline(parts, codes)
        scenario = {"name": f"The {name} moves through {what}", "scene": scene, **({"clients": clients} if clients else {}),
                    "frames": end + after, "input": events,
                    "expect": {"noErrors": True, "pass": [f"TEST Nav: PASS {m}" for m in dict.fromkeys(moves)]}}
        with open(f"Scenarios/nav-{menu}-{device}.scenario.json", "w") as f:
            json.dump(scenario, f, indent=2)
            f.write("\n")
