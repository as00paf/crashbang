"""CrashBang! game UI as skate batch files: the race HUD and results panel, the Title menus and the Garage.

Usage: python3 Tools/ui.py <section> <out.jsonl> [scene]
  sections: hud (a race scene's whole HUD), pause (the pause menu), results_panel (CB-3 addition to an existing race HUD),
            board_fit (CB-23: the board's texts in their new places on a scene that exists),
            controls_fit (CB-20: the Look back row on a title that exists),
            modal (CB-29: the menus of a scene that exists take the left stick),
            readable (CB-22, CB-25: outline, places and one highlight on a scene that exists),
            title (CB-7: rebuilds the home menu: the Title canvas and its Options menu, and the Garage's canvas),
            net_results (CB-6: the online standings panel of a race scene),
            board_results (CB-4: the board panel beside an existing race scene's results panel; needs the mountain id)
Then:  skate batch . <out.jsonl>
"""
import json
import sys

BLUE = [0.18, 0.44, 0.85, 1.0]
GREY = [0.55, 0.59, 0.63, 1.0]
YELLOW = [1.0, 0.78, 0.17, 1.0]
WHITE = [1.0, 1.0, 1.0, 1.0]
DARK_BLUE = [0.06, 0.16, 0.38, 1.0]
INK = [0.08, 0.09, 0.11, 1.0]


def vec4(c):
    return {"x": c[0], "y": c[1], "z": c[2], "w": c[3]}


class Ui:
    def __init__(self, scene):
        self.scene = scene
        self.ops = []

    def op(self, op_name, **args):
        if not op_name.startswith(("scene.", "project.")):
            args.setdefault("scene", self.scene)
        self.ops.append({"op": op_name, "args": args})

    def element(self, kind, name, rect, parent="Canvas"):
        """Creates a UI element under parent, names it and places it (rect: anchor/pivot/x/y/width/height)."""
        self.op("entity.createUi", kind=kind, parent=parent)
        default = {"TEXT": "Text", "BUTTON": "Button", "PANEL": "Panel", "IMAGE": "Image", "TEXT_INPUT": "Text Input"}[kind]
        self.op("entity.rename", entity=f"{parent}/{default}", name=name)
        path = f"{parent}/{name}"
        self.op("entity.setUiRect", entity=path, **rect)
        return path

    def text(self, name, key, rect, size=40, color=WHITE, align=0.0, args=None, parent="Canvas"):
        path = self.element("TEXT", name, rect, parent)
        fields = {"key": key, "fontSize": size, "color": vec4(color), "alignX": align}
        if args is not None:
            fields["args"] = args
        self.op("component.set", entity=path, component="UITextComponent", fields=fields)
        return path

    def button(self, name, key, rect, parent="Canvas", focus=False, size=40):
        path = self.element("BUTTON", name, rect, parent)
        # hoverColor = normalColor (CB-22): a resting pointer must not light a second button beside the selected one.
        self.op("component.set", entity=path, component="UIButtonComponent",
                fields={"labelKey": key, "fontSize": size, "normalColor": vec4(BLUE), "focusColor": vec4(YELLOW),
                        "hoverColor": vec4(BLUE), "labelColor": vec4(WHITE)})
        if focus:
            self.op("component.set", entity=path, component="UIElementComponent", fields={"initialFocus": True})
        return path

    def label_button(self, name, key, rect, parent="Canvas", focus=False, size=40, args=None):
        """A button whose label a script can change: a blank button with a UI text on top, named <Name>Label
        (a button's own label takes no arguments and scripts cannot change it)."""
        path = self.button(name, "", rect, parent, focus, size)
        label = name[:-len("Button")] + "Label" if name.endswith("Button") else name + "Label"
        stretch = {"anchorMinX": 0, "anchorMinY": 0, "anchorMaxX": 1, "anchorMaxY": 1, "pivotX": 0.5, "pivotY": 0.5,
                   "x": 0, "y": 0, "width": 0, "height": 0}
        self.text(label, key, stretch, size=size, color=WHITE, align=0.5, args=args or [], parent=path)
        return path

    def panel(self, name, rect, tint, parent="Canvas", visible=True):
        path = self.element("PANEL", name, rect, parent)
        self.op("component.set", entity=path, component="UIImageComponent", fields={"tint": vec4(tint)})
        if not visible:
            self.op("component.set", entity=path, component="UIElementComponent", fields={"visible": False})
        return path

    def script(self, entity, path, props=None):
        self.op("component.add", entity=entity, type="ScriptComponent")
        self.op("script.setPath", entity=entity, path=path)
        if props:
            self.op("script.editProperties", entity=entity, properties=props)

    def write(self, path):
        with open(path, "w") as f:
            for o in self.ops:
                f.write(json.dumps(o) + "\n")


