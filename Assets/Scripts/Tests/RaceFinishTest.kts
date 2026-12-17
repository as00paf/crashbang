// TEST RaceFinish: the player's GT reaches the finish and the race publishes a result (time, position, medal).
// @param timeout: Float = 60.0

var done = false

onCreate { ctx ->
    ctx.log.info("TEST RaceFinish: started")
    ctx.events.on("race.finished") { m ->
        if (done) return@on
        done = true
        val map = m as? Map<*, *>
        if (map == null || map["time"] == null || map["position"] == null || map["medal"] == null) {
            ctx.log.error("TEST RaceFinish: FAIL result incomplete: $m")
        } else {
            ctx.log.info("TEST RaceFinish: PASS race finished in ${map["time"]}, position ${map["position"]} of ${map["racers"]}, missed ${map["penalties"]}, medal ${map["medal"]}")
        }
    }
}

onUpdate { ctx, dt ->
    if (!done && ctx.time.elapsed > (ctx.properties["timeout"]?.toFloatOrNull() ?: 60f)) {
        done = true
        val p = ctx.scene.find("Player")?.transform?.position
        ctx.log.error("TEST RaceFinish: FAIL no result after the timeout, player at $p")
    }
}
