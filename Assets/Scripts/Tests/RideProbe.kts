// Measures the player's ride (Tools/ride_test.py adds it to a race for one run; never in a scene): one RIDE line at the
// finish, or at `timeout`.
// @param timeout: Float = 120.0

import kotlin.math.sqrt

// The course line (Course.kts, CB-19): how far down the run a place is, how far right of its middle, and the way down there (x, z).
// Without one the run goes straight down -Z.
var bends = false
var way: (Vector3f) -> FloatArray = { floatArrayOf(-it.z, it.x, 0f, -1f) }
@Suppress("UNCHECKED_CAST")
fun watchLine(ctx: ScriptContext) {
    ctx.events.on("course.line") { m ->
        val map = m as? Map<*, *> ?: return@on
        bends = true
        way = map["at"] as (Vector3f) -> FloatArray
    }
    ctx.events.emit("course.ask", null)
}

var from = 0f
var racing = false
var t = 0f
var told = false
var top = 0f
var air = 0f
var flight = 0f
var longest = 0f
var knocks = 0
var falls = 0
var bonus = 0
var maxTrauma = 0f
var maxDistance = 0f
var minDistance = 99f
val total = HashMap<String, String>()

fun tell(ctx: ScriptContext, finished: Boolean) {
    if (told) return
    told = true
    val p = ctx.scene.find("Player")!!.transform.position
    ctx.log.info("RIDE ${ctx.scene.name} finished=$finished time=%.1f down=%.0f top=%.1f mean=%.1f air=%.1f longest=%.2f knocks=$knocks bonus=$bonus camera=%.1f..%.1f"
        .format(t, way(p)[0] - from, top, (way(p)[0] - from) / t, air, longest, minDistance, maxDistance))
}

onCreate { ctx ->
    watchLine(ctx)
    ctx.events.on("race.state") { s -> if (s == "racing") { racing = true; from = way(ctx.scene.find("Player")!!.transform.position)[0] } }
    ctx.events.on("gt.knocked_off") { n -> if (n == "Player") knocks++ }
    ctx.events.on("gt.big_jump") { n -> if (n == "Player") bonus++ }
    ctx.events.on("race.racer_finished") { n -> if (n == "Player") tell(ctx, true) }
}

onFixedUpdate { ctx, dt ->
    if (!racing || told) return@onFixedUpdate
    t += dt
    val e = ctx.scene.find("Player") ?: return@onFixedUpdate
    val v = e.getComponent(ScriptRigidBody::class)!!.linearVelocity
    top = maxOf(top, sqrt(v.x * v.x + v.y * v.y + v.z * v.z))
    if (e.getComponent(ScriptVehicle::class)!!.groundedWheels == 0) { air += dt; flight += dt; longest = maxOf(longest, flight) } else flight = 0f
    ctx.scene.find("Camera")?.transform?.position?.distance(e.transform.position)?.let {
        maxDistance = maxOf(maxDistance, it)
        minDistance = minOf(minDistance, it)
    }
    if (t > (ctx.properties["timeout"]?.toFloatOrNull() ?: 120f)) tell(ctx, false)
}
