// TEST NetBends (CB-19; Test_NetBends, a copy of Yellowpine Pass whose online GTs ride by themselves; Tools/net_test.py bends; CB-27:
// bends-<Scene> puts it on another mountain for one run): on every
// game of the session
// - NetBends: every GT, also the others' as shown here, went down the whole line: past half of the bends, over the finish, never put
//   more than a moment beside the run;
// - NetFinish: every crew has a result, the same list on every game, and the standings show.
// Events in: course.line, results.shown.

var t = 0f
var at: ((Vector3f) -> FloatArray)? = null
var edge = 22f
var shown = false
var told = false
val far = HashMap<String, Float>()
val beside = HashMap<String, Float>()
val half = HashSet<String>()

onCreate { ctx ->
    ctx.events.on("course.line") { m -> at = (m as Map<*, *>)["at"] as (Vector3f) -> FloatArray; edge = (m["edge"] as Number).toFloat() }
    ctx.events.emit("course.ask", null)
    ctx.events.on("results.shown") { shown = true }
}

onUpdate { ctx, dt ->
    if (!ctx.net.isOnline || told) return@onUpdate
    t += dt
    val n = (((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>) ?: return@onUpdate).size
    val end = at?.invoke(ctx.scene.find("Finish")!!.transform.position)?.get(0) ?: return@onUpdate
    for (i in 1..n) {
        val w = at!!(ctx.scene.find("Net_$i")!!.transform.position)
        far["Net_$i"] = maxOf(far["Net_$i"] ?: 0f, w[0])
        if (kotlin.math.abs(w[1]) > edge + 1f && w[0] < end) beside["Net_$i"] = (beside["Net_$i"] ?: 0f) + dt
        if (w[0] > end * 0.4f && w[0] < end * 0.6f) half.add("Net_$i")
    }
    val results = (ctx.net.shared["results"] as? List<*>) ?: listOf<Any?>()
    if (results.size < n || !shown) return@onUpdate
    told = true
    if (half.size == n && far.values.all { it > end - 5f } && beside.values.all { it < 6f }) ctx.log.info("TEST NetBends: PASS $n GTs down the whole line, beside it $beside s")
    else ctx.log.error("TEST NetBends: FAIL seen as far as $far of $end, half way $half, beside the run $beside s")
    if (ctx.scene.find("OnlineResults")?.getComponent(ScriptUiElement::class)?.visible == true) ctx.log.info("TEST NetFinish: PASS $results, last row ${ctx.scene.find("StandingRow$n")?.getComponent(ScriptUiText::class)?.args}")
    else ctx.log.error("TEST NetFinish: FAIL no standings")
}
