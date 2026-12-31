#!/usr/bin/env python3
"""Cuts the head out of MakeHuman's base mesh (CC0 1.0, see docs/models/riders.md) and keeps it, with the shapes ("targets") its makers modelled for it, as head_base.npz.
Only needed to make that file again:  <a Python with numpy> Tools/models/riders/head_base.py <folder with makehuman/data of github.com/makehumancommunity/makehuman, commit a8bc2d5>
Numbers: head_base.npz has v (points, MakeHuman's decimetres, turned to +Z up, facing -Y), f_<part> (faces, four points each), t_<target>_i and _d (which points a target moves, and where to)."""
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = {"body": "skin", "helper-l-eye": "eye_l", "helper-r-eye": "eye_r", "helper-upper-teeth": "teeth_up", "helper-lower-teeth": "teeth_low", "helper-tongue": "tongue"}
LOW = 5.72                                                          # the neck is cut here, in the base's own height


def main(data):
    v, faces, now = [], {}, None
    with open(os.path.join(data, "3dobjs/base.obj"), encoding="utf-8") as f:
        for line in f:
            q = line.split()
            if not q:
                continue
            if q[0] == "v":
                v.append([float(x) for x in q[1:4]])
            elif q[0] == "g":
                now = q[1]
            elif q[0] == "f" and now in PARTS:
                faces.setdefault(PARTS[now], []).append([int(x.split("/")[0]) - 1 for x in q[1:5]])
    v = np.array(v)
    faces = {n: np.array(q) for n, q in faces.items()}
    skin = faces["skin"]
    faces["skin"] = skin[(v[skin][:, :, 1] > LOW).all(1) & (np.abs(v[skin][:, :, 0]) < 1.05).all(1)]
    used = np.unique(np.concatenate([q.ravel() for q in faces.values()]))
    new = np.full(len(v), -1)
    new[used] = np.arange(len(used))
    turn = lambda q: np.stack([q[:, 0], -q[:, 2], q[:, 1]], -1).astype(np.float32)
    out = {"v": turn(v[used])} | {"f_" + n: new[q].astype(np.int16) for n, q in faces.items()}
    for path in sorted(glob.glob(os.path.join(data, "targets/**/*.target"), recursive=True)):
        name = os.path.relpath(path, os.path.join(data, "targets"))[:-7].replace(os.sep, "/").split("/")
        if name[0] == "macrodetails" and not ("child" in name[-1] and ("averagemuscle" in name[-1] or "universal" not in name[-1])):
            continue
        if name[0] == "expression" and name[2] != "caucasian":
            continue
        with open(path, encoding="utf-8") as f:
            q = np.array([[float(x) for x in s.split()[:4]] for s in f if s.strip() and s[0] != "#"])
        if not len(q):
            continue
        i = new[q[:, 0].astype(int)]
        on = i >= 0
        if on.any():
            key = "t_" + ("x_" if name[0] == "expression" else "") + name[-1]
            out[key + "_i"], out[key + "_d"] = i[on].astype(np.int16), turn(q[on, 1:]).astype(np.float16)
    np.savez_compressed(os.path.join(HERE, "head_base.npz"), **out)
    print(len(used), "points", {n: len(q) for n, q in faces.items()}, sum(k.endswith("_i") for k in out), "targets")


if __name__ == "__main__":
    main(sys.argv[1])
