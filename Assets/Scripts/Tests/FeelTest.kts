// The riding feel in one mode (CB-9), on a test copy of its scene:
// - FeelJump: the GT this player rides makes a full held jump (`air` s or more in the air). With `hops` above 0 it jumps
//   exactly that often (doubles: the gunner's button and the keyboard do nothing).
//   Online the host's player jumps: the host tells when, and every other game must have seen that GT that high then.
// - FeelView (CB-20): at some moment the GT the camera follows is so fast that the view is `opens` degrees wider, and the camera
//   is no further behind than its distance and maxTrail (and 1.5 m of height). A script cannot read the widened field of view:
//   it is worked out from the body's speed, as the engine does. Online that covers a gunner, whose GT another game moves.
// Logs "TEST FeelJump: PASS", "TEST FeelView: PASS" or a FAIL line at `seconds`.
// @param seconds: Float = 30.0
// @param air: Float = 1.0
// @param opens: Float = 8.0
// @param hops: Int = 0

var racing = false
var t = 0f
var hops = 0
var best = 0f
var power = 0f
var tookOff = 0.0
var jumpTold = false
var viewTold = false
var widest = 0f
var seen = HashSet<Double>()                              // jumps the host told of
val heights = ArrayList<Pair<Double, Float>>()            // match time -> how high the host's GT was here

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun online(ctx: ScriptContext) = ctx.net.isOnline
fun rider(ctx: ScriptContext) = if (online(ctx)) "Net_1" else "Player"

fun height(ctx: ScriptContext, e: ScriptEntity): Float {
    val p = e.transform.position
    val hit = ctx.physics.raycastHit(Vector3f(p.x, p.y - 0.4f, p.z), Vector3f(p.x, p.y - 30f, p.z)) ?: return 0f
    return p.y - hit.point.y
}

onCreate { ctx ->
    if (ctx.scene.find("RaceManager") == null) racing = true
    ctx.events.on("race.state") { s -> if (s == "racing") racing = true }
    ctx.events.on("gt.hop") { m ->
        val map = m as Map<*, *>
        if (map["attacker"] == rider(ctx)) { hops++; power = (map["power"] as Number).toFloat(); tookOff = ctx.net.time }
    }
    ctx.events.on("gt.landed") { m ->
        val map = m as Map<*, *>
        val air = (map["air"] as Number).toFloat()
        if (map["racer"] != rider(ctx) || power < 0.9f || (online(ctx) && !ctx.net.isHost)) return@on
        power = 0f
        best = maxOf(best, air)
        if (online(ctx) && air >= prop(ctx, "air", 1f)) ctx.net.shared["test.jump"] = listOf(tookOff, ctx.net.time)
    }
}

onUpdate { ctx, dt ->
    if (!racing) return@onUpdate
    t += dt
    val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)
    if (cam != null) {
        val speed = cam.target?.getComponent(ScriptRigidBody::class)?.linearVelocity?.length() ?: 0f
        val wider = cam.speedFov * (speed / cam.speedFovAt).coerceAtMost(1f)
        val away = cam.target?.transform?.position?.distance(ctx.scene.find("Camera")!!.transform.position) ?: 99f
        widest = maxOf(widest, wider)
        if (!viewTold && wider >= prop(ctx, "opens", 8f) && cam.maxTrail > 0f && away < cam.distance + cam.maxTrail + 1.5f) {
            viewTold = true
            ctx.log.info("TEST FeelView: PASS %.1f degrees wider at %.1f m/s, %.1f m from ${cam.target?.name}".format(wider, speed, away))
        }
    }
    val last = t > prop(ctx, "seconds", 30f)
    val far = online(ctx) && !ctx.net.isHost
    if (far && !jumpTold) {
        ctx.scene.find(rider(ctx))?.let { heights.add(ctx.net.time to height(ctx, it)) }
        val jump = (ctx.net.shared["test.jump"] as? List<*>)?.map { (it as Number).toDouble() }
        if (jump != null && ctx.net.time > jump[1] + 1.0 && seen.add(jump[0])) {
            val high = heights.filter { it.first in jump[0]..(jump[1] + 0.7) }.maxOfOrNull { it.second } ?: 0f
            if (high > 1.7f) { jumpTold = true; ctx.log.info("TEST FeelJump: PASS saw the host's GT %.1f m up".format(high)) }
        }
    } else if (!jumpTold && best >= prop(ctx, "air", 1f) && (last || prop(ctx, "hops", 0f) == 0f)) {
        jumpTold = true
        if (prop(ctx, "hops", 0f) > 0f && hops != prop(ctx, "hops", 0f).toInt()) ctx.log.error("TEST FeelJump: FAIL $hops jumps")
        else ctx.log.info("TEST FeelJump: PASS %.2f s in the air, $hops jumps".format(best))
    }
    if (!last) return@onUpdate
    if (!jumpTold) { jumpTold = true; ctx.log.error("TEST FeelJump: FAIL best held jump %.2f s, $hops jumps, told ${seen.size}".format(best)) }
    if (!viewTold) { viewTold = true; ctx.log.error("TEST FeelView: FAIL at most %.1f degrees wider with the camera near enough".format(widest)) }
}
