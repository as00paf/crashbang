// A GT snow racer: gravity drives it, the rider steers, tucks, brakes, hops and throws snowballs.
// The same script drives the player (ai = false, input actions) and the AI racers (ai = true, gate line).
// Doubles (ctx.saves.data["mode"] == "doubles", player GT only): player 1's gamepad pilots (steer, tuck, brake, jump,
// reset) and player 2's gamepad is the gunner (throw); the keyboard is for single player only.
// Duo in Last One Standing (mode "standing" with ctx.saves.data["duo"]): the same. Online duos: the crew's first player
// pilots and the second is the gunner, each from their own game; when one leaves, the other does both.
// Kick (cb.kick) and tackle (cb.tackle) are the gunner's in doubles; Brawl.kts settles who they hit.
// Jump (CB-9): holding cb.jump crouches, releasing it jumps: a tap gives `hopSpeed`, `jumpCharge` seconds or more give
//   `jumpSpeed` (m/s straight up, on top of what the ground gives, so a release on a kicker or just before a lip goes far).
//   The time bonus (gt.big_jump) needs `bigJumpAir` s of air off a kicker or a lip and a clean landing: hopping on an even
//   slope earns nothing.
// AI racers jump too (CB-13): when they ride straight at a kicker's edge or a lip they crouch for it with a chance of
//   `aiJumpChance`, some sooner than others, and let go at the edge. By the player's rules: same button time, same jump, same bonus.
// AI pace (CB-13), on the mountains only: racers differ in skill (`aiSkill` 0..1: how well they hold the line and how often they
//   tuck), and one behind the player tucks more, one ahead less. That is all the help they get or give: the same GT, the same drag, the
//   same speeds as the player's; one far in front only rides more carefully (it brakes a little earlier). They brake when they would miss a gate.
// Tuck: less drag, wider turns (tuckTurn). Brake: more drag, tighter turns (brakeTurn).
// Ice: on a slab named Ice (a raycast down every 0.1 s) the runners grip `iceGrip` times less and turn slower.
// Falling: `fallAir` seconds with no run below (over a wall, into a gap), or down beside the run, puts the GT back at the
//   last gate. A long jump above the run is no fall.
// Online (NetRace.kts): each player's game rides its own GT; everything here is that GT's only. NetRace moves every other
//   GT along the poses its own game sends.
// autosteer (tests only): the player's GT rides the gate line by itself; tuck, brake, jump and attacks stay the player's
//   (aiBrake: it also brakes for a gate it would miss, as the AI racers do).
//   With ai = true as well: an AI racer whose jump is the player's.
// Pacing (tutorial, AI only): on gt.pace the GT rides at an offset (dx, dz m) from a target racer, matching its speed.
// Off the GT (CB-10): a fallen rider lies in the snow, stands up after `standUp` s and runs (cb.run down and up the run,
//   cb.steer sideways) to a free GT: `mountReach` m from one they get on. Their own, or one whose rider is off too: then the
//   two riders change GTs (gt.steal with take). cb.reset at any time: back at the last gate on their own GT, +3 s. The empty
//   GT slides on and stops. This body is the GT, `feet` the rider: whoever wants the rider's place listens to gt.on_foot.
//   Back at the last gate without the +3 s when the rider or their GT went off the run. AI riders run to the nearest free
//   GT, and reset when that takes `aiGiveUp` s.
// Last One Standing (CB-12): slope.chunk (Slope.kts) tells the way down the endless slope, one point per chunk, in place of
//   gates. There, cb.reset does nothing off the GT: getting on one within 5 s is the rule (Survival.kts), so AI riders do not give up either.
// Bends (CB-19): down, sideways and the way ahead go by the course line (Course.kts); the AI racers aim at a point ahead on it, on their
//   way from gate to gate, and brake for a bend too tight for their speed.
// Back at a gate with a gap in the run close below it: at `gapSpeed` m/s, enough to clear it.
// Wedged: a GT that gets no further than 1.5 m in `wedgeTime` s, or three times that while braking (against a tree, on a log pile, behind an
//   empty GT) is hauled clear to the nearest side.
// Stolen (CB-8): the thief's body takes the target's place and speed; the target's takes the thief's: the GT the thief left,
//   which slides on empty, while the thrown rider falls where they were. The parts of the two GTs and the riders' leap,
//   fall and run are drawn by Brawl.kts.
// Events in: gt.pace (Map racer/target/dx/dz), avalanche.caught (racer name), race.state (String), race.checkpoint (Map racer/x/y/z[/gate]), slope.chunk, snowball.hit (Map target/thrower),
//   gt.kicked (Map target/attacker), gt.knock (Map target/by), gt.steal (Map thief/target/to/from[/take][/leap], see Brawl.kts),
//   gt.knocked_off, gt.reset, racer.gone (whose GTs are free).
// Contacts: hitting an obstacle (an entity under Obstacles) with an impulse above knockImpulse knocks the rider off;
//   bumps with other GTs, the fences, the snow and the kickers do not.
// Events out: snowball.throw (Map thrower), gt.kick, gt.tackle, gt.hop (Map attacker/power 0..1),
//   gt.flying (Map racer/air s; a player's GT, an AI's only with `aiLand`, every physics step off the snow, Brawl.kts sees what it lands on),
//   gt.landed (Map racer/impact m/s/air s), gt.crouch (Map racer/amount: 1 = ready to jump, 0.5 tucked, -0.5 braking),
//   gt.knocked_off, gt.reset (on a GT again), gt.reset_manual, gt.big_jump (racer name), gt.on_foot (Map racer/at: x, y, z,
//   facing in degrees; every physics step while off), gt.seated (Map racer/at: x, y, z of the GT), gt.steal with take
//   (through net.act online).
// @param ai: Bool = false
// @param drag: Float = 0.0052
// @param tuckDrag: Float = 0.0026
// @param brakeDrag: Float = 0.012
// @param steerAtSpeed: Float = 0.7
// @param hopSpeed: Float = 3.5
// @param jumpSpeed: Float = 7.0
// @param jumpCharge: Float = 0.6
// @param tuckTurn: Float = 0.7
// @param brakeTurn: Float = 1.35
// @param knockImpulse: Float = 900.0
// @param bigJumpAir: Float = 0.8
// @param startPush: Float = 7.0
// @param runnerGrip: Float = 3.0
// @param maxYawRate: Float = 2.2
// @param turnRate: Float = 1.3
// @param debug: Bool = false
// @param autosteer: Bool = false
// @param aiNoise: Float = 0.25
// @param aiThrowMin: Float = 6.0
// @param aiThrowMax: Float = 10.0
// @param aiLookAhead: Float = 24.0
// @param aiDodge: Float = 5.0
// @param aiKickEvery: Float = 0.5
// @param aiStealEvery: Float = 1.0
// @param aiSkill: Float = 0.5
// @param aiTuckChance: Float = 0.4
// @param aiKeepUp: Float = 0.012
// @param aiBrake: Bool = false
// @param aiJumpChance: Float = 0.4
// @param aiLand: Bool = false
// @param iceGrip: Float = 0.25
// @param iceTurn: Float = 0.6
// @param fallAir: Float = 1.2
// @param standUp: Float = 1.5
// @param runSpeed: Float = 4.2
// @param mountReach: Float = 1.9
// @param mountSpeed: Float = 5.0
// @param gapSpeed: Float = 18.0
// @param aiGiveUp: Float = 9.0
// @param wedgeTime: Float = 2.0

import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

