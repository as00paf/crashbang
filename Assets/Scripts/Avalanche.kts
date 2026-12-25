// Mount CrashBang's finale (CB-3): an avalanche that starts at the top `delay` seconds after GO and chases the pack
// down the run, faster and faster (from `startSpeed` up to `maxSpeed` m/s). A racer inside it (between its front
// and its back) is knocked off; it stops at the finish. Its height follows the run's profile.
// On the endless slope (Last One Standing, CB-12) the profile comes chunk by chunk (slope.chunk, Slope.kts), it never stops, and
// nobody is safe behind it (`sweep`).
// Online it runs on the match clock, the same on every game, and each game judges only its own player's GT.
// On a run with bends (CB-19) it follows the course line (Course.kts) to the finish: `z` is then minus the metres down, and profile and
// stopZ are not used.
// Events in: course.line, slope.chunk (Map z0/y0/z1/y1), race.state, race.racer_finished, racer.gone, gt.on_foot, gt.seated.
// Events out: avalanche.caught (racer name), race.message (player only: hud.avalanche, hud.avalanche_caught).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5
// @param player: String = Player
// @param profile: String =
// @param delay: Float = 6.0
// @param startSpeed: Float = 10.0
// @param maxSpeed: Float = 21.0
// @param accel: Float = 0.5
// @param depth: Float = 8.0
// @param stopZ: Float = -200.0
// @param sweep: Bool = false

val racers = ArrayList<ScriptEntity>()
val done = HashSet<String>()
val immuneUntil = HashMap<String, Float>()
val profile = ArrayList<Pair<Float, Float>>()      // (z, y) points of the run, top first
var racing = false
var t = 0f
var speed = 0f
var z = 0f
var moving = false
var stopped = false

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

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
        z = -way(ctx.entity.transform.position)[0]
        startZ = z
        move(ctx)
    }
    ctx.events.emit("course.ask", null)
}

// Where a racer is: on foot (CB-10) the rider, not the empty GT.
val feet = HashMap<String, Vector3f>()
fun place(e: ScriptEntity) = feet[e.name] ?: e.transform.position
fun watchFeet(ctx: ScriptContext) {
    ctx.events.on("gt.on_foot") { m ->
        val p = ((m as? Map<*, *>)?.get("at") as? List<*>)?.map { (it as? Number)?.toFloat() ?: 0f } ?: return@on
        if (p.size >= 3) feet.getOrPut(m["racer"].toString()) { Vector3f() }.set(p[0], p[1], p[2])
    }
    ctx.events.on("gt.seated") { m -> feet.remove((m as? Map<*, *>)?.get("racer").toString()) }
}

// Who races. Online (NetRace.kts) the match's crews ride Net_1..n and this player's GT is the one of their crew.
fun crews(ctx: ScriptContext) = if (!ctx.net.isOnline) null else
    ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>)?.map { it as List<*> }
fun racerNames(ctx: ScriptContext) = crews(ctx)?.indices?.map { "Net_${it + 1}" }
    ?: (ctx.properties["racers"] ?: "Player").split(",").map { it.trim() }
fun myName(ctx: ScriptContext): String {
    val i = crews(ctx)?.indexOfFirst { c -> c.any { (it as? Number)?.toInt() == ctx.net.localPlayer.id } } ?: -1
    return if (i >= 0) "Net_${i + 1}" else ctx.properties["player"] ?: "Player"
}
// Whether this game rides that GT: online the first player of its crew who is still here does.
fun rides(ctx: ScriptContext, name: String): Boolean {
    val crew = (crews(ctx) ?: return true).getOrNull((name.removePrefix("Net_").toIntOrNull() ?: 0) - 1) ?: return false
    return (crew.firstOrNull { ctx.net.player((it as Number).toInt()) != null } as? Number)?.toInt() == ctx.net.localPlayer.id
}

// Online: how far it is after `s` seconds of moving (the sum the offline steps make).
fun travelled(ctx: ScriptContext, s: Float): Float {
    val v0 = prop(ctx, "startSpeed", 10f)
    val top = prop(ctx, "maxSpeed", 21f)
    val a = maxOf(prop(ctx, "accel", 0.5f), 0.001f)
    val rise = (top - v0) / a
    return if (s <= rise) v0 * s + a * s * s / 2f else v0 * rise + a * rise * rise / 2f + top * (s - rise)
}
var startZ = 0f
var me = "Player"