def corner(ax, ay, x, y, w, h):
    """Anchored to a point of the screen (0..1), pivot on the same point."""
    return {"anchorMinX": ax, "anchorMinY": ay, "anchorMaxX": ax, "anchorMaxY": ay, "pivotX": ax, "pivotY": ay,
            "x": x, "y": y, "width": w, "height": h}


# The race HUD's texts: name, string key, rect, size, colour, align, args, shown from the start (else Hud.kts shows it).
# Countdown and messages end at y 480: the rider's head is at about 560 (CB-22). The tutorial's lines fit above them.
HUD_TEXTS = (
    ("TimeText", "hud.time", corner(0, 0, 40, 30, 420, 70), 56, WHITE, 0.0, ["0:00.00"], True),
    ("GateText", "hud.gate", corner(0, 0, 40, 100, 900, 50), 36, YELLOW, 0.0, ["1", "8"], True),
    ("PositionText", "hud.position", corner(1, 0, -40, 30, 300, 80), 64, YELLOW, 1.0, ["1", "4"], True),
    ("SnowballText", "hud.snowballs", corner(1, 1, -40, -30, 420, 56), 40, WHITE, 1.0, ["3"], True),
    ("CountdownText", "hud.countdown", corner(0.5, 0, 0, 250, 1400, 160), 150, YELLOW, 0.5, ["3"], False),
    ("MessageText", "hud.missed_gate", corner(0.5, 0, 0, 410, 1500, 70), 52, WHITE, 0.5, None, False),
    ("RolesText", "hud.roles", corner(0.5, 0, 0, 30, 1000, 50), 34, YELLOW, 0.5, None, False))   # doubles: who does what
OUTLINE = 0.08      # the outline's width for each unit of font size; the engine stops at about 0.1
TUTORIAL_TEXTS = (          # Bunny Hill: the lesson prompt (under the roles line) and the lesson count (Tutorial.kts)
    ("TutorialText", "tut.steer", corner(0.5, 0, 0, 160, 1500, 120), 44, WHITE, 0.5, None, False),
    ("StepText", "tut.step", corner(0.5, 0, 0, 110, 600, 50), 32, YELLOW, 0.5, ["1", "8"], False))


def hud_text(u, name, key, rect, size, color, align, args, shown):
    path = u.text(name, key, rect, size=size, color=color, align=align, args=args)
    if not shown:
        u.op("component.set", entity=path, component="UIElementComponent", fields={"visible": False})
    outline(u, name, size)


def outline(u, name, size, canvas="Canvas"):
    """A dark edge round the letters (CB-22: white and yellow on snow), drawn by the engine (CB-25)."""
    u.op("component.set", entity=f"{canvas}/{name}", component="UITextComponent",
         fields={"outlineColor": vec4(INK), "outlineWidth": round(size * OUTLINE, 1)})


def modal(u, canvas="Canvas"):
    """CB-29: the left stick moves the highlight only in a modal canvas (GUI-73). Every menu's canvas is one; a race's HUD never."""
    u.op("component.set", entity=canvas, component="UICanvasComponent", fields={"modal": True})


RESULTS = "ResultsCanvas"


def results_canvas(u, name=RESULTS):
    """CB-29: what a race ends with (the results, the online standings) on a modal canvas of its own, above the HUD, hidden until
    Hud.kts or NetRace.kts shows it."""
    u.op("entity.create", name=name)
    u.op("component.add", entity=name, type="UICanvasComponent")
    u.op("component.set", entity=name, component="UICanvasComponent",
         fields={"modal": True, "visible": False, "sortOrder": 10, "screenMatch": "EXPAND"})


def modal_fit(u):
    """CB-29, on a scene made before it."""
    with open(f"Scenes/{u.scene}.scene") as f:
        roots = {e["name"]: e for e in json.load(f)["children"]}
    if RESULTS in roots or "Canvas" not in roots:
        return
    panels = [c["name"] for c in roots["Canvas"]["children"]]
    if "ResultsPanel" not in panels:                    # Title, Garage and their copies: the whole canvas is a menu
        modal(u)
        return
    results_canvas(u)
    for name in ("ResultsPanel", "OnlineResults"):
        if name in panels:
            u.op("entity.reparent", entity=f"Canvas/{name}", parent=RESULTS, keepLocal=True)


def hud(u):
    u.op("entity.createUi", kind="CANVAS")
    for row in HUD_TEXTS:
        hud_text(u, *row)
    u.script("Canvas", "Assets/Scripts/Hud.kts")
    results_panel(u)
    pause(u)