var racing = false
var finished = false
var off = false            // knocked off: this GT is empty, the rider is at `feet`
var offTime = 0f
val feet = Vector3f()      // the rider's, in the world
var fall = 0f              // m/s down
var facing = 180f          // degrees; 180 is down the run
val fling = Vector3f()     // the way the rider still tumbles
var fallFrom: Vector3f? = null       // stolen: where the rider fell off (the GT is already the thief's old one)
var fallSpeed: Vector3f? = null
var feetLost = 0f          // seconds with no run below the rider
var gtLost = 0f            // ... below the empty GT
var asking = 0f            // online: a GT asked for, the host has not answered yet
var wedged = 0f            // seconds within 1.5 m of `wedgedAt` while riding
var wedgedAt = Vector3f()
var crashed = false        // into an obstacle
var turnAside = 1f         // AI on foot: the side it goes round things
var seated: Vector3f? = null         // on a GT again: told at the next physics step
val free = LinkedHashMap<String, ScriptEntity>()         // racers off their GTs: their GTs
var wobbleTime = 0f        // > 0 while wobbling after a snowball hit
val hitTimes = ArrayList<Float>()
var checkpoint = Vector3f()
var aiThrowIn = 8f
var aiTuck = false
var aiTop = 26f             // m/s: faster than this it brakes
var rival: ScriptEntity? = null          // AI: the player, to keep up with
var aiDecisionIn = 0f
var aiOffset = 0f
var gates = ArrayList<Vector3f>()        // where they are, the finish last; or the way down the endless slope
var endless = false
var nextGate = 0
var airTime = 0f
var pushOff = false
var debugIn = 0f
var knockPending = false
var dodge = 0f              // AI: sideways offset (m, + = right of the heading) to ride round an obstacle ahead
var dodgeTime = 0f
var probeIn = 0f
var aiKickIn = 1f
var aiStealIn = 1f
var onIce = false
var pace: ScriptEntity? = null
var paceDx = 0f
var paceDz = 0f
var groundProbeIn = 0f
var overNothing = 0f        // seconds with no run below
var crouching = false       // cb.jump is held
var released = false        // let go: jump at the next physics step
var charge = 0f             // seconds held
val taps = LinkedHashSet<String>()      // attack and reset buttons pressed since the last physics step
var pressed = setOf<String>()           // those this physics step answers: a press counts in one step, however many a frame has (CB-28)
var aiEdgeIn = 0f           // AI: seconds until it looks for an edge to jump off again
var aiEdgeSeen = false      // it made up its mind about the one ahead
var aiLead = 0.6f           // how long before an edge it crouches: its next jump's strength
var flatHop = false         // this flight began with a jump off even snow: no time bonus
var crouch = 0f
var lastV = Vector3f()
var normal = Vector3f(0f, 1f, 0f)       // of the ground below

// The course line (Course.kts, CB-19): how far down the run a place is, how far right of its middle, and the way down there (x, z).
// Without one the run goes straight down -Z.
var bends = false
var way: (Vector3f) -> FloatArray = { floatArrayOf(-it.z, it.x, 0f, -1f) }
var spot: (Float, Float) -> Vector3f = { down, side -> Vector3f(side, 0f, -down) }
@Suppress("UNCHECKED_CAST")
fun watchLine(ctx: ScriptContext) {
    ctx.events.on("course.line") { m ->
        val map = m as? Map<*, *> ?: return@on
        bends = true
        way = map["at"] as (Vector3f) -> FloatArray
        spot = map["spot"] as (Float, Float) -> Vector3f
    }
    ctx.events.emit("course.ask", null)
}
fun yawOf(w: FloatArray) = Math.toDegrees(atan2(w[2], w[3]).toDouble()).toFloat()          // degrees; 180 down a straight run
// The place `side` m to the right of `p` and `ahead` m further down the run, straight on from there.
fun beside(p: Vector3f, w: FloatArray, side: Float, ahead: Float) =
    Vector3f(p.x - w[3] * side + w[2] * ahead, p.y, p.z + w[2] * side + w[3] * ahead)
fun downRun(w: FloatArray, speed: Float) = Vector3f(w[2] * speed, 0f, w[3] * speed)

fun underObstacles(e: ScriptEntity?): Boolean {
    var p: ScriptEntity? = e
    while (p != null) {
        if (p.name == "Obstacles") return true
        p = p.parent
    }
    return false
}

fun setCrouch(ctx: ScriptContext, amount: Float) {
    val a = Math.round(amount * 10f) / 10f
    if (a == crouch) return
    crouch = a
    ctx.events.emit("gt.crouch", mapOf("racer" to ctx.entity.name, "amount" to a))
}

// Whether the ground falls away within half a second of riding: a kicker's edge, or where the run gets steeper.
fun lipAhead(ctx: ScriptContext, v: Vector3f): Boolean {
    val flat = sqrt(v.x * v.x + v.z * v.z)
    val p = ctx.entity.transform.position
    val here = ctx.physics.raycastHit(Vector3f(p.x, p.y + 0.2f, p.z), Vector3f(p.x, p.y - 3f, p.z)) ?: return true
    val n = here.normal
    if (flat < 3f || n.y < 0.3f) return false
    val slope = -(n.x * v.x + n.z * v.z) / (n.y * flat)
    if (v.y / flat - slope > 0.1f) return true          // just past it: the GT flies on, the ground does not
    for (s in listOf(0.12f, 0.25f, 0.5f)) {
        val d = flat * s
        val x = p.x + v.x * s
        val z = p.z + v.z * s
        val y = here.point.y + slope * d
        if (ctx.physics.raycastHit(Vector3f(x, y + 1f, z), Vector3f(x, y - 0.6f, z)) == null) return true
    }
    return false
}

fun isKicker(e: ScriptEntity?) = e != null && "Kicker" in e.name

// Seconds of riding straight on to the next edge (a kicker's end, or where the ground falls `drop` m below its line here), up
// to `within`; -1: none.
fun edgeIn(ctx: ScriptContext, v: Vector3f, within: Float, drop: Float): Float {
    val flat = sqrt(v.x * v.x + v.z * v.z)
    val p = ctx.entity.transform.position
    val here = ctx.physics.raycastHit(Vector3f(p.x, p.y + 0.2f, p.z), Vector3f(p.x, p.y - 3f, p.z)) ?: return -1f
    val n = here.normal
    if (flat < 6f || n.y < 0.3f) return -1f
    val slope = -(n.x * v.x + n.z * v.z) / (n.y * flat)
    var ramp = isKicker(here.entity)
    var s = 0.05f
    while (s <= within) {
        val x = p.x + v.x * s
        val z = p.z + v.z * s
        val y = here.point.y + slope * flat * s
        var hit = ctx.physics.raycastHit(Vector3f(x, y + 3f, z), Vector3f(x, y - drop, z)) ?: return s
        // Its own nose: again from inside the body, which a ray does not hit.
        if (hit.entity?.id == ctx.entity.id) hit = ctx.physics.raycastHit(Vector3f(x, y + 0.5f, z), Vector3f(x, y - drop, z)) ?: return s
        if (!isGt(hit.entity)) {                    // another racer hides what it rides on
            if (ramp && !isKicker(hit.entity)) return s
            ramp = isKicker(hit.entity)
        }
        s += 0.05f
    }
    return -1f
}

