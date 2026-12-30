// Snow you feel (CB-14), entity Snow of every race scene. Looks only: nothing here changes a race.
// - Spray: powder and grains fly up behind the rear runners of every racer on the snow, and a little powder at the front ski: more with speed, most in a hard turn or on the brake.
// - Trails: three grooves behind every racer, the front ski's in the middle. The run is not terrain, so the engine's trail writer cannot press them: they are strips
//   (Snow_Track.prefab) laid on the snow, the newest one stretched along as the racer rides. `pieces` strips are shared by all; the oldest is
//   used again. A new one begins where the way or the slope bends, so a straight takes few.
// - Puffs on a landing (`landAir` s in the air or more) and under a fall; a burst where a snowball hits; stars off a rider who is knocked off,
//   then round their head until they stand up.
// Everything goes by where the racers are, not by their bodies, so other players' GTs (NetRace.kts) do it too.
// No trail on ice and kickers, a little spray on ice. Beyond `far` m from the camera nothing is drawn.
// Everything is spawned at the start: a spawn during the race would be a stutter.
// Events in: gt.on_foot (Map racer/at), gt.seated, gt.knocked_off, gt.reset, gt.steal, gt.crouch (Map racer/amount: -0.5 braking), snowball.burst (Map x/y/z/racer).
// Events out: snow.shown (Map kind: puff|burst|stars, x/y/z), for the tests.
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param pieces: Int = 220
// @param far: Float = 90.0
// @param landAir: Float = 0.3
// @param starSeconds: Float = 1.3
// @param night: Bool = false

import org.joml.Matrix3f
import org.joml.Quaternionf
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.sin
import kotlin.math.sqrt

// Named in full: an export packs the prefabs a script names.
val SPRAY = "Assets/Prefabs/Snow/Snow_Spray.prefab"
val SPRAY_NIGHT = "Assets/Prefabs/Snow/Snow_Spray_Night.prefab"
val PUFF = "Assets/Prefabs/Snow/Snow_Puff.prefab"
val PUFF_NIGHT = "Assets/Prefabs/Snow/Snow_Puff_Night.prefab"
val BURST = "Assets/Prefabs/Snow/Snow_Burst.prefab"
val BURST_NIGHT = "Assets/Prefabs/Snow/Snow_Burst_Night.prefab"
val STARS = "Assets/Prefabs/Snow/Snow_Stars.prefab"
val TRACK = "Assets/Prefabs/Snow/Snow_Track.prefab"

// A prefab with two emitters: itself and its child. The spray has a third, at the front ski.
class Effect(val entity: ScriptEntity) {
    val main = entity.getComponent(ScriptParticleEmitter::class)
    val second = entity.children.firstOrNull()?.getComponent(ScriptParticleEmitter::class)
    val child = entity.children.firstOrNull()
    val front = entity.children.getOrNull(1)?.getComponent(ScriptParticleEmitter::class)
}

class Rider(val entity: ScriptEntity, val spray: Effect?) {
    val last = Vector3f(entity.transform.position)
    val v = Vector3f()                 // smoothed, m/s
    var turn = 0f                      // how fast the way turns, rad/s, + = left
    var air = 0f
    var brake = false
    var from: Vector3f? = null         // the strip being laid starts here
    val fromUp = Vector3f()
    val dir = Vector3f()               // its way at the start
    var strip: ScriptEntity? = null
    var feet: Vector3f? = null         // off the GT: the rider
}

class Dizzy(val rider: Rider, val effect: Effect) { var t = 0f }

val riders = ArrayList<Rider>()
val strips = ArrayList<ScriptEntity>()
var nextStrip = 0
val pools = HashMap<String, List<Effect>>()
val nextOf = HashMap<String, Int>()
val dizzy = ArrayList<Dizzy>()
val fell = LinkedHashSet<String>()     // knocked off since the last frame
var camera: ScriptEntity? = null

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

// Who races. Online (NetRace.kts) the match's crews ride Net_1..n.
fun racerNames(ctx: ScriptContext): List<String> {
    if (ctx.net.isOnline) ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>)?.let { c -> return c.indices.map { "Net_${it + 1}" } }
    if (ctx.saves.data["mode"] == "timetrial") return listOf(ctx.properties["player"] ?: "Player")
    return (ctx.properties["racers"] ?: "Player").split(",").map { it.trim() }
}

fun effect(ctx: ScriptContext, prefab: String): Effect? =
    ctx.scene.spawn(prefab, Vector3f(ctx.entity.transform.position), ctx.entity)?.let { Effect(it) }

fun show(ctx: ScriptContext, kind: String, at: Vector3f, main: Int, second: Int): Effect? {
    if (!near(ctx, at)) return null
    val pool = pools[kind]?.takeIf { it.isNotEmpty() } ?: return null
    val i = nextOf[kind] ?: 0
    nextOf[kind] = (i + 1) % pool.size
    val e = pool[i]
    e.entity.transform.position.set(at)
    if (main > 0) e.main?.burst(main)
    if (second > 0) e.second?.burst(second)
    ctx.events.emit("snow.shown", mapOf("kind" to kind, "x" to at.x, "y" to at.y, "z" to at.z))
    return e
}

