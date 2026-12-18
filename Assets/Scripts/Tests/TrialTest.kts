// Test (Test_Trial, a copy of Bluebird): Time Trial and its ghost. Run 1 switches the game to Time Trial and
// restarts the scene; run 2 races alone (the AI racers are off) and its finish saves the ghost, then restarts;
// run 3 has a ghost, which rides down the run. Logs "TEST Trial: PASS ..." or FAIL lines.
// Events in: ghost.info, ghost.saved.

var t = 0f
var checked = false
var hasGhost = false
var ghostStart: Float? = null

onCreate { ctx ->
    val run = (ctx.saves.data["trialtest"] as? Number)?.toInt() ?: 0
    if (run == 0) {
        ctx.saves.data["mode"] = "timetrial"
        ctx.saves.data["trialtest"] = 1
        ctx.scene.restart()
        return@onCreate
    }
    ctx.log.info("TrialTest: run $run")
    ctx.events.on("ghost.info") { m -> hasGhost = (m as? Map<*, *>)?.get("has") == true }
    if (run == 1) {
        ctx.events.on("ghost.saved") { m ->
            val active = ctx.scene.find("Racer_1")?.active
            if (active != false) ctx.log.error("TEST Trial: FAIL Racer_1 still races in Time Trial")
            ctx.log.info("TrialTest: ghost saved ($m), restarting")
            ctx.saves.data["trialtest"] = 2
            ctx.scene.restart()
        }
    }
}

onUpdate { ctx, dt ->
    if ((ctx.saves.data["trialtest"] as? Number)?.toInt() != 2 || checked) return@onUpdate
    t += dt
    val g = ctx.scene.find("Ghost") ?: return@onUpdate
    if (ghostStart == null) ghostStart = g.transform.position.z
    if (t < 12f) return@onUpdate
    checked = true
    val moved = (ghostStart ?: 0f) - g.transform.position.z
    if (hasGhost && g.visible && moved > 30f) ctx.log.info("TEST Trial: PASS ghost saved, replayed %.0f m down the run".format(moved))
    else ctx.log.error("TEST Trial: FAIL ghost has=$hasGhost visible=${g.visible} moved %.1f m".format(moved))
}
