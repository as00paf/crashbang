// TEST NetStanding (Test_NetStanding: a copy of LastStanding whose online GTs ride by themselves): on every game
// - NetWatch: once this player is out while others ride, the camera follows a GT still in play;
// - NetStanding: when the round is over every crew has a place of its own, the lives are 0 to 3, the panel shows, and
//   the list is the same on every game (Tools/net_test.py compares them).
// Events in: race.racer_finished, results.shown.

val gone = HashSet<String>()
var watchIn = -1f
var watched = false
var shown = false
var checked = false

fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun crews(ctx: ScriptContext) = ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>) ?: listOf<Any?>()
fun me(ctx: ScriptContext) = "Net_" + (crews(ctx).indexOfFirst { c -> (c as List<*>).any { (it as Number).toInt() == ctx.net.localPlayer.id } } + 1)

onCreate { ctx ->
    ctx.events.on("race.racer_finished") { n -> gone.add(n.toString()); if (n == me(ctx)) watchIn = 0.5f }
    ctx.events.on("results.shown") { shown = true }
}

onUpdate { ctx, dt ->
    if (!ctx.net.isOnline) return@onUpdate
    if (watchIn > 0f) {
        watchIn -= dt
        val riding = crews(ctx).indices.map { "Net_${it + 1}" }.filter { it !in gone }
        if (watchIn <= 0f && !watched && riding.isNotEmpty()) {
            watched = true
            val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
            if (cam in riding) ctx.log.info("TEST NetWatch: PASS ${me(ctx)} is out and watches $cam")
            else ctx.log.error("TEST NetWatch: FAIL ${me(ctx)} is out, camera on $cam, riding $riding")
        }
    }
    if (checked || !shown) return@onUpdate
    checked = true
    val rows = ((ctx.net.shared["standing"] as? List<*>) ?: listOf<Any?>()).map { r -> (r as List<*>).map { (it as Number).toInt() } }
    val n = crews(ctx).size
    val last = ctx.scene.find("StandingRow$n")?.getComponent(ScriptUiText::class)
    val ok = rows.size == n && rows.map { it[4] }.toSet() == (1..n).toSet() && rows.all { it[1] in 0..3 && it[2] != 0 } &&
        rows.count { it[2] == 3 } <= 1 && ui(ctx, "OnlineResults")?.visible == true && last?.visible == true && last.args[0] == "$n"
    if (ok) ctx.log.info("TEST NetFinish: PASS $rows, last row ${last?.args}")
    else ctx.log.error("TEST NetFinish: FAIL $rows, last row ${last?.args}")
}
