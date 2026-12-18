// TEST RaceFinish: the player's GT reaches the finish and the race publishes a result (time, position, medal).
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

onCreate { ctx ->
    ctx.log.info("TEST RaceFinish: started")
    boardEvents(ctx)
    ctx.events.on("race.finished") { m ->
        if (done) return@on
        done = true
        val map = m as? Map<*, *>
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
    if (finishedAt >= 0f && !panelChecked &&
        ctx.time.elapsed > finishedAt + (ctx.properties["panelAfter"]?.toFloatOrNull() ?: 2f)) {
        panelChecked = true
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
