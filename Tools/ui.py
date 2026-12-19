"""CrashBang! game UI as skate batch files: the race HUD and results panel, the Title menus and the Garage.

Usage: python3 Tools/ui.py <section> <out.jsonl> [scene]
  sections: hud (a race scene's whole HUD), pause (the pause menu), results_panel and roles (CB-3 additions to an existing race HUD),
            title (rebuilds the Title canvas), garage (the Garage canvas),
            standing_title (CB-3: the Last One Standing button on an existing Title canvas),
            board_title (CB-4: Leaderboards button and board panel on an existing Title canvas),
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
        self.op("component.set", entity=path, component="UIButtonComponent",
                fields={"labelKey": key, "fontSize": size, "normalColor": vec4(BLUE), "focusColor": vec4(YELLOW),
                        "hoverColor": vec4([0.3, 0.55, 0.95, 1.0]), "labelColor": vec4(WHITE)})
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


def hud(u):
    u.op("entity.createUi", kind="CANVAS")
    u.text("TimeText", "hud.time", corner(0, 0, 40, 30, 420, 70), size=56, color=WHITE, args=["0:00.00"])
    u.text("GateText", "hud.gate", corner(0, 0, 40, 100, 420, 50), size=36, color=YELLOW, args=["1", "8"])
    u.text("PositionText", "hud.position", corner(1, 0, -40, 30, 300, 80), size=64, color=YELLOW, align=1.0,
           args=["1", "4"])
    u.text("SnowballText", "hud.snowballs", corner(1, 1, -40, -30, 420, 56), size=40, color=WHITE, align=1.0,
           args=["3"])
    u.text("CountdownText", "hud.countdown", corner(0.5, 0.4, 0, 0, 900, 200), size=150, color=YELLOW, align=0.5,
           args=["3"])
    u.text("MessageText", "hud.missed_gate", corner(0.5, 0.62, 0, 0, 1200, 80), size=52, color=WHITE, align=0.5)
    for name in ("CountdownText", "MessageText"):     # shown by Hud.kts when needed
        u.op("component.set", entity=f"Canvas/{name}", component="UIElementComponent", fields={"visible": False})
    u.script("Canvas", "Assets/Scripts/Hud.kts")
    roles(u)
    results_panel(u)
    pause(u)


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
        u.op("entity.reparent", entity=f"PauseMenu/Panel/{n}", parent="PauseMenu")
        u.op("entity.reparent", entity=f"PauseMenu/{n}", parent="PauseMenu/Panel")
    # CB-5: the engine adds Frame rate and Display rows at run time; the stock 760 px panel then cuts off Volume.
    u.op("component.set", entity="PauseMenu/Panel", component="UIElementComponent", fields={"height": 860.0})


def tutorial(u):
    """Bunny Hill: the lesson prompt (top centre, under the roles line) and the lesson count (Tutorial.kts)."""
    for name, key, rect, size in (
            ("TutorialText", "tut.steer", corner(0.5, 0, 0, 160, 1500, 120), 44),
            ("StepText", "tut.step", corner(0.5, 0, 0, 110, 600, 50), 32)):
        path = u.text(name, key, rect, size=size, color=YELLOW if name == "StepText" else WHITE, align=0.5,
                      args=["1", "8"] if name == "StepText" else None)
        u.op("component.set", entity=path, component="UIElementComponent", fields={"visible": False})


def roles(u):
    """Doubles: who does what, top centre (Hud.kts shows it in doubles only)."""
    path = u.text("RolesText", "hud.roles", corner(0.5, 0, 0, 30, 1000, 50), size=34, color=YELLOW, align=0.5)
    u.op("component.set", entity=path, component="UIElementComponent", fields={"visible": False})


def results_panel(u):
    """The results panel of a race scene, hidden until Hud.kts shows it after the finish (CB-3, GUI-43)."""
    p = u.panel("ResultsPanel", corner(0.5, 0.5, 0, 0, 1000, 820), [0.18, 0.44, 0.85, 0.92], visible=False)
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


def title(u):
    """The Title canvas (CB-3): main menu, the mountain list (Mountain Cup, Time Trial or Doubles), the tutorial offer
    and a message line."""
    u.op("entity.delete", entity="Canvas")
    u.op("entity.createUi", kind="CANVAS")
    u.text("TitleText", "menu.title", corner(0.5, 0.15, 0, 0, 1400, 180), size=160, color=YELLOW, align=0.5)
    u.text("StarsText", "menu.stars", corner(1, 0, -40, 30, 400, 60), size=40, color=YELLOW, align=1.0, args=["0"])
    m = u.panel("MainPanel", corner(0.5, 0.62, 0, 0, 600, 640), [0.06, 0.16, 0.38, 0.0])
    for i, (name, key) in enumerate((("CupButton", "menu.cup"), ("TrialButton", "menu.trial"),
                                     ("DoublesButton", "menu.doubles"), ("TutorialButton", "menu.tutorial"),
                                     ("GarageButton", "menu.garage"), ("QuitButton", "menu.quit"))):
        u.button(name, key, corner(0.5, 0, 0, 10 + i * 105, 520, 90), parent=m, focus=(i == 0))
    mp = u.panel("MountainPanel", corner(0.5, 0.58, 0, 0, 1000, 820), [0.06, 0.16, 0.38, 0.85], visible=False)
    u.text("MountainTitle", "menu.cup", corner(0.5, 0, 0, 20, 900, 70), size=52, color=YELLOW, align=0.5, parent=mp)
    for i, (mountain, scene) in enumerate(MOUNTAINS):
        name = scene + "Button"
        u.label_button(name, f"menu.mountain_{mountain}", corner(0.5, 0, 0, 100 + i * 92, 820, 80), parent=mp,
                       focus=(i == 0), size=34, args=[""])
    u.text("LockText", "menu.locked", corner(0.5, 0, 0, 570, 900, 50), size=30, color=WHITE, align=0.5,
           args=["-", "-"], parent=mp)
    u.button("BackButton", "menu.back", corner(0.5, 1, 0, -30, 400, 90), parent=mp)
    tp = u.panel("TutorialPanel", corner(0.5, 0.6, 0, 0, 1100, 400), [0.06, 0.16, 0.38, 0.92], visible=False)
    u.text("TutorialOffer", "menu.tutorial_offer", corner(0.5, 0, 0, 50, 1000, 60), size=44, color=YELLOW,
           align=0.5, parent=tp)
    u.text("TutorialOffer2", "menu.tutorial_offer2", corner(0.5, 0, 0, 130, 1000, 60), size=36, align=0.5,
           parent=tp)
    u.button("PlayTutorialButton", "menu.play_tutorial", corner(0.5, 1, -240, -50, 420, 90), parent=tp, focus=True)
    u.button("SkipTutorialButton", "menu.skip_tutorial", corner(0.5, 1, 240, -50, 420, 90), parent=tp)
    u.text("MessageText", "menu.need_pads", corner(0.5, 0.92, 0, 0, 1600, 50), size=34, color=YELLOW, align=0.5,
           args=["0"])
    u.op("component.set", entity="Canvas/MessageText", component="UIElementComponent", fields={"visible": False})
    u.text("HintText", "menu.hint", corner(0.5, 1, 0, -10, 1800, 40), size=26, color=WHITE, align=0.5)
    u.script("Canvas", "Assets/Scripts/Title.kts")


def standing_title(u):
    """CB-3: a Last One Standing button in the Title main menu, after Doubles (8 buttons, tighter again)."""
    u.op("entity.setUiRect", entity="Canvas/MainPanel", **corner(0.5, 0.6, 0, 0, 600, 740))
    names = ("CupButton", "TrialButton", "DoublesButton", "StandingButton", "TutorialButton", "BoardButton",
             "GarageButton", "QuitButton")
    u.button("StandingButton", "menu.standing", corner(0.5, 0, 0, 0, 520, 76), parent="Canvas/MainPanel")
    for i, name in enumerate(names):
        u.op("entity.setUiRect", entity=f"Canvas/MainPanel/{name}", **corner(0.5, 0, 0, 6 + i * 88, 520, 76))
    u.op("entity.reparent", entity="Canvas/MainPanel/StandingButton", parent="Canvas/MainPanel")


def board_rows(u, p, top, row_h=52, size=34, status_y=-210):
    """The texts Leaderboard.kts fills: source (Online / Local), 10 rows, an empty line and a status line."""
    u.text("BoardSource", "board.loading", corner(0.5, 0, 0, top, 900, 44), size=30, color=WHITE, align=0.5, parent=p)
    for i in range(1, 11):
        u.text(f"BoardRow{i}", "board.row", corner(0, 0, 40, top + 50 + (i - 1) * row_h, 900, row_h - 4), size=size,
               align=0.0, args=[str(i), "-", "-"], parent=p)
    u.text("BoardEmpty", "board.empty", corner(0.5, 0, 0, top + 60, 900, 50), size=32, align=0.5, parent=p)
    u.text("BoardStatus", "board.sending", corner(0.5, 1, 0, status_y, 900, 44), size=30, color=YELLOW, align=0.5,
           parent=p)


def board_title(u):
    """CB-4: a Leaderboards button in the Title main menu (7 buttons, a bit tighter) and the board panel: the
    mountain, Online / Local, the top 10, previous / next mountain, the player's name and Back."""
    u.op("entity.setUiRect", entity="Canvas/MainPanel", **corner(0.5, 0.62, 0, 0, 600, 690))
    names = ("CupButton", "TrialButton", "DoublesButton", "TutorialButton", "BoardButton", "GarageButton", "QuitButton")
    u.button("BoardButton", "menu.leaderboards", corner(0.5, 0, 0, 0, 520, 84), parent="Canvas/MainPanel")
    for i, name in enumerate(names):
        u.op("entity.setUiRect", entity=f"Canvas/MainPanel/{name}", **corner(0.5, 0, 0, 6 + i * 97, 520, 84))
    p = u.panel("BoardPanel", corner(0.5, 0.56, 0, 0, 1000, 900), [0.06, 0.16, 0.38, 0.9], visible=False)
    u.text("BoardTitle", "board.title", corner(0.5, 0, 0, 14, 900, 50), size=40, color=YELLOW, align=0.5, parent=p)
    u.label_button("PrevBoardButton", "board.prev", corner(0, 0, 30, 70, 120, 70), parent=p, size=40)
    u.text("BoardMountain", "board.mountain", corner(0.5, 0, 0, 80, 640, 60), size=48, align=0.5, args=["-"],
           parent=p)
    u.label_button("NextBoardButton", "board.next", corner(1, 0, -30, 70, 120, 70), parent=p, size=40)
    board_rows(u, p, 150)
    u.text("NameLabel", "board.name", corner(0, 1, 40, -150, 330, 56), size=32, align=0.0, parent=p)
    u.element("TEXT_INPUT", "NameInput", corner(0, 1, 380, -150, 420, 56), parent=p)
    u.op("component.set", entity=f"{p}/NameInput", component="UITextInputComponent",
         fields={"maxLength": 16, "fontSize": 34, "placeholderKey": "board.name_hint"})
    u.button("BoardBackButton", "menu.back", corner(0.5, 1, 0, -30, 400, 84), parent=p)
    u.script(p, "Assets/Scripts/Leaderboard.kts")


