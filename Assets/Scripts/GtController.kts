// A GT snow racer: gravity drives it, the rider steers, tucks, brakes, hops and throws snowballs.
// The same script drives the player (ai = false, input actions) and the AI racers (ai = true, gate line).
// Doubles (ctx.saves.data["mode"] == "doubles", player GT only): player 1's gamepad pilots (steer, tuck, brake, jump,
// reset) and player 2's gamepad is the gunner (throw); the keyboard is for single player only.
// Duo in Last One Standing (mode "standing" with ctx.saves.data["duo"]): the same. Online duos: the crew's first player
// pilots and the second is the gunner, each from their own game; when one leaves, the other does both.
// Kick (cb.kick) and tackle (cb.tackle) are the gunner's in doubles; Brawl.kts settles who they hit.
// Ice: on a slab named Ice (a raycast down every 0.1 s) the runners grip `iceGrip` times less and turn slower.
// Falling: airborne longer than `fallAir` seconds (off the run, into a gap) puts the GT back at the last gate.
// Online (NetRace.kts): each player's game rides its own GT; everything here is that GT's only. NetRace moves every other
//   GT along the poses its own game sends.
// Pacing (tutorial, AI only): on gt.pace the GT rides at an offset (dx, dz m) from a target racer, matching its speed.
// Stolen (CB-8): the thief's body takes the target's place and speed; the target's takes the thief's: the GT the thief left,
//   which slides on slower for 2 s until the thrown rider gets on it, there (at the last gate if it hangs in the air or an
//   obstacle is right ahead). The parts of the two GTs and the riders' leap and fall are drawn by Brawl.kts.
// Events in: gt.pace (Map racer/target/dx/dz), avalanche.caught (racer name), race.state (String), race.checkpoint (Map racer/x/y/z), snowball.hit (Map target/thrower),
//   gt.kicked (Map target/attacker), gt.knock (Map target/by), gt.steal (Map thief/target/to/from, see Brawl.kts).
// Contacts: hitting an obstacle (an entity under Obstacles) with an impulse above knockImpulse knocks the rider off;
//   bumps with other GTs, the fences, the snow and the kickers do not.
// Events out: snowball.throw (Map thrower), gt.kick, gt.tackle, gt.hop (Map attacker[, ai]),
//   gt.knocked_off, gt.reset, gt.reset_manual, gt.big_jump (racer name).
// @param ai: Bool = false
// @param drag: Float = 0.0042
// @param tuckDrag: Float = 0.0026
// @param brakeDrag: Float = 0.012
// @param steerAtSpeed: Float = 0.7
// @param hopSpeed: Float = 4.5
// @param knockImpulse: Float = 900.0
// @param bigJumpAir: Float = 0.8
// @param startPush: Float = 7.0
// @param runnerGrip: Float = 3.0
// @param maxYawRate: Float = 2.2
// @param turnRate: Float = 1.3
// @param debug: Bool = false
// @param aiNoise: Float = 0.25
// @param aiThrowMin: Float = 6.0
// @param aiThrowMax: Float = 10.0
// @param aiLookAhead: Float = 24.0
// @param aiDodge: Float = 5.0
// @param aiKickEvery: Float = 0.5
// @param aiStealEvery: Float = 1.0
// @param iceGrip: Float = 0.25
// @param iceTurn: Float = 0.6
// @param fallAir: Float = 2.5

import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

var racing = false
var finished = false
var spinTime = 0f          // > 0 while knocked off (spinning out)
var wobbleTime = 0f        // > 0 while wobbling after a snowball hit
val hitTimes = ArrayList<Float>()
var checkpoint = Vector3f()
var aiThrowIn = 8f
var aiTuck = false
var aiDecisionIn = 0f
var aiOffset = 0f
var gates = ArrayList<ScriptEntity>()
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
var thrown = false          // off by a steal: a GT without a rider until spinTime is over
var onIce = false
var pace: ScriptEntity? = null
var paceDx = 0f
var paceDz = 0f
var iceProbeIn = 0f

