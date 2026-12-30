"""Online tests (CB-6): plays the lobby and a race with a host and clients in one process (scene.run with clients, no
sockets, with latency and loss) and checks the PASS lines of the test scripts on every game. The
standing and duos runs are scenarios too (standing-online*.scenario.json); here the games' results are also compared.

Usage: python3 Tools/net_test.py [name...] [-v]      (no name: all; -v prints every game's log lines)
Exits 1 when a run fails, logs an ERROR, or a game misses a PASS line.
"""
import json
import os
import subprocess
import sys

from bends_test import online

START = [{"frame": 150, "action": "ui.down", "tap": True}, {"frame": 165, "action": "ui.confirm", "tap": True}]
# Full held jumps by the host's rider, well after GO (FeelTest); some may fall while they are off their GT or wobble.
JUMP = [e for f in (900, 1000, 1100, 1300, 1500, 1900, 2050, 2200) for e in ({"frame": f, "action": "cb.jump", "press": True}, {"frame": f + 45, "action": "cb.jump", "press": False})]
# The host's rider looks back (CB-20); the clients do so by themselves.
LOOK = [{"frame": 1700, "action": "cb.look_back", "press": True}, {"frame": 1760, "action": "cb.look_back", "press": False}]
FEEL = ["TEST LookBack: PASS held", "TEST LookBack: PASS let go", "TEST FeelJump: PASS", "TEST FeelView: PASS"]
# name -> scene, clients, latency ms, loss, frames, host's input, lines every game must log
TESTS = {
    "trial": dict(scene="Test_NetLobby", clients=2, latencyMs=60, loss=0.03, frames=6600,
                  input=START + JUMP + LOOK + [{"frame": 6300, "action": "ui.confirm", "tap": True}],
                  every=["TEST NetLobby: PASS", "TEST NetRoster: PASS", "TEST NetLooks: PASS", "TEST NetMoves: PASS", "TEST NetSteal: PASS", "TEST NetLand: PASS", "TEST NetFoot: PASS", "TEST NetFinish: PASS",
                         "TEST NetReturn: PASS"] + FEEL),
    # The bends (CB-19): the lobby's Bluebird Bowl is Test_NetBends for this run.
    "bends": dict(scene="Test_NetLobby", clients=2, latencyMs=60, loss=0.03, frames=6600, bluebird="Test_NetBends",
                  input=START + [{"frame": 6300, "action": "ui.confirm", "tap": True}],
                  every=["TEST NetLobby: PASS", "TEST NetBends: PASS", "TEST NetFinish: PASS", "TEST NetReturn: PASS"]),
    # The other mountains with bends (CB-27), made ready for one run by bends_test.py: nothing is saved.
    **{f"bends-{scene}": dict(scene="Test_NetLobby", clients=2, latencyMs=60, loss=0.03, frames=6600, bluebird=scene, real=True,
                              input=START + [{"frame": 6300, "action": "ui.confirm", "tap": True}],
                              every=["TEST NetLobby: PASS", "TEST NetBends: PASS", "TEST NetFinish: PASS", "TEST NetReturn: PASS"])
       for scene in ("Bluebird", "Greyrock", "Frostbite", "CrashBang")},
    "standing": dict(scene="Test_NetLobby", clients=2, latencyMs=60, loss=0.03, frames=9600,
                     input=[{"frame": 140, "action": "ui.confirm", "tap": True}] + START + JUMP + LOOK,
                     every=["TEST NetLobby: PASS", "TEST NetSlope: PASS", "TEST NetLate: PASS", "TEST NetFinish: PASS"] + FEEL),
    "duos": dict(scene="Test_NetLobby", clients=3, latencyMs=60, loss=0.03, frames=9600,
                 input=[{"frame": 135, "action": "ui.confirm", "tap": True}, {"frame": 143, "action": "ui.confirm", "tap": True}] + START + JUMP + LOOK,
                 every=["TEST NetLobby: PASS", "TEST NetSlope: PASS", "TEST NetLate: PASS", "TEST NetFinish: PASS", "TEST NetDuo: PASS", "TEST NetDuoSteal: PASS"] + FEEL),
}


def run(name, verbose):
    t = TESTS[name]
    args = {k: t[k] for k in ("scene", "clients", "latencyMs", "loss", "frames")}
    args["input"] = json.dumps(t["input"])
    os.makedirs(".work", exist_ok=True)
    with open(".work/net-test.jsonl", "w") as f:
        if t.get("real"):
            f.writelines(json.dumps(o) + "\n" for o in online(t["bluebird"]))
        if "bluebird" in t:                             # not saved: --dry-run
            f.write(json.dumps({"op": "script.editProperties", "args": {"scene": "Test_NetLobby", "entity": "Canvas/OnlinePanel", "properties": {
                "scene.bluebird": t["bluebird"], "scene.standing": "Test_NetStanding", "seed": "6"}}}) + "\n")
        f.write(json.dumps({"op": "scene.run", "args": args}) + "\n")
        f.write(json.dumps({"op": "logs.list", "args": {"limit": 20000}}) + "\n")
    p = subprocess.run(["skate", "batch", ".", ".work/net-test.jsonl"] + (["--dry-run"] if "bluebird" in t else []), capture_output=True, text=True, encoding="utf-8", errors="replace")
    logs, net = [], None
    for line in p.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict) and "net" in d:
            net = d["net"]
        for e in d if isinstance(d, list) else d.get("entries", d.get("logs", [])) if isinstance(d, dict) else []:
            if isinstance(e, dict) and "message" in e:
                logs.append((e["level"], e["message"]))
    bad = []
    if p.returncode or not net or not net["passed"]:
        bad.append(f"run failed: {[c for c in (net or {}).get('checks', []) if 'FAIL' in c]} {p.stderr[-1500:] if not net else ''}")
    bad += [m for level, m in logs if level == "ERROR"]
    peers = ["[Host]"] + [f"[Client {i + 1}]" for i in range(t["clients"])]
    for peer in peers:
        mine = [m for _, m in logs if m.startswith(peer)]
        for want in t["every"]:
            if not any(want in m for m in mine):
                bad.append(f"{peer} never logged '{want}'")
        # What the host published and every game read: the same on all of them.
    finals = {m.split("PASS ")[1].split(", last row")[0] for _, m in logs if "TEST NetFinish: PASS" in m}
    if len(finals) > 1:
        bad.append(f"the games disagree on the results: {finals}")
    for level, m in logs:
        if verbose and any(m.startswith(x) for x in peers) or "PASS" in m or level == "ERROR":
            print("  ", level[0], m.replace("C:\\workspace\\kotlin\\crashbang\\Assets\\Scripts\\", "")[:260])
    if net:
        for peer in net["peers"]:
            for line in peer["log"][:20]:
                print("   net", peer["name"], line)
    print(f"{'FAIL' if bad else 'PASS'} {name}")
    for b in bad:
        print("   ", b[:400])
    return not bad


names = [a for a in sys.argv[1:] if a != "-v"] or list(TESTS)
sys.exit(0 if all([run(n, "-v" in sys.argv) for n in names]) else 1)