def board_results(u, mountain):
    """CB-4: the results panel moves left and a board panel (hidden until the results show) sits on its right."""
    u.op("entity.setUiRect", entity="Canvas/ResultsPanel", **corner(0.5, 0.5, -280, 0, 1000, 820))
    p = u.panel("BoardPanel", corner(0.5, 0.5, 500, 0, 540, 820), [0.06, 0.16, 0.38, 0.92], visible=False)
    u.text("BoardTitle", "board.title", corner(0.5, 0, 0, 20, 500, 50), size=40, color=YELLOW, align=0.5, parent=p)
    u.text("BoardMountain", "board.mountain", corner(0.5, 0, 0, 74, 500, 50), size=36, align=0.5, args=["-"],
           parent=p)
    u.text("BoardSource", "board.loading", corner(0.5, 0, 0, 130, 500, 40), size=28, align=0.5, parent=p)
    for i in range(1, 11):
        u.text(f"BoardRow{i}", "board.row", corner(0, 0, 30, 180 + (i - 1) * 52, 490, 48), size=30, align=0.0,
               args=[str(i), "-", "-"], parent=p)
    u.text("BoardEmpty", "board.empty", corner(0.5, 0, 0, 190, 500, 50), size=30, align=0.5, parent=p)
    u.text("BoardStatus", "board.sending", corner(0.5, 1, 0, -40, 500, 44), size=28, color=YELLOW, align=0.5,
           parent=p)
    u.script(p, "Assets/Scripts/Leaderboard.kts", {"mountain": mountain})