// AI: whether to jump off what is ahead, and when. `straight`: nothing to steer for, so a flight does no harm.
fun aiJump(ctx: ScriptContext, v: Vector3f, straight: Boolean, dt: Float) {
    if (crouching) {
        val edge = edgeIn(ctx, v, 0.1f, 0.25f)
        if (edge >= 0f) { crouching = false; released = true }
        else if (charge > 1.5f || airTime > 0.12f) crouching = false          // it was none, or rode past it
        return
    }
    aiEdgeIn -= dt
    if (aiEdgeIn > 0f || airTime > 0f) return
    aiEdgeIn = 0.05f
    if (edgeIn(ctx, v, aiLead, 0.6f) < 0f) { aiEdgeSeen = false; return }
    if (aiEdgeSeen || !straight) return
    aiEdgeSeen = true
    if (dice(ctx).chance(prop(ctx, "aiJumpChance", 0.4f))) { crouching = true; released = false; charge = 0f }
    aiLead = dice(ctx).range(0.35f, 0.8f)
}

// AI, on a run with bends: the place to steer at, a little ahead on the way from the last gate to the next. It leaves one gate and meets
// the next along the run, so it cuts no corner.
var startSide: Float? = null
fun onLine(here: FloatArray, speed: Float): Vector3f {
    val first = startSide ?: here[1].also { startSide = it }
    val d = here[0] + clamp(speed * 0.8f, 9f, 20f)
    var i = nextGate
    while (i < gates.size && way(gates[i])[0] < d) i++
    val a = if (i > 0) way(gates[i - 1]) else floatArrayOf(0f, first)
    val b = if (i < gates.size) way(gates[i]) else a
    val k = if (b[0] > a[0]) clamp((d - a[0]) / (b[0] - a[0]), 0f, 1f) else 1f
    return spot(d, a[1] + (b[1] - a[1]) * k * k * (3f - 2f * k))
}

// How sharply the run turns from a third of a second to that and 15 m ahead: radians per metre, + = right.
fun bendAhead(down: Float, speed: Float): Float {
    val a = way(spot(down + speed * 0.33f, 0f))
    val b = way(spot(down + speed * 0.33f + 15f, 0f))
    return atan2(a[2] * b[3] - a[3] * b[2], a[2] * b[2] + a[3] * b[3]) / 15f
}

// This race's own dice (CB-13): ctx.random rolls the same numbers every time a scene opens, so the rivals would do the same in every
// race. RaceManager.kts counts the races in the profile; a test starts without one, so it always sees the first race.
var dice: ScriptRandomStream? = null
fun dice(ctx: ScriptContext) = dice ?: ctx.random.stream("race ${(ctx.saves.data["races"] as? Number)?.toInt() ?: 0} ${ctx.entity.name}").also { dice = it }

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun isAi(ctx: ScriptContext) = ctx.properties["ai"] == "true"

// Whether this game rides this GT: always offline, online when this player is the first of its crew who is still here.
var crew: List<Int>? = null
fun mine(ctx: ScriptContext) = crew?.let { c -> c.firstOrNull { ctx.net.player(it) != null } == ctx.net.localPlayer.id } ?: true
// Whether this player throws, kicks and tackles from this GT: the gunner's job, the pilot's when there is no gunner.
fun attacks(ctx: ScriptContext): Boolean {
    val here = (crew ?: return true).filter { ctx.net.player(it) != null }
    return here.isNotEmpty() && here[minOf(1, here.size - 1)] == ctx.net.localPlayer.id
}
fun duo(ctx: ScriptContext) = !ctx.net.isOnline &&
    (ctx.saves.data["mode"] == "doubles" || (ctx.saves.data["mode"] == "standing" && ctx.saves.data["duo"] == true))
fun attack(ctx: ScriptContext, dt: Float) {
    val me = ctx.entity.name
    if (!isAi(ctx)) {
        if ("cb.throw" in pressed) ctx.events.emit("snowball.throw", mapOf("thrower" to me))
        if ("cb.kick" in pressed) ctx.events.emit("gt.kick", mapOf("attacker" to me))
        if ("cb.tackle" in pressed) ctx.events.emit("gt.tackle", mapOf("attacker" to me))
        return
    }
    aiThrowIn -= dt
    if (aiThrowIn <= 0f) {
        aiThrowIn = dice(ctx).range(prop(ctx, "aiThrowMin", 6f), prop(ctx, "aiThrowMax", 10f))
        ctx.events.emit("snowball.throw", mapOf("thrower" to me, "ai" to true))
    }
    // Kick a racer beside now and then (Brawl.kts decides whether someone is there).
    aiKickIn -= dt
    if (aiKickIn <= 0f) {
        aiKickIn = prop(ctx, "aiKickEvery", 0.5f)
        ctx.events.emit("gt.kick", mapOf("attacker" to me, "ai" to true))
    }
    aiStealIn -= dt
    if (aiStealIn <= 0f) {
        aiStealIn = prop(ctx, "aiStealEvery", 1f)
        ctx.events.emit("gt.tackle", mapOf("attacker" to me, "ai" to true))
    }
}
fun clamp(v: Float, lo: Float, hi: Float) = max(lo, min(hi, v))

fun knockOff(ctx: ScriptContext) {
    if (off) return
    off = true
    offTime = 0f
    wobbleTime = 0f
    asking = 0f
    feetLost = 0f
    gtLost = 0f
    fall = 0f
    noJump(ctx)
    val body = ctx.entity.getComponent(ScriptRigidBody::class)
    val p = Vector3f(fallFrom ?: ctx.entity.transform.position)
    val v = fallSpeed ?: lastV
    fallFrom = null
    fallSpeed = null
    feet.set(p.x, p.y, p.z)
    // Thrown forward and to one side: the GT, which slides better, ends up a little further down. Off a tree or a rock the
    // GT stays there, so the rider bounces back: either way the GT is ahead of them, in view.
    val k = min(if (crashed) 0.4f else 0.6f, (if (crashed) 8f else 14f) / max(sqrt(v.x * v.x + v.z * v.z), 0.1f)) * (if (crashed) -1f else 1f)
    crashed = false
    val w = way(p)
    facing = yawOf(w)
    val inward = if (w[1] > 0f) -2f else 2f
    fling.set(v.x * k - w[3] * inward, 0f, v.z * k + w[2] * inward)
    body?.angularVelocity = Vector3f(0f, 1.2f, 0f)
    ctx.events.emit("gt.knocked_off", ctx.entity.name)
}

// What is below a GT that is off the run: nothing, the valley, or the mountain's sides (the blocks under the slabs).
fun offRun(below: ScriptEntity?) = below == null || below.name == "Valley" || below.name == "Body"

fun noJump(ctx: ScriptContext) {
    overNothing = 0f
    crouching = false
    released = false
    airTime = 0f
    flatHop = false
    setCrouch(ctx, 0f)
}

fun isGt(e: ScriptEntity?) = e != null && e.hasComponent(ScriptVehicle::class)
fun pastEnd(p: Vector3f) = !endless && gates.isNotEmpty() && way(p)[0] > way(gates.last())[0]

// Whether there is run below (or the valley past the finish).
fun onRun(ctx: ScriptContext, p: Vector3f): Boolean {
    val hit = ctx.physics.raycastHit(Vector3f(p.x, p.y + 0.2f, p.z), Vector3f(p.x, p.y - 20f, p.z))
    return !offRun(hit?.entity) || pastEnd(p)
}

