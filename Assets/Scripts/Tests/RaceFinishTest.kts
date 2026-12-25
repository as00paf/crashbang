// TEST RaceFinish: the player's GT reaches the finish and the race publishes a result (time, position, medal).
// TEST SameResult (CB-22): the position and the time are the same everywhere. From the player's finish on, the HUD counts the
//   penalties in; with the results, HUD, panel and the saved best time (ms cut to hundredths) agree.
// TEST HudOutline (CB-25): every HUD text has the engine's outline (white and yellow on snow).
// TEST ResultsPanel: then the results panel shows (the HUD's resultsDelay is 1 s here) with Race again focused.
// TEST BoardSubmit: the leaderboard (Leaderboard.kts with source = fake: never the live service) takes the time and
//   loads the top 10 with the player's row in it (the fake's rivals start at 0:41.25, so a ~46 s run ranks 2 to 11).
// TEST BoardPanel: the board panel shows with the results, the player's row yellow with the race time.
// @param timeout: Float = 60.0
// @param panelAfter: Float = 2.0

var done = false
var finishedAt = -1f
var panelChecked = false
var raceTime = ""
var result: Map<*, *>? = null
var hudAtFinish: List<String>? = null           // the HUD's position in the last frame before the result
var submittedRank = -1
var loadedRank = -1

fun boardEvents(ctx: ScriptContext) {
    ctx.events.on("board.submitted") { m ->
        val map = m as? Map<*, *> ?: return@on
        submittedRank = (map["rank"] as? Number)?.toInt() ?: -1
        if (map["board"] == "bluebird.time" && map["ok"] == true && map["improved"] == true && submittedRank >= 1)
            ctx.log.info("TEST BoardSubmit: PASS submitted to bluebird.time, rank $submittedRank")
        else ctx.log.error("TEST BoardSubmit: FAIL submit answered $map")
    }
    ctx.events.on("board.loaded") { m ->
        val map = m as? Map<*, *> ?: return@on
        loadedRank = (map["rank"] as? Number)?.toInt() ?: -1
        val count = (map["count"] as? Number)?.toInt() ?: 0
        if (count == 10 && loadedRank == submittedRank) ctx.log.info("TEST BoardSubmit: PASS top 10 loaded, me #$loadedRank")
        else ctx.log.error("TEST BoardSubmit: FAIL loaded $map after rank $submittedRank")
    }
}

fun args(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)?.args
fun cut(ms: Long) = "%d:%02d.%02d".format(ms / 60000, ms / 1000 % 60, ms / 10 % 100)

fun sameResult(ctx: ScriptContext) {
    val r = result ?: return
    val place = listOf(r["position"].toString(), r["racers"].toString())
    val best = ((ctx.saves.data["progress"] as? Map<*, *>)?.get("bluebird") as? Map<*, *>)?.get("bestMs") as? Number
    val time = listOf(cut(best?.toLong() ?: -1L))
    val places = mapOf("HUD before the result" to hudAtFinish, "HUD" to args(ctx, "PositionText"),
        "panel" to args(ctx, "ResultPosition"))
    val times = mapOf("HUD" to args(ctx, "TimeText"), "panel" to args(ctx, "ResultTime"))
    val wrong = places.filter { it.value != place } + times.filter { it.value != time }
    if (wrong.isEmpty()) ctx.log.info("TEST SameResult: PASS ${place.joinToString(" of ")} and ${time[0]} everywhere")
    else ctx.log.error("TEST SameResult: FAIL position $place, best time $time, but $wrong")
}

fun hudOutline(ctx: ScriptContext) {
    val names = listOf("TimeText", "GateText", "PositionText", "SnowballText", "CountdownText", "MessageText", "RolesText")
    val bare = names.filter { n -> ctx.scene.find(n)?.getComponent(ScriptUiText::class).let { it == null || it.outlineWidth <= 0f } }
    if (bare.isEmpty()) ctx.log.info("TEST HudOutline: PASS on all ${names.size} texts")
    else ctx.log.error("TEST HudOutline: FAIL no outline on $bare")
}

onCreate { ctx ->
    ctx.log.info("TEST RaceFinish: started")
    boardEvents(ctx)
    ctx.events.on("race.finished") { m ->
        if (done) return@on
        done = true
        val map = m as? Map<*, *>
        result = map
        if (map == null || map["time"] == null || map["position"] == null || map["medal"] == null) {
            ctx.log.error("TEST RaceFinish: FAIL result incomplete: $m")
        } else {
            finishedAt = ctx.time.elapsed
            raceTime = map["time"].toString()
            ctx.log.info("TEST RaceFinish: PASS race finished in ${map["time"]}, position ${map["position"]} of ${map["racers"]}, missed ${map["penalties"]}, medal ${map["medal"]}")
        }
    }
}

onUpdate { ctx, dt ->
    if (!done) hudAtFinish = args(ctx, "PositionText")
    if (finishedAt >= 0f && !panelChecked &&
        ctx.time.elapsed > finishedAt + (ctx.properties["panelAfter"]?.toFloatOrNull() ?: 2f)) {
        panelChecked = true
        sameResult(ctx)
        hudOutline(ctx)
        val panel = ctx.scene.find("ResultsPanel")?.getComponent(ScriptUiElement::class)
        val retry = ctx.scene.find("RetryButton")?.getComponent(ScriptUiElement::class)
        if (panel?.visible == true && retry?.focused == true) ctx.log.info("TEST ResultsPanel: PASS shown, Race again focused")
        else ctx.log.error("TEST ResultsPanel: FAIL panel visible ${panel?.visible}, Race again focused ${retry?.focused}")
        val board = ctx.scene.find("BoardPanel")?.getComponent(ScriptUiElement::class)
        val row = ctx.scene.find("BoardRow$loadedRank")?.getComponent(ScriptUiText::class)
        val yellow = row != null && row.color.x > 0.9f && row.color.z < 0.3f
        if (board?.visible == true && row?.visible == true && yellow && row.args.getOrNull(2) == raceTime)
            ctx.log.info("TEST BoardPanel: PASS shown, row $loadedRank is the player's (${row.args})")
        else ctx.log.error("TEST BoardPanel: FAIL board visible ${board?.visible}, row $loadedRank ${row?.args} color ${row?.color}, race $raceTime")
    }
    if (!done && ctx.time.elapsed > (ctx.properties["timeout"]?.toFloatOrNull() ?: 60f)) {
        done = true
        val p = ctx.scene.find("Player")?.transform?.position
        ctx.log.error("TEST RaceFinish: FAIL no result after the timeout, player at $p")
    }
}