fun underObstacles(e: ScriptEntity): Boolean {
    var p: ScriptEntity? = e
    while (p != null) {
        if (p.name == "Obstacles") return true
        p = p.parent
    }
    return false
}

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
        val gunner = if (duo(ctx)) ctx.input.player(1) else ctx.input
        if (gunner.wasActionPressed("cb.throw")) ctx.events.emit("snowball.throw", mapOf("thrower" to me))
        if (gunner.wasActionPressed("cb.kick")) ctx.events.emit("gt.kick", mapOf("attacker" to me))
        if (gunner.wasActionPressed("cb.tackle")) ctx.events.emit("gt.tackle", mapOf("attacker" to me))
        return
    }
    aiThrowIn -= dt
    if (aiThrowIn <= 0f) {
        aiThrowIn = ctx.random.range(prop(ctx, "aiThrowMin", 6f), prop(ctx, "aiThrowMax", 10f))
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
    spinTime = 2f
    wobbleTime = 0f
    ctx.events.emit("gt.knocked_off", ctx.entity.name)
    if (!isAi(ctx)) ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.shake(0.5f)
}

// The thrown rider gets on the GT the thief left, where it is now; false when it cannot be ridden from there.
fun getOn(ctx: ScriptContext, body: ScriptRigidBody, car: ScriptVehicle): Boolean {
    if (car.groundedWheels < 2) return false
    val p = ctx.entity.transform.position
    if (ctx.physics.overlapBox(Vector3f(p.x, p.y + 0.4f, p.z - 4f), Vector3f(1.2f, 0.8f, 4f), 0f).any { underObstacles(it) }) return false
    val vy = body.linearVelocity.y
    body.teleport(Vector3f(p.x, p.y + 0.3f, p.z), Vector3f(0f, 180f, 0f))
    body.linearVelocity = Vector3f(0f, min(vy, 0f), -5f)
    body.angularVelocity = Vector3f(0f, 0f, 0f)
    return true
}

fun resetToCheckpoint(ctx: ScriptContext, body: ScriptRigidBody) {
    body.teleport(Vector3f(checkpoint.x, checkpoint.y + 0.8f, checkpoint.z), Vector3f(0f, 180f, 0f))
    body.linearVelocity = Vector3f(0f, 0f, -4f)
    body.angularVelocity = Vector3f(0f, 0f, 0f)
}