def readable(u):
    """On a scene made before CB-22 or CB-25: the outline (without the dark copies it once was) and the places of the HUD texts,
    one highlight on the buttons."""
    with open(f"Scenes/{u.scene}.scene") as f:
        roots = json.load(f)["children"]

    def walk(nodes, parent=""):
        for n in nodes:
            path = f"{parent}/{n['name']}" if parent else n["name"]
            yield path, n
            yield from walk(n.get("children", []), path)
    found = dict(walk(roots))
    for path, n in found.items():
        for c in n["components"]:
            if c["type"].endswith(".UIButtonComponent") and c["hoverColor"] != c["normalColor"]:
                u.op("component.set", entity=path, component="UIButtonComponent", fields={"hoverColor": c["normalColor"]})
    if "Canvas/TimeText" not in found:
        return
    for row in HUD_TEXTS + TUTORIAL_TEXTS:
        name, rect, size = row[0], row[2], row[3]
        if f"Canvas/{name}" in found:
            u.op("entity.setUiRect", entity=f"Canvas/{name}", **rect)
            outline(u, name, size)
        for i in range(1, 5):
            if f"Canvas/{name}Edge{i}" in found:
                u.op("entity.delete", entity=f"Canvas/{name}Edge{i}")


def pause(u):
    """CB-3: the engine's pause menu (GUI-44: the game adds its own), plus a Title screen button before Quit
    (Hud.kts handles it)."""
    u.op("entity.createUi", kind="PAUSE_MENU")
    u.op("entity.createUi", kind="BUTTON", parent="PauseMenu/Panel")
    u.op("entity.rename", entity="PauseMenu/Panel/Button", name="PauseTitleButton")
    path = "PauseMenu/Panel/PauseTitleButton"
    u.op("component.set", entity=path, component="UIButtonComponent",
         fields={"labelKey": "menu.to_title", "fontSize": 44.0})
    u.op("entity.setUiRect", entity=path, anchorMinX=0, anchorMinY=0, anchorMaxX=0, anchorMaxY=0, pivotX=0,
         pivotY=0, width=100, height=80)
    for n in ("Quit", "VolumeLabel", "Volume"):      # move them after the new button (the panel is a column)
        u.op("entity.reparent", entity=f"PauseMenu/Panel/{n}", parent="PauseMenu", keepLocal=True)
        u.op("entity.reparent", entity=f"PauseMenu/{n}", parent="PauseMenu/Panel", keepLocal=True)
    # CB-5: the engine adds Frame rate and Display rows at run time; the stock 760 px panel then cuts off Volume.
    u.op("component.set", entity="PauseMenu/Panel", component="UIElementComponent", fields={"height": 860.0})


def tutorial(u):
    for row in TUTORIAL_TEXTS:
        hud_text(u, *row)


def results_panel(u):
    """The results panel of a race scene, hidden until Hud.kts shows it after the finish (CB-3, GUI-43)."""
    results_canvas(u)
    p = u.panel("ResultsPanel", corner(0.5, 0.5, 0, 0, 1000, 820), [0.18, 0.44, 0.85, 0.92], parent=RESULTS, visible=False)
    u.text("ResultsTitle", "results.title", corner(0.5, 0, 0, 40, 900, 120), size=96, color=YELLOW, align=0.5,
           parent=p)
    u.text("ResultTime", "results.time", corner(0.5, 0, 0, 190, 900, 70), size=56, align=0.5, args=["-"], parent=p)
    u.text("ResultPosition", "results.position", corner(0.5, 0, 0, 270, 900, 60), size=44, align=0.5,
           args=["-", "-"], parent=p)
    u.text("ResultPenalties", "results.penalties", corner(0.5, 0, 0, 340, 900, 60), size=40, align=0.5,
           args=["0", "0"], parent=p)
    u.text("ResultMedal", "results.medal_none", corner(0.5, 0, 0, 420, 900, 80), size=64, color=YELLOW, align=0.5,
           parent=p)
    u.text("ResultUnlock", "results.unlocked", corner(0.5, 0, 0, 510, 900, 60), size=40, color=WHITE, align=0.5,
           args=["-"], parent=p)
    u.button("RetryButton", "results.retry", corner(0.5, 1, -220, -50, 400, 90), parent=p, focus=True)
    u.button("MenuButton", "results.title_menu", corner(0.5, 1, 220, -50, 400, 90), parent=p)


MOUNTAINS = [("bluebird", "Bluebird"), ("greyrock", "Greyrock"), ("yellowpine", "Yellowpine"),
             ("frostbite", "Frostbite"), ("crashbang", "CrashBang")]     # (id, scene: buttons are <Scene>Button)


def column(u, panel, rows, step=104, top=0, height=90, focus=0):
    """A column of buttons in a panel; rows is ((name, key), ...)."""
    for i, (name, key) in enumerate(rows):
        u.button(name, key, corner(0, 0, 0, top + i * step, 560, height), parent=panel, focus=(i == focus))


