# CB-8: steals, the riders change GTs

Open the project in the editor and press Play, or export the game as in `CB-6.md` (needed for part 4).
Controls: **tackle / steal** L or pad Y, **kick** K or pad B, **hop** Space or pad A.

## 1. You steal (Play > Mountain Cup, any mountain)

1. In the **Garage** pick a paint, a body (if you have the stars), a hat and a helmet colour, to know your GT and your rider.
2. In a race ride close beside or just behind a racer (a GT length or two) and press **L / Y**.
3. Your rider jumps across: you ride on with **their** GT (their paint and body, your jacket, helmet and hat), at their
   speed. *GT stolen!* The camera stays with you and you steer at once.
4. Look back or wait: the other rider lies in the snow, gets up and rides on with **your** GT, a few seconds behind.
5. Kick a racer (**K / B**), then hop (**Space / A**) right beside it while it wobbles: also a steal.
6. Finish: time, missed gates and position are still yours.

## 2. An AI racer steals from you

1. Ride in the pack, close to the others, after the first 8 seconds. Now and then one jumps on your GT: *Your GT was
   stolen! Take the other one*. You fall, and after 2 seconds you ride on with the GT it left.
2. The AI racers steal from each other too: watch the paints change riders.

## 3. Last One Standing and duos

1. **Play > Last One Standing > Ride alone**: a steal costs the thrown rider one life; the thief loses none.
2. With two gamepads, **Doubles** or **Last One Standing > Duo**: pad 2 presses **Y**: both riders jump to the other GT.
   Pad 1 still steers, pad 2 still throws.

## 4. Online (two computers, set up as in `CB-6.md`)

1. In a race, ride beside the other player and press **L / Y**. On **both** screens the riders change GTs, once, without
   GTs jumping back and forth.
2. The other player steals back. Try both ways: the host steals, the guest steals.
3. The same in **Last One Standing**: the thrown player loses a life on both screens.

## 5. Tell us

- Is it clear, at full speed, that you changed GTs? Is the jump (half a second) too fast or too slow?
- Is 2 seconds on the ground right? Should you get back on right there (now), or at the last gate as after a crash?
- Do the AI racers steal too often, or not enough?

## 6. Automatic checks

```
skate validate .
skate test .
python3 Tools/net_test.py
```
