// The results screen: the player's time, position, gate penalties and medal from ctx.saves.data["result"]
// (written by Hud.kts at the finish), and two buttons: race again, or back to the title screen.
// @param raceScene: String = Bluebird
// @param titleScene: String = Title

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)

val medalColors = mapOf(
    "gold" to Vector4f(1f, 0.78f, 0.17f, 1f),
    "silver" to Vector4f(0.75f, 0.8f, 0.85f, 1f),
    "bronze" to Vector4f(0.85f, 0.55f, 0.3f, 1f),
    "none" to Vector4f(1f, 1f, 1f, 0.7f))

onCreate { ctx ->
    val r = ctx.saves.data["result"] as? Map<*, *>
    if (r == null) ctx.log.warn("Results: no race result (open Results after a race)")
    fun v(key: String) = r?.get(key)?.toString() ?: "-"
    text(ctx, "ResultTime")?.args = listOf(v("time"))
    text(ctx, "ResultPosition")?.args = listOf(v("position"), v("racers"))
    val seconds = (r?.get("penaltySeconds") as? Number)?.let { Math.round(it.toFloat()).toString() } ?: "0"
    text(ctx, "ResultPenalties")?.args = listOf(v("penalties"), seconds)
    val medal = r?.get("medal")?.toString() ?: "none"
    text(ctx, "ResultMedal")?.let {
        it.key = "results.medal_$medal"
        it.color = medalColors[medal] ?: medalColors.getValue("none")
    }
    ctx.log.info("Results: ${v("time")} position ${v("position")} of ${v("racers")}, medal $medal")
    ctx.events.on("ui.clicked") { click ->
        when ((click as ScriptUiClick).entity.name) {
            "RetryButton" -> ctx.scene.load(ctx.properties["raceScene"] ?: "Bluebird")
            "MenuButton" -> ctx.scene.load(ctx.properties["titleScene"] ?: "Title")
        }
    }
}
