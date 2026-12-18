#!/usr/bin/env python3
"""A fake Skate online service (leaderboards only) for local tests: never use the live service in tests.

    python3 Tools/fake_online.py [port] [log] [seed]   # default 8765; logs every request (stdout, or the log file);
                                                        # seed: three rival times on every board

Speaks the /v1 routes of docs/online-service.md that ctx.leaderboards uses: installs, name, boards, scores,
top, around. Everything is in memory; the boards are read from CrashBang.skateproject (online.leaderboards).
"""
import json, os, secrets, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = json.load(open(os.path.join(ROOT, "CrashBang.skateproject"), encoding="utf-8"))
BOARDS = {b["id"]: b for b in PROJECT.get("online", {}).get("leaderboards", [])}
GAME = PROJECT.get("online", {}).get("gameId", "crashbang")
LOCK = threading.Lock()
INSTALLS = {}   # token -> {id, name}
SCORES = {}     # board -> {installId: (score, details, seq)}
SEQ = [0]
LOG = open(sys.argv[2], "a", buffering=1) if len(sys.argv) > 2 else sys.stdout


def ranked(board):
    b = BOARDS[board]
    rows = SCORES.get(board, {})
    sign = 1 if b["order"] == "ascending" else -1
    return sorted(rows.items(), key=lambda kv: (sign * kv[1][0], kv[1][2]))


def names():
    return {i["id"]: i["name"] for i in INSTALLS.values()}


class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        LOG.write("%s %s\n" % (self.command, self.path))

    def reply(self, code, body=None):
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def me(self):
        auth = self.headers.get("Authorization", "")
        return INSTALLS.get(auth[7:]) if auth.startswith("Bearer ") else None

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def route(self):
        path, _, query = self.path.partition("?")
        q = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
        parts = [p for p in path.split("/") if p]
        if path == "/healthz":
            data = b"ok"
            self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(data)
            return
        if parts[:1] != ["v1"]:
            return self.reply(404, {"error": "not found"})
        parts = parts[1:]
        m = self.command
        with LOCK:
            if m == "GET" and parts == ["ip"]:
                return self.reply(200, {"yourAddress": self.client_address[0]})
            if m == "POST" and parts == ["installs"]:
                b = self.body()
                tok = secrets.token_hex(16)
                inst = {"id": secrets.token_hex(8), "name": b.get("name") or "Player"}
                INSTALLS[tok] = inst
                return self.reply(201, {"installId": inst["id"], "token": tok, "name": inst["name"]})
            if m == "PUT" and parts == ["installs", "me", "name"]:
                inst = self.me()
                if not inst: return self.reply(401, {"error": "unauthorized"})
                name = self.body().get("name", "")
                if not (3 <= len(name) <= 16): return self.reply(422, {"error": "bad name"})
                inst["name"] = name
                return self.reply(200, {"name": name})
            if len(parts) >= 3 and parts[0] == "games":
                if parts[1] != GAME: return self.reply(404, {"error": "unknown game"})
                if m == "GET" and parts[2:] == ["boards"]:
                    return self.reply(200, {"boards": list(BOARDS.values())})
                if len(parts) == 5 and parts[2] == "boards":
                    board = parts[3]
                    if board not in BOARDS: return self.reply(404, {"error": "unknown board"})
                    inst = self.me()
                    if m == "POST" and parts[4] == "scores":
                        if not inst: return self.reply(401, {"error": "unauthorized"})
                        b = self.body(); s = int(b["score"]); bd = BOARDS[board]
                        if not (bd["minScore"] <= s <= bd["maxScore"]): return self.reply(422, {"error": "out of bounds"})
                        rows = SCORES.setdefault(board, {})
                        old = rows.get(inst["id"])
                        better = old is None or (s < old[0] if bd["order"] == "ascending" else s > old[0])
                        if better:
                            SEQ[0] += 1
                            rows[inst["id"]] = (s, b.get("details", []), SEQ[0])
                        rank = [k for k, _ in ranked(board)].index(inst["id"]) + 1
                        return self.reply(200, {"rank": rank, "best": rows[inst["id"]][0], "improved": better})
                    if m == "GET" and parts[4] in ("top", "around"):
                        rows = ranked(board); nm = names(); mine = inst["id"] if inst else None
                        entries = [{"rank": i + 1, "name": nm.get(k, "?"), "score": v[0], "details": v[1],
                                    "isMe": k == mine} for i, (k, v) in enumerate(rows)]
                        if parts[4] == "top":
                            entries = entries[:max(1, min(100, int(q.get("count", 10))))]
                        else:
                            idx = next((i for i, e in enumerate(entries) if e["isMe"]), None)
                            r = int(q.get("range", 4))
                            entries = [] if idx is None else entries[max(0, idx - r):idx + r + 1]
                        return self.reply(200, {"entries": entries})
            return self.reply(404, {"error": "not found"})

    do_GET = do_POST = do_PUT = do_DELETE = route


def seed():
    for i, (name, base) in enumerate((("Ada", 41250), ("Bjorn", 47800), ("Chloe", 58020))):
        INSTALLS["seed%d" % i] = {"id": "seed%d" % i, "name": name}
        for board in BOARDS:
            SEQ[0] += 1
            SCORES.setdefault(board, {})["seed%d" % i] = (base, [0, 0], SEQ[0])


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "seed":
        seed()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print("fake Skate online service for %s on http://localhost:%d (%d boards)" % (GAME, port, len(BOARDS)), flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