onCreate { ctx ->
    val p = ctx.entity.transform.position
    checkpoint = Vector3f(p.x, p.y, p.z)
    if (ctx.net.isOnline && ctx.entity.name.startsWith("Net_")) {
        val crews = (ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>
        crew = (crews?.getOrNull(ctx.entity.name.removePrefix("Net_").toInt() - 1) as? List<*>)?.map { (it as Number).toInt() } ?: listOf()
    }
    var i = 1
    while (true) {
        val g = ctx.scene.find("Gate_$i") ?: break
        gates.add(g); i++
    }
    ctx.scene.find("Finish")?.let { gates.add(it) }
    aiThrowIn = ctx.random.range(prop(ctx, "aiThrowMin", 6f), prop(ctx, "aiThrowMax", 10f))
    // Without a race manager (a test scene), race at once.
    if (ctx.scene.find("RaceManager") == null) racing = true
    ctx.events.on("race.state") { s ->
        val wasRacing = racing
        racing = s == "racing"
        if (s == "finished") finished = true
        if (racing && !wasRacing) pushOff = true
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
        if (map["target"] != ctx.entity.name || spinTime > 0f || !mine(ctx) || finished) return@on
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
        if (map["target"] != ctx.entity.name || spinTime > 0f || !racing || finished || !mine(ctx)) return@on
        if (wobbleTime > 0f) { knockOff(ctx); return@on }
        val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@on
        val v = body.linearVelocity
        body.linearVelocity = Vector3f(v.x * 0.85f, v.y, v.z * 0.85f)
        wobbleTime = 1.6f
        if (!isAi(ctx)) ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.shake(0.25f)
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
        if (n == ctx.entity.name && spinTime <= 0f && racing && !finished && mine(ctx)) knockPending = true
    }
    // Thrown off by a tackle or a steal (applied at the next physics step).
    ctx.events.on("gt.knock") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["target"] == ctx.entity.name && spinTime <= 0f && racing && !finished && mine(ctx)) knockPending = true
    }
    // A steal (online: one the host allowed; each game moves its own GT).
    ctx.events.on("gt.steal") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (!mine(ctx) || !racing || finished) return@on
        val thief = map["thief"] == ctx.entity.name
        if (!thief && map["target"] != ctx.entity.name) return@on
        val p = (map[if (thief) "to" else "from"] as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (p.size < 9) return@on
        val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@on
        body.teleport(Vector3f(p[0], p[1] + 0.1f, p[2]), Vector3f(p[3], p[4], p[5]))
        val k = if (thief) 1f else 0.5f
        body.linearVelocity = Vector3f(p[6] * k, p[7], p[8] * k)
        airTime = 0f
        if (thief) {
            wobbleTime = 0f
            hitTimes.clear()
            knockPending = false
            thrown = false
            if (spinTime > 0f) { spinTime = 0f; ctx.events.emit("gt.reset", ctx.entity.name) }    // online: fell before the host's answer
            return@on
        }
        thrown = true
        if (spinTime > 0f) spinTime = 2f else knockPending = true
    }
}

// An obstacle hit hard enough knocks the rider off (applied at the next physics step).
onCollisionEnter { ctx, hit ->
    if (!racing || finished || spinTime > 0f || !mine(ctx) || !underObstacles(hit.other)) return@onCollisionEnter
    if (ctx.properties["debug"] == "true") ctx.log.info("GT ${ctx.entity.name} hit ${hit.other.name} impulse %.0f".format(hit.impulse))
    if (hit.impulse > prop(ctx, "knockImpulse", 900f)) {
        knockPending = true
        ctx.log.info("GT ${ctx.entity.name} knocked off by ${hit.other.name} (impulse %.0f)".format(hit.impulse))
    }
}