def garage(u):
    """The Garage canvas: one button per look (each press picks the next option), the stars and Back (CB-3)."""
    u.op("entity.createUi", kind="CANVAS")
    u.text("GarageTitle", "garage.title", corner(0, 0, 60, 40, 800, 100), size=84, color=YELLOW)
    u.text("StarsText", "menu.stars", corner(1, 0, -40, 30, 400, 60), size=40, color=YELLOW, align=1.0, args=["0"])
    p = u.panel("LooksPanel", corner(0, 0.5, 60, 0, 760, 640), [0.06, 0.16, 0.38, 0.8])
    for i, name in enumerate(("Paint", "Trim", "Jacket", "Shape")):
        u.label_button(f"{name}Button", f"garage.{name.lower()}", corner(0.5, 0, 0, 30 + i * 125, 680, 100),
                       parent=p, focus=(i == 0), size=36, args=["-"])
    u.text("LockText", "garage.locked", corner(0.5, 1, 0, -40, 700, 50), size=30, color=WHITE, align=0.5,
           args=["-", "-"], parent=p)
    u.op("component.set", entity="Canvas/LooksPanel/LockText", component="UIElementComponent",
         fields={"visible": False})
    u.button("BackButton", "menu.back", corner(0, 1, 60, -60, 400, 90))
    u.text("HintText", "garage.hint", corner(0.5, 1, 200, -70, 1200, 50), size=28, color=WHITE, align=0.5)
    u.script("Canvas", "Assets/Scripts/Garage.kts")


if __name__ == "__main__":
    section, out = sys.argv[1], sys.argv[2]
    default = {"tutorial": "BunnyHill", "pause": "Bluebird", "hud": "Bluebird", "results_panel": "Bluebird", "roles": "Bluebird", "title": "Title",
               "garage": "Garage", "board_title": "Title", "standing_title": "Title"}.get(section)
    if section == "board_results":
        scene, mountain = sys.argv[3], sys.argv[4]
        u = Ui(scene)
        board_results(u, mountain)
        u.write(out)
        print(f"{len(u.ops)} operations for {scene}")
        sys.exit(0)
    scene = sys.argv[3] if len(sys.argv) > 3 else default
    u = Ui(scene)
    {"standing_title": standing_title, "board_title": board_title, "tutorial": tutorial, "pause": pause, "hud": hud, "results_panel": results_panel, "roles": roles, "title": title, "garage": garage}[section](u)
    u.write(out)
    print(f"{len(u.ops)} operations for {scene}")