// Where a GT at `p` can be ridden from: there, or beside it when something stands in its way; null: nowhere near.
// `stuck`: it gets nowhere where it is: somewhere else, and no kicker before it (too steep from a standstill).
fun clearSpot(ctx: ScriptContext, p: Vector3f, gt: ScriptEntity, stuck: Boolean = false): Vector3f? {
    val sides = if (stuck) (1..9).flatMap { listOf(it * 1.5f, it * -1.5f) } else listOf(0f, 1.5f, -1.5f, 3f, -3f, 4.5f, -4.5f, 6f, -6f)
    val w = way(p)
    for (side in sides) {
        var spot: Vector3f? = null
        var y = p.y
        var clear = true
        for (d in listOf(0f, 3f, 6f)) {
            val q = beside(p, w, side, d)
            val x = q.x
            val z = q.z
            // From a little above the snow; what stands there (a trunk, another GT) is not snow.
            val hit = ctx.physics.raycastHit(Vector3f(x, y + 2.5f, z), Vector3f(x, y - 6f, z))
            val e = hit?.entity
            if (d == 0f && (hit == null || (offRun(e) && !pastEnd(q)))) { clear = false; break }
            if (stuck && isKicker(e)) { clear = false; break }
            if (hit == null) break                              // a gap ahead: the rider's business
            if (e != null && !isGt(e)) { if (underObstacles(e)) { clear = false; break }; y = hit.point.y }
            if (e == null) y = hit.point.y
            // A GT there: on the snow, or up on a log pile or a rock (a ray does not hit the body it starts in)?
            if (hit != null && isGt(e) && underObstacles(ctx.physics.raycastHit(Vector3f(x, hit.point.y - 0.1f, z), Vector3f(x, hit.point.y - 1.5f, z))?.entity)) { clear = false; break }
            if (d == 0f) spot = Vector3f(x, (if (isGt(e)) p.y - 0.3f else y) + 0.5f, z)
            val things = ctx.physics.overlapBox(Vector3f(x, y + 0.8f, z), Vector3f(0.8f, 0.5f, 1.5f), yawOf(w) - 180f)
            if (things.any { underObstacles(it) || it.name.startsWith("Fence") || ((d == 0f || it.name in free) && isGt(it) && it.id != gt.id && it.id != ctx.entity.id) }) { clear = false; break }
        }
        if (clear && spot != null) return spot
    }
    return null
}

// On a GT again, at `p`.
fun sit(ctx: ScriptContext, p: Vector3f) {
    off = false
    asking = 0f
    seated = Vector3f(p)
    dodge = 0f
    dodgeTime = 0f
    wedged = 0f
    noJump(ctx)
}

fun backAtGate(ctx: ScriptContext, body: ScriptRigidBody) {
    resetToCheckpoint(ctx, body)
    sit(ctx, Vector3f(checkpoint.x, checkpoint.y + 0.8f, checkpoint.z))
}

// The rider goes (x, z) m/s for one step: round what stands in the way when `clever`, else along it.
fun go(ctx: ScriptContext, x: Float, z: Float, dt: Float, clever: Boolean): Boolean {
    val speed = sqrt(x * x + z * z)
    if (speed < 0.05f) return false
    val reach = if (clever) 1.4f else 0.5f
    val turns = if (clever) listOf(0f, 40f, 80f, 120f, -40f, -80f, -120f) else listOf(0f, 40f, -40f, 75f, -75f)
    for (t in turns) {
        val a = Math.toRadians((t * turnAside).toDouble()).toFloat()
        val dx = (x * cos(a) - z * sin(a)) / speed
        val dz = (x * sin(a) + z * cos(a)) / speed
        val hit = ctx.physics.raycastHit(Vector3f(feet.x, feet.y + 0.7f, feet.z), Vector3f(feet.x + dx * reach, feet.y + 0.7f, feet.z + dz * reach))
        if (hit != null && !isGt(hit.entity) && hit.entity?.name != "Snowball" && hit.normal.y < 0.6f) continue
        if (clever && t < 0f) turnAside = -turnAside
        val k = if (clever || t == 0f) 1f else cos(a)
        feet.x += dx * speed * k * dt
        feet.z += dz * speed * k * dt
        return true
    }
    return false
}

// One physics step off the GT: the empty GT slides out, the rider tumbles, stands up and runs.
fun onFoot(ctx: ScriptContext, body: ScriptRigidBody, dt: Float) {
    offTime += dt
    asking = max(asking - dt, 0f)
    crouching = false
    released = false
    val me = ctx.entity
    val gt = me.transform.position
    val v = body.linearVelocity
    val s = sqrt(v.x * v.x + v.z * v.z)
    val k = if (s < 0.4f) 0f else max(s * exp(-1.3f * dt) - 4.5f * dt, 0f) / s
    body.linearVelocity = Vector3f(v.x * k, min(v.y, 2f), v.z * k)
    body.angularVelocity = Vector3f(body.angularVelocity).mul(0.98f)
    val auto = isAi(ctx) || ctx.properties["autosteer"] == "true"
    val pilot = if (duo(ctx)) ctx.input.player(0) else ctx.input

    // The rider: tumbles, then runs.
    val w = way(feet)
    var x = 0f
    var z = 0f
    val up = offTime >= prop(ctx, "standUp", 1.5f)
    var goal: String? = null                 // AI: whose GT
    if (!up) {
        if (!go(ctx, fling.x, fling.z, dt, false)) fling.set(0f, 0f, 0f)
        fling.mul(exp(-2.2f * dt))
    } else if (!finished) {
        if (auto) {
            goal = free.entries.filter { (n, e) -> (n != me.name || gtLost <= 0f) && abs(e.transform.position.y - feet.y) < 25f }
                .minByOrNull { (n, e) -> flat(e.transform.position) + if (n == me.name) 0f else 3f }?.key
            free[goal]?.transform?.position?.let { x = it.x - feet.x; z = it.z - feet.z }
        } else {
            val aside = pilot.action("cb.steer")
            // The triggers run too: down the run and back up, as they speed up and brake on the GT.
            val on = clamp(pilot.action("cb.run") + (if (pilot.isActionDown("cb.tuck")) 1f else 0f) - (if (pilot.isActionDown("cb.brake")) 1f else 0f), -1f, 1f)
            x = -w[3] * aside + w[2] * on
            z = w[2] * aside + w[3] * on
            // Running roughly at a free GT close by goes straight to it.
            val near = free.values.map { it.transform.position }.filter { flat(it) < 7f }.minByOrNull { flat(it) }
            if (near != null) {
                val nx = near.x - feet.x
                val nz = near.z - feet.z
                val len = sqrt(x * x + z * z)
                if (len > 0.3f && (x * nx + z * nz) / (len * max(flat(near), 0.01f)) > 0.6f) { x = nx; z = nz }
            }
        }
        val len = sqrt(x * x + z * z)
        if (len > 0.15f) {
            val pace = prop(ctx, "runSpeed", 4.2f) * (if (auto) 1f else min(len, 1f)) * (1f + 0.25f * (x * w[2] + z * w[3]) / len)      // the snow is deeper uphill
            x *= pace / len
            z *= pace / len
            go(ctx, x, z, dt, auto)
            facing = Math.toDegrees(atan2(x, z).toDouble()).toFloat()
        }
    }
    // Down to the snow.
    val below = ctx.physics.raycastHit(Vector3f(feet.x, feet.y + 1f, feet.z), Vector3f(feet.x, feet.y - 60f, feet.z))
    if (below == null && finished) fall = 0f              // out: the slope they lie on goes away behind the others
    else if (below == null || below.point.y < feet.y - 0.3f) {          // a GT too: over their own empty one they hung in the air, too high to get on (CB-15)
        fall += 9.8f * dt
        feet.y = max(feet.y - fall * dt, if (below != null) below.point.y else -Float.MAX_VALUE)
    } else {
        fall = 0f
        if (!isGt(below.entity) && below.entity?.name != "Snowball") feet.y = below.point.y
    }
    feetLost = if (offRun(below?.entity) && !pastEnd(feet)) feetLost + dt else 0f
    gtLost = if (!onRun(ctx, gt)) gtLost + dt else 0f
    ctx.events.emit("gt.on_foot", mapOf("racer" to me.name, "at" to listOf(feet.x, feet.y, feet.z, facing)))
    if (finished) return

    val reset = if (endless) false else if (isAi(ctx)) up && (offTime > prop(ctx, "aiGiveUp", 9f) || goal == null || flat(free.getValue(goal).transform.position) > 45f)
        else "cb.reset" in pressed || (auto && offTime > prop(ctx, "aiGiveUp", 9f))
    if (reset || feetLost > 0.7f || (up && gtLost > 0.7f)) {
        if (!reset) ctx.log.info("GT ${me.name}: the ${if (feetLost > 0.7f) "rider" else "empty GT"} went off the run")
        else {
            ctx.log.info("GT ${me.name}: reset after %.1f s on foot, %.0f m from its GT".format(offTime, flat(gt)))
            ctx.events.emit("gt.reset_manual", me.name)
        }
        backAtGate(ctx, body)
        return
    }
    if (!up || asking > 0f) return
    val reach = prop(ctx, "mountReach", 1.9f)
    fun close(e: ScriptEntity) = flat(e.transform.position) < reach && abs(e.transform.position.y - feet.y) < 2.2f
    if (close(me)) {
        val spot = clearSpot(ctx, gt, me)
        ctx.log.info("GT ${me.name}: back on after %.1f s on foot%s".format(offTime, if (spot == null) ", at the gate: no room there" else ""))
        if (spot == null) { backAtGate(ctx, body); return }
        val down = way(spot)
        body.teleport(spot, Vector3f(0f, yawOf(down), 0f))
        body.linearVelocity = downRun(down, prop(ctx, "mountSpeed", 5f))
        sit(ctx, spot)
        return
    }
    // Someone else's empty GT: the riders change GTs.
    val other = free.entries.firstOrNull { (n, e) -> n != me.name && close(e) && (goal == null || goal == n) } ?: return
    val spot = clearSpot(ctx, other.value.transform.position, other.value) ?: return
    val r = me.transform.rotation
    val there = way(spot)
    val push = downRun(there, prop(ctx, "mountSpeed", 5f))
    val data = mapOf("thief" to me.name, "target" to other.key, "take" to true,
        "to" to listOf(spot.x, spot.y, spot.z, 0f, yawOf(there), 0f, push.x, 0f, push.z),
        "from" to listOf(gt.x, gt.y, gt.z, r.x, r.y, r.z, v.x, v.y, v.z))
    asking = 0.6f
    ctx.log.info("GT ${me.name}: takes the free GT of ${other.key} after %.1f s on foot".format(offTime))
    if (ctx.net.isOnline) ctx.events.emit("net.act", mapOf("event" to "gt.steal", "data" to data))
    else ctx.events.emit("gt.steal", data)
}

