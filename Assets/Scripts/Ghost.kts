// Time Trial ghost (CB-3): in Time Trial (ctx.saves.data["mode"] == "timetrial") this entity replays the player's
// best run on this mountain, and the run being ridden is recorded (position and heading every `step` seconds).
// A finish faster than the stored ghost replaces it (ctx.saves.data["ghost.<mountain>"] = {ms, frames}) and the
// save slot is written. In the other modes the ghost stays hidden and nothing is recorded.
// Events in: race.state, race.racer_finished, race.finished.
// Events out: ghost.info (Map has/bestMs, on the first frame), ghost.saved (Map ms).
// @param mountain: String = bluebird
// @param player: String = Player
// `course` (CB-19) goes up when the run is rebuilt: a ghost of another course would ride through the mountain, so it is left out.
// @param course: Int = 1
// @param step: Float = 0.1
// @param slot: String = profile

var active = false
var racing = false
var recording = true
var t = 0f
var sampleIn = 0f
val record = ArrayList<Any?>()            // x, y, z, yaw per sample
var replay: List<*> = listOf<Any?>()
var player: ScriptEntity? = null
var infoPending: Map<String, Any?>? = null      // sent on the first update, once every script listens

fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def
fun key(ctx: ScriptContext) = "ghost." + (ctx.properties["mountain"] ?: "bluebird")
fun stored(ctx: ScriptContext) = (ctx.saves.data[key(ctx)] as? Map<*, *>)?.takeIf { ((it["course"] as? Number)?.toInt() ?: 1) == course(ctx) }
fun course(ctx: ScriptContext) = ctx.properties["course"]?.toIntOrNull() ?: 1
fun num(v: Any?) = (v as? Number)?.toFloat() ?: 0f

onCreate { ctx ->
    active = ctx.saves.data["mode"] == "timetrial" && !ctx.net.isOnline
    player = ctx.scene.find(ctx.properties["player"] ?: "Player")
    val stored = stored(ctx)
    replay = (stored?.get("frames") as? List<*>) ?: listOf<Any?>()
    ctx.entity.visible = false
    if (!active) return@onCreate
    val best = (stored?.get("ms") as? Number)?.toLong() ?: -1L
    infoPending = mapOf("has" to (replay.size >= 4), "bestMs" to best)
    ctx.log.info("Ghost: ${replay.size / 4} samples, best ${if (best >= 0) "$best ms" else "none"}")
    ctx.events.on("race.state") { s ->
        racing = s == "racing"
        if (racing && replay.size >= 4) ctx.entity.visible = true
    }
    ctx.events.on("race.racer_finished") { r -> if (r == player?.name) recording = false }
    ctx.events.on("race.finished") { m ->
        val ms = ((m as? Map<*, *>)?.get("timeMs") as? Number)?.toLong() ?: return@on
        val old = (stored(ctx)?.get("ms") as? Number)?.toLong() ?: Long.MAX_VALUE
        if (ms >= old || record.isEmpty()) return@on
        ctx.saves.data[key(ctx)] = hashMapOf<String, Any?>("ms" to ms, "course" to course(ctx), "frames" to ArrayList(record))
        if (!ctx.saves.save(ctx.properties["slot"] ?: "profile")) ctx.log.warn("Ghost: could not write the save slot")
        ctx.events.emit("ghost.saved", mapOf("ms" to ms))
        ctx.log.info("Ghost: new best $ms ms (${record.size / 4} samples) saved")
    }
}

onUpdate { ctx, dt ->
    infoPending?.let { ctx.events.emit("ghost.info", it); infoPending = null }
    if (!active || !racing) return@onUpdate
    t += dt
    val step = prop(ctx, "step", 0.1f)
    // Record the player.
    val p = player
    if (recording && p != null) {
        sampleIn -= dt
        if (sampleIn <= 0f) {
            sampleIn += step
            val q = p.transform.position
            record.add(q.x); record.add(q.y); record.add(q.z); record.add(p.transform.rotation.y)
        }
    }
    // Replay the stored run: interpolate between the two samples around t; stop at its last sample.
    val n = replay.size / 4
    if (n < 2) return@onUpdate
    val f = t / step
    val i = minOf(f.toInt(), n - 2)
    val a = if (f.toInt() >= n - 1) 1f else f - i
    fun at(k: Int, c: Int) = num(replay[k * 4 + c])
    val pos = ctx.entity.transform.position
    pos.set(at(i, 0) + (at(i + 1, 0) - at(i, 0)) * a, at(i, 1) + (at(i + 1, 1) - at(i, 1)) * a,
        at(i, 2) + (at(i + 1, 2) - at(i, 2)) * a)
    ctx.entity.transform.rotation.set(0f, at(i, 3), 0f)
}
