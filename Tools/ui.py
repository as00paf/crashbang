"""CrashBang! game UI as skate batch files (CB-2): the race HUD (Bluebird), the Results scene and the Title scene.

Usage: python3 Tools/ui.py <section> <out.jsonl>   (sections: hud, results, title)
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
        default = {"TEXT": "Text", "BUTTON": "Button", "PANEL": "Panel", "IMAGE": "Image"}[kind]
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

    def button(self, name, key, rect, parent="Canvas"):
        path = self.element("BUTTON", name, rect, parent)
        self.op("component.set", entity=path, component="UIButtonComponent",
                fields={"labelKey": key, "fontSize": 40, "normalColor": vec4(BLUE), "focusColor": vec4(YELLOW),
                        "hoverColor": vec4([0.3, 0.55, 0.95, 1.0]), "labelColor": vec4(WHITE)})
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
    u.script("Canvas", "Assets/Scripts/Hud.kts")


def results(u):
    u.op("scene.create", name="Results")
    u.op("entity.createUi", kind="CANVAS")
    panel = u.element("PANEL", "ResultsPanel", corner(0.5, 0.5, 0, 0, 1000, 760))
    u.op("component.set", entity=panel, component="UIImageComponent", fields={"tint": vec4([0.18, 0.44, 0.85, 0.92])})
    p = panel
    u.text("ResultsTitle", "results.title", corner(0.5, 0, 0, 40, 900, 120), size=96, color=YELLOW, align=0.5,
           parent=p)
    u.text("ResultTime", "results.time", corner(0.5, 0, 0, 190, 900, 70), size=56, align=0.5, args=["-"], parent=p)
    u.text("ResultPosition", "results.position", corner(0.5, 0, 0, 270, 900, 60), size=44, align=0.5,
           args=["-", "-"], parent=p)
    u.text("ResultPenalties", "results.penalties", corner(0.5, 0, 0, 340, 900, 60), size=40, align=0.5,
           args=["0", "0"], parent=p)
    u.text("ResultMedal", "results.medal_none", corner(0.5, 0, 0, 420, 900, 80), size=64, color=YELLOW, align=0.5,
           parent=p)
    u.button("RetryButton", "results.retry", corner(0.5, 1, -220, -50, 400, 90), parent=p)
    u.button("MenuButton", "results.title_menu", corner(0.5, 1, 220, -50, 400, 90), parent=p)
    u.script("Canvas", "Assets/Scripts/Results.kts")
    u.op("environment.applyPreset", preset="CLEAR_DAY")


def title(u):
    u.op("entity.createUi", kind="CANVAS")
    u.text("TitleText", "menu.title", corner(0.5, 0.25, 0, 0, 1400, 220), size=180, color=YELLOW, align=0.5)
    u.text("SubtitleText", "menu.subtitle", corner(0.5, 0.25, 0, 150, 1000, 80), size=56, color=WHITE, align=0.5)
    u.button("StartButton", "menu.start", corner(0.5, 0.55, 0, 0, 480, 100))
    u.button("QuitButton", "menu.quit", corner(0.5, 0.55, 0, 130, 480, 100))
    u.text("HintText", "menu.hint", corner(0.5, 1, 0, -50, 1800, 60), size=30, color=WHITE, align=0.5)
    u.script("Canvas", "Assets/Scripts/Title.kts")


if __name__ == "__main__":
    section, out = sys.argv[1], sys.argv[2]
    scene = {"hud": "Bluebird", "results": "Results", "title": "Title"}[section]
    u = Ui(scene)
    {"hud": hud, "results": results, "title": title}[section](u)
    u.write(out)
    print(f"{len(u.ops)} operations for {scene}")
