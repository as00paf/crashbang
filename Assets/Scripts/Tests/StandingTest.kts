// TEST Standing: Last One Standing (Test_Standing: a copy of LastStanding). The idle player is put out (the
// avalanche or three knock-offs) and the race publishes its result: outcome "out", the position the racers still
// in play left for it, a time. Then the results panel shows "You are out!" and the HUD counted lives and racers in
// play. Racers go out one by one: no place is given twice.

val out = ArrayList<Map<*, *>>()
var result: Map<*, *>? = null
var resultAt = -1f
var checked = false

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)

onCreate { ctx ->
    ctx.events.on("standing.out") { m -> (m as? Map<*, *>)?.let { out.add(it) } }
    ctx.events.on("race.finished") { m -> result = m as? Map<*, *>; resultAt = ctx.time.elapsed }
}

onUpdate { ctx, _ ->
    val r = result
    if (checked || r == null || ctx.time.elapsed < resultAt + 4f) return@onUpdate
    checked = true
    val places = out.map { it["place"] }
    val panel = ctx.scene.find("ResultsPanel")?.getComponent(ScriptUiElement::class)
    val position = (r["position"] as? Number)?.toInt() ?: -1
    val mine = out.firstOrNull { it["racer"] == "Player" }
    val ok = r["outcome"] == "out" && mine != null && mine["place"] == position && places.toSet().size == places.size &&
        panel?.visible == true && text(ctx, "ResultsTitle")?.key == "results.out" &&
        text(ctx, "ResultTime")?.key == "results.lasted" && text(ctx, "PositionText")?.key == "hud.alive" &&
        text(ctx, "GateText")?.key == "hud.lives"
    if (ok) ctx.log.info("TEST Standing: PASS player out in place $position, others out $places")
    else ctx.log.error("TEST Standing: FAIL result $r, out $out, panel ${panel?.visible}, title ${text(ctx, "ResultsTitle")?.key}")
}
