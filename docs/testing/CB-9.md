# CB-9: riding feel

Open the project in the editor and press Play. The models are still boxes; judge the riding.
Controls: **jump** Space or pad A, **tuck** W or right trigger, **brake** S or left trigger.

1. **Play > Mountain Cup > Bluebird Bowl.** Tap jump: a small hop. Hold it for half a second and let go: your rider
   crouches, then jumps over a rock or a log pile.
2. Hold jump on the way up to a **yellow kicker** and let go at its edge: a long flight, then *Big air! -0.5 s*. Hop on an even slope:
   no bonus.
3. Tuck on a straight: faster, but you turn wider. Brake before a gate: slower, but you turn tighter.
4. Watch the view: close at the start, further back at speed. It shakes when you land, are hit, kicked or knocked off.
5. **Frostbite Falls:** clear the gap. Jump over a side wall on any mountain: you are back at the last gate after about a second.
6. The same jump and view in **Doubles** (pad 1 jumps, pad 2 does not), **Last One Standing** and **Online**.

Tell us:

- Is half a second the right time to hold? Is the full jump too high or too low?
- Is the view at top speed too far away, or could it open more? Are the shakes too strong?
- Do tuck and brake feel different enough?

Automatic checks: `skate validate .`, `skate test .`, `python3 Tools/net_test.py`, `python3 Tools/ride_test.py`
