// A GT snow racer: gravity drives it, the rider steers, tucks, brakes, hops and throws snowballs.
// The same script drives the player (ai = false, input actions) and the AI racers (ai = true, gate line).
// Events in: race.state (String), race.checkpoint (Map racer/x/y/z), snowball.hit (Map target/thrower).
// Events out: snowball.throw (Map thrower), gt.knocked_off, gt.reset, gt.reset_manual, gt.big_jump (racer name).
// @param ai: Bool = false
// @param drag: Float = 0.0042
// @param tuckDrag: Float = 0.0026
// @param brakeDrag: Float = 0.012
// @param steerAtSpeed: Float = 0.45
// @param hopSpeed: Float = 4.5
// @param knockDecel: Float = 9.0
// @param bigJumpAir: Float = 0.8
// @param aiNoise: Float = 0.25
// @param aiThrowMin: Float = 6.0
// @param aiThrowMax: Float = 10.0

import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

var racing = false
var finished = false
var lastSpeed = 0f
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

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun isAi(ctx: ScriptContext) = ctx.properties["ai"] == "true"
fun clamp(v: Float, lo: Float, hi: Float) = max(lo, min(hi, v))

fun resetToCheckpoint(ctx: ScriptContext, body: ScriptRigidBody) {
    body.teleport(Vector3f(checkpoint.x, checkpoint.y + 0.8f, checkpoint.z), Vector3f(0f, 180f, 0f))
    body.linearVelocity = Vector3f(0f, 0f, -4f)
    body.angularVelocity = Vector3f(0f, 0f, 0f)
}

onCreate { ctx ->
    val p = ctx.entity.transform.position
    checkpoint = Vector3f(p.x, p.y, p.z)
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
        racing = s == "racing"
        if (s == "finished") finished = true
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
        if (map["target"] != ctx.entity.name || spinTime > 0f) return@on
        val now = ctx.time.elapsed
        hitTimes.add(now)
        hitTimes.removeAll { now - it > 4f }
        val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@on
        val v = body.linearVelocity
        body.linearVelocity = Vector3f(v.x * 0.8f, v.y, v.z * 0.8f)
        wobbleTime = 1f
        if (hitTimes.size >= 3) {
            hitTimes.clear()
            spinTime = 2f
            ctx.events.emit("gt.knocked_off", ctx.entity.name)
        }
    }
}

onFixedUpdate { ctx, dt ->
    val body = ctx.entity.getComponent(ScriptRigidBody::class) ?: return@onFixedUpdate
    val car = ctx.entity.getComponent(ScriptVehicle::class) ?: return@onFixedUpdate
    car.throttle = 0f
    val v = body.linearVelocity
    val speed = sqrt(v.x * v.x + v.y * v.y + v.z * v.z)

    if (!racing && !finished) {             // countdown: held on the start line
        car.brake = 1f
        car.steering = 0f
        body.linearVelocity = Vector3f(0f, min(v.y, 0f), 0f)
        lastSpeed = 0f
        return@onFixedUpdate
    }

    // Knocked off: spin out, then back on the track at the last gate.
    if (spinTime > 0f) {
        spinTime -= dt
        car.brake = 1f
        car.steering = 0f
        body.angularVelocity = Vector3f(0f, 8f, 0f)
        if (spinTime <= 0f) {
            resetToCheckpoint(ctx, body)
            ctx.events.emit("gt.reset", ctx.entity.name)
        }
        lastSpeed = 0f
        return@onFixedUpdate
    }
    // Hitting an obstacle at speed knocks the rider off.
    if (lastSpeed - speed > prop(ctx, "knockDecel", 9f) && lastSpeed > 10f) {
        spinTime = 2f
        ctx.events.emit("gt.knocked_off", ctx.entity.name)
        lastSpeed = 0f
        return@onFixedUpdate
    }
    lastSpeed = speed

    var steer: Float
    var tuck: Boolean
    var brake: Boolean
    var jump: Boolean
    var reset: Boolean
    if (isAi(ctx)) {
        val pos = ctx.entity.transform.position
        while (nextGate < gates.size - 1 && gates[nextGate].transform.position.z > pos.z + 2f) nextGate++
        val target = if (nextGate < gates.size) gates[nextGate].transform.position else Vector3f(pos.x, pos.y, pos.z - 50f)
        aiDecisionIn -= dt
        if (aiDecisionIn <= 0f) {
            aiDecisionIn = ctx.random.range(1f, 3f)
            aiTuck = ctx.random.chance(0.6f)
            aiOffset = ctx.random.range(-1f, 1f) * prop(ctx, "aiNoise", 0.25f) * 10f
        }
        val dx = target.x + aiOffset - pos.x
        val dz = target.z - pos.z
        val f = car.forward
        // Signed angle from the GT's heading to the target, in the ground plane; positive = target to the right.
        val ang = atan2(dx * -f.z + dz * f.x, dx * f.x + dz * f.z)
        steer = clamp(ang * 2.5f, -1f, 1f)
        tuck = aiTuck && abs(ang) < 0.2f
        brake = speed > 26f
        jump = false
        reset = false
        aiThrowIn -= dt
        if (aiThrowIn <= 0f) {
            aiThrowIn = ctx.random.range(prop(ctx, "aiThrowMin", 6f), prop(ctx, "aiThrowMax", 10f))
            ctx.events.emit("snowball.throw", mapOf("thrower" to ctx.entity.name, "ai" to true))
        }
    } else {
        steer = ctx.input.action("cb.steer")
        tuck = ctx.input.isActionDown("cb.tuck")
        brake = ctx.input.isActionDown("cb.brake")
        jump = ctx.input.wasActionPressed("cb.jump")
        reset = ctx.input.wasActionPressed("cb.reset")
        if (ctx.input.wasActionPressed("cb.throw")) ctx.events.emit("snowball.throw", mapOf("thrower" to ctx.entity.name))
    }
    if (finished) { steer = 0f; tuck = false; brake = true; jump = false }

    if (reset) {
        resetToCheckpoint(ctx, body)
        ctx.events.emit("gt.reset", ctx.entity.name)
        ctx.events.emit("gt.reset_manual", ctx.entity.name)
        return@onFixedUpdate
    }

    // Steering: full lock at low speed, less at high speed; a wobble shakes it.
    val atSpeed = prop(ctx, "steerAtSpeed", 0.45f)
    val steerScale = 1f - (1f - atSpeed) * clamp(speed / 25f, 0f, 1f)
    if (wobbleTime > 0f) {
        wobbleTime -= dt
        steer += kotlin.math.sin(ctx.time.elapsed * 25f) * 0.6f
    }
    car.steering = clamp(steer * steerScale, -1f, 1f)
    car.brake = if (brake) 0.35f else 0f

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
    if (jump && grounded) {
        body.linearVelocity = Vector3f(v.x * slow, max(v.y, 0f) + prop(ctx, "hopSpeed", 4.5f), v.z * slow)
    } else {
        body.linearVelocity = Vector3f(v.x * slow, v.y * slow, v.z * slow)
    }
}