fun flat(p: Vector3f): Float = sqrt((p.x - feet.x) * (p.x - feet.x) + (p.z - feet.z) * (p.z - feet.z))

// Whether the run breaks off within 40 m below `p`: from a gate that near nobody gets up the speed to clear a gap.
fun gapAhead(ctx: ScriptContext, p: Vector3f): Boolean {
    if (endless) return false
    var y = p.y
    val w = way(p)
    for (i in 1..16) {
        val q = if (bends) spot(w[0] + i * 2.5f, w[1]) else beside(p, w, 0f, i * 2.5f)
        if (pastEnd(q)) return false
        val hit = ctx.physics.raycastHit(Vector3f(q.x, y + 3f, q.z), Vector3f(q.x, y - 5f, q.z))
        if (hit == null || offRun(hit.entity)) return true
        if (!isGt(hit.entity) && !underObstacles(hit.entity)) y = hit.point.y
    }
    return false
}

fun resetToCheckpoint(ctx: ScriptContext, body: ScriptRigidBody) {
    noJump(ctx)
    val w = way(checkpoint)
    body.teleport(Vector3f(checkpoint.x, checkpoint.y + 0.8f, checkpoint.z), Vector3f(0f, yawOf(w), 0f))
    body.linearVelocity = downRun(w, if (gapAhead(ctx, checkpoint)) prop(ctx, "gapSpeed", 18f) else 4f)
    body.angularVelocity = Vector3f(0f, 0f, 0f)
}

