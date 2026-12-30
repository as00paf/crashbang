// TEST Bends (CB-19; Test_Bends, a copy of Yellowpine Pass whose player steers itself; CB-27: Tools/bends_test.py puts it on any mountain
// for one run): the run with bends is ridden to the end in
// every offline mode, one after the other: Mountain Cup and Doubles (the player and five AI racers), Time Trial (alone). Each time
// everybody is past the finish within `limit` s, went through all gates in order, and the player got a result.
// TEST BendsAvalanche: in the last one an avalanche comes late and fast: it stays on the middle of the run, bends included, faces
// down it and stops at the finish.
// TEST BendsRecords: a best time and a ghost from before the bends (put there by this test) do not count, the medal does.
// Events in: course.line, ghost.info, race.*, gt.knocked_off.
// @param limit: Float = 85.0
// @param mountain: String = yellowpine

val modes = listOf("solo", "doubles", "timetrial")
var run = 0
var t = 0f
var racing = false
var oldGhost: Boolean? = null
var newGhost = false
var told = false
var result: Map<*, *>? = null
val gate = HashMap<String, Int>()
val order = ArrayList<String>()           // gates out of order
val done = LinkedHashMap<String, Float>()
var missed = 0
var falls = 0
var at: ((Vector3f) -> FloatArray)? = null
var aside = 0f
var turned = 0f
var from = -1f
var to = 0f

fun mountain(ctx: ScriptContext) = ctx.properties["mountain"] ?: "yellowpine"

onCreate { ctx ->
    run = (ctx.saves.data["bendstest"] as? Number)?.toInt() ?: 0
    if (run == 0) {
        ctx.saves.data["bendstest"] = 1
        ctx.saves.data["mode"] = modes[0]
        ctx.saves.data["progress"] = mapOf(mountain(ctx) to mapOf("bestMs" to 20000L, "medal" to "gold"))
        ctx.saves.data["ghost.${mountain(ctx)}"] = mapOf("ms" to 20000L, "frames" to List(40) { it.toFloat() })
        ctx.scene.restart()
        return@onCreate
    }
    ctx.events.on("course.line") { m -> at = (m as Map<*, *>)["at"] as (Vector3f) -> FloatArray }
    ctx.events.emit("course.ask", null)
    ctx.events.on("race.state") { s -> if (s == "racing") racing = true }
    ctx.events.on("race.gate") { m ->
        val map = m as Map<*, *>
        val who = map["racer"].toString()
        val n = (map["gate"] as Number).toInt()
        if (n != (gate[who] ?: 0) + 1) order.add("$who $n after ${gate[who]}")
        gate[who] = n
        if (map["missed"] == true) missed++
    }
    ctx.events.on("race.racer_finished") { n -> done[n.toString()] = t }
    ctx.events.on("race.finished") { m -> result = m as? Map<*, *> }
    ctx.events.on("ghost.info") { m -> oldGhost = (m as Map<*, *>)["has"] == true }
    ctx.events.on("ghost.saved") { _ -> newGhost = true }
    ctx.events.on("gt.knocked_off") { _ -> falls++ }
}

fun follow(ctx: ScriptContext) {
    val snow = ctx.scene.find("Avalanche") ?: return
    val where = at ?: return
    if (!snow.visible) return
    val w = where(snow.transform.position)
    if (from < 0f) from = w[0]
    to = w[0]
    aside = maxOf(aside, kotlin.math.abs(w[1]))
    val yaw = Math.toRadians(snow.transform.rotation.y.toDouble())
    turned = maxOf(turned, (1.0 - (-Math.sin(yaw) * w[2] - Math.cos(yaw) * w[3])).toFloat())
}

onUpdate { ctx, dt ->
    if (run == 0 || run > modes.size || !racing) return@onUpdate
    t += dt
    follow(ctx)
    val mode = modes[run - 1]
    val limit = ctx.properties["limit"]?.toFloatOrNull() ?: 85f
    val racers = if (mode == "timetrial") listOf("Player") else listOf("Player") + (1..5).map { "Racer_$it" }
    if (!told && ((done.size == racers.size && result != null) || t > limit)) {
        told = true
        val gates = generateSequence(1) { it + 1 }.takeWhile { ctx.scene.find("Gate_$it") != null }.count()
        val lost = racers.filter { it !in done || gate[it] != gates }
        val times = done.entries.joinToString { "${it.key} %.1f".format(it.value) }
        if (lost.isEmpty() && order.isEmpty() && result != null && at != null)
            ctx.log.info("TEST Bends $mode: PASS all ${racers.size} in: $times; $missed gates missed, $falls falls, player ${result!!["time"]} place ${result!!["position"]}")
        else ctx.log.error("TEST Bends $mode: FAIL not in or gates left out: $lost, in: $times, out of order $order, result $result, line ${at != null}")
    }
    if (!told) return@onUpdate
    if (run < modes.size) {
        ctx.saves.data["bendstest"] = run + 1
        ctx.saves.data["mode"] = modes[run]
        ctx.scene.restart()
        run = 0
        return@onUpdate
    }
    if (t < 100f) return@onUpdate
    run = 99
    val kept = (ctx.saves.data["progress"] as? Map<*, *>)?.get(mountain(ctx)) as? Map<*, *>
    if (oldGhost == false && newGhost && ((kept?.get("bestMs") as? Number)?.toLong() ?: 0L) > 20000L && kept?.get("medal") == "gold") ctx.log.info("TEST BendsRecords: PASS best ${kept["bestMs"]} ms, medal kept, new ghost")
    else ctx.log.error("TEST BendsRecords: FAIL old ghost shown $oldGhost, new one saved $newGhost, kept $kept")
    val end = at!!(ctx.scene.find("Finish")!!.transform.position)[0]
    if (from in -30f..60f && to > end - 20f && to < end + 10f && aside < 0.5f && turned < 0.01f && ctx.scene.find("Avalanche")?.visible == false)
        ctx.log.info("TEST BendsAvalanche: PASS from %.0f to %.0f m down, at most %.2f m off the middle".format(from, to, aside))
    else ctx.log.error("TEST BendsAvalanche: FAIL from $from to $to m of $end, $aside m off the middle, turned $turned")
}
