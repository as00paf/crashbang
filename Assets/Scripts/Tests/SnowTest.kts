// The snow effects (CB-14), in Test_Snow (Bluebird Bowl, the player steers itself): spray and trail on the snow, none in the air, a puff on
// the landing, a burst where a snowball hits, stars that follow a fallen rider and end, no strip across a reset.
// The timeline presses cb.throw, cb.jump and cb.reset. Snow.kts says what it showed (snow.shown).
// Also (CB-15): the front ski and the steering wheel turn the way the player steers, right and left.
import org.joml.Quaternionf
import kotlin.math.abs

var racing = false
var t = 0f
var over = false
val passed = LinkedHashSet<String>()
val need = listOf("spray", "trail", "air", "puff", "burst", "stars", "ring", "ring over", "no strip in between", "trail after", "ski right", "ski left")
var feet: Vector3f? = null
var knockAt = -1f
var resetAt = -1f
var airborne = 0f
var player: ScriptEntity? = null
val strips = ArrayList<ScriptEntity>()
var spray: ScriptParticleEmitter? = null
val rings = ArrayList<ScriptEntity>()
var strange = ""

fun ok(ctx: ScriptContext, what: String) { if (passed.add(what)) ctx.log.info("TEST Snow: $what at %.1f s".format(t)) }
fun flat(a: Vector3f, b: Vector3f) = Vector3f(a.x - b.x, 0f, a.z - b.z).length()

onCreate { ctx ->
    ctx.log.info("TEST Snow: started")
    player = ctx.scene.find("Player")
    ctx.events.on("race.state") { s -> if (s == "racing") racing = true }
    ctx.events.on("gt.on_foot") { m -> ((m as? Map<*, *>)?.takeIf { it["racer"] == "Player" }?.get("at") as? List<*>)?.map { (it as Number).toFloat() }?.let { feet = Vector3f(it[0], it[1], it[2]) } }
    ctx.events.on("gt.reset") { n -> if (n == "Player" && knockAt > 0f) { resetAt = t; feet = null } }
    ctx.events.on("snow.shown") { m ->
        val map = m as Map<*, *>
        val at = Vector3f(map["x"] as Float, map["y"] as Float, map["z"] as Float)
        val p = feet ?: player!!.transform.position
        when (map["kind"]) {
            "puff" -> if (knockAt < 0f && "air" in passed && at.distance(p) < 2.5f) ok(ctx, "puff")
            "burst" -> ok(ctx, "burst")
            "stars" -> if (knockAt > 0f && at.distance(p) < 2.5f) ok(ctx, "stars")
        }
    }
}

onUpdate { ctx, dt ->
    if (!racing || over) return@onUpdate
    t += dt
    val p = player!!.transform.position
    if (strips.isEmpty()) {
        val all = ctx.scene.find("Snow")!!.children
        strips.addAll(all.filter { it.name.startsWith("Snow_Track") })
        spray = all.first { it.name.startsWith("Snow_Spray") }.getComponent(ScriptParticleEmitter::class)      // the first racer's, the player's
        rings.addAll(all.filter { it.name.startsWith("Snow_Stars") }.flatMap { it.children })
    }
    val laid = strips.filter { it.visible }
    val closest = laid.minOfOrNull { flat(it.transform.position, p) - it.transform.scale.z / 2f } ?: 99f
    val wheels = player!!.getComponent(ScriptVehicle::class)!!.groundedWheels
    airborne = if (wheels == 0) airborne + dt else maxOf(airborne - dt * 3f, 0f)
    laid.firstOrNull { it.transform.scale.z > 7f }?.let { strange = "a strip of ${it.transform.scale.z} m" }
    // Forward is +Z and right is -X on a GT.
    val steer = player!!.getComponent(ScriptVehicle::class)!!.steering
    val points = listOf("Ski", "Steer").map { n -> player!!.children.firstOrNull { it.name == n }?.let { Quaternionf(it.transform.orientation).transform(Vector3f(0f, 0f, 1f)).x } ?: 0f }
    if (steer > 0.25f && points.all { it < -0.06f }) ok(ctx, "ski right")
    if (steer < -0.25f && points.all { it > 0.06f }) ok(ctx, "ski left")
    val s = spray!!
    if (t > 2f && knockAt < 0f) {
        if (wheels == 4 && s.emissionRate > 20f && s.particleCount > 3) ok(ctx, "spray")
        if (wheels == 4 && laid.size > 8 && closest < 0.5f) ok(ctx, "trail")
        if (wheels == 0 && airborne > 0.25f && s.emissionRate == 0f && s.particleCount < 5) ok(ctx, "air")
    }
    if (t > 9f && knockAt < 0f && "puff" in passed && "burst" in passed) {
        knockAt = t
        ctx.events.emit("gt.knock", mapOf("target" to "Player", "by" to "SnowTest"))
    }
    if (knockAt > 0f && resetAt < 0f) {
        val ring = rings.firstOrNull { it.getComponent(ScriptParticleEmitter::class)!!.emissionRate > 0f && it.parent!!.transform.position.distance(feet ?: p) < 1.5f }
        if (ring != null) ok(ctx, "ring") else if ("ring" in passed && t > knockAt + 1.4f) ok(ctx, "ring over")
    }
    if (resetAt > 0f && t > resetAt + 2f) {
        if (strange.isEmpty()) ok(ctx, "no strip in between")
        if (closest < 0.5f) ok(ctx, "trail after")
    }
    val left = need.filter { it !in passed }
    if (left.isEmpty()) { over = true; ctx.log.info("TEST Snow: PASS") }
    else if (t > 22f) { over = true; ctx.log.error("TEST Snow: FAIL, not seen: $left $strange") }
}