onFixedUpdate { ctx, dt ->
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
        body.linearVelocity = Vector3f(0f, min(v.y, 0f), 0f)
        return@onFixedUpdate
    }

    // Knocked off: spin out, then back on the track at the last gate.
    if (spinTime > 0f) {
        spinTime -= dt
        car.brake = 1f
        car.steering = 0f
        if (thrown) {
            val slow = 1f - 0.8f * dt
            body.linearVelocity = Vector3f(v.x * slow, v.y, v.z * slow)
        } else body.angularVelocity = Vector3f(0f, 8f, 0f)
        if (spinTime <= 0f) {
            if (!thrown || !getOn(ctx, body, car)) resetToCheckpoint(ctx, body)
            thrown = false
            ctx.events.emit("gt.reset", ctx.entity.name)
        }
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

    var steer: Float
    var tuck: Boolean
    var brake: Boolean
    var jump: Boolean
    var reset: Boolean
    if (isAi(ctx)) {
        val pos = ctx.entity.transform.position
        while (nextGate < gates.size - 1 && gates[nextGate].transform.position.z > pos.z + 2f) nextGate++
        var target = if (nextGate < gates.size) gates[nextGate].transform.position else Vector3f(pos.x, pos.y, pos.z - 50f)
        // Look ahead: once lined up with the gate and close to it, start the turn toward the next one.
        if (nextGate + 1 < gates.size) {
            val g = gates[nextGate].transform.position
            val n = gates[nextGate + 1].transform.position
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
            aiDecisionIn = ctx.random.range(1f, 3f)
            aiTuck = ctx.random.chance(0.6f)
            aiOffset = ctx.random.range(-1f, 1f) * prop(ctx, "aiNoise", 0.25f) * 10f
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
                .firstOrNull { underObstacles(it) }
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
        val dx = target.x + aiOffset + rx * dodge - pos.x
        val dz = target.z + rz * dodge - pos.z
        // Signed angle from the GT's heading to the target, in the ground plane; positive = target to the right.
        val ang = atan2(dx * -f.z + dz * f.x, dx * f.x + dz * f.z)
        steer = clamp(ang * 2.5f + dodge * 0.12f, -1f, 1f)
        tuck = aiTuck && abs(ang) < 0.2f
        brake = speed > 26f || (abs(ang) > 0.5f && speed > 14f)
        jump = false
        reset = false
    } else {
        val pilot = if (duo(ctx)) ctx.input.player(0) else ctx.input
        steer = pilot.action("cb.steer")
        tuck = pilot.isActionDown("cb.tuck")
        brake = pilot.isActionDown("cb.brake")
        jump = pilot.wasActionPressed("cb.jump")
        reset = pilot.wasActionPressed("cb.reset")
    }
    if (!finished && attacks(ctx)) attack(ctx, dt)
    if (finished) { steer = 0f; tuck = false; brake = true; jump = false }

    // Fell off the run (a gap, over a wall): back at the last gate, as a knock-off.
    if (airTime > prop(ctx, "fallAir", 2.5f) && !finished) {
        airTime = 0f
        ctx.log.info("GT ${ctx.entity.name} fell off the run")
        resetToCheckpoint(ctx, body)
        ctx.events.emit("gt.knocked_off", ctx.entity.name)
        ctx.events.emit("gt.reset", ctx.entity.name)
        return@onFixedUpdate
    }
    iceProbeIn -= dt
    if (iceProbeIn <= 0f) {
        iceProbeIn = 0.1f
        val pos = ctx.entity.transform.position
        val hit = ctx.physics.raycastHit(Vector3f(pos.x, pos.y + 0.2f, pos.z), Vector3f(pos.x, pos.y - 2f, pos.z))
        onIce = hit?.entity?.name == "Ice"
    }

    if (reset) {
        resetToCheckpoint(ctx, body)
        ctx.events.emit("gt.reset", ctx.entity.name)
        ctx.events.emit("gt.reset_manual", ctx.entity.name)
        return@onFixedUpdate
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
            val pos = ctx.entity.transform.position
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
        else -> prop(ctx, "drag", 0.0042f)
    }
    val slow = clamp(1f - k * speed * dt, 0f, 1f)
    val grounded = car.groundedWheels >= 2
    // A clean landing after a long air time is a big jump (a small time bonus).
    if (car.groundedWheels == 0) airTime += dt
    else if (grounded) {
        if (airTime >= prop(ctx, "bigJumpAir", 0.8f) && !finished) ctx.events.emit("gt.big_jump", ctx.entity.name)
        airTime = 0f
    }
    // Runners: on the snow they turn sideways slide into speed along the heading (a sled carves); in the air
    // and on the snow the yaw rate is capped so a lip or a bump does not spin the GT round.
    val w = body.angularVelocity
    val maxYaw = prop(ctx, "maxYawRate", 2.2f)
    if (car.groundedWheels == 0) body.angularVelocity = Vector3f(w.x * 0.9f, w.y * 0.85f, w.z * 0.9f)
    else {
        // Arcade turn assist: the yaw rate follows the steering (steer +1 turns toward +X when facing -Z,
        // a negative yaw rate), weaker at walking pace.
        val turn = prop(ctx, "turnRate", 1.3f) * if (onIce) prop(ctx, "iceTurn", 0.6f) else 1f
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
    if (jump && grounded) {
        body.linearVelocity = Vector3f(vx, max(v.y, 0f) + prop(ctx, "hopSpeed", 4.5f), vz)
        ctx.events.emit("gt.hop", mapOf("attacker" to ctx.entity.name))
    } else {
        body.linearVelocity = Vector3f(vx, v.y * slow, vz)
    }
}