onCreate { ctx ->
    val p = ctx.entity.transform.position
    checkpoint = Vector3f(p.x, p.y, p.z)
    if (ctx.net.isOnline && ctx.entity.name.startsWith("Net_")) {
        val crews = (ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>
        crew = (crews?.getOrNull(ctx.entity.name.removePrefix("Net_").toInt() - 1) as? List<*>)?.map { (it as Number).toInt() } ?: listOf()
    }
    watchLine(ctx)
    var i = 1
    while (true) {
        val g = ctx.scene.find("Gate_$i") ?: break
        gates.add(Vector3f(g.transform.position)); i++
    }
    ctx.scene.find("Finish")?.let { gates.add(Vector3f(it.transform.position)) }
    ctx.events.on("slope.chunk") { m ->
        val map = m as? Map<*, *> ?: return@on
        endless = true
        gates.add(Vector3f((map["x"] as Number).toFloat(), (map["y1"] as Number).toFloat(), (map["z1"] as Number).toFloat()))
    }
    // Without a race manager (a test scene), race at once.
    if (ctx.scene.find("RaceManager") == null) racing = true
    ctx.events.on("race.state") { s ->
        val wasRacing = racing
        racing = s == "racing"
        if (s == "finished") finished = true
        if (racing && !wasRacing) {
            pushOff = true
            aiThrowIn = dice(ctx).range(prop(ctx, "aiThrowMin", 6f), prop(ctx, "aiThrowMax", 10f))
        }
    }
    ctx.events.on("race.checkpoint") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["racer"] != ctx.entity.name) return@on
        checkpoint = Vector3f((map["x"] as Number).toFloat(), (map["y"] as Number).toFloat(), (map["z"] as Number).toFloat())
        (map["gate"] as? Number)?.let { nextGate = it.toInt() }
    }
    ctx.events.on("race.racer_finished") { r -> if (r == ctx.entity.name) finished = true }
    ctx.events.on("snowball.hit") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["target"] != ctx.entity.name || off || !mine(ctx) || finished) return@on
        val now = ctx.time.elapsed
        hitTimes.add(now)
        hitTimes.removeAll { now - it > 4f }
        val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@on
        val v = body.linearVelocity
        body.linearVelocity = Vector3f(v.x * 0.8f, v.y, v.z * 0.8f)
        wobbleTime = 1f
        if (hitTimes.size >= 3) {
            hitTimes.clear()
            knockOff(ctx)
        }
    }
    // A kick: a hard wobble and a speed loss; a kick on a wobbling racer knocks it off.
    ctx.events.on("gt.kicked") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["target"] != ctx.entity.name || off || !racing || finished || !mine(ctx)) return@on
        if (wobbleTime > 0f) { knockOff(ctx); return@on }
        val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@on
        val v = body.linearVelocity
        body.linearVelocity = Vector3f(v.x * 0.85f, v.y, v.z * 0.85f)
        wobbleTime = 1.6f
    }
    ctx.events.on("gt.pace") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["racer"] != ctx.entity.name) return@on
        val t = map["target"]?.toString() ?: ""
        pace = if (t.isEmpty()) null else ctx.scene.find(t)
        paceDx = (map["dx"] as? Number)?.toFloat() ?: 0f
        paceDz = (map["dz"] as? Number)?.toFloat() ?: 0f
    }
    ctx.events.on("avalanche.caught") { n ->
        if (n != ctx.entity.name || !racing || !mine(ctx)) return@on
        if (off) { offTime = min(offTime, 0.3f); fling.set(0f, 0f, 0f) }          // knocked down again
        else if (!finished) knockPending = true
    }
    // Thrown off by a tackle or a steal (applied at the next physics step).
    ctx.events.on("gt.knock") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["target"] == ctx.entity.name && !off && racing && !finished && mine(ctx)) knockPending = true
    }
    ctx.events.on("gt.knocked_off") { n -> ctx.scene.find(n.toString())?.let { free[it.name] = it } }
    for (e in listOf("gt.reset", "racer.gone")) ctx.events.on(e) { n -> free.remove(n.toString()) }
    // A steal, or a free GT taken (online: one the host allowed; each game moves its own GT).
    ctx.events.on("gt.steal") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (!mine(ctx) || !racing || (finished && !off)) return@on
        val thief = map["thief"] == ctx.entity.name
        if (!thief && map["target"] != ctx.entity.name) return@on
        val p = (map[if (thief) "to" else "from"] as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (p.size < 9) return@on
        val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@on
        body.teleport(Vector3f(p[0], p[1] + 0.1f, p[2]), Vector3f(p[3], p[4], p[5]))
        // Landed on an empty GT: it often lies against what threw its rider off.
        if (thief && map["leap"] != null && map["take"] == true) ctx.scene.find(map["target"].toString())?.let { empty ->
            clearSpot(ctx, Vector3f(p[0], p[1], p[2]), empty)?.let { body.teleport(it, Vector3f(0f, yawOf(way(it)), 0f)) }
        }
        val k = if (thief) 1f else 0.5f
        body.linearVelocity = Vector3f(p[6] * k, p[7], p[8] * k)
        gtLost = 0f
        if (thief) {
            // An empty GT hardly moves: a push, as when getting on one's own.
            val push = prop(ctx, "mountSpeed", 5f)
            if (p[6] * p[6] + p[8] * p[8] < push * push) body.linearVelocity = downRun(way(Vector3f(p[0], p[1], p[2])), push).also { it.y = p[7] }
            noJump(ctx)
            wobbleTime = 0f
            hitTimes.clear()
            knockPending = false
            if (off) sit(ctx, Vector3f(p[0], p[1] + 0.1f, p[2]))       // took a free GT; or, online, fell before the host's answer
            return@on
        }
        if (off) return@on                          // already on foot: only the empty GT is another one
        val seat = (map["to"] as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        fallFrom = Vector3f(seat[0], seat[1], seat[2])
        fallSpeed = Vector3f(seat[6], 0f, seat[8])
        knockPending = true
    }
}

// An obstacle hit hard enough knocks the rider off (applied at the next physics step).
onCollisionEnter { ctx, hit ->
    if (!racing || finished || off || !mine(ctx) || !underObstacles(hit.other)) return@onCollisionEnter
    if (ctx.properties["debug"] == "true") ctx.log.info("GT ${ctx.entity.name} hit ${hit.other.name} impulse %.0f".format(hit.impulse))
    if (hit.impulse > prop(ctx, "knockImpulse", 900f)) {
        knockPending = true
        crashed = true
        ctx.log.info("GT ${ctx.entity.name} knocked off by ${hit.other.name} (impulse %.0f)".format(hit.impulse))
    }
}

// Read every frame: a frame has no physics step, one or several, so there a press could be missed or count twice.
onUpdate { ctx, _ ->
    if (!isAi(ctx)) {
        val gunner = if (duo(ctx)) ctx.input.player(1) else ctx.input
        for (a in listOf("cb.throw", "cb.kick", "cb.tackle")) if (gunner.wasActionPressed(a)) taps.add(a)
        if ((if (duo(ctx)) ctx.input.player(0) else ctx.input).wasActionPressed("cb.reset")) taps.add("cb.reset")
    }
    if ((isAi(ctx) && ctx.properties["autosteer"] != "true") || !mine(ctx)) return@onUpdate
    val pilot = if (duo(ctx)) ctx.input.player(0) else ctx.input
    if (pilot.wasActionPressed("cb.jump")) { crouching = true; released = false; charge = 0f }
    if (crouching && !pilot.isActionDown("cb.jump")) { crouching = false; released = true }
}