var at = 0                             // where in the profile it is: it only goes down
fun surfaceY(z: Float): Float {
    if (profile.isEmpty()) return 0f
    if (z >= profile[0].first) return profile[0].second
    if (at >= profile.size || profile[at].first < z) at = 0
    for (i in at until profile.size - 1) {
        at = i
        val (z0, y0) = profile[i]
        val (z1, y1) = profile[i + 1]
        if (z <= z0 && z >= z1) return y0 + (y1 - y0) * (z0 - z) / (z0 - z1)
    }
    return profile.last().second
}

fun move(ctx: ScriptContext) {
    val p = ctx.entity.transform.position
    if (!bends) { p.set(p.x, surfaceY(z), z); return }
    p.set(spot(-z, 0f))
    val w = way(p)
    ctx.entity.transform.rotation.set(0f, Math.toDegrees(kotlin.math.atan2(w[2], w[3]).toDouble()).toFloat() - 180f, 0f)
}

onCreate { ctx ->
    me = myName(ctx)
    for (name in racerNames(ctx)) {
        if ((ctx.saves.data["mode"] == "timetrial" || ctx.net.isOnline) && name != me) continue
        ctx.scene.find(name)?.let { racers.add(it) }
    }
    for (pair in (ctx.properties["profile"] ?: "").split(";")) {
        val parts = pair.split(":")
        if (parts.size == 2) profile.add(Pair(parts[0].toFloat(), parts[1].toFloat()))
    }
    ctx.events.on("slope.chunk") { m ->
        fun n(key: String) = ((m as? Map<*, *>)?.get(key) as? Number)?.toFloat() ?: 0f
        if (profile.isEmpty()) profile.add(Pair(n("z0"), n("y0")))
        profile.add(Pair(n("z1"), n("y1")))
    }
    z = ctx.entity.transform.position.z
    startZ = z
    watchFeet(ctx)
    watchLine(ctx)
    move(ctx)
    ctx.entity.visible = false
    ctx.log.info("Avalanche: ${racers.size} racers, ${profile.size} profile points, waits ${prop(ctx, "delay", 6f)} s")
    ctx.events.on("race.state") { s -> racing = s == "racing" }
    ctx.events.on("race.racer_finished") { n -> done.add(n.toString()) }
    ctx.events.on("racer.gone") { n -> done.add(n.toString()) }
}

onUpdate { ctx, dt ->
    if (!racing || stopped) return@onUpdate
    val go = if (ctx.net.isOnline) (ctx.net.shared["go"] as? Number)?.toDouble() else null
    t = if (go != null) (ctx.net.time - go).toFloat() else t + dt
    if (!moving) {
        if (t < prop(ctx, "delay", 6f)) return@onUpdate
        moving = true
        speed = prop(ctx, "startSpeed", 10f)
        ctx.entity.visible = true
        ctx.events.emit("race.message", "hud.avalanche")
        ctx.log.info("Avalanche: released")
    }
    speed = minOf(speed + prop(ctx, "accel", 0.5f) * dt, prop(ctx, "maxSpeed", 21f))
    z = if (go != null) startZ - travelled(ctx, t - prop(ctx, "delay", 6f)) else z - speed * dt
    move(ctx)
    val half = prop(ctx, "depth", 8f)
    val front = z - half
    val end = if (bends) ctx.scene.find("Finish")?.let { -way(it.transform.position)[0] } else null
    if (front < (end ?: prop(ctx, "stopZ", -200f))) {
        stopped = true
        ctx.entity.visible = false
        ctx.log.info("Avalanche: stopped at the finish")
        return@onUpdate
    }
    // A racer inside the avalanche (between its front and its back) is caught; then it has 4 s to get clear.
    for (r in racers) {
        if (!rides(ctx, r.name)) continue
        if (r.name in done || t < (immuneUntil[r.name] ?: 0f)) continue
        val rz = -way(place(r))[0]
        if ((rz <= z + half || ctx.properties["sweep"] == "true") && rz >= front) {
            immuneUntil[r.name] = t + 4f
            ctx.events.emit("avalanche.caught", r.name)
            if (r.name == me) ctx.events.emit("race.message", "hud.avalanche_caught")
            ctx.log.info("Avalanche: caught ${r.name}")
        }
    }
}