fun near(ctx: ScriptContext, p: Vector3f) = camera?.let { it.transform.position.distance(p) < prop(ctx, "far", 90f) } ?: true

// Turns `e` so that its Y is `y` and its Z as near `z` as that leaves; `along`: its Z is `z` and its Y as near `y`.
fun aim(e: ScriptEntity, y: Vector3f, z: Vector3f, along: Boolean = false) {
    val x = Vector3f(y).cross(z)
    if (x.lengthSquared() < 1e-6f) return
    x.normalize()
    val up = if (along) Vector3f(z).cross(x).normalize() else y
    e.transform.setOrientation(Quaternionf().setFromNormalized(Matrix3f(x, up, if (along) z else Vector3f(x).cross(y).normalize())))
}

fun endTrail(r: Rider) { r.from = null; r.strip = null }

fun lay(ctx: ScriptContext, r: Rider, at: Vector3f, up: Vector3f) {
    val from = r.from
    if (from == null) {
        r.from = Vector3f(at)
        r.fromUp.set(up)
        r.strip = null
        return
    }
    val way = Vector3f(at).sub(from)
    val length = way.length()
    if (length < 0.3f) return
    way.div(length)
    val e = r.strip ?: strips[nextStrip].also {
        nextStrip = (nextStrip + 1) % strips.size
        for (other in riders) if (other.strip === it) endTrail(other)
        r.strip = it
        r.dir.set(0f, 0f, 0f)
        it.visible = true
    }
    if (length > 1f && r.dir.lengthSquared() == 0f) r.dir.set(way)
    val mid = Vector3f(up).add(r.fromUp).normalize()
    e.transform.position.set((from.x + at.x) / 2f + mid.x * 0.02f, (from.y + at.y) / 2f + mid.y * 0.02f, (from.z + at.z) / 2f + mid.z * 0.02f)
    e.transform.scale.set(1f, 1f, length + 0.08f)
    aim(e, mid, way, along = true)
    // The next one from here: it is long, or the way or the snow bends.
    if (length > 5f || (length > 1.2f && (way.dot(r.dir) < 0.9985f || up.dot(r.fromUp) < 0.9985f))) {
        r.from = Vector3f(at)
        r.fromUp.set(up)
        r.strip = null
    }
}

fun ride(ctx: ScriptContext, r: Rider, dt: Float) {
    val p = r.entity.transform.position
    val moved = Vector3f(p).sub(r.last)
    r.last.set(p)
    if (!r.entity.active || !near(ctx, p)) { quiet(r); r.air = 0f; return }
    if (moved.length() > 3f + 60f * dt) { quiet(r); r.v.set(0f, 0f, 0f); r.air = 0f; return }         // put somewhere else
    val before = Vector3f(r.v)
    r.v.lerp(moved.div(dt), 1f - exp(-12f * dt))
    val speed = r.v.length()
    // From its middle: from any higher the ray now and then starts outside the GT's own box and hits that.
    val hit = ctx.physics.raycastHit(Vector3f(p), Vector3f(p.x, p.y - 1.6f, p.z))
    val on = hit?.entity?.name
    // The runners are about 0.5 m below the middle of a GT.
    val down = hit != null && (p.y - hit.point.y) * hit.normal.y < 0.85f
    val snow = down && (hit!!.entity == null || on == "Floor")
    if (!down) {
        r.air += dt
        endTrail(r)
        spray(r, 0f)
        return
    }
    if (r.air >= prop(ctx, "landAir", 0.3f) && r.feet == null && (snow || on == "Ice")) {
        val hard = minOf(r.air, 1.6f)
        show(ctx, "puff", Vector3f(hit!!.point), (14 + 26 * hard).toInt(), (10 + 22 * hard).toInt())
    }
    if (riders.none { it.entity.id == hit?.entity?.id }) r.air = 0f            // on another GT's back: the snow is still to come
    if (r.feet != null || speed < 1f) { spray(r, 0f); if (r.feet != null || !snow) endTrail(r); return }
    val flat0 = sqrt(before.x * before.x + before.z * before.z)
    val flat1 = sqrt(r.v.x * r.v.x + r.v.z * r.v.z)
    val turning = if (flat0 > 2f && flat1 > 2f) (before.z * r.v.x - before.x * r.v.z) / (flat0 * flat1) / dt else 0f
    r.turn += (turning - r.turn) * (1f - exp(-8f * dt))
    if (snow) lay(ctx, r, Vector3f(hit!!.point), Vector3f(hit.normal)) else endTrail(r)
    val fast = ((speed - 3f) / 22f).coerceIn(0f, 1f)
    val carve = ((abs(r.turn) - 0.15f) * 1.6f).coerceIn(0f, 1f) * fast
    val amount = (if (snow) 1f else if (on == "Ice") 0.2f else 0f) * (0.4f * fast + 0.6f * carve + if (r.brake) 0.6f * fast else 0f)
    spray(r, minOf(amount, 1f))
    val e = r.spray?.entity ?: return
    // At the back of the rear runners; up, a little along with the GT, and out of the bend.
    val ahead = Vector3f(r.v).div(speed)
    val left = Vector3f(hit!!.normal).cross(ahead)
    e.transform.position.set(Vector3f(hit.point).add(Vector3f(ahead).mul(-0.95f)).add(Vector3f(hit.normal).mul(0.08f)))
    val up = Vector3f(hit.normal).add(Vector3f(ahead).mul(0.5f)).add(left.mul((-r.turn).coerceIn(-1f, 1f) * 0.9f)).normalize()
    aim(e, up, ahead)
}