onFixedUpdate { ctx, dt ->
    pressed = taps.toSet()
    taps.clear()
    if (!mine(ctx)) {                         // another player's GT: its pilot's game rides it
        if (racing && !finished && attacks(ctx)) attack(ctx, dt)        // but this player is its gunner
        return@onFixedUpdate
    }
    val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@onFixedUpdate
    val car = ctx.entity.getComponent(ScriptVehicle::class) ?: return@onFixedUpdate
    car.throttle = 0f
    val v = body.linearVelocity
    val speed = sqrt(v.x * v.x + v.y * v.y + v.z * v.z)

    if (!racing && !finished) {             // countdown: held on the start line
        car.brake = 1f
        car.steering = 0f
        released = false
        body.linearVelocity = Vector3f(0f, min(v.y, 0f), 0f)
        return@onFixedUpdate
    }

    seated?.let {
        seated = null
        ctx.events.emit("gt.reset", ctx.entity.name)
        ctx.events.emit("gt.seated", mapOf("racer" to ctx.entity.name, "at" to listOf(it.x, it.y, it.z)))
    }
    if (off) {
        car.brake = 1f
        car.steering = 0f
        onFoot(ctx, body, dt)
        return@onFixedUpdate
    }
    if (knockPending) {
        knockPending = false
        knockOff(ctx)
        return@onFixedUpdate
    }
    if (pushOff) {                          // GO: the rider pushes off the start line
        pushOff = false
        val f = car.forward
        val push = prop(ctx, "startPush", 7f)
        body.linearVelocity = Vector3f(f.x * push, v.y, f.z * push)
        return@onFixedUpdate
    }

    var steer = 0f
    var tuck = false
    var brake = false
    var reset = false
    val auto = !isAi(ctx) && ctx.properties["autosteer"] == "true"
    if (isAi(ctx) || auto) {
        val pos = ctx.entity.transform.position
        val here = way(pos)
        while (nextGate < gates.size - 1 && (if (bends) way(gates[nextGate])[0] else -gates[nextGate].z) < here[0] - 2f) nextGate++
        var target = if (nextGate < gates.size) Vector3f(gates[nextGate]) else Vector3f(pos.x, pos.y, pos.z - 50f)
        // Look ahead: once lined up with the gate and close to it, start the turn toward the next one.
        val turning = if (bends) bendAhead(here[0], speed) * speed else 0f          // radians a second to follow the run, + = right
        val bend = abs(turning)
        if (bends) target = onLine(here, speed)
        else if (nextGate + 1 < gates.size) {
            val n = gates[nextGate + 1]
            // Through the side of the gate nearer the next one, as anybody would ride it.
            val g = Vector3f(gates[nextGate])
            if (!endless) g.x += clamp((n.x - g.x) * 0.25f, -3f, 3f)
            target = Vector3f(g)
            val near = (pos.z - g.z) / max(speed * 0.7f, 4f)
            if (near < 1f && abs(pos.x - g.x) < 4f) {
                val t = clamp(1f - near, 0f, 0.6f)
                target = Vector3f(g.x + (n.x - g.x) * t, g.y, g.z + (n.z - g.z) * t)
            }
        }
        pace?.let { pt ->
            val pp = pt.transform.position
            val side = if (pp.x > 0f) -paceDx else paceDx
            target = Vector3f(pp.x + side, pp.y, pp.z + paceDz - 12f)
        }
        aiDecisionIn -= dt
        if (aiDecisionIn <= 0f) {
            aiDecisionIn = dice(ctx).range(1f, 3f)
            // Beyond 0..1 this only says yes or no more surely.
            val skill = if (endless || auto) 0.5f else prop(ctx, "aiSkill", 0.5f)
            val lead = if (endless || auto) 0f else (rival ?: ctx.scene.find("Player")?.also { rival = it })?.let { here[0] - way(it.transform.position)[0] } ?: 0f
            aiTuck = dice(ctx).chance(clamp((if (endless) 0.6f else prop(ctx, "aiTuckChance", 0.4f)) + (skill - 0.5f) * 0.6f - lead * prop(ctx, "aiKeepUp", 0.012f), 0f, 1f))
            aiTop = if (endless || auto) 26f else 22f + 4f * skill + clamp(-lead * 0.06f, -4f, 2f)
            aiOffset = dice(ctx).range(-1f, 1f) * prop(ctx, "aiNoise", 0.25f) * 10f * (1.5f - skill)
        }
        val f = car.forward
        // Obstacle ahead (a box along the heading): ride round it on the side away from it.
        probeIn -= dt
        if (probeIn <= 0f) {
            probeIn = 0.1f
            val look = prop(ctx, "aiLookAhead", 24f)
            val fl = max(sqrt(f.x * f.x + f.z * f.z), 0.01f)
            val hx = f.x / fl
            val hz = f.z / fl
            val center = Vector3f(pos.x + hx * (look / 2f + 1.5f), pos.y + 0.6f, pos.z + hz * (look / 2f + 1.5f))
            val yaw = Math.toDegrees(atan2(hx.toDouble(), hz.toDouble())).toFloat()
            val obstacle = ctx.physics.overlapBox(center, Vector3f(1.3f, 0.8f, look / 2f), yaw)
                .firstOrNull { underObstacles(it) || (it.name in free && it.id != ctx.entity.id) }
            if (obstacle != null && dodgeTime <= 0f) {
                val q = obstacle.transform.position
                // Which side of the heading the obstacle is on (+ = right), then aim at the other side.
                val side = (q.x - pos.x) * -hz + (q.z - pos.z) * hx
                dodge = if (side > 0f) -prop(ctx, "aiDodge", 5f) else prop(ctx, "aiDodge", 5f)
                dodgeTime = 0.8f
                if (ctx.properties["debug"] == "true") ctx.log.info("GT ${ctx.entity.name} dodges ${obstacle.name} (side %.1f, dodge %.1f)".format(side, dodge))
            } else if (obstacle != null) dodgeTime = 0.8f      // still ahead: keep riding round it, same side
        }
        if (dodgeTime > 0f) dodgeTime -= dt else dodge = 0f
        // The dodge is sideways to the heading: turn it into world x/z.
        val fl2 = max(sqrt(f.x * f.x + f.z * f.z), 0.01f)
        val rx = -f.z / fl2
        val rz = f.x / fl2
        val dx = target.x - here[3] * aiOffset + rx * dodge - pos.x
        val dz = target.z + here[2] * aiOffset + rz * dodge - pos.z
        // Signed angle from the GT's heading to the target, in the ground plane; positive = target to the right.
        val ang = atan2(dx * -f.z + dz * f.x, dx * f.x + dz * f.z)
        steer = clamp(ang * 2.5f + dodge * 0.12f + turning * 0.6f, -1f, 1f)
        tuck = aiTuck && abs(ang) < 0.2f && bend < 0.5f
        // Where this way passes the next gate, and whether steering alone can still mend it.
        val toGate = if (bends) (way(gates[nextGate])[0] - here[0]) / max(v.x * here[2] + v.z * here[3], 1f) else (pos.z - target.z) / max(-v.z, 1f)
        val drift = if (bends) here[1] + (v.z * here[2] - v.x * here[3]) * toGate - way(gates[nextGate])[1] else pos.x + v.x * toGate - (gates.getOrNull(nextGate)?.x ?: 0f)
        val wide = nextGate < gates.size - 1 && !endless && toGate in 0.1f..1.6f && abs(drift) > 5f
        brake = speed > aiTop || (abs(ang) > 0.5f && speed > 14f) || (wide && speed > 13f) || bend > 0.65f
        if (!finished && isAi(ctx) && ctx.properties["autosteer"] != "true" && pace == null)
            aiJump(ctx, v, abs(ang) < 0.25f && dodge == 0f && wobbleTime <= 0f, dt)
    }
    if (!isAi(ctx)) {
        val pilot = if (duo(ctx)) ctx.input.player(0) else ctx.input
        if (!auto) steer = pilot.action("cb.steer")
        tuck = pilot.isActionDown("cb.tuck")
        brake = pilot.isActionDown("cb.brake") || (auto && brake && ctx.properties["aiBrake"] == "true")
        reset = "cb.reset" in pressed
    }
    if (!finished && attacks(ctx)) attack(ctx, dt)
    if (finished) { steer = 0f; tuck = false; brake = true; crouching = false; released = false }

    // The ground below: ice, its slope, or the valley beside the run.
    val pos = ctx.entity.transform.position
    var fell = false
    groundProbeIn -= dt
    if (groundProbeIn <= 0f) {
        groundProbeIn = 0.1f
        val hit = ctx.physics.raycastHit(Vector3f(pos.x, pos.y + 0.2f, pos.z), Vector3f(pos.x, pos.y - 2f, pos.z))
        onIce = hit?.entity?.name == "Ice"
        if (hit != null) normal = Vector3f(hit.normal)
        val far = hit ?: ctx.physics.raycastHit(Vector3f(pos.x, pos.y - 1f, pos.z), Vector3f(pos.x, pos.y - 60f, pos.z))
        overNothing = if (offRun(far?.entity) && !pastEnd(pos)) overNothing + 0.1f else 0f
        fell = overNothing > prop(ctx, "fallAir", 1.2f) || (hit != null && overNothing > 0f) || airTime > 6f
    }
    // Fell off the run (a gap, over a wall): back at the last gate, as a knock-off.
    if (fell && !finished) {
        ctx.log.info("GT ${ctx.entity.name} fell off the run")
        resetToCheckpoint(ctx, body)
        ctx.events.emit("gt.knocked_off", ctx.entity.name)
        ctx.events.emit("gt.reset", ctx.entity.name)
        return@onFixedUpdate
    }

    if (reset) {
        resetToCheckpoint(ctx, body)
        ctx.events.emit("gt.reset", ctx.entity.name)
        ctx.events.emit("gt.reset_manual", ctx.entity.name)
        return@onFixedUpdate
    }

    // On a slope only something in the way keeps a GT in one place: the brake slows it, it does not hold it. Whoever brakes waits longer.
    if (finished || pos.distance(wedgedAt) > 1.5f) { wedged = 0f; wedgedAt = Vector3f(pos) } else wedged += if (brake) dt / 3f else dt
    if (wedged > prop(ctx, "wedgeTime", 2f)) {
        wedged = 0f
        val spot = clearSpot(ctx, pos, ctx.entity, true)
        if (spot == null) {
            ctx.log.info("GT ${ctx.entity.name}: wedged, no room beside it, back at the gate")
            resetToCheckpoint(ctx, body)
            return@onFixedUpdate
        } else {
            ctx.log.info("GT ${ctx.entity.name}: wedged, hauled clear")
            val down = way(spot)
            body.teleport(spot, Vector3f(0f, yawOf(down), 0f))
            body.linearVelocity = downRun(down, prop(ctx, "mountSpeed", 5f))
            dodgeTime = 0f
            return@onFixedUpdate
        }
    }

    // Steering: full lock at low speed, less at high speed; a wobble shakes it.
    val atSpeed = prop(ctx, "steerAtSpeed", 0.7f)
    val steerScale = 1f - (1f - atSpeed) * clamp(speed / 25f, 0f, 1f)
    if (wobbleTime > 0f) {
        wobbleTime -= dt
        steer += kotlin.math.sin(ctx.time.elapsed * 25f) * 0.6f
    }
    car.steering = clamp(steer * steerScale, -1f, 1f)
    car.brake = if (brake) 0.35f else 0f
    if (ctx.properties["debug"] == "true") {
        debugIn -= dt
        if (debugIn <= 0f) {
            debugIn = 0.25f
            val f = car.forward
            val w = body.angularVelocity
            ctx.log.info("GT ${ctx.entity.name} pos=(%.1f, %.1f) fwd=(%.2f, %.2f) vel=(%.1f, %.1f) yawRate=%.2f steer=%.2f carSteer=%.2f speed=%.1f wheels=${car.groundedWheels} gate=$nextGate".format(
                pos.x, pos.z, f.x, f.z, v.x, v.z, w.y, steer, car.steering, speed))
        }
    }

    // Air drag: what keeps a gravity-driven GT at a sane top speed. Tuck lowers it, braking raises it.
    val k = when {
        brake -> prop(ctx, "brakeDrag", 0.012f)
        tuck -> prop(ctx, "tuckDrag", 0.0026f)
        else -> prop(ctx, "drag", 0.0052f)
    }
    val slow = clamp(1f - k * speed * dt, 0f, 1f)
    val grounded = car.groundedWheels >= 2
    if (car.groundedWheels == 0) airTime += dt
    else if (grounded && airTime > 0f) {
        if (airTime >= 0.3f) {
            val impact = max(-(lastV.x * normal.x + lastV.y * normal.y + lastV.z * normal.z), 0f)
            ctx.events.emit("gt.landed", mapOf("racer" to ctx.entity.name, "impact" to impact, "air" to airTime))
        }
        // A long flight off a lip that lands along the way the GT points is a big jump (a small time bonus).
        val f = car.forward
        val flat = sqrt(v.x * v.x + v.z * v.z) * sqrt(f.x * f.x + f.z * f.z)
        val straight = flat > 0.1f && (v.x * f.x + v.z * f.z) / flat > 0.85f
        if (airTime >= prop(ctx, "bigJumpAir", 0.8f) && !flatHop && straight && wobbleTime <= 0f && !finished)
            ctx.events.emit("gt.big_jump", ctx.entity.name)
        airTime = 0f
        flatHop = false
    }
    lastV = Vector3f(v)
    if (crouching) charge += dt
    val power = clamp((charge - 0.12f) / max(prop(ctx, "jumpCharge", 0.6f) - 0.12f, 0.01f), 0f, 1f)
    val jump = released && (grounded || airTime < 0.12f)       // a moment late at the lip still counts
    released = false
    setCrouch(ctx, if (crouching) 0.5f + 0.5f * power else if (brake) -0.5f else if (tuck) 0.5f else 0f)
    // Runners: on the snow they turn sideways slide into speed along the heading (a sled carves); in the air
    // and on the snow the yaw rate is capped so a lip or a bump does not spin the GT round.
    val w = body.angularVelocity
    val maxYaw = prop(ctx, "maxYawRate", 2.2f)
    if (car.groundedWheels == 0) body.angularVelocity = Vector3f(w.x * 0.9f, w.y * 0.85f, w.z * 0.9f)
    else {
        // Arcade turn assist: the yaw rate follows the steering (steer +1 turns toward +X when facing -Z,
        // a negative yaw rate), weaker at walking pace.
        val turn = prop(ctx, "turnRate", 1.3f) * (if (onIce) prop(ctx, "iceTurn", 0.6f) else 1f) *
            if (brake) prop(ctx, "brakeTurn", 1.35f) else if (tuck) prop(ctx, "tuckTurn", 0.7f) else 1f
        val want = -car.steering * turn * clamp(speed / 6f, 0f, 1f)
        val yaw = w.y + (want - w.y) * clamp(6f * dt, 0f, 1f)
        body.angularVelocity = Vector3f(w.x, clamp(yaw, -maxYaw, maxYaw), w.z)
    }
    var vx = v.x * slow
    var vz = v.z * slow
    if (grounded) {
        val f = car.forward
        val fl = sqrt(f.x * f.x + f.z * f.z)
        if (fl > 0.1f) {
            val fx = f.x / fl
            val fz = f.z / fl
            val along = vx * fx + vz * fz
            val latX = vx - fx * along
            val latZ = vz - fz * along
            val grip = prop(ctx, "runnerGrip", 3f) * if (onIce) prop(ctx, "iceGrip", 0.25f) else 1f
            val g = clamp(grip * dt, 0f, 1f)
            // The sideways part is turned into speed along the heading (sign of the current motion), not lost.
            val latLen = sqrt(latX * latX + latZ * latZ)
            val dir = if (along >= 0f) 1f else -1f
            vx -= latX * g
            vz -= latZ * g
            vx += fx * dir * latLen * g * 0.7f
            vz += fz * dir * latLen * g * 0.7f
        }
    }
    // Pacing: head for the spot at (dx, dz) from the target, at the target's speed (no faster than it + 8 m/s).
    val pt = pace
    if (pt != null && isAi(ctx) && !finished) {
        val pp = pt.transform.position
        val pv = pt.getComponent(ScriptRigidBody::class)?.linearVelocity ?: Vector3f()
        val side = if (pp.x > 0f) -paceDx else paceDx          // the side nearer the middle of the run
        val pos = ctx.entity.transform.position
        val wx = pv.x + clamp((pp.x + side - pos.x) * 1.5f, -8f, 8f)
        val wz = pv.z + clamp((pp.z + paceDz - pos.z) * 1.5f, -8f, 8f)
        val b = clamp(4f * dt, 0f, 1f)
        vx += (wx - vx) * b
        vz += (wz - vz) * b
    }
    if (jump) {
        val hop = prop(ctx, "hopSpeed", 3.5f)
        flatHop = !lipAhead(ctx, v)
        body.linearVelocity = Vector3f(vx, v.y + hop + (prop(ctx, "jumpSpeed", 7f) - hop) * power, vz)
        ctx.events.emit("gt.hop", mapOf("attacker" to ctx.entity.name, "power" to power))
    } else {
        body.linearVelocity = Vector3f(vx, v.y * slow, vz)
    }
    // Last: a landing on a GT moves this body.
    if (airTime > 0.2f && !finished && (!isAi(ctx) || ctx.properties["aiLand"] == "true" || ctx.properties["autosteer"] == "true"))
        ctx.events.emit("gt.flying", mapOf("racer" to ctx.entity.name, "air" to airTime))
}
