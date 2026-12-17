// The race HUD: time, gate, position, snowballs, the countdown and short messages. On the player's finish it keeps
// the result in ctx.saves.data["result"] and opens the Results scene.
// Events in: race.hud, race.countdown, race.message, race.racer_finished, race.finished, snowball.ammo.
// @param player: String = Player
// @param messageSeconds: Float = 2.0
// @param resultsDelay: Float = 3.0
// @param resultsScene: String = Results

var countdownHide = 0f
var messageHide = 0f
var resultsIn = -1f

fun text(ctx: ScriptContext, name: String) = ctx.scene.find(name)?.getComponent(ScriptUiText::class)
fun prop(ctx: ScriptContext, name: String, def: Float) = ctx.properties[name]?.toFloatOrNull() ?: def

fun show(ctx: ScriptContext, name: String, key: String, args: List<String>) {
    val t = text(ctx, name) ?: return
    t.key = key
    t.args = args
    t.visible = true
}

onCreate { ctx ->
    val player = ctx.properties["player"] ?: "Player"
    text(ctx, "CountdownText")?.visible = false
    text(ctx, "MessageText")?.visible = false
    show(ctx, "SnowballText", "hud.snowballs", listOf("3"))
    show(ctx, "TimeText", "hud.time", listOf("0:00.00"))
    ctx.events.on("race.hud") { m ->
        val map = m as? Map<*, *> ?: return@on
        text(ctx, "TimeText")?.args = listOf(map["time"].toString())
        val gates = (map["gates"] as Number).toInt()
        val gate = minOf((map["gate"] as Number).toInt() + 1, gates)
        text(ctx, "GateText")?.args = listOf(gate.toString(), gates.toString())
        text(ctx, "PositionText")?.args = listOf(map["position"].toString(), map["racers"].toString())
    }
    ctx.events.on("snowball.ammo") { m ->
        val map = m as? Map<*, *> ?: return@on
        if (map["racer"] == player) text(ctx, "SnowballText")?.args = listOf(map["count"].toString())
    }
    ctx.events.on("race.countdown") { n ->
        val count = (n as Number).toInt()
        if (count > 0) show(ctx, "CountdownText", "hud.countdown", listOf(count.toString()))
        else show(ctx, "CountdownText", "hud.go", listOf())
        countdownHide = 1f
    }
    ctx.events.on("race.message") { key ->
        show(ctx, "MessageText", key.toString(), listOf())
        messageHide = prop(ctx, "messageSeconds", 2f)
    }
    ctx.events.on("race.racer_finished") { r ->
        if (r != player) return@on
        show(ctx, "CountdownText", "results.title", listOf())
        countdownHide = 0f
    }
    ctx.events.on("race.finished") { m ->
        val map = m as? Map<*, *> ?: return@on
        ctx.saves.data["result"] = HashMap(map.mapKeys { it.key.toString() })
        show(ctx, "CountdownText", "results.title", listOf())
        show(ctx, "MessageText", "results.time", listOf(map["time"].toString()))
        text(ctx, "TimeText")?.args = listOf(map["time"].toString())
        countdownHide = 0f
        messageHide = 0f
        resultsIn = prop(ctx, "resultsDelay", 3f)
    }
}

onUpdate { ctx, dt ->
    if (countdownHide > 0f) {
        countdownHide -= dt
        if (countdownHide <= 0f) text(ctx, "CountdownText")?.visible = false
    }
    if (messageHide > 0f) {
        messageHide -= dt
        if (messageHide <= 0f) text(ctx, "MessageText")?.visible = false
    }
    if (resultsIn > 0f) {
        resultsIn -= dt
        if (resultsIn <= 0f) {
            val scene = ctx.properties["resultsScene"] ?: "Results"
            if (!ctx.scene.load(scene)) ctx.log.warn("Hud: cannot open scene $scene")
        }
    }
}