fun spray(r: Rider, amount: Float) {
    r.spray?.main?.let { it.emissionRate = 320f * amount }
    r.spray?.second?.let { it.emissionRate = 130f * amount }
    r.spray?.front?.let { it.emissionRate = 70f * amount }
}

fun quiet(r: Rider) { spray(r, 0f); endTrail(r) }

onCreate { ctx ->
    camera = ctx.scene.find("Camera")
    val night = ctx.properties["night"] == "true"
    for (n in racerNames(ctx)) ctx.scene.find(n)?.let { riders.add(Rider(it, effect(ctx, if (night) SPRAY_NIGHT else SPRAY))) }
    pools["puff"] = (1..4).mapNotNull { effect(ctx, if (night) PUFF_NIGHT else PUFF) }
    pools["burst"] = (1..4).mapNotNull { effect(ctx, if (night) BURST_NIGHT else BURST) }
    pools["stars"] = (1..4).mapNotNull { effect(ctx, STARS) }
    for (i in 1..maxOf(prop(ctx, "pieces", 220f).toInt(), riders.size + 1)) ctx.scene.spawn(TRACK, Vector3f(ctx.entity.transform.position), ctx.entity)?.let { it.visible = false; strips.add(it) }
    ctx.log.info("Snow: ${riders.size} racers, ${strips.size} pieces of trail")
    fun rider(n: Any?) = riders.firstOrNull { it.entity.name == n }
    fun of(m: Any?, key: String) = (m as? Map<*, *>)?.get(key)
    ctx.events.on("gt.crouch") { m -> rider(of(m, "racer"))?.brake = ((of(m, "amount") as? Number)?.toFloat() ?: 0f) < 0f }
    ctx.events.on("gt.on_foot") { m ->
        val p = (of(m, "at") as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f }?.takeIf { it.size >= 3 } ?: return@on
        rider(of(m, "racer"))?.let { r -> (r.feet ?: Vector3f().also { r.feet = it }).set(p[0], p[1], p[2]) }
    }
    ctx.events.on("gt.seated") { m -> rider(of(m, "racer"))?.let { it.feet = null; endTrail(it) } }
    ctx.events.on("gt.knocked_off") { n -> fell.add(n.toString()) }
    // Off the run and put back at a gate at once: nobody fell in the snow.
    ctx.events.on("gt.reset") { n -> fell.remove(n.toString()); rider(n)?.let { it.feet = null; endTrail(it) } }
    ctx.events.on("gt.steal") { m -> for (k in listOf("thief", "target")) rider(of(m, k))?.let { endTrail(it) } }
    ctx.events.on("racer.gone") { n -> riders.removeAll { r -> (r.entity.name == n).also { if (it) quiet(r) } } }
    ctx.events.on("snowball.burst") { m ->
        fun c(k: String) = (of(m, k) as? Number)?.toFloat() ?: 0f
        val hit = of(m, "racer") == true
        show(ctx, "burst", Vector3f(c("x"), c("y"), c("z")), if (hit) 22 else 12, if (hit) 26 else 14)
    }
}

onUpdate { ctx, dt ->
    if (dt <= 0f || strips.isEmpty()) return@onUpdate
    for (r in riders) ride(ctx, r, dt)
    for (n in fell) {
        val r = riders.firstOrNull { it.entity.name == n } ?: continue
        val p = Vector3f(r.feet ?: r.entity.transform.position)
        show(ctx, "puff", p, 30, 24)
        show(ctx, "stars", Vector3f(p.x, p.y + 0.9f, p.z), 9, 0)?.let { e -> dizzy.removeAll { it.effect === e }; dizzy.add(Dizzy(r, e)) }
    }
    fell.clear()
    // Round the head of who lies there.
    dizzy.removeAll { d ->
        d.t += dt
        val feet = d.rider.feet
        val over = d.t > prop(ctx, "starSeconds", 1.3f) || (feet == null && d.t > 0.2f)
        if (feet != null) {
            d.effect.entity.transform.position.set(feet.x, feet.y + 0.9f, feet.z)
            d.effect.child?.transform?.position?.set(0.55f * cos(d.t * 9f), 0f, 0.55f * sin(d.t * 9f))
        }
        d.effect.second?.emissionRate = if (over || d.t < 0.35f) 0f else 16f
        over
    }
}