def title(u):
    """The home menu (CB-7, Title.kts): one panel per page on the left (Main, Play) or in the middle (the others), the
    engine's pause menu as the Options page. Replaces the canvas and the pause menu the scene has."""
    with open(f"Scenes/{u.scene}.scene") as f:
        roots = [e["name"] for e in json.load(f)["children"]]
    for name in ("Canvas", "PauseMenu"):
        if name in roots:
            u.op("entity.delete", entity=name)
    navy = [0.06, 0.16, 0.38, 0.92]
    clear = [0.06, 0.16, 0.38, 0.0]
    u.op("entity.createUi", kind="CANVAS")
    modal(u)
    u.text("TitleText", "menu.title", corner(0, 0, 100, 60, 1100, 190), size=150, color=YELLOW)
    u.text("StarsText", "menu.stars", corner(1, 0, -40, 30, 400, 60), size=40, color=YELLOW, align=1.0, args=["0"])
    m = u.panel("MainPanel", corner(0, 0.5, 100, 110, 560, 510), clear)
    column(u, m, (("PlayButton", "menu.play"), ("GarageButton", "menu.garage"), ("BoardButton", "menu.leaderboards"),
                  ("OptionsButton", "menu.options"), ("QuitButton", "menu.quit")))
    m = u.panel("PlayPanel", corner(0, 0.5, 100, 130, 560, 722), clear, visible=False)
    column(u, m, (("CupButton", "menu.cup"), ("TrialButton", "menu.trial"), ("DoublesButton", "menu.doubles"),
                  ("StandingButton", "menu.standing"), ("OnlineButton", "menu.online"), ("TutorialButton", "menu.tutorial"),
                  ("PlayBackButton", "menu.back")))
    mp = u.panel("MountainPanel", corner(0.5, 0.5, 0, 0, 1100, 820), navy, visible=False)
    u.text("MountainTitle", "menu.cup", corner(0.5, 0, 0, 20, 1000, 70), size=52, color=YELLOW, align=0.5, parent=mp)
    for i, (mountain, scene) in enumerate(MOUNTAINS):
        u.label_button(scene + "Button", f"menu.mountain_{mountain}", corner(0.5, 0, 0, 100 + i * 92, 960, 80),
                       parent=mp, focus=(i == 0), size=34, args=["", "", ""])
    u.text("LockText", "menu.locked", corner(0.5, 0, 0, 570, 1060, 50), size=30, align=0.5, args=["-", "-"], parent=mp)
    u.button("BackButton", "menu.back", corner(0.5, 1, 0, -30, 400, 90), parent=mp)
    tp = u.panel("TutorialPanel", corner(0.5, 0.5, 0, 0, 1100, 500), navy, visible=False)
    u.text("TutorialOffer", "menu.tutorial_offer", corner(0.5, 0, 0, 40, 1040, 60), size=44, color=YELLOW, align=0.5,
           parent=tp)
    u.text("TutorialOffer2", "menu.tutorial_offer2", corner(0.5, 0, 0, 115, 1040, 60), size=34, align=0.5, parent=tp)
    u.button("PlayTutorialButton", "menu.play_tutorial", corner(0.5, 0, -260, 220, 480, 90), parent=tp, focus=True)
    u.button("SkipTutorialButton", "menu.skip_tutorial", corner(0.5, 0, 260, 220, 480, 90), parent=tp)
    u.button("TutorialBackButton", "menu.back", corner(0.5, 1, 0, -40, 400, 90), parent=tp)
    sp = u.panel("StandingPanel", corner(0.5, 0.5, 0, 0, 1100, 560), navy, visible=False)
    u.text("StandingPageTitle", "menu.standing", corner(0.5, 0, 0, 30, 1040, 70), size=52, color=YELLOW, align=0.5, parent=sp)
    u.text("StandingHint", "menu.standing_hint", corner(0.5, 0, 0, 115, 1060, 50), size=30, align=0.5, parent=sp)
    u.button("StandingSoloButton", "menu.standing_solo", corner(0.5, 0, 0, 200, 760, 90), parent=sp, focus=True)
    u.button("StandingDuoButton", "menu.standing_duo", corner(0.5, 0, 0, 305, 760, 90), parent=sp)
    u.button("StandingBackButton", "menu.back", corner(0.5, 1, 0, -30, 400, 90), parent=sp)
    controls_page(u, navy)
    online_pages(u, navy)
    u.text("MessageText", "menu.need_pads", corner(0.5, 1, 0, -30, 1700, 50), size=34, color=INK, align=0.5, args=["0"])
    u.op("component.set", entity="Canvas/MessageText", component="UIElementComponent", fields={"visible": False})
    board_page(u)
    u.script("Canvas", "Assets/Scripts/Title.kts")
    options_page(u)
    garage(u, roots)


