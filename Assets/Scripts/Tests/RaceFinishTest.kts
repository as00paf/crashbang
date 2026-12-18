// TEST RaceFinish: the player's GT reaches the finish and the race publishes a result (time, position, medal).
// TEST ResultsPanel: then the results panel shows (the HUD's resultsDelay is 1 s here) with Race again focused.
// @param timeout: Float = 60.0
// @param panelAfter: Float = 2.0

var done = false
var finishedAt = -1f
var panelChecked = false

onCreate { ctx ->
    ctx.log.info("TEST RaceFinish: started")
    ctx.events.on("race.finished") { m ->
        if (done) return@on
        done = true
        val map = m as? Map<*, *>
        if (map == null || map["time"] == null || map["position"] == null || map["medal"] == null) {
            ctx.log.error("TEST RaceFinish: FAIL result incomplete: $m")
        } else {
            finishedAt = ctx.time.elapsed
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
    }
    if (!done && ctx.time.elapsed > (ctx.properties["timeout"]?.toFloatOrNull() ?: 60f)) {
        done = true
        val p = ctx.scene.find("Player")?.transform?.position
        ctx.log.error("TEST RaceFinish: FAIL no result after the timeout, player at $p")
    }
}
