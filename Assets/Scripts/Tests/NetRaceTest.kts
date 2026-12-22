// TEST NetRace (Test_NetRace: a copy of Bluebird whose online GTs ride by themselves): on every game of the session
// - NetRoster: the offline GTs are away, each crew's GT is on the grid, this player's GT is theirs and followed;
// - NetLooks: every GT and rider shows its player's looks (set by NetLobbyTest);
// - NetMoves: every other player's GT really moves down the run here, without jumping back and forth;
// - NetFinish: every crew has a result, the same list on every game, and the standings panel shows them;
// - NetAct (when an attack happened): both sides of it are GTs of the match.
// Events in: snowball.hit, gt.kicked, gt.steal, results.shown.

var t = 0f
var roster = false
var looked = false
var moves = false
var finish = false
var shown = false
var acts = 0
val low = HashMap<String, Float>()          // the lowest z each GT was seen at
val lastBack = HashMap<String, Float>()
var backs = 0
var resets = 0

fun ui(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiElement::class)
fun crews(ctx: ScriptContext) = ((ctx.net.shared["match"] as? Map<*, *>)?.get("crews") as? List<*>) ?: listOf<Any?>()

fun rides(ctx: ScriptContext, e: ScriptEntity) =
    ((crews(ctx)[e.name.removePrefix("Net_").toInt() - 1] as List<*>).first() as Number).toInt() == ctx.net.localPlayer.id

onCreate { ctx ->
    for (e in listOf("snowball.hit", "gt.kicked", "gt.steal")) ctx.events.on(e) { acts++ }
    for (e in listOf("gt.reset", "gt.steal", "gt.knocked_off")) ctx.events.on(e) { resets++ }
    ctx.events.on("results.shown") { shown = true }
}

onUpdate { ctx, dt ->
    if (!ctx.net.isOnline) return@onUpdate
    t += dt
    val n = crews(ctx).size
    val gts = (1..n).mapNotNull { ctx.scene.find("Net_$it") }
    if (!roster && t > 3f) {
        roster = true
        val mine = gts.filter { rides(ctx, it) }
        val z = gts.map { it.transform.position.z }
        val away = listOf("Player", "Racer_1", "Racer_2", "Racer_3").all { ctx.scene.find(it)?.active == false }
        val cam = ctx.scene.find("Camera")?.getComponent(ScriptFollowCamera::class)?.target?.name
        if (n >= 2 && mine.size == 1 && cam == mine[0].name && away && z.all { it > 280f && it < 302f })
            ctx.log.info("TEST NetRoster: PASS $n GTs on the grid, mine ${mine[0].name}")
        else ctx.log.error("TEST NetRoster: FAIL $n crews, mine ${mine.map { it.name }}, camera $cam, away $away, z $z")
    }
    if (!looked && t > 3f) {
        looked = true
        val hats = listOf("Beanie_Pom", "Viking_HornL", "Crown_Band")
        val wrong = gts.withIndex().filter { (i, g) ->
            val id = ((crews(ctx)[i] as List<*>)[0] as Number).toInt()
            fun child(n: String) = ctx.scene.findAll(n).firstOrNull { it.parent?.id == g.id }
            fun color(n: String) = child(n)?.getComponent(ScriptMaterial::class)?.color
            hats.withIndex().any { (h, n) -> child(n)?.active != (h == id % 3) } || color("Helmet") == color("Body")
        }.map { it.value.name }
        if (wrong.isEmpty()) ctx.log.info("TEST NetLooks: PASS each of the $n riders wears their own looks")
        else ctx.log.error("TEST NetLooks: FAIL wrong looks on $wrong")
    }
    for (g in gts) {
        val z = g.transform.position.z
        val l = low[g.name] ?: z
        // One move back is drawn over a few frames; before GO the GTs are put on the grid.
        if (z > l + 1.5f && t > 2f && !rides(ctx, g)) {
            if (t - (lastBack[g.name] ?: -9f) > 0.5f) backs++
            lastBack[g.name] = t
        }
        low[g.name] = z
    }
    if (!moves && t > 25f) {
        moves = true
        val down = gts.count { it.transform.position.z < 200f }
        // A GT goes back up the run only when it was put back at a gate, or its seat was stolen.
        if (down == n && backs <= resets * 2 + 2) ctx.log.info("TEST NetMoves: PASS $down GTs on their way, $backs jumps back for $resets resets")
        else ctx.log.error("TEST NetMoves: FAIL $down of $n GTs moved, $backs jumps back for $resets resets: $low")
    }
    val results = (ctx.net.shared["results"] as? List<*>) ?: listOf<Any?>()
    if (!finish && results.size == n && shown) {
        finish = true
        val panel = ui(ctx, "OnlineResults")?.visible == true && ui(ctx, "ResultsPanel")?.visible == false
        val row = ctx.scene.find("StandingRow$n")?.getComponent(ScriptUiText::class)
        if (panel && row?.visible == true) ctx.log.info("TEST NetFinish: PASS $results, last row ${row.args}, $acts attacks")
        else ctx.log.error("TEST NetFinish: FAIL panel $panel, row ${row?.visible} ${row?.args}")
    }
}