def online_pages(u, tint):
    """CB-6: Online (host, or join with a code or an address) and the lobby; Online.kts drives both."""
    p = u.panel("OnlinePanel", corner(0.5, 0.5, 0, 0, 1200, 760), tint, visible=False)
    u.text("OnlineTitle", "online.title", corner(0.5, 0, 0, 24, 1100, 70), size=52, color=YELLOW, align=0.5, parent=p)
    u.button("HostButton", "online.host", corner(0.5, 0, 0, 120, 560, 90), parent=p, focus=True)
    u.text("OnlineHostHint", "online.host_hint", corner(0.5, 0, 0, 220, 1140, 40), size=26, align=0.5, parent=p)
    u.text("CodeLabel", "online.code", corner(0.5, 0, 0, 300, 1100, 50), size=36, align=0.5, parent=p)
    u.element("TEXT_INPUT", "CodeInput", corner(0.5, 0, -150, 360, 480, 80), parent=p)
    u.op("component.set", entity=f"{p}/CodeInput", component="UITextInputComponent",
         fields={"maxLength": 45, "fontSize": 40, "placeholderKey": "online.code_hint"})
    u.button("JoinButton", "online.join", corner(0.5, 0, 250, 360, 280, 80), parent=p)
    # One line (the engine draws no line breaks): the longest French message fits at this size.
    u.text("OnlineMessage", "online.joining", corner(0.5, 0, 0, 500, 1140, 60), size=28, color=YELLOW, align=0.5, parent=p)
    u.op("component.set", entity=f"{p}/OnlineMessage", component="UIElementComponent", fields={"visible": False})
    u.button("OnlineBackButton", "menu.back", corner(0.5, 1, 0, -30, 400, 90), parent=p)

    p = u.panel("LobbyPanel", corner(0.5, 0.5, 0, 0, 1300, 900), tint, visible=False)
    u.text("LobbyCode", "lobby.code", corner(0.5, 0, 0, 20, 1240, 80), size=56, color=YELLOW, align=0.5, args=["-"], parent=p)
    u.button("LobbyModeButton", "lobby.mode_trial", corner(0.5, 0, -315, 120, 610, 80), parent=p, focus=True, size=34)
    u.button("LobbyMountainButton", "lobby.mountain", corner(0.5, 0, 315, 120, 610, 80), parent=p, size=34)
    u.button("LobbySeatButton", "lobby.seat", corner(0.5, 0, 315, 120, 610, 80), parent=p, size=34)       # duos
    u.op("component.set", entity=f"{p}/LobbySeatButton", component="UIElementComponent", fields={"visible": False})
    for i in range(16):
        u.text(f"LobbyPlayer{i + 1}", "lobby.player", corner(0, 0, 50 + (i // 8) * 620, 230 + (i % 8) * 54, 590, 48),
               size=32, args=["-", "0"], parent=p)
    u.text("LobbyStatus", "lobby.players", corner(0.5, 1, 0, -150, 1240, 50), size=32, color=YELLOW, align=0.5, args=["1"],
           parent=p)
    u.button("LobbyStartButton", "lobby.start", corner(0.5, 1, -315, -36, 610, 90), parent=p)
    u.button("LobbyLeaveButton", "lobby.leave", corner(0.5, 1, 315, -36, 610, 90), parent=p)
    u.script("Canvas/OnlinePanel", "Assets/Scripts/Online.kts")


# The rows of the Controls page and how many keys and gamepad buttons each has (Assets/Data/input.actions.json). Steering takes
# one whole stick for both directions: one button beside the two rows.
CONTROLS = (("steer_left", 2, 1), ("steer_right", 2, 0), ("tuck", 2, 1), ("brake", 2, 1), ("jump", 1, 1), ("throw", 2, 2),
            ("kick", 1, 1), ("tackle", 1, 1), ("look_back", 1, 1), ("reset", 1, 1))


CONTROL_X = (520, 780, 1060, 1320)


def control_rects(i, name, keys, pads):
    """The places of row i: 0 its text, 1 to 4 its buttons."""
    y = 100 + i * 63
    rects = {0: corner(0, 0, 40, y + 1, 470, 54)}
    for column in [*range(1, keys + 1), *range(3, 3 + pads)]:
        tall = 119 if name == "steer_left" and column == 3 else 56
        rects[column] = corner(0, 0, CONTROL_X[column - 1], y, 250, tall)
    return rects


def controls_fit(u):
    """CB-20, on a scene made before it: the row of cb.look_back, and the others closer together."""
    p = "Canvas/ControlsPanel"
    for i, (name, keys, pads) in enumerate(CONTROLS):
        rects = control_rects(i, name, keys, pads)
        if name == "look_back":
            u.text(f"Control_{name}", f"controls.{name}", rects.pop(0), size=32, parent=p)
            for column, rect in rects.items():
                u.button(f"Bind_{name}_{column}", "controls.waiting", rect, parent=p, size=26)
            continue
        for column, rect in rects.items():
            u.op("entity.setUiRect", entity=f"{p}/Bind_{name}_{column}" if column else f"{p}/Control_{name}", **rect)


def controls_page(u, tint):
    """CB-18: a button per binding, which Controls.kts names and changes: Bind_<row>_<column> (1, 2: keys; 3, 4: gamepad)."""
    p = u.panel("ControlsPanel", corner(0.5, 0.5, 0, 0, 1600, 1000), tint, visible=False)
    x = CONTROL_X
    u.text("ControlsTitle", "controls.title", corner(0, 0, 40, 24, 460, 70), size=52, color=YELLOW, parent=p)
    u.text("ControlsKeys", "controls.keys", corner(0, 0, x[0], 40, 510, 48), size=32, color=YELLOW, align=0.5, parent=p)
    u.text("ControlsPads", "controls.pads", corner(0, 0, x[2], 40, 510, 48), size=32, color=YELLOW, align=0.5, parent=p)
    for i, (name, keys, pads) in enumerate(CONTROLS):
        rects = control_rects(i, name, keys, pads)
        u.text(f"Control_{name}", f"controls.{name}", rects.pop(0), size=32, parent=p)
        for column, rect in rects.items():
            u.button(f"Bind_{name}_{column}", "controls.waiting", rect, parent=p, focus=(i == 0 and column == 1), size=26)
    u.text("ControlsPause", "controls.pause", corner(0.5, 0, 0, 746, 1500, 40), size=28, align=0.5, parent=p)
    u.text("ControlsMessage", "controls.done", corner(0.5, 0, 0, 800, 1540, 48), size=32, color=YELLOW, align=0.5,
           args=["-", "-", "-"], parent=p)
    u.op("component.set", entity=f"{p}/ControlsMessage", component="UIElementComponent", fields={"visible": False})
    u.button("ControlsResetButton", "controls.reset_all", corner(0.5, 1, -260, -30, 480, 90), parent=p)
    u.button("ControlsBackButton", "menu.back", corner(0.5, 1, 260, -30, 480, 90), parent=p)
    u.script(p, "Assets/Scripts/Controls.kts")


# The look of the rows the engine adds to its pause menu (Frame rate, Display): our rows in that menu match it.
ENGINE_BUTTON = {"normalColor": vec4([0.2, 0.2, 0.25, 0.9]), "hoverColor": vec4([0.2, 0.2, 0.25, 0.9]),
                 "focusColor": vec4([1.0, 0.8, 0.2, 1.0]), "fontSize": 44.0}


def options_page(u):
    """The engine's pause menu as the Options page: Back (its Resume row), Language, Frame rate and Display (the engine
    adds these two), then this game's three volume rows and Controls. Off until Title.kts opens it, so Esc does not."""
    p = "PauseMenu/Panel"
    u.op("entity.createUi", kind="PAUSE_MENU")
    for name in ("Restart", "SaveLoad", "Quit", "VolumeLabel", "Volume"):
        u.op("entity.delete", entity=f"{p}/{name}")
    u.op("component.set", entity=f"{p}/Title", component="UITextComponent",
         fields={"key": "menu.options", "color": vec4(YELLOW)})
    u.op("component.set", entity=f"{p}/Resume", component="UIButtonComponent", fields={"labelKey": "menu.back"})
    for name in ("Volume", "Music", "Effects"):           # all sound, then the two parts of it (CB-17)
        row = u.panel(f"{name}Row", corner(0, 0, 0, 0, 100, 80), [0.0, 0.0, 0.0, 0.0], parent=p)
        u.button(f"{name}DownButton", "options.less", corner(0, 0.5, 0, 0, 110, 80), parent=row, size=52)
        u.text(f"{name}Text", f"options.{name.lower()}", corner(0.5, 0.5, 0, 0, 380, 60), size=40, align=0.5, args=["100"], parent=row)
        u.button(f"{name}UpButton", "options.more", corner(1, 0.5, 0, 0, 110, 80), parent=row, size=52)
    u.button("ControlsButton", "options.controls", corner(0, 0, 0, 0, 100, 80), parent=p)
    u.op("component.set", entity=p, component="UIElementComponent", fields={"width": 700.0, "height": 950.0})
    for name in [f"{n}Row/{n}{way}Button" for n in ("Volume", "Music", "Effects") for way in ("Down", "Up")] + ["ControlsButton"]:
        u.op("component.set", entity=f"{p}/{name}", component="UIButtonComponent", fields=ENGINE_BUTTON)
    u.op("entity.setEnabled", entity="PauseMenu", enabled=False)


def board_texts(width, top, row_h, row_size, row_x, note_size, status_y, status_h):
    """The texts Leaderboard.kts fills: source (Online / Local, two lines), 10 rows, an empty line and a status line
    (two lines beside the results). Long text does not wrap: the strings break it with \\n (CB-23)."""
    rows = [(f"BoardRow{i}", "board.row", corner(0, 0, row_x, top + 74 + (i - 1) * row_h, width - 10, row_h - 4), row_size,
             WHITE, 0.0, [str(i), "-", "-"]) for i in range(1, 11)]
    return [("BoardSource", "board.loading", corner(0.5, 0, 0, top, width, 72), note_size, WHITE, 0.5, None), *rows,
            ("BoardEmpty", "board.empty", corner(0.5, 0, 0, top + 84, width, 80), row_size, WHITE, 0.5, None),
            ("BoardStatus", "board.sending", corner(0.5, 1, 0, status_y, width, status_h), note_size, YELLOW, 0.5, None)]


TITLES = ("Title", "Test_Board", "Test_NetLobby", "Test_Looks")          # the scenes with the home menu
BOARD_TITLE = board_texts(900, 142, 48, 34, 40, 30, -128, 44)
BOARD_TITLE_PANEL = corner(0.5, 0.5, 0, 0, 1000, 940)
NAME_RECTS = {"NameLabel": corner(0, 1, 40, -190, 330, 56), "NameInput": corner(0, 1, 380, -190, 420, 56)}
BOARD_RACE = board_texts(500, 126, 50, 30, 30, 28, -30, 84)


def board_fit(u):
    """CB-23, on a scene made before it: the new places of the board's texts."""
    title_page = u.scene in TITLES
    for name, _, rect, *_ in (BOARD_TITLE if title_page else BOARD_RACE):
        u.op("entity.setUiRect", entity=f"Canvas/BoardPanel/{name}", **rect)
    if title_page:
        u.op("entity.setUiRect", entity="Canvas/BoardPanel", **BOARD_TITLE_PANEL)
        for name, rect in NAME_RECTS.items():
            u.op("entity.setUiRect", entity=f"Canvas/BoardPanel/{name}", **rect)


def board_page(u):
    """CB-4: the leaderboards page: the mountain, Online / Local, the top 10, previous / next mountain, the player's
    name and Back."""
    p = u.panel("BoardPanel", BOARD_TITLE_PANEL, [0.06, 0.16, 0.38, 0.92], visible=False)
    u.text("BoardTitle", "board.title", corner(0.5, 0, 0, 14, 900, 50), size=40, color=YELLOW, align=0.5, parent=p)
    u.label_button("PrevBoardButton", "board.prev", corner(0, 0, 30, 70, 120, 70), parent=p, size=40)
    u.text("BoardMountain", "board.mountain", corner(0.5, 0, 0, 80, 640, 60), size=48, align=0.5, args=["-"],
           parent=p)
    u.label_button("NextBoardButton", "board.next", corner(1, 0, -30, 70, 120, 70), parent=p, size=40)
    for name, key, rect, size, color, align, args in BOARD_TITLE:
        u.text(name, key, rect, size=size, color=color, align=align, args=args, parent=p)
    u.text("NameLabel", "board.name", NAME_RECTS["NameLabel"], size=32, align=0.0, parent=p)
    u.element("TEXT_INPUT", "NameInput", NAME_RECTS["NameInput"], parent=p)
    u.op("component.set", entity=f"{p}/NameInput", component="UITextInputComponent",
         fields={"maxLength": 16, "fontSize": 34, "placeholderKey": "board.name_hint"})
    u.button("BoardBackButton", "menu.back", corner(0.5, 1, 0, -30, 400, 84), parent=p)
    u.script(p, "Assets/Scripts/Leaderboard.kts")


def board_results(u, mountain):
    """CB-4: the results panel moves left and a board panel (hidden until the results show) sits on its right."""
    u.op("entity.setUiRect", entity=f"{RESULTS}/ResultsPanel", **corner(0.5, 0.5, -280, 0, 1000, 820))
    p = u.panel("BoardPanel", corner(0.5, 0.5, 500, 0, 540, 820), [0.06, 0.16, 0.38, 0.92], visible=False)
    u.text("BoardTitle", "board.title", corner(0.5, 0, 0, 20, 500, 50), size=40, color=YELLOW, align=0.5, parent=p)
    u.text("BoardMountain", "board.mountain", corner(0.5, 0, 0, 74, 500, 50), size=36, align=0.5, args=["-"],
           parent=p)
    for name, key, rect, size, color, align, args in BOARD_RACE:
        u.text(name, key, rect, size=size, color=color, align=align, args=args, parent=p)
    u.script(p, "Assets/Scripts/Leaderboard.kts", {"mountain": mountain})


def net_results(u):
    """CB-6: the standings of an online race, in place of the results panel (NetRace.kts), hidden until the finish."""
    x = 0 if u.scene.endswith("Standing") else -280       # beside the leaderboard, where the scene has one
    p = u.panel("OnlineResults", corner(0.5, 0.5, x, 0, 1000, 820), [0.18, 0.44, 0.85, 0.92], parent=RESULTS, visible=False)
    u.text("StandingTitle", "online.standings", corner(0.5, 0, 0, 24, 940, 80), size=60, color=YELLOW, align=0.5, parent=p)
    for i in range(1, 17):
        u.text(f"StandingRow{i}", "online.standing_row", corner(0, 0, 50, 116 + (i - 1) * 33, 900, 32), size=28,
               args=[str(i), "-", "-"], parent=p)
    u.text("StandingStatus", "online.still_riding", corner(0.5, 1, 0, -128, 940, 36), size=26, color=YELLOW, align=0.5,
           parent=p)
    u.button("OnlineLobbyButton", "online.to_lobby", corner(0.5, 1, -235, -26, 450, 88), parent=p, size=36)
    u.button("OnlineLeaveButton", "lobby.leave", corner(0.5, 1, 235, -26, 450, 88), parent=p, size=36)


GARAGE = "GarageCanvas"


def garage(u, roots):
    """The Garage canvas: one button per look (each press picks the next option), the stars and Back (CB-3). The Parts page (CB-35) takes the place of the looks and
    has the same Back below it. A page of the Title scene since CB-17, on a canvas of its own that Title.kts shows."""
    if GARAGE in roots:
        u.op("entity.delete", entity=GARAGE)
    results_canvas(u, GARAGE)
    u.text("GarageTitle", "garage.title", corner(0, 0, 60, 40, 800, 100), size=84, color=YELLOW, parent=GARAGE)
    u.text("GarageStars", "menu.stars", corner(1, 0, -40, 30, 400, 60), size=40, color=YELLOW, align=1.0, args=["0"], parent=GARAGE)
    place, tint = corner(0, 0.5, 60, -8, 760, 760), [0.06, 0.16, 0.38, 0.8]
    p = u.panel("LooksPanel", place, tint, parent=GARAGE)
    y = 12
    for group, names in (("GtText", ("Paint", "Trim", "Shape", "Parts")), ("RiderText", ("Kid", "Helmet", "Hat", "Gear"))):
        u.text(group, f"garage.{group[:-4].lower()}", corner(0.5, 0, 0, y, 680, 44), size=32, color=YELLOW, parent=p)
        y += 46
        for name in names:
            rect = corner(0.5, 0, 0, y, 680, 70)
            if name == "Parts":                      # no value to show
                u.button("PartsButton", "garage.parts", rect, parent=p, size=34)
            else:
                u.label_button(f"{name}Button", f"garage.{name.lower()}", rect, parent=p, focus=(name == "Paint"), size=34, args=["-"])
            y += 77
        y += 4
    p = u.panel("PartsPanel", place, tint, parent=GARAGE, visible=False)
    u.text("PartsText", "garage.parts_title", corner(0.5, 0, 0, 14, 680, 44), size=32, color=YELLOW, parent=p)
    for i, name in enumerate(("Steering", "Seat", "Nose", "Skis", "Frame")):
        u.label_button(f"{name}Button", f"garage.{name.lower()}", corner(0.5, 0, 0, 70 + i * 96, 680, 84), parent=p, focus=(i == 0), size=36, args=["-"])
    u.text("GarageLockText", "garage.locked", corner(0, 0.5, 70, 348, 740, 36), size=26, color=WHITE, align=0.5,
           args=["-", "-"], parent=GARAGE)
    u.op("component.set", entity=f"{GARAGE}/GarageLockText", component="UIElementComponent",
         fields={"visible": False})
    u.button("GarageBackButton", "menu.back", corner(0, 1, 60, -60, 400, 90), parent=GARAGE)
    u.text("HintText", "garage.hint", corner(0.5, 1, 200, -70, 1200, 50), size=28, color=WHITE, align=0.5, parent=GARAGE)
    for name, size in (("GarageTitle", 84), ("GarageStars", 40), ("HintText", 28)):       # on the snow when the camera comes close
        outline(u, name, size, GARAGE)
    u.script(GARAGE, "Assets/Scripts/Garage.kts")


if __name__ == "__main__":
    section, out = sys.argv[1], sys.argv[2]
    default = {"tutorial": "BunnyHill", "pause": "Bluebird", "hud": "Bluebird", "results_panel": "Bluebird", "title": "Title", "controls_fit": "Title"}.get(section)
    if section == "board_results":
        scene, mountain = sys.argv[3], sys.argv[4]
        u = Ui(scene)
        board_results(u, mountain)
        u.write(out)
        print(f"{len(u.ops)} operations for {scene}")
        sys.exit(0)
    scene = sys.argv[3] if len(sys.argv) > 3 else default
    u = Ui(scene)
    {"tutorial": tutorial, "pause": pause, "hud": hud, "results_panel": results_panel, "modal": modal_fit, "readable": readable, "board_fit": board_fit, "controls_fit": controls_fit, "title": title, "net_results": net_results}[section](u)
    u.write(out)
    print(f"{len(u.ops)} operations for {scene}")
