// Mount CrashBang's finale (CB-3): an avalanche that starts at the top `delay` seconds after GO and chases the pack
// down the run, faster and faster (from `startSpeed` up to `maxSpeed` m/s). A racer inside it (between its front
// and its back) is knocked off; it stops at the finish. Its height follows the run's profile.
// Events in: race.state, race.racer_finished.
// Events out: avalanche.caught (racer name), race.message (player only: hud.avalanche, hud.avalanche_caught).
// @param racers: String = Player,Racer_1,Racer_2,Racer_3
// @param player: String = Player
// @param profile: String =
// @param delay: Float = 6.0
// @param startSpeed: Float = 10.0
// @param maxSpeed: Float = 21.0
// @param accel: Float = 0.5
// @param depth: Float = 8.0
// @param stopZ: Float = -200.0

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

fun surfaceY(z: Float): Float {
    if (profile.isEmpty()) return 0f
    if (z >= profile[0].first) return profile[0].second
    for (i in 0 until profile.size - 1) {
        val (z0, y0) = profile[i]
        val (z1, y1) = profile[i + 1]
        if (z <= z0 && z >= z1) return y0 + (y1 - y0) * (z0 - z) / (z0 - z1)
    }
    return profile.last().second
}

fun place(ctx: ScriptContext) {
    val p = ctx.entity.transform.position
    p.set(p.x, surfaceY(z), z)
}

onCreate { ctx ->
    for (name in (ctx.properties["racers"] ?: "Player").split(",")) {
        if (ctx.saves.data["mode"] == "timetrial" && name.trim() != (ctx.properties["player"] ?: "Player")) continue
        ctx.scene.find(name.trim())?.let { racers.add(it) }
    }
    for (pair in (ctx.properties["profile"] ?: "").split(";")) {
        val parts = pair.split(":")
        if (parts.size == 2) profile.add(Pair(parts[0].toFloat(), parts[1].toFloat()))
    }
    z = ctx.entity.transform.position.z
    place(ctx)
    ctx.entity.visible = false
    ctx.log.info("Avalanche: ${racers.size} racers, ${profile.size} profile points, waits ${prop(ctx, "delay", 6f)} s")
    ctx.events.on("race.state") { s -> racing = s == "racing" }
    ctx.events.on("race.racer_finished") { n -> done.add(n.toString()) }
}

onUpdate { ctx, dt ->
    if (!racing || stopped) return@onUpdate
    t += dt
    if (!moving) {
        if (t < prop(ctx, "delay", 6f)) return@onUpdate
        moving = true
        speed = prop(ctx, "startSpeed", 10f)
        ctx.entity.visible = true
        ctx.events.emit("race.message", "hud.avalanche")
        ctx.log.info("Avalanche: released")
    }
    speed = minOf(speed + prop(ctx, "accel", 0.5f) * dt, prop(ctx, "maxSpeed", 21f))
    z -= speed * dt
    place(ctx)
    val half = prop(ctx, "depth", 8f)
    val front = z - half
    if (front < prop(ctx, "stopZ", -200f)) {
        stopped = true
        ctx.entity.visible = false
        ctx.log.info("Avalanche: stopped at the finish")
        return@onUpdate
    }
    // A racer inside the avalanche (between its front and its back) is caught; then it has 4 s to get clear.
    val player = ctx.properties["player"] ?: "Player"
    for (r in racers) {
        if (r.name in done || t < (immuneUntil[r.name] ?: 0f)) continue
        val rz = r.transform.position.z
        if (rz <= z + half && rz >= front) {
            immuneUntil[r.name] = t + 4f
            ctx.events.emit("avalanche.caught", r.name)
            if (r.name == player) ctx.events.emit("race.message", "hud.avalanche_caught")
            ctx.log.info("Avalanche: caught ${r.name}")
        }
    }
}
